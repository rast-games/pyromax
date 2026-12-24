import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from pyromax.config import CallsConfig, EnvelopeMapperConfigV11
from pyromax.core.CoreMixins.Calls import CallsMixin
from pyromax.dispatcher import CallsRouter
from pyromax.methods import (
    AcceptCallMethod,
    AuthenticateCallsMethod,
    ChangeCallMediaSettingsMethod,
    CreateCallConversationMethod,
    CreateCallMethod,
    GetCallRoomsMethod,
    GetCallsTokenMethod,
    LinkCallToChatMethod,
    NextCallSignalingUpdateMethod,
    SendCallCustomDataMethod,
    StartCallMethod,
    TransmitCallDataMethod,
    UpdateCallDisplayLayoutMethod,
)
from pyromax.models import (
    Call,
    CallAcceptResult,
    CallConnectionUpdate,
    CallIceServer,
    CallMediaSettings,
    CallSession,
    CallToken,
    CallTurnServer,
    IncomingCallEvent,
    IncomingCallSignalingConfig,
)


class CallsFacadeTest(unittest.IsolatedAsyncioTestCase):
    async def test_create_call_uses_high_level_method(self) -> None:
        direct_mapper_call = AsyncMock()
        invoke = AsyncMock(side_effect=lambda method, **kwargs: kwargs["call"])
        calls_router = CallsRouter()

        class Facade(SimpleNamespace):
            async def __call__(
                self,
                method: type[CreateCallMethod],
                **kwargs: object,
            ) -> Call:
                return await invoke(method, **kwargs)

        facade = Facade(
            mapper=SimpleNamespace(create_call=direct_mapper_call),
            extra_config=SimpleNamespace(
                mapper=EnvelopeMapperConfigV11(
                    calls_config=CallsConfig(
                        calls_router_factory=lambda: calls_router,
                    )
                )
            ),
        )

        result = await CallsMixin.create_call(  # type: ignore[arg-type]
            facade,
            [1, "2"],
            42,
            is_video=True,
            internal_params="internal",
        )

        self.assertIsInstance(result, Call)
        self.assertIs(result.bot, facade)
        self.assertEqual(result.external_ids, [1, "2"])
        self.assertEqual(result.chat_id, 42)
        self.assertTrue(result.is_video)
        self.assertEqual(result.internal_params, "internal")
        self.assertIs(result.router, calls_router)
        invoke.assert_awaited_once_with(CreateCallMethod, call=result)
        direct_mapper_call.assert_not_awaited()

    async def test_call_facades_use_corresponding_high_level_methods(self) -> None:
        result = object()

        class Facade(SimpleNamespace):
            async def __call__(
                self,
                method: type[object],
                **kwargs: object,
            ) -> object:
                self.invocations.append((method, kwargs))
                return result

        facade = Facade(invocations=[])
        call = Call(external_ids=[], chat_id=1)
        media_settings = CallMediaSettings(is_audio_enabled=True)

        returned = [
            await CallsMixin.start_call(  # type: ignore[arg-type]
                facade,
                call,
            ),
            await CallsMixin.get_call_rooms(  # type: ignore[arg-type]
                facade,
                call,
                with_participants=True,
                timeout=1,
            ),
            await CallsMixin.accept_call(  # type: ignore[arg-type]
                facade,
                call,
                media_settings,
                timeout=2,
            ),
            await CallsMixin.change_call_media_settings(  # type: ignore[arg-type]
                facade,
                call,
                media_settings,
                timeout=3,
            ),
            await CallsMixin.transmit_call_data(  # type: ignore[arg-type]
                facade,
                call,
                42,
                {"sdp": {"type": "offer", "sdp": "v=0"}},
                participant_type="USER",
                timeout=4,
            ),
            await CallsMixin.send_call_custom_data(  # type: ignore[arg-type]
                facade,
                call,
                {"sdk": {"type": "bad-net"}},
                participant_id=None,
                timeout=5,
            ),
            await CallsMixin.update_call_display_layout(  # type: ignore[arg-type]
                facade,
                call,
                {"u42:sCAMERA": "ss"},
                timeout=6,
            ),
            await CallsMixin.next_call_signaling_update(  # type: ignore[arg-type]
                facade,
                call,
            ),
            await CallsMixin.get_calls_token(facade),  # type: ignore[arg-type]
            await CallsMixin.link_call_to_chat(  # type: ignore[arg-type]
                facade,
                1,
                "conversation",
                True,
                "internal",
            ),
            await CallsMixin.authenticate_calls(  # type: ignore[arg-type]
                facade,
                "calls-token",
                "device",
            ),
            await CallsMixin.create_call_conversation(  # type: ignore[arg-type]
                facade,
                "session",
                "conversation",
                [1, "2"],
                True,
            ),
        ]

        self.assertIsNone(returned[0])
        self.assertTrue(all(item is result for item in returned[1:]))
        self.assertEqual(
            facade.invocations,
            [
                (
                    StartCallMethod,
                    {"call": call, "incoming_event": None},
                ),
                (
                    GetCallRoomsMethod,
                    {
                        "call": call,
                        "with_participants": True,
                        "timeout": 1,
                    },
                ),
                (
                    AcceptCallMethod,
                    {
                        "call": call,
                        "media_settings": media_settings,
                        "timeout": 2,
                    },
                ),
                (
                    ChangeCallMediaSettingsMethod,
                    {
                        "call": call,
                        "media_settings": media_settings,
                        "timeout": 3,
                    },
                ),
                (
                    TransmitCallDataMethod,
                    {
                        "call": call,
                        "participant_id": 42,
                        "participant_type": "USER",
                        "data": {"sdp": {"type": "offer", "sdp": "v=0"}},
                        "timeout": 4,
                    },
                ),
                (
                    SendCallCustomDataMethod,
                    {
                        "call": call,
                        "data": {"sdk": {"type": "bad-net"}},
                        "participant_id": None,
                        "timeout": 5,
                    },
                ),
                (
                    UpdateCallDisplayLayoutMethod,
                    {
                        "call": call,
                        "layouts": {"u42:sCAMERA": "ss"},
                        "timeout": 6,
                    },
                ),
                (NextCallSignalingUpdateMethod, {"call": call}),
                (GetCallsTokenMethod, {}),
                (
                    LinkCallToChatMethod,
                    {
                        "chat_id": 1,
                        "conversation_id": "conversation",
                        "is_video": True,
                        "internal_params": "internal",
                    },
                ),
                (
                    AuthenticateCallsMethod,
                    {
                        "auth_calls_token": "calls-token",
                        "device_id": "device",
                    },
                ),
                (
                    CreateCallConversationMethod,
                    {
                        "session_key": "session",
                        "conversation_id": "conversation",
                        "external_ids": [1, "2"],
                        "is_video": True,
                    },
                ),
            ],
        )

    async def test_incoming_event_accept_returns_started_call(self) -> None:
        updates: asyncio.Queue[CallConnectionUpdate] = asyncio.Queue()
        await updates.put(CallConnectionUpdate())
        mapping_core = SimpleNamespace(start=AsyncMock(), stop=AsyncMock())
        accepted = CallAcceptResult(sequence=1, stamp=0)
        calls_router = CallsRouter()
        mapper_config = EnvelopeMapperConfigV11(
            calls_config=CallsConfig(
                calls_router_factory=lambda: calls_router,
            )
        )

        class Facade(SimpleNamespace):
            async def __call__(
                self,
                method: type[object],
                **kwargs: object,
            ) -> object:
                self.invocations.append((method, kwargs))
                call = kwargs["call"]
                assert isinstance(call, Call)
                if method is CreateCallMethod:
                    return call.bind_mapping_core(mapping_core)  # type: ignore[arg-type]
                if method is StartCallMethod:
                    return None
                raise AssertionError(f"Unexpected method: {method}")

            async def accept_incoming_call(
                self,
                event: IncomingCallEvent,
                *,
                media_settings: CallMediaSettings | None = None,
                timeout: float | None = None,
            ) -> Call:
                return await CallsMixin.accept_incoming_call(  # type: ignore[arg-type]
                    self,
                    event,
                    media_settings=media_settings,
                    timeout=timeout,
                )

            async def start_call(
                self,
                call: Call,
                *,
                incoming_event: IncomingCallEvent | None = None,
            ) -> None:
                await CallsMixin.start_call(  # type: ignore[arg-type]
                    self,
                    call,
                    incoming_event=incoming_event,
                )

            async def next_call_signaling_update(
                self,
                *,
                call: Call,
            ) -> CallConnectionUpdate:
                return await updates.get()

        facade = Facade(
            invocations=[],
            workflow_data={},
            extra_config=SimpleNamespace(mapper=mapper_config),
            get_calls_token=AsyncMock(
                return_value=CallToken(
                    token="calls-token",
                    token_lifetime_ts=100,
                    token_refresh_ts=80,
                )
            ),
            authenticate_calls=AsyncMock(
                return_value=CallSession(
                    uid="signaling-uid",
                    session_key="session-key",
                    session_secret_key="secret",
                    api_server="https://calls.test",
                    external_user_id="current-user",
                )
            ),
            accept_call=AsyncMock(return_value=accepted),
        )
        event = IncomingCallEvent(
            vcp="encoded-vcp",
            caller_id=100500,
            conversation_id="conversation-id",
            chat_id=42,
            call_type="AUDIO",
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
        ).as_(facade)  # type: ignore[arg-type]

        call = await event.accept(timeout=2)

        self.assertTrue(call.started)
        self.assertEqual(call.external_ids, [100500])
        self.assertEqual(call.conversation_id, "conversation-id")
        self.assertIs(event.accepted_call, call)
        self.assertIs(await event.accept(), call)
        self.assertEqual(
            facade.invocations,
            [
                (CreateCallMethod, {"call": call}),
                (
                    StartCallMethod,
                    {"call": call, "incoming_event": event},
                ),
            ],
        )
        facade.accept_call.assert_awaited_once()
        media_settings = facade.accept_call.await_args.kwargs["media_settings"]
        self.assertTrue(media_settings.is_audio_enabled)
        self.assertFalse(media_settings.is_video_enabled)

        await call.stop()


if __name__ == "__main__":
    unittest.main()
