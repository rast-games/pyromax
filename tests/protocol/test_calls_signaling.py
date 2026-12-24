import asyncio
import json
import logging
import unittest
from typing import Any

from pyromax.encoding import JsonEncoding
from pyromax.protocol.CallsSignaling import (
    CallsSignalingProtocol,
    CallsSignalingRequest,
    CallsSignalingResponse,
)
from pyromax.routing.event_router import EventRouter


class QueueTransport:
    def __init__(self) -> None:
        self.incoming: asyncio.Queue[Any] = asyncio.Queue()
        self.sent: list[Any] = []

    async def recv(self) -> Any:
        return await self.incoming.get()

    async def send(self, data: Any) -> None:
        self.sent.append(data)


class SetCommand:
    def __init__(self, command: str) -> None:
        self.command = command

    async def __call__(
        self,
        request: CallsSignalingRequest,
    ) -> CallsSignalingRequest:
        request.command = self.command
        return request


def make_protocol(
    transport: QueueTransport | None = None,
) -> CallsSignalingProtocol:
    protocol = object.__new__(CallsSignalingProtocol)
    protocol.event_router = EventRouter(
        reset_lim=float("inf"),
        initial_sequence=1,
    )
    protocol._transport = transport or QueueTransport()
    protocol._encoding = JsonEncoding(object())  # type: ignore[arg-type]
    protocol._network_lock = asyncio.Lock()
    protocol._sending_timeout = 1
    protocol._connection_id = object()
    protocol._connection_reporter = None
    protocol._logger = logging.getLogger("CallsSignalingProtocolTest")
    return protocol


class CallsSignalingTest(unittest.IsolatedAsyncioTestCase):
    async def test_sequence_starts_at_one_and_request_has_no_payload(self) -> None:
        protocol = make_protocol()

        first = await protocol.from_request({})
        second = await protocol.from_request({"withParticipants": False})

        self.assertEqual((first.sequence, second.sequence), (1, 2))
        self.assertNotIn("payload", second.model_dump(exclude_none=True))

    async def test_send_serializes_command_arguments_at_root(self) -> None:
        transport = QueueTransport()
        protocol = make_protocol(transport)

        response_future = await protocol.send(
            SetCommand("get-rooms"),
            data={"withParticipants": False},
        )

        self.assertEqual(
            json.loads(transport.sent[0]),
            {
                "sequence": 1,
                "command": "get-rooms",
                "withParticipants": False,
            },
        )
        response_future.cancel()
        await asyncio.sleep(0)

    async def test_send_preserves_explicit_null_command_argument(self) -> None:
        transport = QueueTransport()
        protocol = make_protocol(transport)

        response_future = await protocol.send(
            SetCommand("custom-data"),
            data={"participantId": None, "data": {"sdk": {"type": "bad-net"}}},
        )

        self.assertIn("participantId", json.loads(transport.sent[0]))
        self.assertIsNone(json.loads(transport.sent[0])["participantId"])
        response_future.cancel()
        await asyncio.sleep(0)

    async def test_response_matches_sequence_and_command(self) -> None:
        router = EventRouter[CallsSignalingRequest, CallsSignalingResponse](
            reset_lim=float("inf"),
            initial_sequence=1,
        )
        request = CallsSignalingRequest(sequence=1, command="get-rooms")
        response_future = router.create_record(request)

        notification = CallsSignalingResponse(
            type="notification",
            notification="settings-update",
            stamp=10,
        )
        self.assertFalse(await router.resolve_response(notification))

        wrong_command = CallsSignalingResponse(
            type="response",
            sequence=1,
            response="accept-call",
            stamp=0,
        )
        self.assertFalse(await router.resolve_response(wrong_command))
        self.assertFalse(response_future.done())

        response = CallsSignalingResponse(
            type="response",
            sequence=1,
            response="get-rooms",
            stamp=0,
        )
        self.assertTrue(await router.resolve_response(response))
        self.assertIs(await response_future, response)
        self.assertEqual(
            await router.pop_all_updates(),
            [notification, wrong_command],
        )

    async def test_connection_error_is_an_update(self) -> None:
        router = EventRouter[CallsSignalingRequest, CallsSignalingResponse](
            reset_lim=float("inf"),
            initial_sequence=1,
        )
        error = CallsSignalingResponse(
            type="error",
            code=0,
            message="conversation-ended",
            reason="HUNGUP",
        )

        self.assertFalse(await router.resolve_response(error))
        self.assertEqual(await router.pop_all_updates(), [error])

    async def test_sequence_error_can_resolve_a_request(self) -> None:
        router = EventRouter[CallsSignalingRequest, CallsSignalingResponse](
            reset_lim=float("inf"),
            initial_sequence=1,
        )
        request = CallsSignalingRequest(sequence=1, command="accept-call")
        response_future = router.create_record(request)
        error = CallsSignalingResponse(
            type="error",
            sequence=1,
            code=400,
            message="invalid-command",
        )

        self.assertTrue(await router.resolve_response(error))
        self.assertIs(await response_future, error)

    async def test_raw_ping_is_answered_before_json_decoding(self) -> None:
        transport = QueueTransport()
        protocol = make_protocol(transport)
        reader = asyncio.create_task(protocol.receive_reader())
        try:
            await transport.incoming.put("ping")
            await transport.incoming.put(
                json.dumps(
                    {
                        "type": "notification",
                        "notification": "connection",
                        "stamp": 123,
                    }
                )
            )

            updates = await asyncio.wait_for(protocol.get_updates(), timeout=1)

            self.assertEqual(transport.sent, ["pong"])
            self.assertEqual(updates[0].notification, "connection")
        finally:
            reader.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await reader


if __name__ == "__main__":
    unittest.main()
