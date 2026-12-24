import asyncio
import unittest
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

from pyromax.config import (
    CallsConfig,
    EnvelopeMapperConfigV11,
    ExtraConfig,
    WebSocketTransportConfig,
)
from pyromax.exceptions import (
    CallCoreNotStartedError,
    CallSignalingError,
    CallSignalingServerError,
)
from pyromax.mapping.envelope.v11.mixins.calls import CallsMixin, MappingV11CallCore
from pyromax.models import (
    Call,
    CallAcceptResult,
    CallConversation,
    CallCustomDataResult,
    CallDataTransmissionResult,
    CallDisplayLayoutResult,
    CallIceCandidate,
    CallIceServer,
    CallMediaSettings,
    CallMediaSettingsChangedUpdate,
    CallMediaSettingsChangeResult,
    CallRooms,
    CallSession,
    CallSessionDescription,
    CallToken,
    CallTurnServer,
    IncomingCallEvent,
    IncomingCallSignalingConfig,
)
from pyromax.protocol import (
    BaseSignalingProtocol,
    CallsSignalingRequest,
    CallsSignalingResponse,
)


class FakeEncoding:
    def __init__(self, extra_config: ExtraConfig) -> None:
        self.extra_config = extra_config


class FakeTransport:
    def __init__(self, extra_config: ExtraConfig) -> None:
        self.extra_config = extra_config
        self.close_calls = 0

    async def close(self) -> None:
        self.close_calls += 1


class FakeCallsProtocol(
    BaseSignalingProtocol[CallsSignalingRequest, CallsSignalingResponse]
):
    connect_calls: int
    close_calls: int
    reporter_factory: Any
    updates: asyncio.Queue[list[CallsSignalingResponse]]
    sent: list[tuple[str | None, dict[str, Any]]]
    next_sequence: int

    def __init__(self, transport: FakeTransport) -> None:
        self._transport = transport
        self.connect_calls = 0
        self.close_calls = 0
        self.reporter_factory = None
        self.updates = asyncio.Queue()
        self.sent = []
        self.next_sequence = 1

    async def _async_init(self, transport: FakeTransport) -> None:
        self.__init__(transport)

    @property
    def transport(self) -> FakeTransport:
        return self._transport

    async def connect(self) -> None:
        self.connect_calls += 1

    async def close(self, pending_requests_exc: Exception | None = None) -> None:
        self.close_calls += 1
        await self._transport.close()

    def set_error_reporter_factory(self, reporter_factory: Any) -> None:
        self.reporter_factory = reporter_factory

    async def get_updates(self) -> list[CallsSignalingResponse]:
        return await self.updates.get()

    async def send(self, method: Any, data: Any = None) -> asyncio.Future[Any]:
        request = CallsSignalingRequest(sequence=self.next_sequence)
        self.next_sequence += 1
        request = await method(request)
        params = dict(data or {})
        self.sent.append((request.command, params))
        response = CallsSignalingResponse(
            type="response",
            response=request.command,
            sequence=request.sequence,
            stamp=0,
        )
        future = asyncio.get_running_loop().create_future()
        future.set_result(response)
        return future

    async def emit(self, response: CallsSignalingResponse) -> None:
        await self.updates.put([response])

    def fail(self, error: Exception) -> None:
        reporter = self.reporter_factory()
        reporter(error, "FakeCallsProtocol.reader")


