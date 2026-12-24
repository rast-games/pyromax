from ..models.Contact import Contact
from .Base import BaseMaxApiMethod


class AddContactMethod(BaseMaxApiMethod[Contact]):
    async def __call__(self, contact_id: int) -> Contact:
        """Execute the add contact MAX API method.

        :param contact_id: Identifier of the contact.
        :type contact_id: int
        :returns: The resulting Contact value.
        :rtype: Contact
        :raises RuntimeError: If addContact method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError("AddContact method not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
            contact_id=contact_id,
        )
# ruff: noqa: N999
