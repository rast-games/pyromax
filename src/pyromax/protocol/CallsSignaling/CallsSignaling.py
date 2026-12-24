from __future__ import annotations

import asyncio
import logging
from asyncio import Future
from collections.abc import Callable, Iterable, Mapping
from enum import StrEnum
from typing import TYPE_CHECKING, Any, cast

from pydantic import BaseModel, ConfigDict, Field

from ...encoding import BaseEncoding
from ...exceptions import (
    AlreadyCancelledError,
    BaseProtocolError,
    CloseProtocolError,
    CloseTransportError,
    ConnectProtocolError,
    ConnectTransportError,
    GetUpdatesProtocolError,
    RoutingError,
    SendingProtocolError,
    SendingTransportError,
    SequenceExhaustedError,
)
from ...routing.event_router import EventRouter
from ...transport import StreamTransport
from ...utils import hide_func_call
from ..bases import BaseMaxProtocolMethod, BaseSignalingProtocol, Request, Response
from ..registry import register_protocol

if TYPE_CHECKING:
    from ...config import ExtraConfig


class FrameTypes(StrEnum):
    notification = "notification"
    response = "response"
    error = "error"


KNOWN_FRAME_TYPES = frozenset(frame_type.value for frame_type in FrameTypes)
PING = "ping"
PONG = "pong"


class CallsSignalingFrame(BaseModel):
    """Common model settings for signaling messages.

    Signaling arguments live at the root of a message, so unknown fields must
    be retained instead of being moved into a conventional ``payload``.
    """

    model_config = ConfigDict(extra="allow")


class CallsSignalingResponse(CallsSignalingFrame, Response):
    """A server response, notification, error, or future frame type."""

    type: str
    sequence: int | None = Field(default=None, ge=1)
    stamp: int | None = None
    response: str | None = None
    notification: str | None = None

    def is_update(self) -> bool:
        """Return whether the frame belongs to the unsolicited update stream.

        Connection-level errors don't carry ``sequence`` and therefore cannot
        resolve a pending request. Sequence-bearing errors are left available
        for request correlation in case the server emits them.
        """
        if self.type == FrameTypes.notification:
            return True
        if self.type == FrameTypes.error:
            return self.sequence is None
        return self.type != FrameTypes.response

    @property
    def is_error(self) -> bool:
        return self.type == FrameTypes.error


class CallsSignalingRequest(CallsSignalingFrame, Request["CallsSignalingResponse"]):
    """A client command.

    ``command`` is temporarily optional because protocol methods receive a
    draft request and populate the operation name, just like envelope methods
    populate ``opcode`` in the main MAX protocol.
    """

    sequence: int = Field(ge=1)
    command: str | None = None

    def is_my_response(self, response: CallsSignalingResponse) -> bool:
        if response.is_update():
            return False

        if response.sequence != self.sequence:
            return False

        if response.type == FrameTypes.error:
            return True

        return (
            response.type == FrameTypes.response
            and self.command is not None
            and response.response == self.command
        )

    def __hash__(self) -> int:
        return hash((self.command, self.sequence))


