from collections.abc import Iterable
from contextlib import suppress
from typing import Any, cast

from ...config import EnvelopeMapperConfigV11
from ...methods import (
    AcceptCallMethod,
    AuthenticateCallsMethod,
    ChangeCallMediaSettingsMethod,
    CreateCallConversationMethod,
    CreateCallMethod,
    GetCallRoomsMethod,
    GetCallsTokenMethod,
    LinkCallToChatMethod,
    NextCallSignalingUpdateMethod,
    SendCallCustomDataMethod,
    StartCallMethod,
    TransmitCallDataMethod,
    UpdateCallDisplayLayoutMethod,
)
from ...models import (
    Call,
    CallAcceptResult,
    CallChatLinkResult,
    CallConversation,
    CallCustomDataResult,
    CallDataTransmissionResult,
    CallDisplayLayoutResult,
    CallMediaSettings,
    CallMediaSettingsChangeResult,
    CallRooms,
    CallSession,
    CallSignalingUpdate,
    CallToken,
    IncomingCallEvent,
)
from .CoreMixinsProtocol import CoreMixinsProtocol


class CallsMixin(CoreMixinsProtocol):
    async def create_call(
        self,
        external_ids: Iterable[int | str],
        chat_id: int,
        *,
        is_video: bool = False,
        internal_params: str = "",
    ) -> Call:
        """Create a call and let the active mapper attach its signaling core."""
        from ..client import MaxApi

        max_api = cast(MaxApi, self)
        mapper_config = cast(EnvelopeMapperConfigV11, max_api.extra_config.mapper)
        call = Call(
            external_ids=list(external_ids),
            chat_id=chat_id,
            is_video=is_video,
            internal_params=internal_params,
        ).as_(max_api)
        call.bind_calls_router(mapper_config.calls_config.calls_router_factory())
        return await self(CreateCallMethod, call=call)

    async def accept_incoming_call(
        self,
        event: IncomingCallEvent,
        *,
        media_settings: CallMediaSettings | None = None,
        timeout: float | None = None,
    ) -> Call:
        """Create, connect, and accept a call represented by an incoming event."""
        from ..client import MaxApi

        if event.signaling is None:
            from ...exceptions import IncomingCallDecodeError

            raise IncomingCallDecodeError(
                event.decode_error or "Incoming call has no signaling data"
            )

        max_api = cast(MaxApi, self)
        mapper_config = cast(EnvelopeMapperConfigV11, max_api.extra_config.mapper)
        call = Call(
            conversation_id=event.conversation_id,
            external_ids=[event.caller_id],
            chat_id=event.chat_id,
            is_video=event.is_video,
        ).as_(max_api)
        call.bind_calls_router(mapper_config.calls_config.calls_router_factory())
        call = await self(CreateCallMethod, call=call)

        initial_media = media_settings or CallMediaSettings(
            is_audio_enabled=True,
            is_video_enabled=event.is_video,
            is_screen_sharing_enabled=False,
            is_fast_screen_sharing_enabled=False,
            is_audio_sharing_enabled=False,
            is_animoji_enabled=False,
        )
        try:
            await call._start(incoming_event=event)
            await call.wait_until_connected(
                timeout=(timeout or mapper_config.calls_config.connection_timeout)
            )
            await call.accept(
                initial_media,
                timeout=timeout,
            )
            return call
        except BaseException:
            with suppress(Exception):
                await call.stop()
            raise

    async def start_call(
        self,
        call: Call,
        *,
        incoming_event: IncomingCallEvent | None = None,
    ) -> None:
        """Start a call through the active mapper's complete call workflow."""
        await self(
            StartCallMethod,
            call=call,
            incoming_event=incoming_event,
        )

    async def get_call_rooms(
        self,
        call: Call,
        *,
        with_participants: bool = False,
        timeout: float | None = None,
    ) -> CallRooms:
        return await self(
            GetCallRoomsMethod,
            call=call,
            with_participants=with_participants,
            timeout=timeout,
        )

    async def accept_call(
        self,
        call: Call,
        media_settings: CallMediaSettings,
        *,
        timeout: float | None = None,
    ) -> CallAcceptResult:
        return await self(
            AcceptCallMethod,
            call=call,
            media_settings=media_settings,
            timeout=timeout,
        )

    async def change_call_media_settings(
        self,
        call: Call,
        media_settings: CallMediaSettings,
        *,
        timeout: float | None = None,
    ) -> CallMediaSettingsChangeResult:
        return await self(
            ChangeCallMediaSettingsMethod,
            call=call,
            media_settings=media_settings,
            timeout=timeout,
        )

    async def transmit_call_data(
        self,
        call: Call,
        participant_id: int,
        data: Any,
        *,
        participant_type: str = "USER",
        timeout: float | None = None,
    ) -> CallDataTransmissionResult:
        return await self(
            TransmitCallDataMethod,
            call=call,
            participant_id=participant_id,
            participant_type=participant_type,
            data=data,
            timeout=timeout,
        )

    async def send_call_custom_data(
        self,
        call: Call,
        data: dict[str, Any],
        *,
        participant_id: int | None = None,
        timeout: float | None = None,
    ) -> CallCustomDataResult:
        return await self(
            SendCallCustomDataMethod,
            call=call,
            data=data,
            participant_id=participant_id,
            timeout=timeout,
        )

    async def update_call_display_layout(
        self,
        call: Call,
        layouts: dict[str, str],
        *,
        timeout: float | None = None,
    ) -> CallDisplayLayoutResult:
        return await self(
            UpdateCallDisplayLayoutMethod,
            call=call,
            layouts=layouts,
            timeout=timeout,
        )

    async def next_call_signaling_update(
        self,
        call: Call,
    ) -> CallSignalingUpdate:
        return await self(NextCallSignalingUpdateMethod, call=call)

    async def get_calls_token(self) -> CallToken:
        return await self(GetCallsTokenMethod)

    async def link_call_to_chat(
        self,
        chat_id: int,
        conversation_id: str,
        is_video: bool,
        internal_params: str = "",
    ) -> CallChatLinkResult:
        return await self(
            LinkCallToChatMethod,
            chat_id=chat_id,
            conversation_id=conversation_id,
            is_video=is_video,
            internal_params=internal_params,
        )

    async def authenticate_calls(
        self,
        auth_calls_token: str,
        device_id: str,
    ) -> CallSession:
        return await self(
            AuthenticateCallsMethod,
            auth_calls_token=auth_calls_token,
            device_id=device_id,
        )

    async def create_call_conversation(
        self,
        session_key: str,
        conversation_id: str,
        external_ids: Iterable[int | str],
        is_video: bool = False,
    ) -> CallConversation:
        return await self(
            CreateCallConversationMethod,
            session_key=session_key,
            conversation_id=conversation_id,
            external_ids=external_ids,
            is_video=is_video,
        )


__all__ = ["CallsMixin"]
# ruff: noqa: N999
