from collections.abc import Sequence

from ..models.Contact import Contact
from .Base import BaseMaxApiMethod


class GetMembersByIdsMethod(BaseMaxApiMethod[Sequence[Contact]]):
    async def __call__(
        self,
        member_ids: list[int],
    ) -> Sequence[Contact]:
        """Execute the get members by ids MAX API method.

        :param member_ids: Identifiers of the members.
        :type member_ids: list[int]
        :returns: The resulting collection.
        :rtype: Sequence[Contact]
        :raises RuntimeError: If getMembersByIdsMethod method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError(
                "GetMembersByIdsMethod method not bound to MaxApi instance"
            )
        return await self._max_api.mapper.call_method(
            type(self),
            member_ids=member_ids,
        )
# ruff: noqa: N999
