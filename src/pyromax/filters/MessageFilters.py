from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ..models import Message
from .base import Filter

if TYPE_CHECKING:
    from .. import MaxApi


class FromMeFilter(Filter):
    """Match updates that were sent by the current user."""

    @property
    def work_with(self) -> tuple[type[Message]]:
        """Work with.

        :returns: The resulting tuple[type[Message]] value.
        :rtype: tuple[type[Message]]
        """
        return (Message,)

    async def _check(self, msg: Message, max_api: MaxApi) -> bool | dict[str, Any]:
        """Check.

        :param msg: Message instance to process.
        :type msg: Message
        :param max_api: MAX client to bind or use.
        :type max_api: MaxApi
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        if not max_api:
            self._logger.warning("Required argument(max_api) not provided")
        return max_api.id == msg.sender_id




class ReplyToMessageFilter(Filter):
    """Match messages that are replies to another message."""

    @property
    def work_with(self) -> tuple[type[Message]]:
        """Work with.

        :returns: The resulting tuple[type[Message]] value.
        :rtype: tuple[type[Message]]
        """
        return (Message,)

    async def _check(self, message: Message) -> bool | dict[str, Any]:
        """Check.

        :param message: Message instance to process.
        :type message: Message
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        if not message.link:
            return False

        return message.link.type == "REPLY"





class MessageForwardFromFilter(Filter):
    """Match forwarded messages."""

    @property
    def work_with(self) -> tuple[type[Message]]:
        """Work with.

        :returns: The resulting tuple[type[Message]] value.
        :rtype: tuple[type[Message]]
        """
        return (Message,)

    async def _check(self, message: Message) -> bool | dict[str, Any]:
        """Check.

        :param message: Message instance to process.
        :type message: Message
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        if not message.link:
            return False

        return message.link.type == "FORWARD"





class MessageRemovedFilter(Filter):
    """Match removed messages."""

    @property
    def work_with(self) -> tuple[type[Message]]:
        """Work with.

        :returns: The resulting tuple[type[Message]] value.
        :rtype: tuple[type[Message]]
        """
        return (Message,)

    async def _check(self, message: Message) -> bool | dict[str, Any]:
        """Check.

        :param message: Message instance to process.
        :type message: Message
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        return message.status == "REMOVED"




class FromChatFilter(Filter):
    """Match messages from a specific chat."""

    def __init__(self, chat_ids: int | Iterable[int]) -> None:
        """Initialize the from chat filter.

        :param chat_ids: Identifiers of the chats.
        :type chat_ids: int | Iterable[int]
        """
        super().__init__()
        if isinstance(chat_ids, int):
            chat_ids = (chat_ids,)
        self.chat_ids = chat_ids

    @property
    def work_with(self) -> tuple[type[Message]]:
        """Work with.

        :returns: The resulting tuple[type[Message]] value.
        :rtype: tuple[type[Message]]
        """
        return (Message,)

    async def _check(self, msg: Message) -> bool | dict[str, Any]:
        """Check.

        :param msg: Message instance to process.
        :type msg: Message
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        return msg.chat_id in self.chat_ids


class HaveAttachFilter(Filter):
    """Match messages that contain attachments."""

    @property
    def work_with(self) -> tuple[type[Message]]:
        """Work with.

        :returns: The resulting tuple[type[Message]] value.
        :rtype: tuple[type[Message]]
        """
        return (Message,)

    async def _check(self, msg: Message) -> bool | dict[str, Any]:
        """Check.

        :param msg: Message instance to process.
        :type msg: Message
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        return bool(msg.attaches)
# ruff: noqa: N999
