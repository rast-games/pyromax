from ...payloads.requests import LinkCallToChat
from .base import BaseMethod, Cmd, Envelope, Opcode


class GetCallsTokenMethod(BaseMethod):
    async def __call__(self, request: Envelope) -> Envelope:
        request.cmd = Cmd.REQUEST
        request.opcode = Opcode.GET_CALLS_TOKEN
        request.payload = {}
        request.ver = self.VERSION

        return request


class LinkCallToChatMethod(BaseMethod):
    async def __call__(self, request: Envelope) -> Envelope:
        request.cmd = Cmd.REQUEST
        request.ver = self.VERSION
        request.opcode = Opcode.LINK_CALL_TO_CHAT
        request.payload = LinkCallToChat(
            chat_id=self.args["chat_id"],
            conversation_id=self.args["conversation_id"],
            is_video=self.args["is_video"],
            internal_params=self.args["internal_params"],
        )
        return request


__all__ = [
    "GetCallsTokenMethod",
    "LinkCallToChatMethod",
]
