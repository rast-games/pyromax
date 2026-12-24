from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterable
from contextlib import suppress
from typing import TYPE_CHECKING, Any, Literal, Self, TypeAlias

from pydantic import Field, PrivateAttr

from ..exceptions import CallCoreNotStartedError, IncomingCallDecodeError
from .base import BaseMaxObject

if TYPE_CHECKING:
    from ..dispatcher.CallsRouter import CallsRouter
    from ..mapping.bases.MappingDomainCores import AbstractMappingCallCore


class CallToken(BaseMaxObject):
    token: str
    token_lifetime_ts: int
    token_refresh_ts: int


class CallChatLinkResult(BaseMaxObject):
    """Forward-compatible result of linking a calls conversation to a chat."""

    data: dict[str, Any] = Field(default_factory=dict)


class CallSession(BaseMaxObject):
    uid: str
    session_key: str
    session_secret_key: str
    api_server: str
    external_user_id: str


class CallIceServer(BaseMaxObject):
    urls: list[str] = Field(default_factory=list)


class CallTurnServer(CallIceServer):
    username: str
    credential: str


class CallConversation(BaseMaxObject):
    token: str | None = None
    endpoint: str
    websocket_endpoint: str | None = None
    turn_server: CallTurnServer
    stun_server: CallIceServer
    client_type: str | None = None
    device_index: int | None = None
    is_concurrent: bool = False
    p2p_forbidden: bool = False


class CallExternalId(BaseMaxObject):
    id: str
    type: str | None = None


class CallParticipant(BaseMaxObject):
    id: int
    external_id: CallExternalId | None = None
    participant_type: str | None = None
    state: str | None = None
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    media_settings: CallMediaSettings | None = None


class CallRoom(BaseMaxObject):
    id: int | str | None = None
    participants: list[CallParticipant] = Field(default_factory=list)


class CallRooms(BaseMaxObject):
    sequence: int
    stamp: int | None = None
    rooms: list[CallRoom] = Field(default_factory=list)


class CallAcceptedParticipant(BaseMaxObject):
    """One participant returned by ``accept-call``.

    The signaling wire format carries three parallel arrays.  The domain
    model deliberately joins them so callers cannot accidentally mix their
    indexes.
    """

    id: int
    type: str | None = None
    device_index: int | None = None


class CallAcceptResult(BaseMaxObject):
    sequence: int
    stamp: int | None = None
    participants: list[CallAcceptedParticipant] = Field(default_factory=list)


class CallMediaSettingsChangeResult(BaseMaxObject):
    sequence: int
    stamp: int | None = None


class CallDataTransmissionResult(BaseMaxObject):
    sequence: int
    stamp: int | None = None


class CallCustomDataResult(BaseMaxObject):
    sequence: int
    stamp: int | None = None


class CallDisplayLayoutResult(BaseMaxObject):
    sequence: int
    stamp: int | None = None


class CallMediaSettings(BaseMaxObject):
    is_audio_enabled: bool | None = None
    is_video_enabled: bool | None = None
    is_screen_sharing_enabled: bool | None = None
    is_fast_screen_sharing_enabled: bool | None = None
    is_audio_sharing_enabled: bool | None = None
    is_animoji_enabled: bool | None = None


class CallSessionDescription(BaseMaxObject):
    """SDP value accepted by and received from ``transmit-data``."""

    type: str
    sdp: str


class CallIceCandidate(BaseMaxObject):
    """ICE candidate accepted by and received from ``transmit-data``."""

    candidate: str
    sdp_mid: str | None = None
    sdp_m_line_index: int | None = None
    username_fragment: str | None = None


class CallPeer(BaseMaxObject):
    id: int
    type: str | None = None


class CallConversationParams(BaseMaxObject):
    turn: CallTurnServer | None = None
    stun: CallIceServer | None = None
    server_time: int | None = None
    activity_timeout: int | None = None


class CallMediaModifiers(BaseMaxObject):
    denoise: bool | None = None
    denoise_ann: bool | None = None


class CallConversationState(BaseMaxObject):
    id: str | None = None
    state: str | None = None
    topology: str | None = None
    participants: list[CallParticipant] = Field(default_factory=list)
    participants_limit: int | None = None
    features: list[str] = Field(default_factory=list)
    features_per_role: dict[str, Any] = Field(default_factory=dict)
    options: list[str] = Field(default_factory=list)
    client_type: str | None = None
    hand_count: int | None = None


class CallVideoSettings(BaseMaxObject):
    max_dimension: int | None = None
    max_bitrate_k: int | None = None
    max_framerate: int | None = None
    degradation_preference: str | None = None


