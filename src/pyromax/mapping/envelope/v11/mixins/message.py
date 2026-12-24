from __future__ import annotations

import asyncio
import time
from collections.abc import Iterable, Sequence
from datetime import datetime, timedelta
from typing import Any, Literal, cast, overload

from .....exceptions import (
    BackoffError,
    BaseTransportError,
    MapperApiError,
    ReactionMapperError,
    SendMessageError,
    SendMessageFileError,
    SendMessageNotFoundError,
)
from .....models import (
    Chat,
    CommentsInfo,
    CommentsInfoUpdate,
    EmojiReaction,
    Message,
    MessageLink,
    Poll,
    PollState,
    ReadState,
)
from .....utils import Backoff, clean_and_map
from ..constants import DEFAULT_BACKOFF_CONFIG, ErrorCode
from ..methods.immutable import (
    AddCommentReactionMethod as AddCommentReactionProtocolMethod,
)
from ..methods.immutable import (
    AddReactionMethod,
    DeleteMessageMethod,
    EditMessageMethod,
    GetChatHistoryMethod,
    GetMessagesMethod,
    GetReactionsMethod,
    PinMessageMethod,
    ReadMessageMethod,
    RemoveReactionMethod,
    SendMessageMethod,
    VotePollMethod,
)
from ..methods.immutable import (
    DeleteCommentMethod as DeleteCommentProtocolMethod,
)
from ..methods.immutable import (
    DeleteUserCommentsMethod as DeleteUserCommentsProtocolMethod,
)
from ..methods.immutable import (
    EditCommentMethod as EditCommentProtocolMethod,
)
from ..methods.immutable import (
    FetchCommentsMethod as FetchCommentsProtocolMethod,
)
from ..methods.immutable import (
    GetCommentsInfoMethod as GetCommentsInfoProtocolMethod,
)
from ..methods.immutable import (
    GetCommentsMethod as GetCommentsProtocolMethod,
)
from ..methods.immutable import (
    RemoveCommentReactionMethod as RemoveCommentReactionProtocolMethod,
)
from ..methods.immutable import (
    SendCommentMethod as SendCommentProtocolMethod,
)
from ..methods.immutable import (
    SubscribeCommentsMethod as SubscribeCommentsProtocolMethod,
)
from ..payloads.models import (
    BaseFileMappingModel,
    PollMappingModel,
    ReadStateMappingModel,
)
from ..payloads.responses import (
    AddOrRemoveReactionResponse,
    CommentsInfoUpdatesResponse,
    EditMessageResponse,
    GetChatHistoryMessagesIdsResponse,
    GetChatHistoryMessagesResponse,
    GetChatHistoryResponse,
    GetMessagesResponse,
    GetReactionsResponse,
    SendMessageResponse,
    VoteStateContainsResponse,
)
from ..translate.FromDTO import reverse_translate_poll
from ..translate.ToDTO import translate_models
from .MixinProtocol import MixinProtocol