@register_protocol("CallsSignalingProtocol")
class CallsSignalingProtocol(
    BaseSignalingProtocol[
        CallsSignalingRequest,
        CallsSignalingResponse,
        StreamTransport[BaseEncoding[Any, Any, Any, Any]],
    ]
):
    def __init__(
        self,
        transport: StreamTransport[BaseEncoding[Any, Any, Any, Any]],
        encoding: BaseEncoding[Any, Any, Any, Any],
        extra_config: ExtraConfig,
    ) -> None:
        if not isinstance(transport, StreamTransport):
            raise TypeError("transport must be StreamTransport")

        self.event_router: (
            EventRouter[CallsSignalingRequest, CallsSignalingResponse] | None
        )

        self._network_lock = asyncio.Lock()

        from ...config import CallsSignalingProtocolConfig

        protocol_config = extra_config.protocol

        if not isinstance(protocol_config, CallsSignalingProtocolConfig):
            raise TypeError(
                "CallsSignalingProtocol can work only with CallsSignalingProtocolConfig"
            )

        self._protocol_config = protocol_config

        self._sending_timeout = self._protocol_config.sending_timeout

        self._logger = logging.getLogger("CallsSignalingProtocol")

        self._transport = transport
        self._reader_task: asyncio.Task[Any] | None = None

        self._encoding = encoding

        self._connection_id: object | None = None
        self._connection_reporter: Callable[[Exception, str], None] | None = None

        self._exceptions_reporter_factory: (
            Callable[[], Callable[[Exception, str], Any]] | None
        ) = None

    def set_error_reporter_factory(
        self,
        exceptions_reporter_factory: (
            Callable[[], Callable[[Exception, str], Any]] | None
        ),
    ) -> None:
        """Set exceptions callback."""
        self._exceptions_reporter_factory = exceptions_reporter_factory

    @property
    def _error_reporter(self) -> Callable[[Exception, str], None] | None:
        error_reporter = None
        if self._exceptions_reporter_factory is not None:
            error_reporter = self._exceptions_reporter_factory()
        return error_reporter

    async def _async_init(
        self,
        transport: StreamTransport[BaseEncoding[Any, Any, Any, Any]],
        encoding: BaseEncoding[Any, Any, Any, Any],
        extra_config: ExtraConfig,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """Async init.

        :param transport: Transport backend or transport instance.
        :type transport: StreamTransport
        # :param ping_interval: The ping interval value.
        # :type ping_interval: int
        :raises TypeError: If transport must be StreamTransport.
        """
        if not isinstance(transport, StreamTransport):
            raise TypeError("transport must be StreamTransport")

        # Reinitialize instance state after async construction.
        # We intentionally reuse __init__ to keep IDE/type-checkers
        # aware of attribute initialization.
        hide_func_call(
            type(self).__init__,
            self,
            transport=transport,
            encoding=encoding,
            extra_config=extra_config,
        )

        self.event_router = self._new_event_router()
        self._logger.info("protocol connected")

    def _new_event_router(
        self,
    ) -> EventRouter[CallsSignalingRequest, CallsSignalingResponse]:
        """Create connection-local routing state with sequence starting at 1."""
        return EventRouter(
            self._protocol_config.max_seq,
            initial_sequence=1,
        )

    @property
    def transport(self) -> StreamTransport[BaseEncoding[Any, Any, Any, Any]]:
        """Return the stream transport used by the signaling connection."""
        return self._transport

    async def _close_after_connect_failure(self) -> None:
        """Clean up a partial connection without masking its original error."""
        try:
            await self._close()
        except CloseProtocolError as close_error:
            self._logger.warning(
                "Cleanup after connection failure also failed: %s",
                close_error,
            )

    async def connect(self) -> None:
        """Connect the protocol transport and start its response reader.

        :raises ConnectProtocolError: If the transport cannot be connected.

        """
        async with self._network_lock:

            try:
                await self._close()
            except CloseProtocolError as e:
                self._logger.warning("Closing protocol error while connect: %s", e)
                raise ConnectProtocolError("Closing error") from e

            try:
                await asyncio.wait_for(self._transport.connect(), timeout=30)

            except ConnectTransportError as e:
                await self._close_after_connect_failure()
                self._logger.exception(
                    "Transport got connection error while connecting",


                )
                raise ConnectProtocolError("Transport connection error") from e
            except TimeoutError as e:
                self._logger.error("Connection timeout")
                await self._close_after_connect_failure()
                raise ConnectProtocolError("Timeout to connect") from e
            except Exception as e:
                await self._close_after_connect_failure()
                raise ConnectProtocolError("Connect error") from e

            try:
                router = self.event_router
                if router:
                    self.event_router = None
                    await router.cancel_all()

                self.event_router = self._new_event_router()
                self._connection_id = object()
                error_reporter = self._connection_reporter = self._error_reporter
                reader_task = asyncio.create_task(self.receive_reader())

                reader_task.add_done_callback(
                    lambda task: self._reader_done(task, error_reporter)
                )
                self._reader_task = reader_task
                self._logger.info("Background tasks started")

            except Exception as start_error:
                self._logger.error("Start background tasks error")
                try:
                    await self._close()
                except CloseProtocolError as close_error:
                    self._logger.warning(
                        "Closing protocol error while connect: %s", close_error
                    )
                    raise ConnectProtocolError("Closing error") from close_error
                raise ConnectProtocolError(
                    "Start background tasks error"
                ) from start_error

    async def _close(
        self,
        pending_requests_exc: Exception | None = None,
    ) -> None:
        """Close."""
        self._connection_id = None
        self._connection_reporter = None

        self._logger.info("Closing protocol")
        reader_task = self._reader_task
        self._reader_task = None
        if reader_task:
            try:
                reader_task.cancel()
                await asyncio.wait_for(reader_task, timeout=5)
            except asyncio.CancelledError:
                self._logger.debug("Reader already cancelled(in close)")
            except TimeoutError:
                self._logger.warning("Reader task did not stop before close timeout")
            except Exception:
                self._logger.exception("Reader ended with exception")

        event_router = self.event_router
        if event_router:
            self.event_router = None
            await event_router.cancel_all(pending_requests_exc)

        self._logger.info("Terminated reader task")
        try:
            await asyncio.wait_for(self._transport.close(), timeout=30)
            self._logger.info("Transport closed")
            self._logger.info("Protocol closed")
        except TimeoutError as e:
            self._logger.warning("Transport close timeout")
            raise CloseProtocolError("Transport close timeout") from e
        except CloseTransportError as e:
            self._logger.warning("Transport close error=%s", e, exc_info=True)
            raise CloseProtocolError("Transport close error") from e
        except Exception as e:
            self._logger.warning("Transport close failed")
            raise CloseProtocolError("Transport close failed") from e

    async def close(
        self,
        pending_requests_exc: Exception | None = None,
    ) -> None:
        """Close."""
        async with self._network_lock:
            await self._close(pending_requests_exc)

    async def send(
        self,
        method: BaseMaxProtocolMethod[CallsSignalingRequest],
        data: Any | None = None,
    ) -> Future[CallsSignalingResponse]:
        """Build and send one signaling command.

        ``data`` contains command arguments placed at the root of the JSON
        object. The method sets ``command``. The returned future is resolved by
        a matching server frame; callers remain responsible for their RPC
        timeout, as in the main MAX protocol.

        :raises SendingProtocolError: If the protocol is disconnected, request
            construction fails, or the transport cannot send the frame.
        :raises TypeError: If ``data`` is not a dictionary.
        """

        if data is None:
            data = {}

        connection_id = self._connection_id

        if connection_id is None:
            raise SendingProtocolError("Protocol not connected")

        error_reporter = self._connection_reporter
        event_router = self.event_router
        if not event_router:
            raise SendingProtocolError("No event router while send")

        if not isinstance(data, dict):
            raise TypeError("Data must be dict instance")
        try:

            calls_signaling_frame = await self.from_request(request_data=data)
        except SequenceExhaustedError as e:
            self._logger.info("Session exhausted")
            try:
                if error_reporter is not None:
                    error_reporter(
                        e,
                        "CallsSignalingProtocol.EventRouter.correlator.next_counter",
                    )
            except Exception:
                self._logger.exception("Exceptions callback failed")

            raise SendingProtocolError("Session exhausted") from e
        try:
            request = await method(request=calls_signaling_frame)
        except Exception as e:
            self._logger.exception(
                "Failed to create signaling request, method: %s",
                method.__class__.__name__,
            )
            raise SendingProtocolError("Failed to create signaling request") from e

        if not request.command:
            raise SendingProtocolError("Signaling method did not set a command")

        async with self._network_lock:
            if connection_id is not self._connection_id:
                raise SendingProtocolError(
                    "Connection changed during request preparation"
                )

            try:
                record = event_router.create_record(request)
            except AlreadyCancelledError:
                raise SendingProtocolError("Event router already cancelled")
            except RoutingError as e:
                raise SendingProtocolError("Routing error") from e

            try:
                encoded_frame = self._encoding.encode(
                    # ``custom-data`` uses an explicit ``participantId: null``
                    # for the conversation-wide context, so request-side
                    # ``None`` values are protocol data rather than omissions.
                    request.model_dump(by_alias=True)
                )
                await asyncio.wait_for(
                    self._transport.send(encoded_frame), timeout=self._sending_timeout
                )
            except asyncio.CancelledError:
                await event_router.cancel_request(request)
                raise
            except TimeoutError:
                self._logger.error(
                    "Transport sending timeout for signaling request: %s", request
                )
                await event_router.cancel_request(request)
                raise SendingProtocolError("Transport sending timeout")

            except SendingTransportError as e:
                self._logger.exception("Transport sending error")
                try:
                    if error_reporter is not None:
                        error_reporter(e, "CallsSignalingProtocol.send")
                except Exception:
                    self._logger.exception("Exceptions callback failed")
                await event_router.cancel_request(request)
                raise SendingProtocolError("Transport sending error") from e
            except Exception as e:
                self._logger.exception("Sending error")
                try:
                    if error_reporter is not None:
                        error_reporter(e, "CallsSignalingProtocol.send")
                except Exception:
                    self._logger.exception("Exceptions callback failed")
                await event_router.cancel_request(request)
                raise SendingProtocolError("Sending error") from e
            self._logger.debug("Sent signaling request: %s", request)

        return record

    def _reader_done(
        self,
        task: asyncio.Task[Any],
        error_reporter: Callable[[Exception, str], Any] | None,
    ) -> None:
        """Report an exception raised by the background reader."""
        from ...utils import debug_tasks

        self._logger.debug("%s", debug_tasks())

        try:
            exc = task.exception()
        except asyncio.CancelledError:
            self._logger.warning("Reader task cancelled outer")
            return
        except Exception:
            self._logger.exception(
                "Failed to inspect reader task, get exception operation ended with unknown exception",


            )
            return
        except BaseException:
            raise

        if exc is not None:
            try:
                if error_reporter is not None:
                    self._logger.debug("Sending exception into exceptions callback")
                    error_reporter(
                        cast(Exception, exc), "CallsSignalingProtocol.receive_reader"
                    )
            except Exception:
                self._logger.exception(
                    "Exception occurred while sending reader exception into exceptions callback"
                )

                self._logger.error(
                    "Reader unhandled exception",
                    exc_info=(type(exc), exc, exc.__traceback__),
                )

    async def receive_reader(self) -> None:
        """Receive reader.

        :raises RuntimeError: If no event router while receive.
        """
        event_router = self.event_router
        if event_router is None:
            raise RuntimeError("No event router while receive")
        while True:
            raw_data = await self._transport.recv()

            heartbeat = self._heartbeat_value(raw_data)
            if heartbeat is not None:
                if heartbeat == PING:
                    await self._send_pong()
                continue

            decoded = self._encoding.decode(raw_data)
            if not isinstance(decoded, Mapping):
                raise TypeError("Decoded signaling frame must be a mapping")

            response = self.from_response(decoded)

            if response.type not in KNOWN_FRAME_TYPES:
                self._logger.debug("Unknown frame type=%s", response.type)

            self._logger.debug("fetched response %s", response)
            response_resolved = await event_router.resolve_response(response)
            if response_resolved:
                # Let the request coroutine consume a delivered response before
                # reading again.  Some API errors are immediately followed by a
                # server-side socket close; without this hand-off the lifecycle
                # observer can cancel the request and mask the domain error with
                # a generic transport failure.
                await asyncio.sleep(0)

    @staticmethod
    def _heartbeat_value(raw_data: Any) -> str | None:
        """Recognize application-level heartbeat frames before JSON decoding."""
        if raw_data in (PING, PONG):
            return cast(str, raw_data)
        if raw_data == b"ping":
            return PING
        if raw_data == b"pong":
            return PONG
        return None

    async def _send_pong(self) -> None:
        """Reply to a signaling heartbeat without consuming a sequence value."""
        try:
            async with self._network_lock:
                await asyncio.wait_for(
                    self._transport.send(PONG),
                    timeout=self._sending_timeout,
                )
        except TimeoutError as e:
            raise SendingProtocolError("Signaling pong timeout") from e
        except SendingTransportError as e:
            raise SendingProtocolError("Failed to send signaling pong") from e

    async def get_updates(self) -> Iterable[CallsSignalingResponse]:
        """Wait for and return the currently queued unsolicited frames."""
        try:
            event_router = self.event_router
            if event_router is None:
                raise GetUpdatesProtocolError("No event router while receive")
            updates = await event_router.pop_all_updates()
        except (AlreadyCancelledError, RoutingError) as e:
            self._logger.exception(
                "get_all_updates end with exception"
            )
            raise GetUpdatesProtocolError(
                "get_all_updates end with exception while getting updates"
            ) from e
        return updates

    async def from_request(self, request_data: dict[str, Any]) -> CallsSignalingRequest:
        """Create a request draft and allocate its connection-local sequence."""
        frame_data = dict(request_data)
        if "sequence" not in frame_data:
            event_router = self.event_router
            if not event_router:
                raise BaseProtocolError("no event router while parse request")
            frame_data["sequence"] = await event_router.correlator.next_counter()
        return CallsSignalingRequest(**frame_data)

    def from_response(self, data: Mapping[str, Any]) -> CallsSignalingResponse:
        """Validate a decoded server frame without discarding unknown fields."""
        return CallsSignalingResponse.model_validate(data)
# ruff: noqa: N999
