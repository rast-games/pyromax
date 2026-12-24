from collections.abc import Iterable

from ..models.Chat import Chat
from .Base import BaseMaxApiMethod


class DeclineJoinRequestsMethod(BaseMaxApiMethod[Chat | None]):
    async def __call__(
        self,
        chat_id: int,
        user_ids: Iterable[int],
    ) -> Chat | None:
        """Execute the decline join requests MAX API method.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param user_ids: Identifiers of the users.
        :type user_ids: Iterable[int]
        :returns: The resulting Chat | None value.
        :rtype: Chat | None
        :raises RuntimeError: If declineJoinRequests method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError(
                "DeclineJoinRequests method not bound to MaxApi instance"
            )

        return await self._max_api.mapper.call_method(
            type(self),
            chat_id=chat_id,
            user_ids=user_ids,
        )
# ruff: noqa: N999
