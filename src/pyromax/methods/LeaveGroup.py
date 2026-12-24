
from ..models.Message import Message
from .Base import BaseMaxApiMethod


class LeaveGroupMethod(BaseMaxApiMethod[Message | None]):
    async def __call__(self, chat_id: int) -> Message | None:
        """Execute the leave group MAX API method.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :returns: The resulting Message | None value.
        :rtype: Message | None
        :raises RuntimeError: If leaveGroup method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError("LeaveGroup method not bound to MaxApi instance")

        return await self._max_api.mapper.call_method(type(self), chat_id=chat_id)


class LeaveChannelMethod(BaseMaxApiMethod[Message | None]):
    async def __call__(self, chat_id: int) -> Message | None:
        """Execute the leave channel MAX API method.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :returns: The resulting Message | None value.
        :rtype: Message | None
        :raises RuntimeError: If leaveChannel method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError("LeaveChannel method not bound to MaxApi instance")

        return await self._max_api.mapper.call_method(type(self), chat_id=chat_id)
# ruff: noqa: N999