class CallsCoreTest(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def make_call() -> Call:
        return Call(external_ids=[], chat_id=1)

    @staticmethod
    def make_calls_config(
        url: str = "wss://calls.test/ws",
    ) -> CallsConfig:
        return CallsConfig(
            transport=WebSocketTransportConfig(url=url),
            request_timeout=1,
        )

    def make_core(
        self,
    ) -> tuple[MappingV11CallCore, ExtraConfig, list[FakeCallsProtocol]]:
        mapper_config = EnvelopeMapperConfigV11(
            calls_config=self.make_calls_config(),
        )
        config = ExtraConfig(mapper=mapper_config)
        protocols: list[FakeCallsProtocol] = []

        def encoding_factory(extra_config: ExtraConfig) -> FakeEncoding:
            return FakeEncoding(extra_config)

        async def transport_factory(
            *,
            encoding: FakeEncoding,
            extra_config: ExtraConfig,
        ) -> FakeTransport:
            return FakeTransport(extra_config)

        async def protocol_factory(
            *,
            transport: FakeTransport,
            encoding: FakeEncoding,
            extra_config: ExtraConfig,
        ) -> FakeCallsProtocol:
            protocol = await FakeCallsProtocol(transport)
            protocols.append(protocol)
            return protocol

        config.encoding_registry = {"JsonEncoding": encoding_factory}
        config.transport_registry = {"Websocket": transport_factory}
        config.protocol_registry = {"CallsSignalingProtocol": protocol_factory}
        mapper = SimpleNamespace(
            mapper_config=config.mapper,
            extra_config=config,
        )
        return MappingV11CallCore(mapper), config, protocols  # type: ignore[arg-type]

    async def test_start_and_stop_are_idempotent_and_use_private_config(self) -> None:
        core, base_config, protocols = self.make_core()
        calls_config = self.make_calls_config("wss://runtime-calls.test/ws")

        await asyncio.gather(core.start(calls_config), core.start(calls_config))

        self.assertTrue(core.started)
        self.assertEqual(len(protocols), 1)
        self.assertEqual(protocols[0].connect_calls, 1)
        self.assertIsNot(core.stack_config, base_config)
        self.assertEqual(
            core.stack_config.transport.url,
            "wss://runtime-calls.test/ws",
        )
        self.assertNotEqual(
            base_config.transport.url,
            "wss://runtime-calls.test/ws",
        )

        await asyncio.gather(core.stop(), core.stop())

        self.assertFalse(core.started)
        self.assertEqual(protocols[0].close_calls, 1)

    async def test_mapper_binds_fresh_core_to_provided_call(self) -> None:
        core, _, _ = self.make_core()
        api = object()
        provided_call = self.make_call().as_(api)
        mapper = SimpleNamespace(
            create_call_core=lambda: core,
        )

        call = await CallsMixin.create_call(  # type: ignore[arg-type]
            mapper,
            provided_call,
        )

        self.assertIs(call, provided_call)
        self.assertIs(call.mapping_core, core)
        self.assertIs(call.bot, api)

    async def test_outgoing_workflow_is_prepared_by_v11_mapping(self) -> None:
        source_calls_config = CallsConfig(
            transport=WebSocketTransportConfig(url=""),
            request_timeout=7,
        )
        mapper_config = EnvelopeMapperConfigV11(calls_config=source_calls_config)
        mapping_core = SimpleNamespace(start=AsyncMock())
        call = Call(
            conversation_id="conversation-id",
            external_ids=[1, "2"],
            chat_id=42,
            is_video=True,
            internal_params="internal",
        ).bind_mapping_core(mapping_core)  # type: ignore[arg-type]
        token = CallToken(
            token="calls-token",
            token_lifetime_ts=100,
            token_refresh_ts=80,
        )
        session = CallSession(
            uid="signaling-uid",
            session_key="session-key",
            session_secret_key="secret",
            api_server="https://calls.test",
            external_user_id="current-user",
        )
        conversation = CallConversation(
            token="signaling-token",
            endpoint="wss://signaling.test/ws2?existing=value",
            turn_server=CallTurnServer(
                urls=["turn:turn.test"],
                username="turn-user",
                credential="turn-password",
            ),
            stun_server=CallIceServer(urls=["stun:stun.test"]),
            client_type="ONE_ME",
            device_index=3,
        )
        mapper = SimpleNamespace(
            mapper_config=mapper_config,
            get_calls_token=AsyncMock(return_value=token),
            call_auth_anonym_login=AsyncMock(return_value=session),
            create_conversation=AsyncMock(return_value=conversation),
            link_call_to_chat=AsyncMock(),
        )

        await CallsMixin.start_call(mapper, call)  # type: ignore[arg-type]

        mapper.get_calls_token.assert_awaited_once_with()
        mapper.call_auth_anonym_login.assert_awaited_once_with(
            "calls-token",
            mapper_config.user_agent_config.device_id,
        )
        mapper.create_conversation.assert_awaited_once_with(
            session_key="session-key",
            conversation_id="conversation-id",
            external_ids=[1, "2"],
            is_video=True,
        )
        mapper.link_call_to_chat.assert_awaited_once_with(
            chat_id=42,
            conversation_id="conversation-id",
            is_video=True,
            internal_params="internal",
        )
        runtime_config = mapping_core.start.await_args.args[0]
        self.assertIsNot(runtime_config, source_calls_config)
        self.assertEqual(runtime_config.request_timeout, 7)
        self.assertEqual(source_calls_config.transport.url, "")
        endpoint = urlsplit(runtime_config.transport.url)
        self.assertEqual(endpoint.netloc, "signaling.test")
        self.assertEqual(
            parse_qs(endpoint.query),
            {
                "existing": ["value"],
                "platform": ["WEB"],
                "appVersion": ["1.1"],
                "version": ["5"],
                "device": ["browser"],
                "deviceIdx": ["3"],
                "capabilities": ["603F"],
                "clientType": ["ONE_ME"],
                "tgt": ["start"],
            },
        )

    async def test_incoming_workflow_is_prepared_by_v11_mapping(self) -> None:
        mapper_config = EnvelopeMapperConfigV11(
            calls_config=CallsConfig(
                transport=WebSocketTransportConfig(url=""),
            )
        )
        mapping_core = SimpleNamespace(start=AsyncMock())
        call = Call(
            conversation_id="conversation-id",
            external_ids=[100500],
            chat_id=42,
        ).bind_mapping_core(mapping_core)  # type: ignore[arg-type]
        event = IncomingCallEvent(
            vcp="encoded-vcp",
            caller_id=100500,
            conversation_id="conversation-id",
            signaling=IncomingCallSignalingConfig(
                token="signaling-token",
                endpoint="wss://signaling.test/ws2",
                stun_server=CallIceServer(urls=["stun:stun.test"]),
                turn_server=CallTurnServer(
                    urls=["turn:turn.test"],
                    username="turn-user",
                    credential="turn-password",
                ),
            ),
        )
        session = CallSession(
            uid="signaling-uid",
            session_key="session-key",
            session_secret_key="secret",
            api_server="https://calls.test",
            external_user_id="current-user",
        )
        mapper = SimpleNamespace(
            mapper_config=mapper_config,
            get_calls_token=AsyncMock(
                return_value=CallToken(
                    token="calls-token",
                    token_lifetime_ts=100,
                    token_refresh_ts=80,
                )
            ),
            call_auth_anonym_login=AsyncMock(return_value=session),
            create_conversation=AsyncMock(),
            link_call_to_chat=AsyncMock(),
        )

        await CallsMixin.start_call(  # type: ignore[arg-type]
            mapper,
            call,
            incoming_event=event,
        )

        mapper.create_conversation.assert_not_awaited()
        mapper.link_call_to_chat.assert_not_awaited()
        runtime_config = mapping_core.start.await_args.args[0]
        endpoint = urlsplit(runtime_config.transport.url)
        self.assertEqual(endpoint.netloc, "signaling.test")
        self.assertEqual(
            parse_qs(endpoint.query),
            {
                "userId": ["signaling-uid"],
                "entityType": ["USER"],
                "conversationId": ["conversation-id"],
                "token": ["signaling-token"],
                "platform": ["WEB"],
                "appVersion": ["1.1"],
                "version": ["5"],
                "device": ["browser"],
                "deviceIdx": ["0"],
                "capabilities": ["2A03F"],
                "clientType": ["one_me"],
                "tgt": ["accept"],
            },
        )

    def test_call_core_can_only_be_assigned_once(self) -> None:
        first_core, _, _ = self.make_core()
        second_core, _, _ = self.make_core()
        call = self.make_call().bind_mapping_core(first_core)

        with self.assertRaisesRegex(AttributeError, "immutable"):
            call.bind_mapping_core(second_core)
        with self.assertRaisesRegex(AttributeError, "immutable"):
            call._mapping_core = second_core

        self.assertIs(call.mapping_core, first_core)

    async def test_send_and_recv_translate_wire_frames(self) -> None:
        core, _, protocols = self.make_core()
        await core.start(self.make_calls_config())
        protocol = protocols[0]
        call = self.make_call().bind_mapping_core(core)
        try:
            response = await CallsMixin.get_call_rooms(
                SimpleNamespace(bind_api_instance=lambda value: value),  # type: ignore[arg-type]
                call,
                with_participants=False,
            )
            self.assertIsInstance(response, CallRooms)
            self.assertEqual(response.sequence, 1)
            self.assertEqual(response.rooms, [])
            self.assertEqual(
                protocol.sent,
                [("get-rooms", {"withParticipants": False})],
            )

            await protocol.emit(
                CallsSignalingResponse(
                    type="notification",
                    notification="media-settings-changed",
                    stamp=123,
                    participantId=42,
                    mediaSettings={"isAudioEnabled": True},
                )
            )
            update = await asyncio.wait_for(
                CallsMixin.next_call_signaling_update(
                    SimpleNamespace(bind_api_instance=lambda value: value),  # type: ignore[arg-type]
                    call,
                ),
                timeout=1,
            )
            self.assertIsInstance(update, CallMediaSettingsChangedUpdate)
            self.assertEqual(update.stamp, 123)
            self.assertEqual(update.participant_id, 42)
            self.assertTrue(update.media_settings.is_audio_enabled)
        finally:
            await core.stop()

    async def test_all_signaling_commands_use_their_own_models(self) -> None:
        core, _, protocols = self.make_core()
        await core.start(self.make_calls_config())
        protocol = protocols[0]
        call = self.make_call().bind_mapping_core(core)
        mapper = SimpleNamespace(bind_api_instance=lambda value: value)
        media = CallMediaSettings(
            is_audio_enabled=True,
            is_video_enabled=False,
            is_screen_sharing_enabled=False,
            is_fast_screen_sharing_enabled=False,
            is_audio_sharing_enabled=False,
            is_animoji_enabled=False,
        )
        try:
            accepted = await CallsMixin.accept_call(  # type: ignore[arg-type]
                mapper,
                call,
                media_settings=media,
            )
            changed = await CallsMixin.change_call_media_settings(  # type: ignore[arg-type]
                mapper,
                call,
                media_settings=media,
            )
            transmitted = await CallsMixin.transmit_call_data(  # type: ignore[arg-type]
                mapper,
                call,
                participant_id=42,
                data={
                    "sdp": CallSessionDescription(
                        type="offer",
                        sdp="v=0\r\n",
                    ),
                    "candidate": CallIceCandidate(
                        candidate="candidate:1",
                        sdp_mid="0",
                        sdp_m_line_index=0,
                    ),
                },
            )
            custom = await CallsMixin.send_call_custom_data(  # type: ignore[arg-type]
                mapper,
                call,
                data={"sdk": {"type": "bad-net", "rtt": 7, "loss": 0}},
            )
            layout = await CallsMixin.update_call_display_layout(  # type: ignore[arg-type]
                mapper,
                call,
                layouts={"u42:sCAMERA": "ss"},
            )

            self.assertIsInstance(accepted, CallAcceptResult)
            self.assertIsInstance(changed, CallMediaSettingsChangeResult)
            self.assertIsInstance(transmitted, CallDataTransmissionResult)
            self.assertIsInstance(custom, CallCustomDataResult)
            self.assertIsInstance(layout, CallDisplayLayoutResult)
            self.assertEqual(
                protocol.sent,
                [
                    (
                        "accept-call",
                        {
                            "mediaSettings": {
                                "isAudioEnabled": True,
                                "isVideoEnabled": False,
                                "isScreenSharingEnabled": False,
                                "isFastScreenSharingEnabled": False,
                                "isAudioSharingEnabled": False,
                                "isAnimojiEnabled": False,
                            }
                        },
                    ),
                    (
                        "change-media-settings",
                        {
                            "mediaSettings": {
                                "isAudioEnabled": True,
                                "isVideoEnabled": False,
                                "isScreenSharingEnabled": False,
                                "isFastScreenSharingEnabled": False,
                                "isAudioSharingEnabled": False,
                                "isAnimojiEnabled": False,
                            }
                        },
                    ),
                    (
                        "transmit-data",
                        {
                            "participantId": 42,
                            "participantType": "USER",
                            "data": {
                                "sdp": {"type": "offer", "sdp": "v=0\r\n"},
                                "candidate": {
                                    "candidate": "candidate:1",
                                    "sdpMid": "0",
                                    "sdpMLineIndex": 0,
                                },
                            },
                        },
                    ),
                    (
                        "custom-data",
                        {
                            "data": {
                                "sdk": {
                                    "type": "bad-net",
                                    "rtt": 7,
                                    "loss": 0,
                                }
                            },
                            "participantId": None,
                        },
                    ),
                    (
                        "update-display-layout",
                        {"layouts": {"u42:sCAMERA": "ss"}},
                    ),
                ],
            )
        finally:
            await core.stop()

    async def test_protocol_failure_is_raised_and_start_can_rebuild(self) -> None:
        core, _, protocols = self.make_core()
        calls_config = self.make_calls_config()
        await core.start(calls_config)
        call = self.make_call().bind_mapping_core(core)
        protocols[0].fail(ConnectionError("reader crashed"))

        with self.assertRaises(CallSignalingError) as raised:
            await CallsMixin.next_call_signaling_update(
                SimpleNamespace(bind_api_instance=lambda value: value),  # type: ignore[arg-type]
                call,
            )
        self.assertIsInstance(raised.exception.cause, ConnectionError)
        self.assertFalse(core.started)

        await core.start(calls_config)
        self.assertTrue(core.started)
        self.assertEqual(len(protocols), 2)
        await core.stop()

    async def test_protocol_failure_interrupts_all_pending_receivers(self) -> None:
        core, _, protocols = self.make_core()
        await core.start(self.make_calls_config())
        call = self.make_call().bind_mapping_core(core)
        receivers = [
            asyncio.create_task(
                CallsMixin.next_call_signaling_update(
                    SimpleNamespace(bind_api_instance=lambda value: value),  # type: ignore[arg-type]
                    call,
                )
            )
            for _ in range(2)
        ]
        await asyncio.sleep(0)

        protocols[0].fail(ConnectionError("reader crashed"))

        results = await asyncio.wait_for(
            asyncio.gather(*receivers, return_exceptions=True),
            timeout=1,
        )
        self.assertTrue(
            all(isinstance(result, CallSignalingError) for result in results)
        )
        await core.stop()

    async def test_server_error_is_raised_from_update_stream(self) -> None:
        core, _, protocols = self.make_core()
        await core.start(self.make_calls_config())
        call = self.make_call().bind_mapping_core(core)
        try:
            receiver = asyncio.create_task(
                CallsMixin.next_call_signaling_update(
                    SimpleNamespace(bind_api_instance=lambda value: value),  # type: ignore[arg-type]
                    call,
                )
            )
            await asyncio.sleep(0)
            await protocols[0].emit(
                CallsSignalingResponse(
                    type="error",
                    code=0,
                    message="conversation-ended",
                    reason="HUNGUP",
                )
            )

            with self.assertRaises(CallSignalingServerError) as raised:
                await asyncio.wait_for(receiver, timeout=1)
            self.assertEqual(str(raised.exception), "conversation-ended")
            self.assertEqual(raised.exception.reason, "HUNGUP")
        finally:
            await core.stop()

    async def test_stop_unblocks_pending_receiver(self) -> None:
        core, _, _ = self.make_core()
        await core.start(self.make_calls_config())
        call = self.make_call().bind_mapping_core(core)
        receiver = asyncio.create_task(
            CallsMixin.next_call_signaling_update(
                SimpleNamespace(bind_api_instance=lambda value: value),  # type: ignore[arg-type]
                call,
            )
        )
        await asyncio.sleep(0)

        await core.stop()

        with self.assertRaises(CallCoreNotStartedError):
            await receiver


if __name__ == "__main__":
    unittest.main()
