from ....utils import BackoffConfig
from ...bases.MappingConstants import MappingConstants
from ..constants import Cmd as Cmd  # noqa: PLC0414 - public re-export
from ..constants import Opcode as Opcode  # noqa: PLC0414 - public re-export
from .payloads.models import (
    AppUserAgentMappingModel,
    BaseUserAgentMappingModel,
    MobileUserAgentMappingModel,
    WebUserAgentMappingModel,
)

DEVICE_TYPE_TO_USERAGENT_MODEL: dict[str, type[BaseUserAgentMappingModel]] = {
    "WEB": WebUserAgentMappingModel,
    "DESKTOP": AppUserAgentMappingModel,
    "ANDROID": MobileUserAgentMappingModel,
    "IOS": MobileUserAgentMappingModel,
}

DEFAULT_BACKOFF_CONFIG = BackoffConfig(
    min_delay=1.0, max_delay=5.0, factor=1.3, jitter=0.1
)

VERSION = 11


class ErrorCode(MappingConstants):
    """Error codes emitted by the Envelope V11 API."""

    UNSUPPORTED_CLIENT_VERSION = "client.unsupported-version"
    LOGIN_TOKEN = "login.token"
    LOGIN_CREDENTIALS = "login.cred"
    VERIFY_CODE_WRONG = "verify.code.wrong"
    LIMIT_VIOLATED = "error.limit.violate"
    CODE_ATTEMPT_LIMIT = "error.code.attempt.limit"
    AUTH_REQUEST_FORBIDDEN = "auth.request.forbidden"
    ATTACHMENT_NOT_READY = "attachment.not.ready"
    VIDEO_NOT_READY = "errors.process.attachment.video.not.ready"
    PROTOCOL_PAYLOAD = "proto.payload"
    NOT_FOUND = "not.found"
    UNKNOWN_REACTION = "error.message.like.unknown.reaction"


class HttpApiEndpoints(MappingConstants):
    CALLS_API = "https://calls.okcdn.ru/fb.do"


class ApiConstants(MappingConstants):
    CALLS_HTTP_API_APP_KEY = "CNHIJPLGDIHBABABA"


class CallsCommand(MappingConstants):
    """Commands understood by the V11 calls signaling endpoint."""

    ACCEPT_CALL = "accept-call"
    GET_ROOMS = "get-rooms"
    TRANSMIT_DATA = "transmit-data"
    CHANGE_MEDIA_SETTINGS = "change-media-settings"
    CUSTOM_DATA = "custom-data"
    UPDATE_DISPLAY_LAYOUT = "update-display-layout"