class CallNetworkThreshold(BaseMaxObject):
    rtt: float | None = None
    loss: float | None = None


class CallNetworkSettings(BaseMaxObject):
    bad_net: CallNetworkThreshold | None = None
    good_net: CallNetworkThreshold | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class CallMarker(BaseMaxObject):
    rank: int | None = None
    ts: int | None = None


class BaseCallSignalingUpdate(BaseMaxObject):
    stamp: int | None = None


class CallConnectionUpdate(BaseCallSignalingUpdate):
    kind: Literal["connection"] = "connection"
    peer: CallPeer | None = None
    endpoint: str | None = None
    conversation_params: CallConversationParams | None = None
    conversation: CallConversationState | None = None
    is_concurrent: bool | None = None
    media_modifiers: CallMediaModifiers | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class CallSettingsUpdate(BaseCallSignalingUpdate):
    kind: Literal["settings-update"] = "settings-update"
    camera: CallVideoSettings | None = None
    screen_sharing: CallVideoSettings | None = None
    settings: CallNetworkSettings | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class CallTransmittedDataUpdate(BaseCallSignalingUpdate):
    kind: Literal["transmitted-data"] = "transmitted-data"
    data: Any = None
    peer: CallPeer | None = None
    participant_id: int | None = None
    participant_type: str | None = None


class CallMediaSettingsChangedUpdate(BaseCallSignalingUpdate):
    kind: Literal["media-settings-changed"] = "media-settings-changed"
    participant_id: int
    participant_type: str | None = None
    peer: CallPeer | None = None
    media_settings: CallMediaSettings = Field(default_factory=CallMediaSettings)


class CallFeatureSetChangedUpdate(BaseCallSignalingUpdate):
    kind: Literal["feature-set-changed"] = "feature-set-changed"
    features: list[str] = Field(default_factory=list)


class CallFeaturesPerRoleChangedUpdate(BaseCallSignalingUpdate):
    kind: Literal["features-per-role-changed"] = "features-per-role-changed"
    features_per_role: dict[str, Any] = Field(default_factory=dict)


class CallPeerRegisteredUpdate(BaseCallSignalingUpdate):
    kind: Literal["registered-peer"] = "registered-peer"
    participant_id: int | None = None
    participant_type: str | None = None
    client_type: str | None = None
    peer: CallPeer | None = None


class CallHungUpUpdate(BaseCallSignalingUpdate):
    kind: Literal["hungup"] = "hungup"
    participant_id: int | None = None
    participant_type: str | None = None
    peer: CallPeer | None = None
    markers: dict[str, CallMarker] = Field(default_factory=dict)
    device_count: int | None = None
    reason: str | None = None
    trace_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class CallConversationClosedUpdate(BaseCallSignalingUpdate):
    kind: Literal["closed-conversation"] = "closed-conversation"
    reason: str | None = None


class UnknownCallSignalingUpdate(BaseCallSignalingUpdate):
    kind: str
    data: dict[str, Any] = Field(default_factory=dict)


CallSignalingUpdate: TypeAlias = (
    CallConnectionUpdate
    | CallSettingsUpdate
    | CallTransmittedDataUpdate
    | CallMediaSettingsChangedUpdate
    | CallFeatureSetChangedUpdate
    | CallFeaturesPerRoleChangedUpdate
    | CallPeerRegisteredUpdate
    | CallHungUpUpdate
    | CallConversationClosedUpdate
    | UnknownCallSignalingUpdate
)


class IncomingCallSignalingConfig(BaseMaxObject):
    """Decoded connection data carried by an incoming-call VCP value."""

    token: str
    endpoint: str
    stun_server: CallIceServer
    turn_server: CallTurnServer
    source_client: str | None = None
    tenant_user_id: str | None = None
    expires_at: int | None = None
    is_video: bool | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class IncomingCallEvent(BaseMaxObject):
    """A call invitation delivered by the main MAX connection."""

    _accept_lock: asyncio.Lock = PrivateAttr(default_factory=asyncio.Lock)
    _accepted_call: Call | None = PrivateAttr(default=None)

    vcp: str
    caller_id: int
    conversation_id: str
    chat_id: int = 0
    call_type: str | None = None
    is_contact: bool | None = None
    signaling: IncomingCallSignalingConfig | None = None
    decode_error: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_video(self) -> bool:
        if self.call_type is not None:
            return self.call_type.upper() == "VIDEO"
        return bool(self.signaling and self.signaling.is_video)

    @property
    def accepted_call(self) -> Call | None:
        return self._accepted_call

    async def accept(
        self,
        media_settings: CallMediaSettings | None = None,
        *,
        timeout: float | None = None,
    ) -> Call:
        """Accept this invitation and return the connected domain call."""
        if self.signaling is None:
            detail = self.decode_error or "incoming call has no signaling data"
            raise IncomingCallDecodeError(detail)

        async with self._accept_lock:
            if self._accepted_call is not None:
                return self._accepted_call
            call = await self.max_api.accept_incoming_call(
                self,
                media_settings=media_settings,
                timeout=timeout,
            )
            self._accepted_call = call
            return call


