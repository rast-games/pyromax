from __future__ import annotations

import abc
from typing import Any, ClassVar

from ......protocol import BaseMaxProtocolMethod
from ......protocol.CallsSignaling import CallsSignalingRequest
from ...constants import CallsCommand


class BaseCallsSignalingMethod(
    BaseMaxProtocolMethod[CallsSignalingRequest],
    abc.ABC,
):
    """Immutable V11 signaling method with root-level request arguments."""

    command: ClassVar[str]

    def __init__(self, *, timeout: float | None = None, **arguments: Any) -> None:
        self.arguments = arguments
        self.timeout = timeout

    async def __call__(
        self,
        request: CallsSignalingRequest,
    ) -> CallsSignalingRequest:
        request.command = self.command
        return request


class GetCallRoomsSignalingMethod(BaseCallsSignalingMethod):
    """Build the V11 ``get-rooms`` signaling command."""

    command = CallsCommand.GET_ROOMS

    def __init__(
        self,
        *,
        with_participants: bool = False,
        timeout: float | None = None,
    ) -> None:
        super().__init__(
            timeout=timeout,
            withParticipants=with_participants,
        )


class AcceptCallSignalingMethod(BaseCallsSignalingMethod):
    """Build the V11 ``accept-call`` signaling command."""

    command = CallsCommand.ACCEPT_CALL

    def __init__(
        self,
        *,
        media_settings: dict[str, Any],
        timeout: float | None = None,
    ) -> None:
        super().__init__(timeout=timeout, mediaSettings=media_settings)


class ChangeCallMediaSettingsSignalingMethod(BaseCallsSignalingMethod):
    """Build the V11 ``change-media-settings`` signaling command."""

    command = CallsCommand.CHANGE_MEDIA_SETTINGS

    def __init__(
        self,
        *,
        media_settings: dict[str, Any],
        timeout: float | None = None,
    ) -> None:
        super().__init__(timeout=timeout, mediaSettings=media_settings)


class TransmitCallDataSignalingMethod(BaseCallsSignalingMethod):
    """Build the V11 ``transmit-data`` signaling command."""

    command = CallsCommand.TRANSMIT_DATA

    def __init__(
        self,
        *,
        participant_id: int,
        data: Any,
        participant_type: str = "USER",
        timeout: float | None = None,
    ) -> None:
        super().__init__(
            timeout=timeout,
            participantId=participant_id,
            participantType=participant_type,
            data=data,
        )


class SendCallCustomDataSignalingMethod(BaseCallsSignalingMethod):
    """Build the V11 ``custom-data`` signaling command."""

    command = CallsCommand.CUSTOM_DATA

    def __init__(
        self,
        *,
        data: dict[str, Any],
        participant_id: int | None = None,
        timeout: float | None = None,
    ) -> None:
        super().__init__(
            timeout=timeout,
            data=data,
            participantId=participant_id,
        )


class UpdateCallDisplayLayoutSignalingMethod(BaseCallsSignalingMethod):
    """Build the V11 ``update-display-layout`` signaling command."""

    command = CallsCommand.UPDATE_DISPLAY_LAYOUT

    def __init__(
        self,
        *,
        layouts: dict[str, str],
        timeout: float | None = None,
    ) -> None:
        super().__init__(timeout=timeout, layouts=layouts)


__all__ = [
    "AcceptCallSignalingMethod",
    "BaseCallsSignalingMethod",
    "ChangeCallMediaSettingsSignalingMethod",
    "GetCallRoomsSignalingMethod",
    "SendCallCustomDataSignalingMethod",
    "TransmitCallDataSignalingMethod",
    "UpdateCallDisplayLayoutSignalingMethod",
]
