from typing import Protocol

from ...mixins import AsyncConstructorMeta
from .Auth import AuthMixin
from .Calls import CallsMixin
from .Chat import ChatMixin
from .Contacts import ContactsMixin
from .File import FileMixin
from .Message import MessageMixin
from .User import UserMixin


class AsyncConstructorProtocolMeta(type(Protocol), AsyncConstructorMeta):  # type: ignore[misc]
    pass


class FullMixin(
    AuthMixin,
    CallsMixin,
    MessageMixin,
    ChatMixin,
    UserMixin,
    FileMixin,
    ContactsMixin,
):
    pass


__all__ = [
    "AsyncConstructorProtocolMeta",
    "CallsMixin",
    "FullMixin",
]