class MessageMixin(MixinProtocol):
    async def send_message(
        self,
        chat_id: int,
        text: str | None = None,
        attaches: Sequence[BaseFileMappingModel] | None = None,
        link: MessageLink | None = None,
        parse_tags: bool = True,
        notify: bool = True,
        send_at: datetime | timedelta | int | None = None,
        **kwargs: Any,
    ) -> Message | None:
        """Send a message through the envelope mapper.

        :raises SendMessageError: If MAX rejects the message or it cannot be sent.


        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param text: Message or textual content.
        :type text: str | None
        :param attaches: Attachments associated with the message.
        :type attaches: Sequence[BaseFileMappingModel] | None
        :param link: Invite, message, or resource link.
        :type link: MessageLink | None
        :param parse_tags: The parse tags value.
        :type parse_tags: bool
        :param notify: Whether MAX should notify affected users.
        :type notify: bool
        :param send_at: Scheduled send time as an absolute datetime, a relative
            timedelta, or Unix time in seconds. None and 0 send immediately.
        :type send_at: datetime | timedelta | int | None
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The resulting Message | None value.
        :rtype: Message | None
        :raises asyncio.CancelledError: If the calling task is cancelled.
        :raises SendMessageFileError: If the requested action cannot be completed.
        :raises SendMessageNotFoundError: If the requested action cannot be completed.
        """
        original_attaches = attaches
        if not attaches:
            attaches = []
        attachments = []
        for attach in attaches:
            if hasattr(attach, "is_attach") and attach.is_attach:
                attachments.extend(attach.to_payload)
        backoff = Backoff(config=DEFAULT_BACKOFF_CONFIG)
        elements = kwargs.get("elements", [])




        if parse_tags:
            text, _elements = clean_and_map(
                text if text else "",
                ["STRONG", "EMPHASIZED", "UNDERLINE", "STRIKETHROUGH", "QUOTE", "LINK"],
            )
            elements += _elements
        try:
            response = await self.send(
                method=SendMessageMethod(
                    chat_id=chat_id,
                    text=text,
                    cid=-self._next_cid(),
                    attaches=attachments,
                    elements=elements,
                    link=link,
                    notify=notify,
                    send_at=send_at,
                ),
            )

            try:
                while (
                    error_if_exist := response.model_dump()
                    .get("payload", {})
                    .get("error")
                ):
                    error_message = (
                        response.model_dump().get("payload", {}).get("message")
                    )
                    title = response.model_dump().get("payload", {}).get("title")
                    match error_if_exist:
                        case ErrorCode.ATTACHMENT_NOT_READY:
                            response = await self.send(
                                method=SendMessageMethod(
                                    chat_id=chat_id,
                                    text=text,
                                    cid=-self._next_cid(),
                                    attaches=attachments,
                                    elements=elements,
                                    link=link,
                                    notify=notify,
                                    send_at=send_at,
                                ),
                            )
                            await backoff.asleep()
                            continue
                        case ErrorCode.PROTOCOL_PAYLOAD:
                            raise SendMessageFileError(f"""
                                title: {title},
                                error: {error_if_exist},
                                message: {error_message}
                                """)
                        case ErrorCode.NOT_FOUND:
                            raise SendMessageNotFoundError(f"""
                                title: {title},
                                error: {error_if_exist},
                                message: {error_message}
                                """)
                        case _:
                            raise SendMessageError(f"""
                                title: {title},
                                error: {error_if_exist},
                                message: {error_message}
                                """)
            except BackoffError:
                raise SendMessageError("Max attempts to send message exceeded")
            response_parsed = SendMessageResponse(**response.payload)
            for attach in response_parsed.message.attaches:
                if hasattr(attach, "is_attach") and attach.is_attach:
                    attach.message_id = response_parsed.message.id
                    attach.chat_id = response_parsed.chat_id
                    attach.uploaded = True
            for i, attach in enumerate(original_attaches or []):
                if (
                    hasattr(attach, "is_attach")
                    and attach.is_attach
                    and hasattr(attach, "is_downloadable")
                    and attach.is_downloadable
                ):
                    recv_attach = response_parsed.message.attaches[i]
                    for attr, value in recv_attach.__dict__.items():
                        if hasattr(attach, attr):
                            setattr(attach, attr, value)
            mapped_message = response_parsed.message
            mapped_message.chat_id = response_parsed.chat_id
            translated_message = cast(
                Message,
                translate_models(
                    mapped_message, fallback_chat_id=response_parsed.chat_id
                ),
            )

            self.bind_api_instance(translated_message)
            return translated_message

        except asyncio.CancelledError:
            raise
        except BaseTransportError as e:
            self._logger.error("Error sending message: %s", e)
            return None

    async def forward_message(
        self,
        message_id: int | str,
        to_chat_id: int,
        from_chat_id: int,
        notify: bool = True,
    ) -> Message | None:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param message_id: Identifier of the message.
        :type message_id: int | str
        :param to_chat_id: Identifier of the destination chat.
        :type to_chat_id: int
        :param from_chat_id: Identifier of the source chat.
        :type from_chat_id: int
        :param notify: Whether MAX should notify affected users.
        :type notify: bool
        :returns: The resulting Message | None value.
        :rtype: Message | None
        """

        # if isinstance(message_id, int):
        #     msg_id = str(message_id)

        link = MessageLink(
            type="FORWARD",
            message_id=message_id,
            chat_id=from_chat_id,
        )

        return await self.send_message(
            chat_id=to_chat_id,
            link=link,
            notify=notify,
        )

    async def edit_message(
        self,
        chat_id: int,
        message_id: int | str,
        text: str | None = None,
        attaches: Sequence[BaseFileMappingModel] | None = None,
        parse_tags: bool = True,
        **kwargs: Any,
    ) -> Message:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_id: Identifier of the message.
        :type message_id: int | str
        :param text: Message or textual content.
        :type text: str | None
        :param attaches: Attachments associated with the message.
        :type attaches: Sequence[BaseFileMappingModel] | None
        :param parse_tags: The parse tags value.
        :type parse_tags: bool
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The resulting Message value.
        :rtype: Message
        """

        if not attaches:
            attaches = []
        elements = kwargs.get("elements", [])




        attachments = []
        for attach in attaches:
            if hasattr(attach, "is_attach") and attach.is_attach:
                attachments.extend(attach.to_payload)

        if parse_tags:
            text, _elements = clean_and_map(
                text if text else "",
                ["STRONG", "EMPHASIZED", "UNDERLINE", "STRIKETHROUGH", "QUOTE", "LINK"],
            )
            elements += _elements

        response = await self.send(
            method=EditMessageMethod(
                chat_id=chat_id,
                message_id=message_id,
                text=text,
                elements=elements,
                attaches=attachments,
            ),
        )

        mapped_edited_message = EditMessageResponse(**response.payload).message

        edited_message = cast(
            Message,
            translate_models(mapped_edited_message),
        )
        edited_message.chat_id = chat_id

        return self.bind_api_instance(edited_message)

    async def get_messages(
        self,
        chat_id: int,
        message_ids: Iterable[str] | Iterable[int],
    ) -> list[Message]:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_ids: Identifiers of the messages.
        :type message_ids: Iterable[str] | Iterable[int]
        :returns: The resulting collection.
        :rtype: list[Message]
        """

        # msg_ids = [str(msg_id) for msg_id in message_ids]
        response = await self.send(
            method=GetMessagesMethod(
                chat_id=chat_id,
                message_ids=message_ids,
            )
        )

        mapped_messages = GetMessagesResponse(**response.payload)
        for message in mapped_messages.messages:
            message.chat_id = mapped_messages.chat_id
        messages = [translate_models(message) for message in mapped_messages.messages]

        msgs = cast(list[Message], messages)

        return [self.bind_api_instance(message) for message in msgs]

    @overload
    async def get_chat_history(
        self,
        chat_id: int,
        forward: int = ...,
        backward: int = ...,
        backward_time: int = ...,
        forward_time: int = ...,
        from_time: int | None = ...,
        item_type: str = ...,
        get_chat: Literal[False] = False,
        get_messages: Literal[True] = True,
        interactive: bool = ...,
    ) -> list[Message]:
        """Retrieve chat history.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param forward: The forward value.
        :type forward: int
        :param backward: The backward value.
        :type backward: int
        :param backward_time: The backward time value.
        :type backward_time: int
        :param forward_time: The forward time value.
        :type forward_time: int
        :param from_time: The from time value.
        :type from_time: int | None
        :param item_type: The item type value.
        :type item_type: str
        :param get_chat: The get chat value.
        :type get_chat: bool
        :param get_messages: Literal[True] instance to process.
        :type get_messages: Literal[True]
        :param interactive: The interactive value.
        :type interactive: bool
        :returns: The resulting collection.
        :rtype: list[Message]
        """

    @overload
    async def get_chat_history(
        self,
        chat_id: int,
        forward: int = ...,
        backward: int = ...,
        backward_time: int = ...,
        forward_time: int = ...,
        from_time: int | None = ...,
        item_type: str = ...,
        get_chat: Literal[True] = True,
        get_messages: Literal[True] = True,
        interactive: bool = ...,
    ) -> tuple[list[Message], Chat | None]: ...

    @overload
    async def get_chat_history(
        self,
        chat_id: int,
        forward: int = ...,
        backward: int = ...,
        backward_time: int = ...,
        forward_time: int = ...,
        from_time: int | None = ...,
        item_type: str = ...,
        get_chat: Literal[False] = False,
        get_messages: Literal[False] = False,
        interactive: bool = ...,
    ) -> list[str | int]:
        """Retrieve chat history.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param forward: The forward value.
        :type forward: int
        :param backward: The backward value.
        :type backward: int
        :param backward_time: The backward time value.
        :type backward_time: int
        :param forward_time: The forward time value.
        :type forward_time: int
        :param from_time: The from time value.
        :type from_time: int | None
        :param item_type: The item type value.
        :type item_type: str
        :param get_chat: The get chat value.
        :type get_chat: bool
        :param get_messages: Literal[False] instance to process.
        :type get_messages: Literal[False]
        :param interactive: The interactive value.
        :type interactive: bool
        :returns: The resulting collection.
        :rtype: list[str | int]
        """

    @overload
    async def get_chat_history(
        self,
        chat_id: int,
        forward: int = ...,
        backward: int = ...,
        backward_time: int = ...,
        forward_time: int = ...,
        from_time: int | None = ...,
        item_type: str = ...,
        get_chat: Literal[True] = True,
        get_messages: Literal[False] = False,
        interactive: bool = ...,
    ) -> tuple[list[str | int], Chat | None]: ...

    @overload
    async def get_chat_history(
        self,
        chat_id: int,
        forward: int = ...,
        backward: int = ...,
        backward_time: int = ...,
        forward_time: int = ...,
        from_time: int | None = ...,
        item_type: str = ...,
        get_chat: bool = ...,
        get_messages: bool = ...,
        interactive: bool = ...,
    ) -> (
        list[Message]
        | list[str | int]
        | tuple[list[Message] | list[str | int], Chat | None]
    ): ...

    async def get_chat_history(
        self,
        chat_id: int,
        forward: int = 0,
        backward: int = 40,
        backward_time: int = 0,
        forward_time: int = 0,
        from_time: int | None = None,
        item_type: str = "REGULAR",
        get_chat: bool = False,
        get_messages: bool = True,
        interactive: bool = False,
    ) -> (
        list[Message]
        | list[str | int]
        | tuple[list[Message] | list[str | int], Chat | None]
    ):
        """Retrieve chat history.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param forward: The forward value.
        :type forward: int
        :param backward: The backward value.
        :type backward: int
        :param backward_time: The backward time value.
        :type backward_time: int
        :param forward_time: The forward time value.
        :type forward_time: int
        :param from_time: The from time value.
        :type from_time: int | None
        :param item_type: The item type value.
        :type item_type: str
        :param get_chat: The get chat value.
        :type get_chat: bool
        :param get_messages: The get messages value.
        :type get_messages: bool
        :param interactive: The interactive value.
        :type interactive: bool
        :returns: History items, paired with the requested chat when ``get_chat`` is true.
        :rtype: list[Message] | list[str | int] | tuple[list[Message] | list[str | int], Chat | None]
        :raises MapperApiError: If server return unknown response different from expected.
        """
        response = await self.send(
            method=GetChatHistoryMethod(
                chat_id=chat_id,
                forward=forward,
                backward=backward,
                backward_time=backward_time,
                forward_time=forward_time,
                from_time=from_time or int(time.time() * 1000),
                item_type=item_type,
                get_chat=get_chat,
                get_messages=get_messages,
                interactive=interactive,
            )
        )

        mapped_messages = GetChatHistoryResponse(payload=response.payload)
        chat = None
        if mapped_messages.payload.chat is not None:
            chat = self.bind_api_instance(
                cast(Chat, translate_models(mapped_messages.payload.chat))
            )

        if get_messages:
            if not isinstance(mapped_messages.payload, GetChatHistoryMessagesResponse):
                raise MapperApiError(
                    "server return unknown response different from expected"
                )
            for message in mapped_messages.payload.messages:
                message.chat_id = chat_id

            messages = [
                translate_models(message)
                for message in mapped_messages.payload.messages
            ]

            msgs = cast(list[Message], messages)
            if get_chat:
                return [self.bind_api_instance(message) for message in msgs] or [], chat
            return [self.bind_api_instance(message) for message in msgs] or []
        if not isinstance(mapped_messages.payload, GetChatHistoryMessagesIdsResponse):
            raise MapperApiError(
                "server return unknown response different from expected"
            )
        if get_chat:
            return mapped_messages.payload.message_ids or [], chat
        return mapped_messages.payload.message_ids or []

    async def delete_messages(
        self, chat_id: int, message_ids: list[str] | list[int], for_me: bool = False
    ) -> None:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_ids: Identifiers of the messages.
        :type message_ids: list[str] | list[int]
        :param for_me: The for me value.
        :type for_me: bool
        """

        await self.send(
            method=DeleteMessageMethod(
                chat_id=chat_id,
                message_ids=message_ids,
                for_me=for_me,
            )
        )


    async def pin_message(
        self,
        chat_id: int,
        pin_message_id: int | str,
        notify_pin: bool = True,
    ) -> None:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param pin_message_id: Identifier of the pin message.
        :type pin_message_id: int | str
        :param notify_pin: The notify pin value.
        :type notify_pin: bool
        """

        await self.send(
            method=PinMessageMethod(
                chat_id=chat_id, pin_message_id=pin_message_id, notify_pin=notify_pin
            )
        )

    async def add_reaction(
        self,
        chat_id: int,
        message_id: int | str,
        reaction_id: str,
        reaction_type: str = "EMOJI",
    ) -> EmojiReaction | None:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param chat_id: int
        :type chat_id: int
        :param message_id: int | str
        :type message_id: int | str
        :param reaction_id: str
        :type reaction_id: str
        :param reaction_type: str
        :type reaction_type: str

        :returns: info about reaction or None if cannot get this info
        :rtype: EmojiReaction | None

        :raises ReactionMapperError: if adding reaction failed
        """

        try:
            response = await self.send(
                method=AddReactionMethod(
                    chat_id=chat_id,
                    message_id=message_id,
                    reaction_id=reaction_id,
                    reaction_type=reaction_type,
                ),
                check_errors=True,
            )
        except MapperApiError as e:
            if e.error == ErrorCode.UNKNOWN_REACTION:
                raise ReactionMapperError(
                    "Your reaction_id is not supported by server"
                ) from e
            raise ReactionMapperError(
                "Unknown error while adding reaction to message"
            ) from e

        mapped_reaction_info = AddOrRemoveReactionResponse(
            **response.payload
        ).reaction_info

        if mapped_reaction_info is None:
            return None

        reaction_info = cast(
            EmojiReaction,
            translate_models(
                mapped_reaction_info,
                chat_id=chat_id,
                message_id=message_id,
                status="ADD",
            ),
        )

        return reaction_info

    async def remove_reaction(
        self,
        chat_id: int,
        message_id: str | int,
    ) -> EmojiReaction | None:
        """Remove reaction.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_id: Identifier of the message.
        :type message_id: str | int
        :returns: The resulting EmojiReaction | None value.
        :rtype: EmojiReaction | None
        """
        response = await self.send(
            method=RemoveReactionMethod(
                chat_id=chat_id,
                message_id=message_id,
            )
        )
        mapped_reaction_info = AddOrRemoveReactionResponse(
            **response.payload
        ).reaction_info

        if mapped_reaction_info is None:
            return None

        reaction_info = cast(
            EmojiReaction,
            translate_models(
                mapped_reaction_info,
                chat_id=chat_id,
                message_id=message_id,
                status="REMOVE",
            ),
        )

        return self.bind_api_instance(reaction_info)

    async def get_reactions(
        self,
        chat_id: int,
        message_ids: list[str] | list[int],
    ) -> dict[str, EmojiReaction] | None:
        """Retrieve reactions.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_ids: Identifiers of the messages.
        :type message_ids: list[str] | list[int]
        :returns: The resulting dict[str, EmojiReaction] | None value.
        :rtype: dict[str, EmojiReaction] | None
        """
        response = await self.send(
            method=GetReactionsMethod(
                chat_id=chat_id,
                message_ids=message_ids,
            ),
        )

        mapped_messages_reactions = GetReactionsResponse(
            **response.payload
        ).messages_reactions
        if mapped_messages_reactions is None:
            return None

        res = cast(
            dict[str, EmojiReaction],
            {
                message_id: translate_models(
                    reaction_info, chat_id=chat_id, message_id=message_id
                )
                for message_id, reaction_info in mapped_messages_reactions.items()
            },
        )

        [self.bind_api_instance(reaction) for reaction in res.values()]

        return res

    async def read_message(
        self,
        chat_id: int,
        message_id: int | str,
        typeof: str,
        mark: int | None = None,
    ) -> ReadState:
        """Websocket can work with both message id types(str | int), but browser uses str, and if you want mask the use
        userbot, should use str type

        Socket use only int, and server raise exception if you try to send message ids use str type

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_id: Identifier of the message.
        :type message_id: int | str
        :param typeof: Attachment class that determines the upload type.
        :type typeof: str
        :param mark: The mark value.
        :type mark: int | None
        :returns: The resulting ReadState value.
        :rtype: ReadState
        """

        if mark is None:
            mark = int(time.time() * 1000)
        response = await self.send(
            method=ReadMessageMethod(
                chat_id=chat_id,
                message_id=message_id,
                type=typeof,
                mark=mark,
            )
        )

        mapped_read_state = ReadStateMappingModel(**response.payload)

        read_state = cast(
            ReadState,
            translate_models(
                mapped_read_state,
                chat_id=chat_id,
                message_id=message_id,
            ),
        )

        return self.bind_api_instance(read_state)

    async def create_poll(self, poll: Poll[None]) -> PollMappingModel:
        """Create poll.

        :param poll: Poll[None] instance to process.
        :type poll: Poll[None]
        :returns: The resulting PollMappingModel value.
        :rtype: PollMappingModel
        """
        return reverse_translate_poll(poll)

    async def vote_poll(
        self,
        chat_id: int,
        message_id: int | str,
        poll_id: int,
        answer_ids: list[int],
    ) -> PollState:
        """Submit a vote for poll.

        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_id: Identifier of the message.
        :type message_id: int | str
        :param poll_id: Identifier of the poll.
        :type poll_id: int
        :param answer_ids: Identifiers of the answer objects.
        :type answer_ids: list[int]
        :returns: The resulting PollState value.
        :rtype: PollState
        :raises MapperApiError: If server dont return poll state.
        """
        response = await self.send(
            method=VotePollMethod(
                chat_id=chat_id,
                message_id=message_id,
                poll_id=poll_id,
                answer_ids=answer_ids,
            )
        )

        mapped_poll_state = VoteStateContainsResponse(**response.payload)
        if mapped_poll_state is None:
            raise MapperApiError("Server dont return poll state")

        poll_state = cast(PollState, translate_models(mapped_poll_state))
        return self.bind_api_instance(poll_state)

    async def send_comment(
        self,
        chat_id: int,
        post_id: int,
        text: str | None = None,
        reply_to: int | str | None = None,
        attachments: Sequence[BaseFileMappingModel] | None = None,
        *,
        notify: bool = True,
    ) -> Message | None:
        """Send a comment to a channel post."""
        if not text and not attachments:
            raise ValueError("Either text or attachments must be provided")

        original_attachments = attachments
        attachment_payloads = []
        for attachment in attachments or []:
            if hasattr(attachment, "is_attach") and attachment.is_attach:
                attachment_payloads.extend(attachment.to_payload)

        text, elements = clean_and_map(
            text if text else "",
            [
                "STRONG",
                "EMPHASIZED",
                "UNDERLINE",
                "STRIKETHROUGH",
                "QUOTE",
                "LINK",
            ],
        )
        link = (
            MessageLink(type="REPLY", message_id=reply_to)
            if reply_to is not None
            else None
        )
        method_args = {
            "chat_id": chat_id,
            "post_id": post_id,
            "text": text,
            "cid": -self._next_cid(),
            "attaches": attachment_payloads,
            "elements": elements,
            "link": link,
            "notify": notify,
        }

        backoff = Backoff(config=DEFAULT_BACKOFF_CONFIG)
        try:
            response = await self.send(
                method=SendCommentProtocolMethod(**method_args),
            )
            try:
                while error := response.model_dump().get("payload", {}).get("error"):
                    error_message = (
                        response.model_dump().get("payload", {}).get("message")
                    )
                    title = response.model_dump().get("payload", {}).get("title")
                    if error == ErrorCode.ATTACHMENT_NOT_READY:
                        response = await self.send(
                            method=SendCommentProtocolMethod(**method_args),
                        )
                        await backoff.asleep()
                        continue
                    if error == ErrorCode.PROTOCOL_PAYLOAD:
                        raise SendMessageFileError(
                            f"title: {title}, error: {error}, message: {error_message}"
                        )
                    if error == ErrorCode.NOT_FOUND:
                        raise SendMessageNotFoundError(
                            f"title: {title}, error: {error}, message: {error_message}"
                        )
                    raise SendMessageError(
                        f"title: {title}, error: {error}, message: {error_message}"
                    )
            except BackoffError:
                raise SendMessageError("Max attempts to send comment exceeded")

            response_parsed = SendMessageResponse(**response.payload)
            response_chat_id = response_parsed.chat_id or chat_id
            for attachment in response_parsed.message.attaches:
                if hasattr(attachment, "is_attach") and attachment.is_attach:
                    attachment.message_id = response_parsed.message.id
                    attachment.chat_id = response_chat_id
                    attachment.uploaded = True
            for index, attachment in enumerate(original_attachments or []):
                if (
                    hasattr(attachment, "is_attach")
                    and attachment.is_attach
                    and hasattr(attachment, "is_downloadable")
                    and attachment.is_downloadable
                ):
                    received_attachment = response_parsed.message.attaches[index]
                    for attr, value in received_attachment.__dict__.items():
                        if hasattr(attachment, attr):
                            setattr(attachment, attr, value)

            response_parsed.message.chat_id = response_chat_id
            comment = cast(
                Message,
                translate_models(
                    response_parsed.message,
                    fallback_chat_id=response_chat_id,
                ),
            )
            return self.bind_api_instance(comment)
        except asyncio.CancelledError:
            raise
        except BaseTransportError as error:
            self._logger.error("Error sending comment: %s", error)
            return None

    @overload
    async def fetch_comments(
        self,
        chat_id: int,
        post_id: int,
        from_: int | None = ...,
        backward: int = ...,
        get_messages: Literal[True] = True,
        forward: int = ...,
        get_chat: Literal[False] = False,
    ) -> list[Message]: ...

    @overload
    async def fetch_comments(
        self,
        chat_id: int,
        post_id: int,
        from_: int | None = ...,
        backward: int = ...,
        get_messages: Literal[True] = True,
        forward: int = ...,
        get_chat: Literal[True] = True,
    ) -> tuple[list[Message], Chat | None]: ...

    @overload
    async def fetch_comments(
        self,
        chat_id: int,
        post_id: int,
        from_: int | None = ...,
        backward: int = ...,
        get_messages: Literal[False] = False,
        forward: int = ...,
        get_chat: Literal[False] = False,
    ) -> list[int | str]: ...

    @overload
    async def fetch_comments(
        self,
        chat_id: int,
        post_id: int,
        from_: int | None = ...,
        backward: int = ...,
        get_messages: Literal[False] = False,
        forward: int = ...,
        get_chat: Literal[True] = True,
    ) -> tuple[list[int | str], Chat | None]: ...

    @overload
    async def fetch_comments(
        self,
        chat_id: int,
        post_id: int,
        from_: int | None = ...,
        backward: int = ...,
        get_messages: bool = ...,
        forward: int = ...,
        get_chat: bool = ...,
    ) -> (
        list[Message]
        | list[int | str]
        | tuple[list[Message] | list[int | str], Chat | None]
    ): ...

    async def fetch_comments(
        self,
        chat_id: int,
        post_id: int,
        from_: int | None = None,
        backward: int = 30,
        get_messages: bool = True,
        forward: int = 0,
        get_chat: bool = False,
    ) -> (
        list[Message]
        | list[int | str]
        | tuple[list[Message] | list[int | str], Chat | None]
    ):
        """Fetch comments for a channel post."""
        response = await self.send(
            method=FetchCommentsProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                forward=forward,
                backward=backward,
                backward_time=0,
                forward_time=0,
                from_time=-1 if from_ is None else from_,
                item_type="REGULAR",
                get_chat=get_chat,
                get_messages=get_messages,
                interactive=False,
            ),
            check_errors=True,
        )
        mapped_comments = GetChatHistoryResponse(payload=response.payload)
        chat = None
        if mapped_comments.payload.chat is not None:
            chat = self.bind_api_instance(
                cast(Chat, translate_models(mapped_comments.payload.chat))
            )

        if get_messages:
            if not isinstance(
                mapped_comments.payload,
                GetChatHistoryMessagesResponse,
            ):
                raise MapperApiError(
                    "Server returned comment IDs when comments were requested"
                )

            for comment in mapped_comments.payload.messages:
                comment.chat_id = chat_id
            comments = cast(
                list[Message],
                [
                    translate_models(comment)
                    for comment in mapped_comments.payload.messages
                ],
            )
            bound_comments = [self.bind_api_instance(comment) for comment in comments]
            if get_chat:
                return bound_comments, chat
            return bound_comments

        if not isinstance(
            mapped_comments.payload,
            GetChatHistoryMessagesIdsResponse,
        ):
            raise MapperApiError(
                "Server returned comments when comment IDs were requested"
            )
        if get_chat:
            return mapped_comments.payload.message_ids, chat
        return mapped_comments.payload.message_ids

    async def edit_comment(
        self,
        chat_id: int,
        post_id: int,
        message_id: int | str,
        text: str | None = None,
        attachments: Sequence[BaseFileMappingModel] | None = None,
    ) -> Message:
        """Edit a comment on a channel post."""
        if not text and not attachments:
            raise ValueError("Either text or attachments must be provided")

        attachment_payloads = []
        for attachment in attachments or []:
            if hasattr(attachment, "is_attach") and attachment.is_attach:
                attachment_payloads.extend(attachment.to_payload)

        text, elements = clean_and_map(
            text if text else "",
            [
                "STRONG",
                "EMPHASIZED",
                "UNDERLINE",
                "STRIKETHROUGH",
                "QUOTE",
                "LINK",
            ],
        )
        response = await self.send(
            method=EditCommentProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                message_id=message_id,
                text=text,
                elements=elements,
                attaches=attachment_payloads,
            )
        )
        mapped_comment = EditMessageResponse(**response.payload).message
        mapped_comment.chat_id = chat_id
        comment = cast(Message, translate_models(mapped_comment))
        return self.bind_api_instance(comment)

    async def get_comments(
        self,
        chat_id: int,
        post_id: int,
        message_ids: list[int | str],
    ) -> list[Message]:
        """Get specific comments from a channel post."""
        response = await self.send(
            method=GetCommentsProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                message_ids=message_ids,
            ),
            check_errors=True,
        )
        mapped_comments = GetChatHistoryMessagesResponse(**response.payload).messages
        for comment in mapped_comments:
            comment.chat_id = chat_id
        comments = cast(
            list[Message],
            [translate_models(comment) for comment in mapped_comments],
        )
        return [self.bind_api_instance(comment) for comment in comments]

    async def get_comment(
        self,
        chat_id: int,
        post_id: int,
        message_id: int | str,
    ) -> Message | None:
        """Get one comment from a channel post."""
        comments = await self.get_comments(chat_id, post_id, [message_id])
        return comments[0] if comments else None

    async def delete_comment(
        self,
        chat_id: int,
        post_id: int,
        message_ids: list[int] | list[str],
        for_me: bool = False,
    ) -> bool:
        """Delete comments from a channel post."""
        await self.send(
            method=DeleteCommentProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                message_ids=message_ids,
                for_me=for_me,
            ),
            check_errors=True,
        )
        return True

    async def add_comment_reaction(
        self,
        chat_id: int,
        post_id: int,
        message_id: int | str,
        reaction: str,
    ) -> EmojiReaction | None:
        """Add or replace the current account's reaction to a comment."""
        try:
            response = await self.send(
                method=AddCommentReactionProtocolMethod(
                    chat_id=chat_id,
                    post_id=post_id,
                    message_id=message_id,
                    reaction_id=reaction,
                    reaction_type="EMOJI",
                ),
                check_errors=True,
            )
        except MapperApiError as error:
            if error.error == ErrorCode.UNKNOWN_REACTION:
                raise ReactionMapperError(
                    "Your reaction is not supported by server"
                ) from error
            raise ReactionMapperError(
                "Unknown error while adding reaction to comment"
            ) from error

        mapped_reaction_info = AddOrRemoveReactionResponse(
            **response.payload
        ).reaction_info
        if mapped_reaction_info is None:
            return None

        reaction_info = cast(
            EmojiReaction,
            translate_models(
                mapped_reaction_info,
                chat_id=chat_id,
                message_id=message_id,
                status="ADD",
            ),
        )
        return self.bind_api_instance(reaction_info)

    async def remove_comment_reaction(
        self,
        chat_id: int,
        post_id: int,
        message_id: int | str,
    ) -> EmojiReaction | None:
        """Remove the current account's reaction from a comment."""
        response = await self.send(
            method=RemoveCommentReactionProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                message_id=message_id,
            ),
            check_errors=True,
        )
        mapped_reaction_info = AddOrRemoveReactionResponse(
            **response.payload
        ).reaction_info
        if mapped_reaction_info is None:
            return None

        reaction_info = cast(
            EmojiReaction,
            translate_models(
                mapped_reaction_info,
                chat_id=chat_id,
                message_id=message_id,
                status="REMOVE",
            ),
        )
        return self.bind_api_instance(reaction_info)

    async def subscribe_comments(
        self,
        chat_id: int,
        post_id: int,
        subscribe: bool = True,
    ) -> None:
        """Subscribe to or unsubscribe from a post's comment events."""
        await self.send(
            method=SubscribeCommentsProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                subscribe=subscribe,
            ),
            check_errors=True,
        )

    async def get_comments_info(
        self,
        chat_id: int,
        post_ids: list[int],
    ) -> list[CommentsInfoUpdate]:
        """Get comment counters for channel posts."""
        response = await self.send(
            method=GetCommentsInfoProtocolMethod(
                chat_id=chat_id,
                post_ids=post_ids,
            ),
            check_errors=True,
        )
        mapped_updates = CommentsInfoUpdatesResponse(
            **response.payload
        ).comments_info_updates
        updates = [
            CommentsInfoUpdate(
                post_id=update.post_id,
                comments_info=(
                    CommentsInfo(total_count=update.comments_info.total_count)
                    if update.comments_info is not None
                    else None
                ),
            )
            for update in mapped_updates
        ]
        return [self.bind_api_instance(update) for update in updates]

    async def delete_user_comments(
        self,
        chat_id: int,
        post_id: int,
        user_id: int,
        message_id: int | str,
    ) -> bool:
        """Delete a user's comments through the dedicated server operation."""
        await self.send(
            method=DeleteUserCommentsProtocolMethod(
                chat_id=chat_id,
                post_id=post_id,
                user_id=user_id,
                message_id=message_id,
            ),
            check_errors=True,
        )
        return True
