from .Base import BaseMaxApiMethod

NoneType = type(None)


class LogoutMethod(BaseMaxApiMethod[NoneType]):
    async def __call__(self) -> None:
        """Execute the logout MAX API method.

        :raises RuntimeError: If logout method not bound to MaxApi instance.
        """
        if not self._max_api:
            raise RuntimeError("Logout method not bound to MaxApi instance")
        return await self._max_api.mapper.call_method(
            type(self),
        )
# ruff: noqa: N999
