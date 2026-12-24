from .BaseMaxApiException import BaseMaxApiException
from .HttpErrors import BaseMaxHttpError


class BaseMapperError(BaseMaxApiException):
    """Base class for mapper errors."""


class BaseMapperHttpError(BaseMaxHttpError, BaseMapperError):
    pass


class ApiMapperHttpError(BaseMapperHttpError):
    pass


class CallMapperHttpError(ApiMapperHttpError):
    pass


class AuthInputRequired(BaseMapperError):
    """Raised when authentication needs input that cannot be obtained."""


class RestartMapperError(BaseMapperError):
    """Raised when the mapper needs to be restarted."""


class NeedReloginMapperError(RestartMapperError):
    """The stored login token was rejected and authentication is required."""


class GetQRError(BaseMapperError):
    """Raised when QR code retrieval fails."""


class MapperApiError(BaseMapperError):
    """Raised when the remote API returns an error response."""

    title: str | None = None
    localized_message: str | None = None
    message: str | None = None
    error: str | None = None


class UnsupportedClientVersionMapperError(MapperApiError):
    """MAX rejected the application version reported by the client."""

    def __init__(self, message: str, app_version: str | None = None) -> None:
        super().__init__(message)
        self.app_version = app_version


class AlreadyFailedError(BaseMapperError):
    """Raised when a send is attempted after mapper failure."""


class MapperCancelledError(MapperApiError):
    """Raised when a send was cancelled."""


class MapperTransportError(BaseMapperError):
    """Raised when a send fails."""


class MapperConnectionError(BaseMapperError):
    pass


class MapperConnectError(MapperConnectionError):
    """Raised when connect fails."""


class MapperCloseError(MapperConnectionError):
    """Raised when close fails."""


class MapperLifecycleError(BaseMapperError):
    pass


class MapperRestartCycleError(MapperLifecycleError):
    pass


class StopLifecycleError(MapperLifecycleError):
    pass


class MapperNeedReloginLifecycleError(MapperRestartCycleError):
    pass


class MapperNotImplementedError(BaseMapperError, NotImplementedError):
    pass


class MapperNotImplementedMethodError(MapperNotImplementedError):
    pass


class MapperTransportNotSupportedForMethodError(MapperNotImplementedError):
    pass


class ReactionMapperError(MapperApiError):
    """Raised when the operations with reactions fails."""


class AttachmentUploadError(MapperApiError):
    """Raised when an attachment upload fails."""
# ruff: noqa: N999
