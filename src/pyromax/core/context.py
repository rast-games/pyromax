from __future__ import annotations

from collections.abc import Mapping
from enum import Enum
from typing import TYPE_CHECKING, Any, TypeVar, cast

from ..encoding.registry import ENCODINGS as _ENCODINGS
from ..mapping import BaseMapper
from ..mapping.registry import MAPPERS as _MAPPERS
from ..mixins import AsyncConstructorType
from ..protocol import BaseMaxProtocol
from ..protocol.registry import PROTOCOLS as _PROTOCOLS
from ..transport import BaseTransport
from ..transport.registry import TRANSPORTS as _TRANSPORTS

if TYPE_CHECKING:
    from ..models.enum.Registrys import BaseRegistry

REG = TypeVar("REG")


def from_registry(registry: Mapping[str, REG], registry_key: BaseRegistry | str) -> REG:
    if isinstance(registry_key, Enum):
        registry_key = registry_key.value
    return registry[registry_key]


PROTOCOLS = cast(dict[str, AsyncConstructorType[BaseMaxProtocol[Any, Any]]], _PROTOCOLS)
TRANSPORTS = cast(dict[str, AsyncConstructorType[BaseTransport[Any]]], _TRANSPORTS)
MAPPERS = cast(dict[str, AsyncConstructorType[BaseMapper[Any, Any]]], _MAPPERS)
ENCODINGS = _ENCODINGS
