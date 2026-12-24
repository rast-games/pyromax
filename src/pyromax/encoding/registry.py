from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .base import BaseEncoding

ENCODINGS: dict[str, type[BaseEncoding[Any, Any, Any, Any]]] = {}


def register_encoding(
    encoding: str,
) -> Callable[
    [type[BaseEncoding[Any, Any, Any, Any]]], type[BaseEncoding[Any, Any, Any, Any]]
]:
    """Register protocol.

    :param encoding: name of protocol.
    :type encoding: str
    :returns: The resulting Callable[[type[BaseMaxProtocol[Any, Any]]], type[BaseMaxProtocol[Any, Any]]] value.
    :rtype: Callable[[type[BaseMaxProtocol[Any, Any]]], type[BaseMaxProtocol[Any, Any]]]
    """


    def wrapper(
        cls: type[BaseEncoding[Any, Any, Any, Any]],
    ) -> type[BaseEncoding[Any, Any, Any, Any]]:
        """Wrapper.

        :returns: The resulting type[BaseMaxProtocol[Any, Any]] value.
        :rtype: type[BaseMaxProtocol[Any, Any]]
        """
        ENCODINGS[encoding] = cls
        return cls

    return wrapper
