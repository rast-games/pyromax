from typing import Literal

from typing_extensions import TypedDict

from .base import BaseMaxObject


class Counters(TypedDict):
    count: int
    reaction: str


class EmojiReaction(BaseMaxObject):
    chat_id: int
    message_id: str | int
    counters: list[Counters] | None
    total_count: int | None
    your_reaction: str | None
    status: Literal["ADD", "REMOVE"] = "ADD"
# ruff: noqa: N999
