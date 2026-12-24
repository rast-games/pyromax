from __future__ import annotations

from abc import abstractmethod
from collections.abc import Awaitable, Iterable
from typing import TYPE_CHECKING, Any, Generic

from typing_extensions import TypeVar

from ...mixins import AsyncInitializerMixin
from .request_response import Request, Response

if TYPE_CHECKING:
    from ...config import ExtraConfig
    from ...encoding import BaseEncoding
    from ...transport import BaseTransport
    from .methods import BaseMaxProtocolMethod

RequestType_contra = TypeVar("RequestType_contra", bound=Request[Any], contravariant=True)
ResponseType_co = TypeVar("ResponseType_co", bound=Response, covariant=True)

TRANSPORT_TYPE = TypeVar("TRANSPORT_TYPE", bound="BaseTransport[Any]", default=Any)


class BaseMaxProtocol(
    AsyncInitializerMixin, Generic[RequestType_contra, ResponseType_co, TRANSPORT_TYPE]
):

    @abstractmethod
    async def _async_init(
        self,
        transport: TRANSPORT_TYPE,
        encoding: BaseEncoding[Any, Any, Any, Any],
        extra_config: ExtraConfig,
        *args: Any,
        **kwargs: Any,
    ) -> Any: ...

    @abstractmethod
    def __init__(
        self,
        transport: BaseTransport[Any],
        encoding: BaseEncoding[Any, Any, Any, Any],
        extra_config: ExtraConfig,
        *args: Any,
        **kwargs: Any,
    ) -> None: ...

    @abstractmethod
    async def send(
        self, method: BaseMaxProtocolMethod[RequestType_contra], data: Any | None = None
    ) -> Awaitable[ResponseType_co]:
        """Send.

        :param method: BaseMaxProtocolMethod[T] instance to process.
        :type method: BaseMaxProtocolMethod[T]
        :param data: Contextual data passed through the processing pipeline.
        :type data: Any | None
        :returns: The resulting Awaitable[R] value.
        :rtype: Awaitable[R]
        """

    @abstractmethod
    async def get_updates(self) -> Iterable[Any]:
        """Retrieve updates.

        :returns: The resulting collection.
        :rtype: Iterable[Any]
        """

    @property
    @abstractmethod
    def transport(self) -> BaseTransport[Any]:
        """Transport.

        :returns: The resulting BaseTransport value.
        :rtype: BaseTransport
        """
