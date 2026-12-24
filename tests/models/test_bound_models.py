import asyncio
import unittest
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

from pyromax.dispatcher import CallsRouter
from pyromax.models.Call import (
    Call,
    CallFeatureSetChangedUpdate,
    CallMediaSettings,
)
from pyromax.models.Chat import Chat
from pyromax.models.Message import Message
from tests.helpers.fakes import FakeApi


def make_message(message_id: int | str = 7) -> Message:
    return Message(
        message_id=message_id,
        chat_id=10,
        time=123,
        type="USER",
        text="hello",
        cid=None,
    )


class BoundMessageTest(unittest.IsolatedAsyncioTestCase):
    async def test_message_actions_delegate_identifiers_and_options(self) -> None:
        marker = object()
        api = FakeApi(marker)
        message = make_message().as_(api)  # type: ignore[arg-type]

        await message.forward(20, notify=False)
        await message.pin(notify_pin=False)
        await message.edit("changed", attachments=[])
        await message.delete(for_me=True)
        await message.read()
        await message.react("heart")
        await message.unreact()
        await message.get_reactions()

        self.assertEqual(
            api.calls,
            [
                (
                    "forward_message",
                    {
                        "from_chat_id": 10,
                        "to_chat_id": 20,
                        "message_id": 7,
                        "notify": False,
                    },
                ),
                ("pin_message", {"chat_id": 10, "message_id": 7, "notify": False}),
                (
                    "edit_message",
                    {
                        "chat_id": 10,
                        "message_id": 7,
                        "text": "changed",
                        "attachments": [],
                    },
                ),
                (
                    "delete_messages",
                    {"chat_id": 10, "message_ids": [7], "for_me": True},
                ),
                ("read_message", {"chat_id": 10, "message_id": 7}),
                (
                    "add_reaction",
                    {"chat_id": 10, "message_id": 7, "reaction_id": "heart"},
                ),
                ("remove_reaction", {"chat_id": 10, "message_id": 7}),
                ("get_reactions", {"chat_id": 10, "message_ids": [7]}),
            ],
        )


class BoundCallTest(unittest.IsolatedAsyncioTestCase):
    async def test_start_delegates_workflow_and_propagates_updates(self) -> None:
        signaling_updates: asyncio.Queue[object] = asyncio.Queue()

        async def next_call_signaling_update(*, call: Call) -> object:
            return await signaling_updates.get()

        api = SimpleNamespace(
            workflow_data={},
            start_call=AsyncMock(),
            next_call_signaling_update=next_call_signaling_update,
        )
        mapping_core = SimpleNamespace(start=AsyncMock(), stop=AsyncMock())
        call = (
            Call(
                external_ids=[1, "2"],
                chat_id=42,
                is_video=True,
                internal_params="internal",
            )
            .as_(api)  # type: ignore[arg-type]
            .bind_mapping_core(mapping_core)  # type: ignore[arg-type]
            .bind_calls_router(CallsRouter())
        )

        await call.start()

        api.start_call.assert_awaited_once_with(
            call=call,
            incoming_event=None,
        )
        self.assertTrue(call.started)
        self.assertIsNotNone(call.updates_task)

        handled = asyncio.Event()
        received: list[CallFeatureSetChangedUpdate] = []

        @call.router.feature_set_changed()
        async def on_feature_set_changed(
            update: CallFeatureSetChangedUpdate,
        ) -> None:
            received.append(update)
            handled.set()

        update = CallFeatureSetChangedUpdate(features=["RECORD"])
        await signaling_updates.put(update)
        await asyncio.wait_for(handled.wait(), timeout=1)

        self.assertEqual(received, [update])

        await call.stop()

        self.assertFalse(call.started)
        self.assertIsNone(call.updates_task)
        mapping_core.stop.assert_awaited_once()

    async def test_call_actions_delegate_call_and_options(self) -> None:
        marker = object()
        api = FakeApi(marker)
        call = Call(
            conversation_id="conversation",
            external_ids=[1, "2"],
            chat_id=1,
        ).as_(api)  # type: ignore[arg-type]
        media_settings = CallMediaSettings(is_audio_enabled=True)

        results = [
            await call.get_calls_token(),
            await call.authenticate("calls-token", "device"),
            await call.create_conversation(
                "session",
                [1, "2"],
                True,
            ),
            await call.link_to_chat(1, True, "internal"),
            await call.get_rooms(with_participants=True, timeout=1),
            await call.accept(media_settings, timeout=2),
            await call.change_media_settings(media_settings, timeout=3),
            await call.transmit_data(
                42,
                {"candidate": {"candidate": "candidate:1"}},
                participant_type="USER",
                timeout=4,
            ),
            await call.send_custom_data(
                {"sdk": {"type": "bad-net"}},
                participant_id=None,
                timeout=5,
            ),
            await call.update_display_layout(
                {"u42:sCAMERA": "ss"},
                timeout=6,
            ),
            await call.next_signaling_update(),
        ]

        self.assertTrue(all(result is marker for result in results))
        self.assertEqual(
            api.calls,
            [
                ("get_calls_token", {}),
                (
                    "authenticate_calls",
                    {
                        "auth_calls_token": "calls-token",
                        "device_id": "device",
                    },
                ),
                (
                    "create_call_conversation",
                    {
                        "session_key": "session",
                        "conversation_id": "conversation",
                        "external_ids": [1, "2"],
                        "is_video": True,
                    },
                ),
                (
                    "link_call_to_chat",
                    {
                        "chat_id": 1,
                        "conversation_id": "conversation",
                        "is_video": True,
                        "internal_params": "internal",
                    },
                ),
                (
                    "get_call_rooms",
                    {
                        "call": call,
                        "with_participants": True,
                        "timeout": 1,
                    },
                ),
                (
                    "accept_call",
                    {
                        "call": call,
                        "media_settings": media_settings,
                        "timeout": 2,
                    },
                ),
                (
                    "change_call_media_settings",
                    {
                        "call": call,
                        "media_settings": media_settings,
                        "timeout": 3,
                    },
                ),
                (
                    "transmit_call_data",
                    {
                        "call": call,
                        "participant_id": 42,
                        "data": {"candidate": {"candidate": "candidate:1"}},
                        "participant_type": "USER",
                        "timeout": 4,
                    },
                ),
                (
                    "send_call_custom_data",
                    {
                        "call": call,
                        "data": {"sdk": {"type": "bad-net"}},
                        "participant_id": None,
                        "timeout": 5,
                    },
                ),
                (
                    "update_call_display_layout",
                    {
                        "call": call,
                        "layouts": {"u42:sCAMERA": "ss"},
                        "timeout": 6,
                    },
                ),
                ("next_call_signaling_update", {"call": call}),
            ],
        )

    async def test_unbound_call_action_raises_context_error(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "MaxApi instance"):
            await Call(external_ids=[], chat_id=1).get_rooms()

    # async def test_reply_constructs_reply_link(self) -> None:
    #     marker = object()
    #     api = FakeApi(marker)
    #     message = make_message("server-id").as_(api)  # type: ignore[arg-type]


