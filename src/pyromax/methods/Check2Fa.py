from .Base import BaseMaxApiMethod


class Check2FaMethod(BaseMaxApiMethod[bool]):
    async def __call__(
        self,
    ) -> bool:
        """Execute the check2 fa MAX API method.

        :raises RuntimeError: If check2Fa method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError("Check2Fa method not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
        )
# ruff: noqa: N999
