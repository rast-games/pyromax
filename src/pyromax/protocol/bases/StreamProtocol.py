from abc import abstractmethod
from typing import Generic

from .base import TRANSPORT_TYPE, BaseMaxProtocol, RequestType_contra, ResponseType_co


class StreamMaxProtocol(
    BaseMaxProtocol[RequestType_contra, ResponseType_co, TRANSPORT_TYPE],
    Generic[RequestType_contra, ResponseType_co, TRANSPORT_TYPE],
):

    @abstractmethod
    async def connect(self) -> None:
        """Connect the protocol transport and start its response reader.

        :raises ConnectProtocolError: If the transport cannot be connected.


        :param gen: The current error gen.
        :type gen: int
        """

    @abstractmethod
    async def close(self) -> None:
        """Close."""

    @property
    @abstractmethod
    def transport(self) -> TRANSPORT_TYPE:
        """Transport.

        :returns: The resulting StreamTransport value.
        :rtype: StreamTransport
        """
# ruff: noqa: N999
