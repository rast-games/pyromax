import abc
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from ..core.MaxApiContextController import ContextController

T = TypeVar("T")


class BaseMaxApiMethod(ContextController, BaseModel, abc.ABC, Generic[T]):

    @abc.abstractmethod
    async def __call__(self, *args: Any, **kwargs: Any) -> T:
        """Execute the base max api MAX API method.

        :param args: Positional arguments forwarded to the wrapped callable.
        :type args: Any
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The method result.
        :rtype: T
        """
# ruff: noqa: N999
