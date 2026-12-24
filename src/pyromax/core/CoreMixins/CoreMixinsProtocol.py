from __future__ import annotations

from logging import Logger
from typing import TYPE_CHECKING, Any, Protocol, TypeVar

from ...methods import BaseMaxApiMethod

if TYPE_CHECKING:
    from ...mapping import BaseMapper

T_method = TypeVar("T_method")


class CoreMixinsProtocol(Protocol):

    mapper: BaseMapper[Any, Any]

    async def __call__(
        self,
        class_of_method: type[BaseMaxApiMethod[T_method]],
        *args: Any,
        **kwargs: Any,
    ) -> T_method: ...

    _logger: Logger | None
# ruff: noqa: N999
