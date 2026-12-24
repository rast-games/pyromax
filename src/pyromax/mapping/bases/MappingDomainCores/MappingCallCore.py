from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, TypeVar

from .BaseMappingDomainCore import BaseAbstractMappingDomainCore

if TYPE_CHECKING:
    from ....config import CallsConfig

SendType_contra = TypeVar("SendType_contra", contravariant=True)
ReceiveType_co = TypeVar("ReceiveType_co", covariant=True)


class AbstractMappingCallCore(
    BaseAbstractMappingDomainCore,
    Protocol[SendType_contra, ReceiveType_co],
):
    """Mapper-independent lifecycle and I/O contract for one call core."""

    async def start(self, calls_config: CallsConfig) -> None: ...

    async def stop(self) -> None: ...

    async def _send(self, data: SendType_contra) -> ReceiveType_co: ...

    async def _recv(self) -> ReceiveType_co: ...
# ruff: noqa: N999
