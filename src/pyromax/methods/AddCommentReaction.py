from ..models.EmojiReaction import EmojiReaction
from .Base import BaseMaxApiMethod


class AddCommentReactionMethod(BaseMaxApiMethod[EmojiReaction | None]):
    async def __call__(
        self,
        chat_id: int,
        post_id: int,
        message_id: int | str,
        reaction: str,
    ) -> EmojiReaction | None:
        """Add or replace the current account's reaction to a comment."""
        if not self._max_api:
            raise RuntimeError("AddCommentReaction method not bound to MaxApi instance")

        return await self._max_api.mapper.call_method(
            type(self),
            chat_id=chat_id,
            post_id=post_id,
            message_id=message_id,
            reaction=reaction,
        )
# ruff: noqa: N999