#
#     send_at = timedelta(minutes=5)
#     self.assertIs(
#         await message.reply("answer", notify=False, send_at=send_at),
#         marker,
#     )
#     method_name, kwargs = api.calls[0]
#     self.assertEqual(method_name, "__call__")
#     self.assertEqual(kwargs["class_of_method"].__name__, "SendMessageMethod")
#     self.assertEqual(kwargs["chat_id"], 10)
#     self.assertEqual(kwargs["link"].type, "REPLY")
#     self.assertEqual(kwargs["link"].message_id, "server-id")
#     self.assertFalse(kwargs["notify"])
#     self.assertIs(kwargs["send_at"], send_at)


class BoundChatTest(unittest.IsolatedAsyncioTestCase):
    async def test_answer_uses_chat_id_and_normalizes_empty_text(self) -> None:
        marker = object()
        api = FakeApi(marker)
        chat = Chat(id=5, type="CHAT", status="ACTIVE", owner=1).as_(api)  # type: ignore[arg-type]

        send_at = timedelta(seconds=30)
        self.assertIs(
            await chat.answer(None, notify=False, send_at=send_at),
            marker,
        )
        self.assertEqual(
            api.calls,
            [
                (
                    "send_message",
                    {
                        "chat_id": 5,
                        "text": "",
                        "link": None,
                        "attaches": None,
                        "notify": False,
                        "send_at": send_at,
                    },
                )
            ],
        )

    async def test_set_comments_delegates_for_channel(self) -> None:
        marker = object()
        api = FakeApi(marker)
        channel = Chat(
            id=5,
            type="CHANNEL",
            status="ACTIVE",
            owner=1,
        ).as_(api)  # type: ignore[arg-type]

        self.assertIs(await channel.set_comments(enabled=False), marker)
        self.assertEqual(
            api.calls,
            [("set_channel_comments", {"chat_id": 5, "enabled": False})],
        )

    async def test_set_comments_rejects_non_channel_chats(self) -> None:
        for chat_type in ("CHAT", "DIALOG"):
            with self.subTest(chat_type=chat_type):
                api = FakeApi()
                chat = Chat(
                    id=5,
                    type=chat_type,
                    status="ACTIVE",
                    owner=1,
                ).as_(api)  # type: ignore[arg-type]

                with self.assertRaisesRegex(RuntimeError, "CHANNEL"):
                    await chat.set_comments(enabled=True)

                self.assertEqual(api.calls, [])
