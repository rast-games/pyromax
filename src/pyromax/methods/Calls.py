from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..models import (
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
from .Base import BaseMaxApiMethod


class CreateCallMethod(BaseMaxApiMethod[Call]):
    """Attach a mapper-specific signaling core to a facade-created call."""

    async def __call__(self, call: Call) -> Call:
        if not self._max_api:
            raise RuntimeError("CreateCallMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(type(self), call=call)


class StartCallMethod(BaseMaxApiMethod[None]):
    """Prepare and start a call using the active mapper implementation."""

    async def __call__(
        self,
        call: Call,
        *,
        incoming_event: IncomingCallEvent | None = None,
    ) -> None:
        if not self._max_api:
            raise RuntimeError("StartCallMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            incoming_event=incoming_event,
        )


class GetCallRoomsMethod(BaseMaxApiMethod[CallRooms]):
    """Get the signaling rooms visible to the current call connection."""

    async def __call__(
        self,
        call: Call,
        *,
        with_participants: bool = False,
        timeout: float | None = None,
    ) -> CallRooms:
        if not self._max_api:
            raise RuntimeError("GetCallRoomsMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            with_participants=with_participants,
            timeout=timeout,
        )


class AcceptCallMethod(BaseMaxApiMethod[CallAcceptResult]):
    """Accept an incoming call with the requested initial media state."""

    async def __call__(
        self,
        call: Call,
        media_settings: CallMediaSettings,
        *,
        timeout: float | None = None,
    ) -> CallAcceptResult:
        if not self._max_api:
            raise RuntimeError("AcceptCallMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            media_settings=media_settings,
            timeout=timeout,
        )


class ChangeCallMediaSettingsMethod(BaseMaxApiMethod[CallMediaSettingsChangeResult]):
    """Publish a new complete media state for the current participant."""

    async def __call__(
        self,
        call: Call,
        media_settings: CallMediaSettings,
        *,
        timeout: float | None = None,
    ) -> CallMediaSettingsChangeResult:
        if not self._max_api:
            raise RuntimeError(
                "ChangeCallMediaSettingsMethod not bound to MaxApi instance"
            )
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            media_settings=media_settings,
            timeout=timeout,
        )


class TransmitCallDataMethod(BaseMaxApiMethod[CallDataTransmissionResult]):
    """Transmit SDP, an ICE candidate, or custom data to a participant."""

    async def __call__(
        self,
        call: Call,
        participant_id: int,
        data: Any,
        *,
        participant_type: str = "USER",
        timeout: float | None = None,
    ) -> CallDataTransmissionResult:
        if not self._max_api:
            raise RuntimeError("TransmitCallDataMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            participant_id=participant_id,
            participant_type=participant_type,
            data=data,
            timeout=timeout,
        )


class SendCallCustomDataMethod(BaseMaxApiMethod[CallCustomDataResult]):
    """Send SDK/service data through the signaling ``custom-data`` command."""

    async def __call__(
        self,
        call: Call,
        data: dict[str, Any],
        *,
        participant_id: int | None = None,
        timeout: float | None = None,
    ) -> CallCustomDataResult:
        if not self._max_api:
            raise RuntimeError("SendCallCustomDataMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            participant_id=participant_id,
            data=data,
            timeout=timeout,
        )


class UpdateCallDisplayLayoutMethod(BaseMaxApiMethod[CallDisplayLayoutResult]):
    """Report the current video layout to the signaling service."""

    async def __call__(
        self,
        call: Call,
        layouts: dict[str, str],
        *,
        timeout: float | None = None,
    ) -> CallDisplayLayoutResult:
        if not self._max_api:
            raise RuntimeError(
                "UpdateCallDisplayLayoutMethod not bound to MaxApi instance"
            )
        return await self._max_api.mapper.call_method(
            type(self),
            call=call,
            layouts=layouts,
            timeout=timeout,
        )


class NextCallSignalingUpdateMethod(BaseMaxApiMethod[CallSignalingUpdate]):
    """Wait for the next translated signaling update."""

    async def __call__(self, call: Call) -> CallSignalingUpdate:
        if not self._max_api:
            raise RuntimeError(
                "NextCallSignalingUpdateMethod not bound to MaxApi instance"
            )
        return await self._max_api.mapper.call_method(type(self), call=call)


class GetCallsTokenMethod(BaseMaxApiMethod[CallToken]):
    """Get a token for authenticating against the Calls HTTP API."""

    async def __call__(self) -> CallToken:
        if not self._max_api:
            raise RuntimeError("GetCallsTokenMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(type(self))


class LinkCallToChatMethod(BaseMaxApiMethod[CallChatLinkResult]):
    """Associate an existing calls conversation with a MAX chat."""

    async def __call__(
        self,
        chat_id: int,
        conversation_id: str,
        is_video: bool,
        internal_params: str = "",
    ) -> CallChatLinkResult:
        if not self._max_api:
            raise RuntimeError("LinkCallToChatMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            chat_id=chat_id,
            conversation_id=conversation_id,
            is_video=is_video,
            internal_params=internal_params,
        )


class AuthenticateCallsMethod(BaseMaxApiMethod[CallSession]):
    """Authenticate a session against the Calls HTTP API."""

    async def __call__(
        self,
        auth_calls_token: str,
        device_id: str,
    ) -> CallSession:
        if not self._max_api:
            raise RuntimeError("AuthenticateCallsMethod not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            auth_calls_token=auth_calls_token,
            device_id=device_id,
        )


class CreateCallConversationMethod(BaseMaxApiMethod[CallConversation]):
    """Start a conversation through the Calls HTTP API."""

    async def __call__(
        self,
        session_key: str,
        conversation_id: str,
        external_ids: Iterable[int | str],
        is_video: bool = False,
    ) -> CallConversation:
        if not self._max_api:
            raise RuntimeError(
                "CreateCallConversationMethod not bound to MaxApi instance"
            )
        return await self._max_api.mapper.call_method(
            type(self),
            session_key=session_key,
            conversation_id=conversation_id,
            external_ids=external_ids,
            is_video=is_video,
        )


__all__ = [
    "AcceptCallMethod",
    "AuthenticateCallsMethod",
    "ChangeCallMediaSettingsMethod",
    "CreateCallConversationMethod",
    "CreateCallMethod",
    "GetCallRoomsMethod",
    "GetCallsTokenMethod",
    "LinkCallToChatMethod",
    "NextCallSignalingUpdateMethod",
    "SendCallCustomDataMethod",
    "StartCallMethod",
    "TransmitCallDataMethod",
    "UpdateCallDisplayLayoutMethod",
]
# ruff: noqa: N999
