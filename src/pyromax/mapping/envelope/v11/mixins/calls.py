from __future__ import annotations

import asyncio
from collections.abc import Iterable, Mapping
from enum import Enum
from typing import TYPE_CHECKING, Any, NoReturn, cast
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import aiohttp

from .....config import CallsConfig, ExtraConfig, from_config_to_registry
from .....encoding import BaseEncoding
from .....exceptions import (
    CallCoreConfigurationError,
    CallCoreNotStartedError,
    CallCoreStartError,
    CallCoreStopError,
    CallMapperHttpError,
    CallSignalingError,
    CallSignalingRequestError,
    IncomingCallDecodeError,
    RequestWasCancelledError,
    SendingProtocolError,
)
from .....models import (
    BaseCallSignalingUpdate,
    Call,
    CallAcceptResult,
    CallChatLinkResult,
    CallConversation,
    CallCustomDataResult,
    CallDataTransmissionResult,
    CallDisplayLayoutResult,
    CallIceCandidate,
    CallMediaSettings,
    CallMediaSettingsChangeResult,
    CallRooms,
    CallSession,
    CallSessionDescription,
    CallSignalingUpdate,
    CallToken,
    IncomingCallEvent,
)
from .....protocol import (
    BaseSignalingProtocol,
    CallsSignalingRequest,
    CallsSignalingResponse,
)
from .....transport import StreamTransport
from ....bases.MappingDomainCores import (
    AbstractMappingCallCore,
)
from ..constants import ApiConstants, HttpApiEndpoints
from ..methods.immutable import (
    AcceptCallSignalingMethod,
    BaseCallsSignalingMethod,
    ChangeCallMediaSettingsSignalingMethod,
    GetCallRoomsSignalingMethod,
    SendCallCustomDataSignalingMethod,
    TransmitCallDataSignalingMethod,
    UpdateCallDisplayLayoutSignalingMethod,
)
from ..methods.immutable import (
    GetCallsTokenMethod as GetCallsTokenV11Method,
)
from ..methods.immutable import (
    LinkCallToChatMethod as LinkCallToChatV11Method,
)
from ..payloads.calls import (
    AcceptCallResponseMappingModel,
    CallMediaSettingsMappingModel,
    CallSignalingMessageMappingModel,
    CallSignalingNotificationMappingModel,
    CallSignalingResponseMappingModel,
    ChangeMediaSettingsResponseMappingModel,
    CustomDataResponseMappingModel,
    GetCallRoomsResponseMappingModel,
    TransmitDataResponseMappingModel,
    UpdateDisplayLayoutResponseMappingModel,
)
from ..payloads.models import CallSessionData
from ..payloads.requests import (
    CallAuthAnonymLoginRequest,
    CreateConversationRequest,
    DefaultCallApiRequest,
)
from ..payloads.responses import (
    CallAuthAnonymLoginResponse,
    CreateConversationResponse,
    GetCallsTokenResponse,
    LinkCallToChatResponse,
)
from ..translate.CallsSignalingTranslate import (
    translate_calls_signaling_error,
    translate_calls_signaling_response,
)
from ..translate.ToDTO import translate_models
from .MixinProtocol import MixinProtocol

if TYPE_CHECKING:
    from ..Mapper import Mapper


