import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from pyromax.config import CallsConfig
from pyromax.dispatcher import CallsRouter, create_default_calls_router
from pyromax.models import (
    Call,
    CallConversationClosedUpdate,
    CallFeatureSetChangedUpdate,
    CallMediaSettings,
    CallMediaSettingsChangedUpdate,
)


def make_call(*, recall_when_call_end: bool = False) -> Call:
    api = SimpleNamespace(
        workflow_data={},
        extra_config=SimpleNamespace(
            recall_when_call_end=recall_when_call_end,
        ),
    )
    return Call(external_ids=[], chat_id=1).as_(api)  # type: ignore[arg-type]


class CallsRouterTest(unittest.IsolatedAsyncioTestCase):
    async def test_typed_handler_receives_update_call_and_router(self) -> None:
        router = CallsRouter()
        call = make_call()
        received: list[object] = []

        @router.media_settings_changed()
        async def handler(
            update: CallMediaSettingsChangedUpdate,
            call: Call,
            calls_router: CallsRouter,
        ) -> str:
            received.extend((update, call, calls_router))
            return "handled"

        update = CallMediaSettingsChangedUpdate(
            participant_id=42,
            media_settings=CallMediaSettings(is_audio_enabled=True),
        )

        result = await router.propagate(update, call)

        self.assertEqual(result, "handled")
        self.assertEqual(received, [update, call, router])

    async def test_catch_all_handler_receives_unhandled_typed_update(self) -> None:
        router = CallsRouter()
        call = make_call()
        received: list[CallFeatureSetChangedUpdate] = []

        @router.update()
        async def handler(update: CallFeatureSetChangedUpdate) -> None:
            received.append(update)

        update = CallFeatureSetChangedUpdate(features=["RECORD"])

        await router.propagate(update, call)

        self.assertEqual(received, [update])

    async def test_default_router_remembers_updates_and_stops_closed_call(
        self,
    ) -> None:
        router = create_default_calls_router()
        call = make_call()
        regular_update = CallFeatureSetChangedUpdate(features=["RECORD"])

        await router.propagate(regular_update, call)

        self.assertIs(call.last_signaling_update, regular_update)

        closed_update = CallConversationClosedUpdate(reason="CANCELED")
        stop = AsyncMock()
        with patch.object(Call, "stop", stop):
            await router.propagate(closed_update, call)

        self.assertIs(call.last_signaling_update, closed_update)
        stop.assert_awaited_once_with()

    async def test_default_router_recalls_when_enabled(self) -> None:
        router = create_default_calls_router()
        call = make_call(recall_when_call_end=True)
        closed_update = CallConversationClosedUpdate(reason="CANCELED")
        stop = AsyncMock()
        start = AsyncMock()

        with (
            patch.object(Call, "stop", stop),
            patch.object(Call, "start", start),
        ):
            await router.propagate(closed_update, call)

        stop.assert_awaited_once_with()
        start.assert_awaited_once_with()

    async def test_default_factory_registers_regular_observer_handlers(self) -> None:
        router = create_default_calls_router()

        self.assertEqual(len(router.update.handlers), 1)
        self.assertEqual(len(router.closed_conversation.handlers), 1)

    def test_default_config_factory_returns_isolated_routers(self) -> None:
        config = CallsConfig()

        first = config.calls_router_factory()
        second = config.calls_router_factory()

        self.assertIsInstance(first, CallsRouter)
        self.assertIsInstance(second, CallsRouter)
        self.assertIsNot(first, second)

    async def test_closed_conversation_stops_call_consumer_and_core(self) -> None:
        updates: asyncio.Queue[CallConversationClosedUpdate] = asyncio.Queue()

        async def next_call_signaling_update(
            *,
            call: Call,
        ) -> CallConversationClosedUpdate:
            return await updates.get()

        api = SimpleNamespace(
            workflow_data={},
            extra_config=SimpleNamespace(recall_when_call_end=False),
            next_call_signaling_update=next_call_signaling_update,
        )
        core = SimpleNamespace(stop=AsyncMock())
        call = (
            Call(external_ids=[], chat_id=1)
            .as_(api)  # type: ignore[arg-type]
            .bind_mapping_core(core)  # type: ignore[arg-type]
            .bind_calls_router(create_default_calls_router())
        )
        call._started = True
        task = asyncio.create_task(call._consume_signaling_updates())
        call._updates_task = task

        closed = CallConversationClosedUpdate(reason="CANCELED")
        await updates.put(closed)
        await asyncio.wait_for(task, timeout=1)

        self.assertFalse(call.started)
        self.assertIsNone(call.updates_task)
        self.assertIs(call.last_signaling_update, closed)
        self.assertIsNone(call.updates_error)
        core.stop.assert_awaited_once_with()

    async def test_recall_replaces_current_update_consumer(self) -> None:
        updates: asyncio.Queue[CallConversationClosedUpdate] = asyncio.Queue()

        async def next_call_signaling_update(
            *,
            call: Call,
        ) -> CallConversationClosedUpdate:
            return await updates.get()

        api = SimpleNamespace(
            workflow_data={},
            extra_config=SimpleNamespace(recall_when_call_end=True),
            next_call_signaling_update=next_call_signaling_update,
            start_call=AsyncMock(),
        )
        core = SimpleNamespace(stop=AsyncMock())
        call = (
            Call(external_ids=[], chat_id=1)
            .as_(api)  # type: ignore[arg-type]
            .bind_mapping_core(core)  # type: ignore[arg-type]
            .bind_calls_router(create_default_calls_router())
        )
        call._started = True
        old_consumer = asyncio.create_task(call._consume_signaling_updates())
        call._updates_task = old_consumer

        await updates.put(CallConversationClosedUpdate(reason="CANCELED"))
        await asyncio.wait_for(old_consumer, timeout=1)

        new_consumer = call.updates_task
        self.assertTrue(call.started)
        self.assertIsNotNone(new_consumer)
        self.assertIsNot(new_consumer, old_consumer)
        self.assertTrue(old_consumer.done())
        self.assertFalse(new_consumer.done())
        self.assertIsNone(call.updates_error)

        await call.stop()

    async def test_consumer_retains_routing_error_and_stops_core(self) -> None:
        error = RuntimeError("handler failed")

        async def next_call_signaling_update(
            *, call: Call
        ) -> CallFeatureSetChangedUpdate:
            raise error

        api = SimpleNamespace(
            workflow_data={},
            next_call_signaling_update=next_call_signaling_update,
        )
        core = SimpleNamespace(stop=AsyncMock())
        call = (
            Call(external_ids=[], chat_id=1)
            .as_(api)  # type: ignore[arg-type]
            .bind_mapping_core(core)  # type: ignore[arg-type]
            .bind_calls_router(CallsRouter())
        )
        call._started = True
        task = asyncio.create_task(call._consume_signaling_updates())
        call._updates_task = task

        await asyncio.wait_for(task, timeout=1)

        self.assertIs(call.updates_error, error)
        self.assertFalse(call.started)
        core.stop.assert_awaited_once_with()


if __name__ == "__main__":
    unittest.main()
