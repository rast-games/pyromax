from __future__ import annotations

from abc import abstractmethod
from collections.abc import AsyncGenerator, Callable, Mapping
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from pydantic import BaseModel

from ...mixins import AsyncInitializerMixin
from ...protocol import Response

if TYPE_CHECKING:
    from ...config import ExtraConfig
    from ...core import MaxApi
    from ...methods import BaseMaxApiMethod
    from ...models import ApkBuildFingerprint, BaseFileAttachment, BaseMaxObject
    from ...protocol import BaseMaxProtocol


T_protocol = TypeVar("T_protocol", bound="BaseMaxProtocol[Any, Any]")
T_file = TypeVar("T_file", bound="BaseFileAttachment")
T_method = TypeVar("T_method")
# attaches_type = TypeVar('attaches_type', bound=BaseFileAttachment)


class BaseMapper(AsyncInitializerMixin, Generic[T_protocol, T_file]):

    protocol: T_protocol

    @property
    @abstractmethod
    def DEVICE_TYPE_TO_USERAGENT_MODEL(self) -> Mapping[str, type[BaseModel]]:
        """D e v i c e t y p e t o u s e r a g e n t m o d e l.

        :returns: The resulting Mapping[str, type[BaseModel]] value.
        :rtype: Mapping[str, type[BaseModel]]
        """

    @abstractmethod
    async def _async_init(
        self,
        max_api: MaxApi,
        protocol: T_protocol,
        extra_config: ExtraConfig,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """Async init.

        :param max_api: MAX client to bind or use.
        :type max_api: MaxApi
        :param protocol: Protocol backend or protocol instance.
        :type protocol: T_protocol
        :param args: Positional arguments forwarded to the wrapped callable.
        :type args: Any
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        """

    @abstractmethod
    async def start(self, *args: Any, **kwargs: Any) -> None:
        """Initialize client.

        :param device_type: The device type value.
        :type device_type: str
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        """

    @abstractmethod
    async def stop(self) -> None:
        pass

    @abstractmethod
    async def wait_until_ready(self) -> None:
        """Wait until the mapper is connected and authorized."""

    def apply_app_version(
        self,
        app_version: str,
        fingerprint: ApkBuildFingerprint,
    ) -> None:
        """Apply an application version to the live mapper user-agent."""

        raise NotImplementedError("Mapper does not support runtime app versions")

    async def reconnect_for_app_version_change(self, app_version: str) -> None:
        """Reconnect an established mapper after its app version changes."""

        raise NotImplementedError("Mapper does not support runtime app versions")

    # async def create_call(self) -> Call:
    #     """Create a call backed by this mapper's signaling implementation."""
    #     raise NotImplementedError("Mapper does not support calls")

    @abstractmethod
    async def start_auth_flow(self, *args: Any, **kwargs: Any) -> Any: ...

    @abstractmethod
    async def end_auth_flow(
        self, token: str | None, *args: Any, **kwargs: Any
    ) -> Any: ...

    @abstractmethod
    def listen_updates(
        self, context: Any
    ) -> tuple[
        Callable[[Response], Response | BaseMaxObject], AsyncGenerator[Response, None]
    ]:
        """Listen for updates.

        :param context: Runtime context used while processing the request.
        :type context: Any
        :returns: Items produced by the iterator.
        :rtype: tuple[Callable[[Response], Response | BaseMaxObject], AsyncGenerator[Response, None]]
        """

    @abstractmethod
    async def call_method(
        self, method: type[BaseMaxApiMethod[T_method]], *args: Any, **kwargs: Any
    ) -> T_method:
        """Call a high layer method in mapper

        :param method: High layer method to call
        :type method: type[BaseMaxApiMethod[T_method]]

        :returns: High layer domain model as a rule
        :rtype: T_method

        :raises MapperNotImplementedMethodError: if mapper not support this method
        :raises MapperTransportNotSupportedForMethodError: if mapper not support this method for chosen transport

        :param args: Positional arguments forwarded to the wrapped callable.
        :type args: Any
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        """

    @property
    def VERSION(self) -> int:
        return -1
# ruff: noqa: N999
