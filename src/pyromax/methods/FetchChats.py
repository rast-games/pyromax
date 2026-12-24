from ..models.Chat import Chat
from .Base import BaseMaxApiMethod


class FetchChatsMethod(BaseMaxApiMethod[list[Chat]]):
    async def __call__(self, marker: int | None = None) -> list[Chat]:
        """Execute the fetch chats MAX API method.

        :param marker: Pagination marker from which to continue.
        :type marker: int | None
        :returns: The resulting collection.
        :rtype: list[Chat]
        :raises RuntimeError: If fetchChats method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError("FetchChats method not bound to MaxApi instance")

        return await self._max_api.mapper.call_method(
            type(self),
            marker=marker,
        )
# ruff: noqa: N999
