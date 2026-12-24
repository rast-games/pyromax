from __future__ import annotations

from typing import Any

from .MapperErrors import BaseMapperError


class CallCoreError(BaseMapperError):
    """Base error raised by a mapper call core."""


class CallCoreConfigurationError(CallCoreError):
    """The calls stack cannot be resolved from its configuration."""


class CallCoreStartError(CallCoreError):
    """The signaling stack failed to start."""


class CallCoreStopError(CallCoreError):
    """The signaling stack failed to stop cleanly."""


class CallCoreNotStartedError(CallCoreError):
    """An I/O operation was requested while the call core was stopped."""


class IncomingCallDecodeError(CallCoreError):
    """An incoming-call VCP payload could not be decoded."""


class CallSignalingError(CallCoreError):
    """The active signaling connection failed."""

    def __init__(
        self,
        message: str,
        *,
        source: str | None = None,
        cause: BaseException | None = None,
    ) -> None:
        super().__init__(message)
        self.source = source
        self.cause = cause


class CallSignalingRequestError(CallSignalingError):
    """A signaling RPC request failed or timed out."""


class CallSignalingServerError(CallSignalingError):
    """The signaling server returned a frame with ``type=error``."""

    def __init__(
        self,
        message: str,
        *,
        code: int | None = None,
        reason: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, source="signaling.server")
        self.code = code
        self.reason = reason
        self.data = data or {}
# ruff: noqa: N999
