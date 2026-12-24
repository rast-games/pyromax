from .....protocol import EnvelopeProtocol
from ....bases import BaseMapper
from ..payloads.models import BaseFileMappingModel
from .auth import AuthMixin
from .calls import CallsMixin
from .calls import MappingV11CallCore as MappingV11CallCore
from .chat import ChatMixin
from .construct import ConstructorMixin
from .contact import ContactMixin
from .file import FileMixin
from .message import MessageMixin
from .transport import TransportMixin
from .user import UserMixin


class FullMixin(  # type: ignore[misc]
    TransportMixin,
    AuthMixin,
    CallsMixin,
    ConstructorMixin,
    MessageMixin,
    ChatMixin,
    UserMixin,
    ContactMixin,
    FileMixin,
    BaseMapper[EnvelopeProtocol, BaseFileMappingModel],
):
    pass
