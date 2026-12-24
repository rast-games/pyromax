from abc import abstractmethod
from collections.abc import Callable, Iterable
from typing import Any, Generic

from .base import TRANSPORT_TYPE, RequestType_contra, ResponseType_co
from .StreamProtocol import StreamMaxProtocol


class BaseSignalingProtocol(
    StreamMaxProtocol[RequestType_contra, ResponseType_co, TRANSPORT_TYPE],
    Generic[RequestType_contra, ResponseType_co, TRANSPORT_TYPE],
):
    """Stream protocol for signaling requests, responses, and updates."""

    @abstractmethod
    def set_error_reporter_factory(
        self,
        exceptions_reporter_factory: Callable[[], Callable[[Exception, str], Any]]
        | None,
    ) -> None:
        """Set the reader error reporter factory, or clear it with None."""

    @abstractmethod
    async def get_updates(self) -> Iterable[ResponseType_co]:
        """Receive unsolicited signaling frames."""
# ruff: noqa: N999