class MappingV11CallCore(
    AbstractMappingCallCore[BaseCallsSignalingMethod, CallSignalingMessageMappingModel]
):
    """Own one independent signaling stack for an Envelope V11 mapper."""

    def __init__(self, mapper: Mapper) -> None:
        self._mapper = mapper
        self._lifecycle_lock = asyncio.Lock()
        self._events: asyncio.Queue[CallSignalingNotificationMappingModel] = (
            asyncio.Queue()
        )
        self._terminal_event = asyncio.Event()
        self._signaling_task: asyncio.Task[None] | None = None
        self._protocol: BaseSignalingProtocol[
            CallsSignalingRequest, CallsSignalingResponse
        ] | None = None
        self._transport: StreamTransport[BaseEncoding[Any, Any, Any, Any]] | None = None
        self._encoding: BaseEncoding[Any, Any, Any, Any] | None = None
        self._stack_config: ExtraConfig | None = None
        self._calls_config: CallsConfig | None = None
        self._failure: CallSignalingError | None = None
        self._started = False

    @property
    def started(self) -> bool:
        return self._started and self._failure is None

    @property
    def protocol(
        self,
    ) -> BaseSignalingProtocol[CallsSignalingRequest, CallsSignalingResponse] | None:
        return self._protocol

    @property
    def stack_config(self) -> ExtraConfig | None:
        """Return the private config copy used by the signaling stack."""
        return self._stack_config

    def _build_stack_config(self, calls_config: CallsConfig) -> ExtraConfig:
        # ExtraConfig may already contain live storages/interactors which are
        # neither safe nor necessary to deepcopy.  Only the three signaling
        # layers need to be independent from the main API stack.
        stack_config = self._mapper.extra_config.model_copy(deep=False)
        stack_config.transport = calls_config.transport.model_copy(deep=True)
        stack_config.encoding = calls_config.encoding.model_copy(deep=True)
        stack_config.protocol = calls_config.protocol.model_copy(deep=True)
        return stack_config

    @staticmethod
    def _resolve_backend(
        stack_config: ExtraConfig,
        layer: Any,
        registry: Mapping[str, Any],
        layer_name: str,
    ) -> Any:
        registry_key = from_config_to_registry(
            type(layer),
            configs_per_registry=stack_config._configs_per_registry,
        )
        if registry_key is None:
            raise CallCoreConfigurationError(
                f"Calls {layer_name} config is not registered: {type(layer).__name__}"
            )
        key = (
            registry_key.value if isinstance(registry_key, Enum) else str(registry_key)
        )
        backend = registry.get(key)
        if backend is None:
            raise CallCoreConfigurationError(
                f"Calls {layer_name} backend is not registered: {key}"
            )
        return backend

    async def _create_stack(self, calls_config: CallsConfig) -> None:
        stack_config = self._build_stack_config(calls_config)
        encoding_factory = self._resolve_backend(
            stack_config,
            stack_config.encoding,
            stack_config.encoding_registry,
            "encoding",
        )
        transport_factory = self._resolve_backend(
            stack_config,
            stack_config.transport,
            stack_config.transport_registry,
            "transport",
        )
        protocol_factory = self._resolve_backend(
            stack_config,
            stack_config.protocol,
            stack_config.protocol_registry,
            "protocol",
        )

        encoding = encoding_factory(stack_config)
        transport = await transport_factory(
            encoding=encoding,
            extra_config=stack_config,
        )
        self._transport = transport
        protocol = await protocol_factory(
            transport=transport,
            encoding=encoding,
            extra_config=stack_config,
        )
        if not isinstance(protocol, BaseSignalingProtocol):
            raise CallCoreConfigurationError(
                "Calls protocol must inherit BaseSignalingProtocol"
            )

        self._stack_config = stack_config
        self._encoding = encoding
        self._protocol = protocol
        protocol.set_error_reporter_factory(lambda: self._report_protocol_error)

    async def start(self, calls_config: CallsConfig) -> None:
        """Build and connect signaling; repeated calls while healthy are no-ops."""
        async with self._lifecycle_lock:
            if self.started:
                return
            if self._protocol is not None or self._transport is not None:
                try:
                    await self._stop_unlocked(notify_receiver=True)
                except CallCoreStopError:
                    # A failed old stack must not prevent a clean reconstruction.
                    pass

            self._events = asyncio.Queue()
            self._terminal_event = asyncio.Event()
            self._failure = None
            self._calls_config = calls_config.model_copy(deep=True)
            try:
                await self._create_stack(self._calls_config)
                protocol = self._protocol
                if protocol is None:
                    raise RuntimeError("Calls protocol was not created")
                # The protocol starts its reader inside connect(); mark the
                # core active first so an immediate reader failure is retained.
                self._started = True
                await protocol.connect()
                if self._failure is not None:
                    raise self._failure
                self._signaling_task = asyncio.create_task(
                    self._relay_updates(),
                    name="pyromax-calls-signaling-updates",
                )
            except asyncio.CancelledError:
                await self._cleanup_failed_start()
                raise
            except CallCoreConfigurationError:
                await self._cleanup_failed_start()
                raise
            except Exception as e:
                await self._cleanup_failed_start()
                raise CallCoreStartError("Failed to start calls signaling") from e

    async def _cleanup_failed_start(self) -> None:
        try:
            await self._stop_unlocked(notify_receiver=False)
        except CallCoreStopError:
            pass

    async def stop(self) -> None:
        """Stop signaling; repeated calls after cleanup are no-ops."""
        async with self._lifecycle_lock:
            await self._stop_unlocked(notify_receiver=True)

    async def _stop_unlocked(self, *, notify_receiver: bool) -> None:
        had_stack = any(
            value is not None
            for value in (self._signaling_task, self._protocol, self._transport)
        )
        self._started = False
        task = self._signaling_task
        self._signaling_task = None
        protocol = self._protocol
        transport = self._transport
        self._protocol = None
        self._transport = None
        self._encoding = None
        self._stack_config = None
        self._calls_config = None

        if notify_receiver and had_stack:
            # Wake receivers before potentially slow protocol/transport close.
            self._terminal_event.set()

        if task is not None and task is not asyncio.current_task():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        close_error: Exception | None = None
        if protocol is not None:
            protocol.set_error_reporter_factory(None)
            try:
                await protocol.close()
            except Exception as e:  # noqa: BLE001 - converted to call-core error
                close_error = e
        elif transport is not None:
            try:
                await transport.close()
            except Exception as e:  # noqa: BLE001 - converted to call-core error
                close_error = e

        if close_error is not None:
            raise CallCoreStopError("Failed to stop calls signaling") from close_error

    def _report_protocol_error(self, exception: Exception, source: str) -> None:
        if self._protocol is None or self._failure is not None:
            return
        self._record_failure(
            CallSignalingError(
                "Calls signaling failed",
                source=source,
                cause=exception,
            )
        )

    def _record_failure(self, error: CallSignalingError) -> None:
        if self._failure is not None:
            return
        self._failure = error
        self._started = False
        self._terminal_event.set()

    async def _relay_updates(self) -> None:
        protocol = self._protocol
        if protocol is None:
            return
        try:
            while True:
                updates = await protocol.get_updates()
                for response in updates:
                    if response.is_error:
                        self._record_failure(translate_calls_signaling_error(response))
                        return
                    mapped_response = translate_calls_signaling_response(response)
                    if not isinstance(
                        mapped_response,
                        CallSignalingNotificationMappingModel,
                    ):
                        self._record_failure(
                            CallSignalingError(
                                "Unexpected response in signaling update stream",
                                source="MappingV11CallCore._relay_updates",
                            )
                        )
                        return
                    await self._events.put(mapped_response)
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001 - protocol failures are domain errors
            self._report_protocol_error(e, "MappingV11CallCore._relay_updates")

    def _get_running_protocol(
        self,
    ) -> BaseSignalingProtocol[CallsSignalingRequest, CallsSignalingResponse]:
        if self._failure is not None:
            raise self._failure from self._failure.cause
        if not self.started or self._protocol is None:
            raise CallCoreNotStartedError("Calls signaling is not started")
        return self._protocol

    async def _send(
        self,
        method: BaseCallsSignalingMethod,
    ) -> CallSignalingResponseMappingModel:
        """Send one RPC command and return its translated acknowledgment."""
        protocol = self._get_running_protocol()
        calls_config = self._calls_config
        if calls_config is None:
            raise CallCoreNotStartedError("Calls signaling is not started")
        timeout = (
            method.timeout
            if method.timeout is not None
            else calls_config.request_timeout
        )
        try:
            response_future = await protocol.send(
                method,
                data=method.arguments,
            )
            response = await asyncio.wait_for(response_future, timeout=timeout)
        except asyncio.CancelledError:
            raise
        except (TimeoutError, SendingProtocolError, RequestWasCancelledError) as e:
            raise CallSignalingRequestError(
                f"Signaling command failed: {method.command}",
                source="MappingV11CallCore._send",
                cause=e,
            ) from e
        except Exception as e:
            raise CallSignalingRequestError(
                f"Unexpected signaling command failure: {method.command}",
                source="MappingV11CallCore._send",
                cause=e,
            ) from e

        if response.is_error:
            raise translate_calls_signaling_error(response)
        mapped_response = translate_calls_signaling_response(response)
        if not isinstance(mapped_response, CallSignalingResponseMappingModel):
            raise CallSignalingRequestError(
                f"Unexpected signaling response: {method.command}",
                source="MappingV11CallCore._send",
            )
        return mapped_response

    def _raise_terminal_state(self) -> NoReturn:
        if self._failure is not None:
            raise self._failure from self._failure.cause
        raise CallCoreNotStartedError("Calls signaling is not started")

    async def _recv(self) -> CallSignalingNotificationMappingModel:
        """Wait for an update or raise the connection's terminal error."""
        if self._terminal_event.is_set() or not self.started:
            self._raise_terminal_state()

        update_task = asyncio.create_task(self._events.get())
        terminal_task = asyncio.create_task(self._terminal_event.wait())
        try:
            done, _ = await asyncio.wait(
                (update_task, terminal_task),
                return_when=asyncio.FIRST_COMPLETED,
            )
            # A terminal state wins even when an update and an error become
            # ready during the same event-loop iteration.
            if terminal_task in done or self._terminal_event.is_set():
                self._raise_terminal_state()
            return update_task.result()
        finally:
            for task in (update_task, terminal_task):
                if not task.done():
                    task.cancel()
            await asyncio.gather(
                update_task,
                terminal_task,
                return_exceptions=True,
            )


