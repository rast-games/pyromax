import abc
from typing import TYPE_CHECKING, Any, ClassVar, Generic

from typing_extensions import TypeVar

from ......exceptions import BaseMapperError
from ......protocol import BaseMaxProtocolMethod, Envelope
from ....constants import Cmd, Opcode
from ...constants import VERSION

if TYPE_CHECKING:
    from .....bases import BaseMapper
    from ...Mapper import Mapper

    MapperType = TypeVar("MapperType", default=Mapper, bound=BaseMapper[Any, Any])
else:
    MapperType = TypeVar("MapperType")


class BaseMethod(abc.ABC, BaseMaxProtocolMethod[Envelope], Generic[MapperType]):
    # Transport failures do not contain an API response, so breaker recovery
    # cycles are enabled by default and can be disabled for a specific method.
    circuit_breaker_transport_retry_enabled: ClassVar[bool] = True

    # API failures are explicit responses. Retrying them is opt-in because a
    # rejected mutating operation is not necessarily safe to replay.
    circuit_breaker_retry_safe: ClassVar[bool] = False

    def __init__(self, **kwargs: Any) -> None:
        """Initialize the base method.

        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        """
        self.args = kwargs

    @abc.abstractmethod
    async def __call__(self, request: Envelope) -> Envelope:
        """Populate an envelope for the base protocol request.

        :param request: Protocol request envelope to populate or send.
        :type request: Envelope
        :returns: The envelope populated with the request opcode and payload.
        :rtype: Envelope
        """

    _mapper: MapperType | None = None

    @property
    def mapper(self) -> MapperType:
        if self._mapper is None:
            raise BaseMapperError("Immutable mapper method not bound to mapper")
        return self._mapper

    @mapper.setter
    def mapper(self, mapper: MapperType) -> None:
        if self._mapper is not None:
            raise BaseMapperError("Immutable mapper method already bound to mapper")
        self._mapper = mapper

    @property
    def is_bound(self) -> bool:
        return self._mapper is not None

    @property
    def VERSION(self) -> int:
        if self._mapper is None:
            return VERSION
        return self._mapper.VERSION


__all__ = [
    "VERSION",
    "BaseMethod",
    "Cmd",
    "Envelope",
    "Opcode",
]