class Call(BaseMaxObject):
    _mapping_core: AbstractMappingCallCore[Any, Any] = PrivateAttr()
    _calls_router: CallsRouter | None = PrivateAttr(default=None)
    _updates_task: asyncio.Task[None] | None = PrivateAttr(default=None)
    _updates_error: Exception | None = PrivateAttr(default=None)
    _started: bool = PrivateAttr(default=False)
    _lifecycle_lock: asyncio.Lock = PrivateAttr(default_factory=asyncio.Lock)
    _connection_event: asyncio.Event = PrivateAttr(default_factory=asyncio.Event)
    _connection_received: bool = PrivateAttr(default=False)
    conversation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    external_ids: list[int | str]
    is_video: bool = False
    chat_id: int
    internal_params: str = ""
    last_signaling_update: BaseCallSignalingUpdate | None = None

    def __setattr__(self, name: str, value: Any) -> None:
        if name == "_mapping_core":
            private_attributes = getattr(self, "__pydantic_private__", None)
            if private_attributes is not None and name in private_attributes:
                raise AttributeError(
                    "Call mapping core is immutable after its first assignment"
                )
        super().__setattr__(name, value)

    async def start(self) -> None:
        """Start an outgoing call idempotently."""
        await self._start()

    async def _start(
        self,
        *,
        incoming_event: IncomingCallEvent | None = None,
    ) -> None:
        async with self._lifecycle_lock:
            if self._started:
                return

            # Calls created by the public facade always receive a router.  Do
            # the check before opening signaling so a manually assembled Call
            # fails without leaking a connected core.
            _ = self.calls_router
            self._updates_error = None
            self._connection_received = False
            self._connection_event.clear()
            await self.max_api.start_call(
                call=self,
                incoming_event=incoming_event,
            )
            self._started = True
            self._updates_task = asyncio.create_task(
                self._consume_signaling_updates(),
                name=f"pyromax-call-{self.conversation_id}-updates",
            )

    async def stop(self) -> None:
        """Stop update propagation and the signaling core idempotently."""
        async with self._lifecycle_lock:
            self._started = False
            self._connection_event.set()
            task = self._updates_task
            self._updates_task = None
            if task is not None and task is not asyncio.current_task():
                with suppress(asyncio.CancelledError):
                    task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            await self._mapping_core.stop()

    async def _consume_signaling_updates(self) -> None:
        task = asyncio.current_task()
        try:
            while self._started:
                update = await self.next_signaling_update()
                if isinstance(update, CallConnectionUpdate):
                    self._connection_received = True
                    self._connection_event.set()
                await self.calls_router.propagate(update, self)
                # A handler may stop and restart this call (for example the
                # default auto-recall handler). In that case ``start`` has
                # installed a new consumer and this old task must terminate
                # instead of becoming a second signaling reader.
                if self._updates_task is not task:
                    return
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001 - retained as call lifecycle state
            self._updates_error = error
            self._connection_event.set()
            try:
                await self.stop()
            except Exception as stop_error:  # noqa: BLE001 - background task must drain
                self._updates_error = ExceptionGroup(
                    "Calls update consumer and signaling shutdown failed",
                    [error, stop_error],
                )
        finally:
            if self._updates_task is task:
                self._updates_task = None

    @property
    def started(self) -> bool:
        return self._started

    @property
    def updates_task(self) -> asyncio.Task[None] | None:
        return self._updates_task

    @property
    def updates_error(self) -> Exception | None:
        return self._updates_error

    async def wait_until_connected(self, timeout: float | None = None) -> None:
        """Wait until signaling emits its initial ``connection`` notification."""
        if not self._connection_received:
            await asyncio.wait_for(self._connection_event.wait(), timeout=timeout)
        if self._connection_received:
            return
        if self._updates_error is not None:
            raise self._updates_error
        raise CallCoreNotStartedError(
            "Calls signaling stopped before the connection notification"
        )

    @property
    def calls_router(self) -> CallsRouter:
        if self._calls_router is None:
            raise RuntimeError("Calls router has not been bound to Call")
        return self._calls_router

    @property
    def router(self) -> CallsRouter:
        """Alias used when registering handlers directly on a call."""
        return self.calls_router

    def bind_calls_router(self, router: CallsRouter) -> Self:
        from ..dispatcher.CallsRouter import CallsRouter

        if not isinstance(router, CallsRouter):
            raise TypeError("Calls router factory must return CallsRouter")
        self._calls_router = router
        return self

    @property
    def mapping_core(self) -> AbstractMappingCallCore[Any, Any]:
        """Return the mapper-specific signaling core owned by this call."""
        try:
            return self._mapping_core
        except AttributeError as e:
            raise RuntimeError("Call core has not been bound to Call") from e

    def bind_mapping_core(
        self,
        mapping_core: AbstractMappingCallCore[Any, Any],
    ) -> Self:
        """Attach the mapper-specific signaling core exactly once."""
        self._mapping_core = mapping_core
        return self

    async def get_calls_token(self) -> CallToken:
        """Get a token for the Calls HTTP API."""
        return await self.max_api.get_calls_token()

    async def authenticate(
        self,
        auth_calls_token: str,
        device_id: str,
    ) -> CallSession:
        """Authenticate a Calls HTTP API session."""
        return await self.max_api.authenticate_calls(
            auth_calls_token=auth_calls_token,
            device_id=device_id,
        )

    async def create_conversation(
        self,
        session_key: str,
        # conversation_id: str,
        external_ids: Iterable[int | str],
        is_video: bool = False,
    ) -> CallConversation:
        """Create the server-side conversation associated with this call."""
        return await self.max_api.create_call_conversation(
            session_key=session_key,
            conversation_id=self.conversation_id,
            external_ids=external_ids,
            is_video=is_video,
        )

    async def link_to_chat(
        self,
        chat_id: int,
        # conversation_id: str,
        is_video: bool,
        internal_params: str = "",
    ) -> CallChatLinkResult:
        """Link a calls conversation to a MAX chat."""
        return await self.max_api.link_call_to_chat(
            chat_id=chat_id,
            conversation_id=self.conversation_id,
            is_video=is_video,
            internal_params=internal_params,
        )

    async def get_rooms(
        self,
        *,
        with_participants: bool = False,
        timeout: float | None = None,
    ) -> CallRooms:
        """Get rooms visible through this call's signaling connection."""
        return await self.max_api.get_call_rooms(
            call=self,
            with_participants=with_participants,
            timeout=timeout,
        )

    async def accept(
        self,
        media_settings: CallMediaSettings,
        *,
        timeout: float | None = None,
    ) -> CallAcceptResult:
        """Accept this incoming call."""
        return await self.max_api.accept_call(
            call=self,
            media_settings=media_settings,
            timeout=timeout,
        )

    async def change_media_settings(
        self,
        media_settings: CallMediaSettings,
        *,
        timeout: float | None = None,
    ) -> CallMediaSettingsChangeResult:
        """Publish a new media state for this call."""
        return await self.max_api.change_call_media_settings(
            call=self,
            media_settings=media_settings,
            timeout=timeout,
        )

    async def transmit_data(
        self,
        participant_id: int,
        data: Any,
        *,
        participant_type: str = "USER",
        timeout: float | None = None,
    ) -> CallDataTransmissionResult:
        """Transmit SDP, ICE, or custom data to a call participant."""
        return await self.max_api.transmit_call_data(
            call=self,
            participant_id=participant_id,
            data=data,
            participant_type=participant_type,
            timeout=timeout,
        )

    async def send_custom_data(
        self,
        data: dict[str, Any],
        *,
        participant_id: int | None = None,
        timeout: float | None = None,
    ) -> CallCustomDataResult:
        """Send SDK/service data in this call's signaling context."""
        return await self.max_api.send_call_custom_data(
            call=self,
            data=data,
            participant_id=participant_id,
            timeout=timeout,
        )

    async def update_display_layout(
        self,
        layouts: dict[str, str],
        *,
        timeout: float | None = None,
    ) -> CallDisplayLayoutResult:
        """Report this call's current video layout."""
        return await self.max_api.update_call_display_layout(
            call=self,
            layouts=layouts,
            timeout=timeout,
        )

    async def next_signaling_update(self) -> CallSignalingUpdate:
        """Wait for the next translated signaling update for this call."""
        return await self.max_api.next_call_signaling_update(call=self)
# ruff: noqa: N999