class CallsMixin(MixinProtocol):
    CALLS_HTTP_API_ENDPOINT: str = HttpApiEndpoints.CALLS_API
    CALLS_APP_KEY: str = ApiConstants.CALLS_HTTP_API_APP_KEY

    def create_call_core(self) -> MappingV11CallCore:
        """Create an unstarted V11 core using the mapper's calls config."""
        return MappingV11CallCore(cast("Mapper", self))

    async def create_call(self, call: Call) -> Call:
        """Attach a new mapper-specific signaling core to an existing call."""
        call.bind_mapping_core(self.create_call_core())
        return call

    @staticmethod
    def _with_signaling_query(endpoint: str, values: Mapping[str, Any]) -> str:
        split = urlsplit(endpoint)
        query = dict(parse_qsl(split.query, keep_blank_values=True))
        query.update(
            {key: str(value) for key, value in values.items() if value is not None}
        )
        return urlunsplit(
            (split.scheme, split.netloc, split.path, urlencode(query), split.fragment)
        )

    @classmethod
    def _build_signaling_endpoint(
        cls,
        *,
        call: Call,
        session: CallSession,
        conversation: CallConversation,
        calls_config: CallsConfig,
        incoming: bool,
    ) -> str:
        query: dict[str, Any] = {
            "platform": calls_config.signaling_platform,
            "appVersion": calls_config.signaling_app_version,
            "version": calls_config.signaling_version,
            "device": calls_config.signaling_device,
            "deviceIdx": conversation.device_index or 0,
        }
        if incoming:
            query.update(
                {
                    "userId": session.uid,
                    "entityType": "USER",
                    "conversationId": call.conversation_id,
                    "token": conversation.token,
                    "capabilities": calls_config.incoming_capabilities,
                    "clientType": calls_config.incoming_client_type,
                    "tgt": "accept",
                }
            )
        else:
            query.update(
                {
                    "capabilities": calls_config.outgoing_capabilities,
                    "clientType": (
                        conversation.client_type or calls_config.outgoing_client_type
                    ),
                    "tgt": "start",
                }
            )
        return cls._with_signaling_query(conversation.endpoint, query)

    async def start_call(
        self,
        call: Call,
        *,
        incoming_event: IncomingCallEvent | None = None,
    ) -> None:
        """Prepare V11 call state and start the call's signaling core."""
        mapper = cast("Mapper", self)
        calls_config = mapper.mapper_config.calls_config.model_copy(deep=True)
        calls_token = await self.get_calls_token()
        session = await self.call_auth_anonym_login(
            calls_token.token,
            mapper.mapper_config.user_agent_config.device_id,
        )

        if incoming_event is None:
            conversation = await self.create_conversation(
                session_key=session.session_key,
                conversation_id=call.conversation_id,
                external_ids=call.external_ids,
                is_video=call.is_video,
            )
            await self.link_call_to_chat(
                chat_id=call.chat_id,
                conversation_id=call.conversation_id,
                is_video=call.is_video,
                internal_params=call.internal_params,
            )
        else:
            signaling = incoming_event.signaling
            if signaling is None:
                raise IncomingCallDecodeError(
                    incoming_event.decode_error or "Incoming call has no signaling data"
                )
            conversation = CallConversation(
                token=signaling.token,
                endpoint=signaling.endpoint,
                turn_server=signaling.turn_server,
                stun_server=signaling.stun_server,
                client_type=signaling.source_client,
                device_index=0,
            )

        if not getattr(calls_config.transport, "url", None):
            calls_config.transport = calls_config.transport.model_copy(
                update={
                    "url": CallsMixin._build_signaling_endpoint(
                        call=call,
                        session=session,
                        conversation=conversation,
                        calls_config=calls_config,
                        incoming=incoming_event is not None,
                    )
                },
                deep=True,
            )
        await call.mapping_core.start(calls_config)

    @staticmethod
    def _serialize_media_settings(
        media_settings: CallMediaSettings,
    ) -> dict[str, Any]:
        mapped = CallMediaSettingsMappingModel.model_validate(
            media_settings.model_dump(exclude_none=True)
        )
        return mapped.model_dump(by_alias=True, exclude_none=True)

    @classmethod
    def _serialize_call_data(cls, value: Any) -> Any:
        """Serialize known signaling values without rewriting custom JSON keys."""
        if isinstance(value, CallSessionDescription):
            return value.model_dump(exclude_none=True)
        if isinstance(value, CallIceCandidate):
            candidate = {
                "candidate": value.candidate,
                "sdpMid": value.sdp_mid,
                "sdpMLineIndex": value.sdp_m_line_index,
                "usernameFragment": value.username_fragment,
            }
            return {key: item for key, item in candidate.items() if item is not None}
        if isinstance(value, Mapping):
            return {key: cls._serialize_call_data(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [cls._serialize_call_data(item) for item in value]
        return value

    async def accept_call(
        self,
        call: Call,
        *,
        media_settings: CallMediaSettings,
        timeout: float | None = None,
    ) -> CallAcceptResult:
        response = await call.mapping_core._send(
            AcceptCallSignalingMethod(
                media_settings=CallsMixin._serialize_media_settings(media_settings),
                timeout=timeout,
            )
        )
        if not isinstance(response, AcceptCallResponseMappingModel):
            raise CallSignalingRequestError(
                "Unexpected response for accept-call",
                source="CallsMixin.accept_call",
            )
        translated = translate_models(response)
        if not isinstance(translated, CallAcceptResult):
            raise CallSignalingRequestError(
                "accept-call response was not translated to CallAcceptResult",
                source="CallsMixin.accept_call",
            )
        return self.bind_api_instance(translated)

    async def change_call_media_settings(
        self,
        call: Call,
        *,
        media_settings: CallMediaSettings,
        timeout: float | None = None,
    ) -> CallMediaSettingsChangeResult:
        response = await call.mapping_core._send(
            ChangeCallMediaSettingsSignalingMethod(
                media_settings=CallsMixin._serialize_media_settings(media_settings),
                timeout=timeout,
            )
        )
        if not isinstance(response, ChangeMediaSettingsResponseMappingModel):
            raise CallSignalingRequestError(
                "Unexpected response for change-media-settings",
                source="CallsMixin.change_call_media_settings",
            )
        translated = translate_models(response)
        if not isinstance(translated, CallMediaSettingsChangeResult):
            raise CallSignalingRequestError(
                "change-media-settings response was not translated",
                source="CallsMixin.change_call_media_settings",
            )
        return self.bind_api_instance(translated)

    async def transmit_call_data(
        self,
        call: Call,
        *,
        participant_id: int,
        data: Any,
        participant_type: str = "USER",
        timeout: float | None = None,
    ) -> CallDataTransmissionResult:
        response = await call.mapping_core._send(
            TransmitCallDataSignalingMethod(
                participant_id=participant_id,
                participant_type=participant_type,
                data=CallsMixin._serialize_call_data(data),
                timeout=timeout,
            )
        )
        if not isinstance(response, TransmitDataResponseMappingModel):
            raise CallSignalingRequestError(
                "Unexpected response for transmit-data",
                source="CallsMixin.transmit_call_data",
            )
        translated = translate_models(response)
        if not isinstance(translated, CallDataTransmissionResult):
            raise CallSignalingRequestError(
                "transmit-data response was not translated",
                source="CallsMixin.transmit_call_data",
            )
        return self.bind_api_instance(translated)

    async def send_call_custom_data(
        self,
        call: Call,
        *,
        data: dict[str, Any],
        participant_id: int | None = None,
        timeout: float | None = None,
    ) -> CallCustomDataResult:
        response = await call.mapping_core._send(
            SendCallCustomDataSignalingMethod(
                participant_id=participant_id,
                data=cast(dict[str, Any], CallsMixin._serialize_call_data(data)),
                timeout=timeout,
            )
        )
        if not isinstance(response, CustomDataResponseMappingModel):
            raise CallSignalingRequestError(
                "Unexpected response for custom-data",
                source="CallsMixin.send_call_custom_data",
            )
        translated = translate_models(response)
        if not isinstance(translated, CallCustomDataResult):
            raise CallSignalingRequestError(
                "custom-data response was not translated",
                source="CallsMixin.send_call_custom_data",
            )
        return self.bind_api_instance(translated)

    async def update_call_display_layout(
        self,
        call: Call,
        *,
        layouts: dict[str, str],
        timeout: float | None = None,
    ) -> CallDisplayLayoutResult:
        response = await call.mapping_core._send(
            UpdateCallDisplayLayoutSignalingMethod(
                layouts=layouts,
                timeout=timeout,
            )
        )
        if not isinstance(response, UpdateDisplayLayoutResponseMappingModel):
            raise CallSignalingRequestError(
                "Unexpected response for update-display-layout",
                source="CallsMixin.update_call_display_layout",
            )
        translated = translate_models(response)
        if not isinstance(translated, CallDisplayLayoutResult):
            raise CallSignalingRequestError(
                "update-display-layout response was not translated",
                source="CallsMixin.update_call_display_layout",
            )
        return self.bind_api_instance(translated)

    async def get_call_rooms(
        self,
        call: Call,
        *,
        with_participants: bool = False,
        timeout: float | None = None,
    ) -> CallRooms:
        """Translate the public rooms method into its V11 signaling method."""
        response = await call.mapping_core._send(
            GetCallRoomsSignalingMethod(
                with_participants=with_participants,
                timeout=timeout,
            )
        )
        if not isinstance(response, GetCallRoomsResponseMappingModel):
            raise CallSignalingRequestError(
                "Unexpected response for get-rooms",
                source="CallsMixin.get_call_rooms",
            )
        translated_response = translate_models(response)
        if not isinstance(translated_response, CallRooms):
            raise CallSignalingRequestError(
                "get-rooms mapping model was not translated to CallRooms",
                source="CallsMixin.get_call_rooms",
            )
        return self.bind_api_instance(translated_response)

    async def next_call_signaling_update(
        self,
        call: Call,
    ) -> CallSignalingUpdate:
        """Wait for the next update from the core owned by ``call``."""
        update = await call.mapping_core._recv()
        if not isinstance(update, CallSignalingNotificationMappingModel):
            raise CallSignalingError(
                "Unexpected signaling update mapping model",
                source="CallsMixin.next_call_signaling_update",
            )
        translated_update = translate_models(update)
        if not isinstance(translated_update, BaseCallSignalingUpdate):
            raise CallSignalingError(
                "Signaling mapping model was not translated to a domain update",
                source="CallsMixin.next_call_signaling_update",
            )
        return self.bind_api_instance(cast(CallSignalingUpdate, translated_update))

    async def get_calls_token(self) -> CallToken:
        response = await self.send(
            method=GetCallsTokenV11Method(),
        )

        mapped_response = GetCallsTokenResponse(**response.payload)
        translated_response = translate_models(mapped_response)
        if not isinstance(translated_response, CallToken):
            raise TypeError("GetCallsTokenResponse was not translated to CallToken")
        return self.bind_api_instance(translated_response)

    async def link_call_to_chat(
        self,
        chat_id: int,
        conversation_id: str,
        is_video: bool,
        internal_params: str = "",
    ) -> CallChatLinkResult:
        response = await self.send(
            method=LinkCallToChatV11Method(
                chat_id=chat_id,
                conversation_id=conversation_id,
                is_video=is_video,
                internal_params=internal_params,
            ),
        )
        mapped_response = LinkCallToChatResponse(**response.payload)
        translated_response = translate_models(mapped_response)
        if not isinstance(translated_response, CallChatLinkResult):
            raise TypeError(
                "LinkCallToChatResponse was not translated to CallChatLinkResult"
            )
        return self.bind_api_instance(translated_response)

    async def _http_calls_api(
        self,
        method: str,
        data: dict[Any, Any],
        params: Mapping[str, Any] | None = None,
    ) -> dict[Any, Any]:
        lifecycle_manager = self._lifecycle_manager
        if lifecycle_manager is None:
            raise RuntimeError("Lifecycle manager is not initialized")
        gen = lifecycle_manager.get_generation()
        request_data = DefaultCallApiRequest(
            method=method,
            format="JSON",
            application_key=self.CALLS_APP_KEY,
        ).model_dump()
        request_data.update(data)

        async with (
            aiohttp.ClientSession() as session,
            session.post(
                self.CALLS_HTTP_API_ENDPOINT,
                data=request_data,
                params=params,
            ) as response,
        ):
            try:
                response.raise_for_status()
                return cast(dict[Any, Any], await response.json())
            except aiohttp.ClientResponseError as e:
                lifecycle_manager.notify_about_exception(
                    exception=e, generation=gen, source="mapper._http_calls_api"
                )

                raise CallMapperHttpError("Api error in calls api") from e

    async def call_auth_anonym_login(
        self,
        auth_calls_token: str,
        device_id: str,
    ) -> CallSession:
        response = await self._http_calls_api(
            method="auth.anonymLogin",
            data=CallAuthAnonymLoginRequest(
                session_data=CallSessionData(
                    device_id=device_id,
                    auth_token=auth_calls_token,
                    client_type="SDK_JS",
                    client_version="1.1",
                    version=3,
                )
            ).model_dump(),
        )

        mapped_response = CallAuthAnonymLoginResponse(**response)
        translated_response = translate_models(mapped_response)
        if not isinstance(translated_response, CallSession):
            raise TypeError(
                "CallAuthAnonymLoginResponse was not translated to CallSession"
            )
        return self.bind_api_instance(translated_response)

    async def create_conversation(
        self,
        session_key: str,
        conversation_id: str,
        external_ids: Iterable[int | str],
        is_video: bool = False,
    ) -> CallConversation:
        response = await self._http_calls_api(
            method="vchat.startConversation",
            data=CreateConversationRequest(
                session_key=session_key,
                conversation_id=conversation_id,
                external_ids=",".join(map(str, external_ids)),
                is_video=is_video,
                protocol_version="5",
                payload={
                    "is_video": is_video,
                },
            ).model_dump(by_alias=True),
        )

        mapped_response = CreateConversationResponse(**response)
        translated_response = translate_models(mapped_response)
        if not isinstance(translated_response, CallConversation):
            raise TypeError(
                "CreateConversationResponse was not translated to CallConversation"
            )
        return self.bind_api_instance(translated_response)
