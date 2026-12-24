from typing import Any

from ..models import EmojiReaction
from .base import Filter


class EmojiReactionAddFilter(Filter):
    """Match emoji reaction add events."""

    @property
    def work_with(self) -> tuple[type[EmojiReaction]]:
        """Work with.

        :returns: The resulting tuple[type[EmojiReaction]] value.
        :rtype: tuple[type[EmojiReaction]]
        """
        return (EmojiReaction,)

    async def _check(self, emoji_reaction: EmojiReaction) -> bool | dict[str, Any]:
        """Check.

        :param emoji_reaction: EmojiReaction instance to process.
        :type emoji_reaction: EmojiReaction
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        return emoji_reaction.status == "ADD"


class EmojiReactionRemoveFilter(Filter):
    """Match emoji reaction remove events."""

    @property
    def work_with(self) -> tuple[type[EmojiReaction]]:
        """Work with.

        :returns: The resulting tuple[type[EmojiReaction]] value.
        :rtype: tuple[type[EmojiReaction]]
        """
        return (EmojiReaction,)

    async def _check(self, emoji_reaction: EmojiReaction) -> bool | dict[str, Any]:
        """Check.

        :param emoji_reaction: EmojiReaction instance to process.
        :type emoji_reaction: EmojiReaction
        :returns: The resulting bool | dict[str, Any] value.
        :rtype: bool | dict[str, Any]
        """
        return emoji_reaction.status == "REMOVE"
# ruff: noqa: N999
