import operator
from abc import ABC, abstractmethod
from enum import Enum
from functools import reduce
from typing import TYPE_CHECKING, Any, Generic, Literal, cast

from typing_extensions import TypeVar

from ......models import (
    BaseFileAttachment,
    BaseMaxObject,
    CallAcceptedParticipant,
    CallAcceptResult,
    CallChatLinkResult,
    CallConnectionUpdate,
    CallConversation,
    CallConversationClosedUpdate,
    CallConversationParams,
    CallConversationState,
    CallCustomDataResult,
    CallDataTransmissionResult,
    CallDisplayLayoutResult,
    CallExternalId,
    CallFeatureSetChangedUpdate,
    CallFeaturesPerRoleChangedUpdate,
    CallHungUpUpdate,
    CallIceServer,
    CallMarker,
    CallMediaModifiers,
    CallMediaSettings,
    CallMediaSettingsChangedUpdate,
    CallMediaSettingsChangeResult,
    CallNetworkSettings,
    CallNetworkThreshold,
    CallParticipant,
    CallPeer,
    CallPeerRegisteredUpdate,
    CallRoom,
    CallRooms,
    CallSession,
    CallSettingsUpdate,
    CallToken,
    CallTransmittedDataUpdate,
    CallTurnServer,
    CallVideoSettings,
    Chat,
    Contact,
    DelayedAttributes,
    EmojiReaction,
    Folder,
    FolderList,
    FolderUpdate,
    IncomingCallEvent,
    IncomingCallSignalingConfig,
    Member,
    Message,
    MessageLink,
    Name,
    Poll,
    PollAnswer,
    PollFlags,
    PollResult,
    PollState,
    PollVote,
    Presence,
    Profile,
    ReadState,
    Session,
    UnknownCallSignalingUpdate,
)
from ...payloads.calls import (
    AcceptCallResponseMappingModel,
    CallConnectionUpdateMappingModel,
    CallConversationClosedUpdateMappingModel,
    CallConversationParamsMappingModel,
    CallConversationStateMappingModel,
    CallExternalIdMappingModel,
    CallFeatureSetChangedUpdateMappingModel,
    CallFeaturesPerRoleChangedUpdateMappingModel,
    CallHungUpUpdateMappingModel,
    CallIceServerMappingModel,
    CallMarkerMappingModel,
    CallMediaModifiersMappingModel,
    CallMediaSettingsChangedUpdateMappingModel,
    CallMediaSettingsMappingModel,
    CallNetworkSettingsMappingModel,
    CallNetworkThresholdMappingModel,
    CallParticipantMappingModel,
    CallPeerMappingModel,
    CallPeerRegisteredUpdateMappingModel,
    CallRoomMappingModel,
    CallSettingsUpdateMappingModel,
    CallSignalingNotificationMappingModel,
    CallTransmittedDataUpdateMappingModel,
    CallTurnServerMappingModel,
    CallVideoSettingsMappingModel,
    ChangeMediaSettingsResponseMappingModel,
    CustomDataResponseMappingModel,
    GetCallRoomsResponseMappingModel,
    IncomingCallUpdateMappingModel,
    IncomingCallVcpMappingModel,
    TransmitDataResponseMappingModel,
    UpdateDisplayLayoutResponseMappingModel,
)
from ...payloads.models import (
    ChatMappingModel,
    ContactMappingModel,
    FolderListMappingModel,
    FolderMappingModel,
    FolderUpdateMappingModel,
    MemberMappingModel,
    MessageMappingModel,
    NameMappingModel,
    PollMappingModel,
    PollResultMappingModel,
    PollStateMappingModel,
    PollVoteMappingModel,
    PresenceMappingModel,
    ProfileMappingModel,
    ReactionInfoMappingModel,
    ReadStateMappingModel,
    SessionMappingModel,
)
from ...payloads.responses import (
    CallAuthAnonymLoginResponse,
    CreateConversationResponse,
    GetCallsTokenResponse,
    IceResponse,
    LinkCallToChatResponse,
    StunResponse,
    TurnResponse,
)
from ...payloads.shared import (
    CamelCaseModel,
    PollAnswerMappingModel,
    PollFlagsMappingModel,
)

TranslateObj = TypeVar("TranslateObj", bound=CamelCaseModel | Enum)
ReturnObj = TypeVar(
    "ReturnObj", bound=BaseMaxObject | BaseFileAttachment | Enum, default=BaseMaxObject
)


class BaseTranslateMappingModel(ABC, Generic[TranslateObj, ReturnObj]):

    if TYPE_CHECKING:

        @staticmethod
        @abstractmethod
        def translate(*args: Any, **kwargs: Any) -> ReturnObj:
            """Translate the mapping payload into ReturnObj.

            :param args: Positional arguments forwarded to the wrapped callable.
            :type args: Any
            :param kwargs: Keyword arguments forwarded to the wrapped callable.
            :type kwargs: Any
            :returns: The resulting ReturnObj value.
            :rtype: ReturnObj
            """

    else:

        @staticmethod
        @abstractmethod
        def translate(
            mapping_model: TranslateObj, *args: Any, **kwargs: Any
        ) -> BaseMaxObject:
            """Translate the mapping payload into BaseMaxObject.

            :param mapping_model: Mapping model to translate.
            :type mapping_model: TranslateObj
            :param args: Positional arguments forwarded to the wrapped callable.
            :type args: Any
            :param kwargs: Keyword arguments forwarded to the wrapped callable.
            :type kwargs: Any
            :returns: The resulting BaseMaxObject value.
            :rtype: BaseMaxObject
            """


class TranslateName(BaseTranslateMappingModel[NameMappingModel]):
    @staticmethod
    def translate(
        mapping_model: NameMappingModel,
    ) -> Name:
        """Translate translate between mapping and public models.

        :param mapping_model: Mapping model to translate.
        :type mapping_model: NameMappingModel
        :returns: The translated Name instance.
        :rtype: Name
        """
        return Name(
            name=mapping_model.name,
            first_name=mapping_model.first_name,
            last_name=mapping_model.last_name,
            type=mapping_model.type,
        )


class TranslateContact(BaseTranslateMappingModel[ContactMappingModel]):
    @staticmethod
    def translate(contact: ContactMappingModel) -> Contact:
        """Translate translate between mapping and public models.

        :param contact: ContactMappingModel instance to process.
        :type contact: ContactMappingModel
        :returns: The translated Contact instance.
        :rtype: Contact
        """
        return Contact(
            id=contact.id,
            names=[TranslateName.translate(name) for name in contact.names],
            description=contact.description,
            first_name=contact.names[0].first_name if contact.names else "",
            last_name=contact.names[0].last_name if contact.names else "",
            phone=str(contact.phone),
            avatar_url=contact.base_url,
            raw_avatar_url=contact.base_raw_url,
            photo_id=str(contact.photo_id),
            country=contact.country,
            account_status=contact.account_status,
            email=contact.email,
            registration_time=contact.registration_time,
            update_time=contact.update_time,
            options=contact.options,
            status=contact.status,
            gender=contact.gender,
            link=contact.link,
            web_app=contact.web_app,
            menu_button=contact.menu_button,
        )


class TranslateProfile(BaseTranslateMappingModel[ProfileMappingModel]):
    @staticmethod
    def translate(profile: ProfileMappingModel) -> Profile:
        """Translate translate between mapping and public models.

        :param profile: ProfileMappingModel instance to process.
        :type profile: ProfileMappingModel
        :returns: The translated Profile instance.
        :rtype: Profile
        """
        profile_options = []
        for option in profile.profile_options:
            if isinstance(option, int):
                profile_options.append(option)
            elif isinstance(option, str) and option.isdigit():
                profile_options.append(int(option))
        return Profile(
            contact=TranslateContact.translate(profile.contact),
            profile_options=profile_options,
        )


class TranslatePresence(BaseTranslateMappingModel[PresenceMappingModel]):
    @staticmethod
    def translate(presence: PresenceMappingModel) -> Presence:
        """Translate translate between mapping and public models.

        :param presence: PresenceMappingModel instance to process.
        :type presence: PresenceMappingModel
        :returns: The translated Presence instance.
        :rtype: Presence
        """
        return Presence(
            seen=presence.seen,
            status=presence.status,
        )


class TranslateMember(BaseTranslateMappingModel[MemberMappingModel]):
    @staticmethod
    def translate(member: MemberMappingModel) -> Member:
        """Translate translate between mapping and public models.

        :param member: MemberMappingModel instance to process.
        :type member: MemberMappingModel
        :returns: The translated Member instance.
        :rtype: Member
        """
        return Member(
            presence=TranslatePresence.translate(member.presence),
            contact=TranslateContact.translate(member.contact),
        )


class TranslateMessage(BaseTranslateMappingModel[MessageMappingModel]):
    @staticmethod
    def translate(message: MessageMappingModel, fallback_chat_id: int = -1) -> Message:

        """Translate translate between mapping and public models.

        :param message: MessageMappingModel instance to process.
        :type message: MessageMappingModel
        :param fallback_chat_id: Identifier of the fallback chat.
        :type fallback_chat_id: int
        :returns: The translated Message instance.
        :rtype: Message
        """
        def translate_message(msg: MessageMappingModel) -> Message:
            """Translate message between mapping and public models.

            :param msg: MessageMappingModel instance to process.
            :type msg: MessageMappingModel
            :returns: The translated Message instance.
            :rtype: Message
            """
            msg_id = msg.id
            # if message.id is None:
            #     msg_id = 0
            # else:
            #     msg_id = int(msg_id) if type(msg_id) is str and msg_id.isdigit() or type(msg_id) is int else 0

            msg_link = msg.link

            if type(msg_id) is str:
                msg_id = int(msg_id) if msg_id.isdigit() else 0
            elif msg_id is None:
                msg_id = -1



            if msg.chat_id is None:
                chat_id = fallback_chat_id
            else:
                chat_id = msg.chat_id

            if msg.time is None:
                msg_time = -1
            else:
                msg_time = msg.time

            delayed_attributes = (
                DelayedAttributes(
                    time_to_fire=msg.delayed_attributes.time_to_fire,
                    notify_sender=msg.delayed_attributes.notify_sender,
                    notify_opponents=msg.delayed_attributes.notify_opponents,
                )
                if msg.delayed_attributes is not None
                else None
            )
            if msg_link is not None and msg_link.message is not None:
                return Message(
                    message_id=cast(int, msg_id),
                    type=msg.type,
                    chat_id=chat_id,
                    cid=msg.cid,
                    time=msg_time,
                    text=msg.text,
                    status=msg.status,
                    elements=msg.elements,
                    sender_id=msg.sender,
                    attaches=msg.attaches,
                    delayed_attributes=delayed_attributes,
                    link=MessageLink(
                        message=translate_message(msg=msg_link.message),
                        message_id=msg_link.message_id,
                        type=msg_link.type,
                    ),
                )

            return Message(
                message_id=cast(int, msg_id),
                type=msg.type,
                chat_id=chat_id,
                cid=msg.cid,
                time=msg_time,
                text=msg.text,
                status=msg.status,
                elements=msg.elements,
                sender_id=msg.sender,
                attaches=msg.attaches,
                delayed_attributes=delayed_attributes,
            )

        return translate_message(msg=message)


class TranslateReactionInfo(BaseTranslateMappingModel[ReactionInfoMappingModel]):

    @staticmethod
    def translate(
        reaction: ReactionInfoMappingModel,
        chat_id: int,
        message_id: int | str,
        status: str = "ADD",
    ) -> EmojiReaction:
        """Translate translate between mapping and public models.

        :param reaction: ReactionInfoMappingModel instance to process.
        :type reaction: ReactionInfoMappingModel
        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_id: Identifier of the message.
        :type message_id: int | str
        :param status: The status value.
        :type status: str
        :returns: The translated EmojiReaction instance.
        :rtype: EmojiReaction
        """
        from ......models.EmojiReaction import Counters

        return EmojiReaction(
            chat_id=chat_id,
            message_id=message_id,
            counters=cast(list[Counters] | None, reaction.counters),
            total_count=reaction.total_count,
            your_reaction=reaction.your_reaction,
            status=cast(Literal["ADD", "REMOVE"], status),
        )


class TranslateReadState(BaseTranslateMappingModel[ReadStateMappingModel]):
    @staticmethod
    def translate(
        read_state: ReadStateMappingModel,
        chat_id: int,
        message_id: int | str,
    ) -> ReadState:
        """Translate translate between mapping and public models.

        :param read_state: ReadStateMappingModel instance to process.
        :type read_state: ReadStateMappingModel
        :param chat_id: Identifier of the chat.
        :type chat_id: int
        :param message_id: Identifier of the message.
        :type message_id: int | str
        :returns: The translated ReadState instance.
        :rtype: ReadState
        """
        return ReadState(
            chat_id=chat_id,
            message_id=message_id,
            mark=read_state.mark,
            unread=read_state.unread,
        )


class TranslateChat(BaseTranslateMappingModel[ChatMappingModel]):
    @staticmethod
    def translate(chat: ChatMappingModel) -> Chat:
        """Translate translate between mapping and public models.

        :param chat: ChatMappingModel instance to process.
        :type chat: ChatMappingModel
        :returns: The translated Chat instance.
        :rtype: Chat
        """
        return Chat(
            id=chat.id,
            type=chat.type,
            status=chat.status,
            owner=chat.owner,
            participants=chat.participants,
            title=chat.title,
            base_raw_icon_url=chat.base_raw_icon_url,
            base_icon_url=chat.base_icon_url,
            last_message=(
                TranslateMessage.translate(
                    message=chat.last_message, fallback_chat_id=chat.id
                )
                if chat.last_message
                else None
            ),
            last_event_time=chat.last_event_time,
            last_delayed_update_time=chat.last_delayed_update_time,
            last_fire_delayed_error_time=chat.last_fire_delayed_error_time,
            created=chat.created,
            new_messages=chat.new_messages,
            link=chat.link,
            access=chat.access,
            restrictions=chat.restrictions,
            pinned_message=(
                TranslateMessage.translate(
                    message=chat.pinned_message, fallback_chat_id=chat.id
                )
                if chat.pinned_message
                else None
            ),
            participants_count=chat.participants_count,
            description=chat.description,
            options=chat.options,
            join_time=chat.join_time,
            invited_by=chat.invited_by,
            modified=chat.modified,
            messages_count=chat.messages_count,
            has_bots=chat.has_bots,
            prev_message_id=chat.prev_message_id,
            admin_participants=chat.admin_participants,
            admins=chat.admins,
            cid=chat.cid,
        )


class TranslateFolder(BaseTranslateMappingModel[FolderMappingModel]):
    @staticmethod
    def translate(folder: FolderMappingModel) -> Folder:
        """Translate translate between mapping and public models.

        :param folder: FolderMappingModel instance to process.
        :type folder: FolderMappingModel
        :returns: The translated Folder instance.
        :rtype: Folder
        """
        return Folder(
            source_id=folder.source_id,
            include=folder.include,
            options=folder.options,
            update_time=folder.update_time,
            id=folder.id,
            filters=folder.filters,
            title=folder.title,
        )


class TranslateFolderUpdate(BaseTranslateMappingModel[FolderUpdateMappingModel]):

    @staticmethod
    def translate(folder_update: FolderUpdateMappingModel) -> FolderUpdate:
        """Translate translate between mapping and public models.

        :param folder_update: FolderUpdateMappingModel instance to process.
        :type folder_update: FolderUpdateMappingModel
        :returns: The translated FolderUpdate instance.
        :rtype: FolderUpdate
        """
        return FolderUpdate(
            folder_sync=folder_update.folder_sync,
            folders_order=folder_update.folders_order,
            folder=(
                TranslateFolder.translate(folder=folder_update.folder)
                if folder_update.folder is not None
                else folder_update.folder
            ),
        )


class TranslateFolderList(BaseTranslateMappingModel[FolderListMappingModel]):

    @staticmethod
    def translate(folder_list: FolderListMappingModel) -> FolderList:
        """Translate translate between mapping and public models.

        :param folder_list: FolderListMappingModel instance to process.
        :type folder_list: FolderListMappingModel
        :returns: The translated FolderList instance.
        :rtype: FolderList
        """
        return FolderList(
            folder_sync=folder_list.folder_sync,
            folders_order=folder_list.folders_order,
            all_filter_exclude_folders=folder_list.all_filter_exclude_folders,
            folders=[
                TranslateFolder.translate(folder) for folder in folder_list.folders
            ],
        )


class TranslateSession(BaseTranslateMappingModel[SessionMappingModel]):
    @staticmethod
    def translate(session: SessionMappingModel) -> Session:
        """Translate translate between mapping and public models.

        :param session: SessionMappingModel instance to process.
        :type session: SessionMappingModel
        :returns: The translated Session instance.
        :rtype: Session
        """
        location = None
        ip = None
        if session.location is not None and ", IP" in session.location:
            location, ip = tuple(
                map(
                    str.strip,
                    session.location.split(", IP"),
                )
            )

        return Session(
            id=session.id,
            device_id=session.device_id,
            current=session.current,
            user_agent=session.user_agent,
            app_version=session.app_version,
            device_name=session.client or session.device_name,
            device_type=session.device_type,
            platform=session.platform,
            ip=ip,
            location=location,
            created=session.created,
            updated=session.updated,
            last_activity=session.last_activity,
            options=session.options,
            info=session.info,
            time=session.time,
        )


class TranslatePollFlags(BaseTranslateMappingModel[PollFlagsMappingModel, PollFlags]):
    @staticmethod
    def translate(poll_flags: PollFlagsMappingModel) -> PollFlags:
        """Translate translate between mapping and public models.

        :param poll_flags: PollFlagsMappingModel instance to process.
        :type poll_flags: PollFlagsMappingModel
        :returns: The translated PollFlags instance.
        :rtype: PollFlags
        """
        poll_flags_map: dict[PollFlagsMappingModel, PollFlags] = {
            PollFlagsMappingModel.FLAG_SETTINGS_QUIZ: PollFlags.FLAG_SETTINGS_QUIZ,
            PollFlagsMappingModel.FLAG_SETTINGS_CLOSED: PollFlags.FLAG_SETTINGS_CLOSED,
            PollFlagsMappingModel.FLAG_SETTINGS_REVOTE: PollFlags.FLAG_SETTINGS_REVOTE,
            PollFlagsMappingModel.FLAG_SETTINGS_MULTISELECT: PollFlags.FLAG_SETTINGS_MULTISELECT,
            PollFlagsMappingModel.FLAG_SETTINGS_CAN_FORWARD: PollFlags.FLAG_SETTINGS_CAN_FORWARD,
            PollFlagsMappingModel.FLAG_SETTINGS_ANONYMOUS: PollFlags.FLAG_SETTINGS_ANONYMOUS,
        }

        flags = [poll_flags_map[poll_flag] for poll_flag in poll_flags]

        if not flags:
            return PollFlags(0)

        return reduce(operator.or_, flags)


class TranslatePollAnswer(BaseTranslateMappingModel[PollAnswerMappingModel]):
    @staticmethod
    def translate(poll_answer: PollAnswerMappingModel) -> PollAnswer:
        """Translate translate between mapping and public models.

        :param poll_answer: PollAnswerMappingModel instance to process.
        :type poll_answer: PollAnswerMappingModel
        :returns: The translated PollAnswer instance.
        :rtype: PollAnswer
        """
        return PollAnswer(
            answer_id=poll_answer.answer_id,
            text=poll_answer.text,
        )


class TranslatePollVote(BaseTranslateMappingModel[PollVoteMappingModel]):
    @staticmethod
    def translate(poll_vote: PollVoteMappingModel) -> PollVote:
        """Translate translate between mapping and public models.

        :param poll_vote: PollVoteMappingModel instance to process.
        :type poll_vote: PollVoteMappingModel
        :returns: The translated PollVote instance.
        :rtype: PollVote
        """
        return PollVote(
            timestamp=poll_vote.timestamp,
            user_id=poll_vote.user_id,
        )


class TranslatePollResult(BaseTranslateMappingModel[PollResultMappingModel]):
    @staticmethod
    def translate(poll_result: PollResultMappingModel) -> PollResult:
        """Translate translate between mapping and public models.

        :param poll_result: PollResultMappingModel instance to process.
        :type poll_result: PollResultMappingModel
        :returns: The translated PollResult instance.
        :rtype: PollResult
        """
        return PollResult(
            votes=[TranslatePollVote.translate(vote) for vote in poll_result.votes],
            vote_count=poll_result.vote_count,
            rate=poll_result.rate,
            answer_id=poll_result.answer_id,
            options=poll_result.options,
        )


class TranslatePollState(BaseTranslateMappingModel[PollStateMappingModel]):
    @staticmethod
    def translate(poll_state: PollStateMappingModel) -> PollState:
        """Translate translate between mapping and public models.

        :param poll_state: PollStateMappingModel instance to process.
        :type poll_state: PollStateMappingModel
        :returns: The translated PollState instance.
        :rtype: PollState
        """
        poll_result = (
            [TranslatePollResult.translate(res) for res in poll_state.result]
            if poll_state.result is not None
            else None
        )
        return PollState(
            total=poll_state.total,
            voter_preview_ids=poll_state.voter_preview_ids,
            result=poll_result,
        )


class TranslatePoll(BaseTranslateMappingModel[PollMappingModel, Poll]):
    @staticmethod
    def translate(poll: PollMappingModel) -> Poll:
        """Translate translate between mapping and public models.

        :param poll: PollMappingModel instance to process.
        :type poll: PollMappingModel
        :returns: The translated Poll instance.
        :rtype: Poll
        """
        return Poll(
            title=poll.title,
            settings=TranslatePollFlags.translate(poll.settings),
            answers=[TranslatePollAnswer.translate(answer) for answer in poll.answers],
            poll_id=poll.poll_id,
            version=poll.version,
            state=(
                TranslatePollState.translate(poll.state)
                if poll.state is not None
                else None
            ),
        )


class TranslateCallExternalId(
    BaseTranslateMappingModel[CallExternalIdMappingModel, CallExternalId]
):
    @staticmethod
    def translate(external_id: CallExternalIdMappingModel) -> CallExternalId:
        return CallExternalId(id=str(external_id.id), type=external_id.type)


class TranslateCallParticipant(
    BaseTranslateMappingModel[CallParticipantMappingModel, CallParticipant]
):
    @staticmethod
    def translate(participant: CallParticipantMappingModel) -> CallParticipant:
        return CallParticipant(
            id=participant.id,
            external_id=(
                TranslateCallExternalId.translate(participant.external_id)
                if participant.external_id is not None
                else None
            ),
            participant_type=participant.participant_type,
            state=participant.state,
            roles=participant.roles,
            permissions=participant.permissions,
            media_settings=(
                TranslateCallMediaSettings.translate(participant.media_settings)
                if participant.media_settings is not None
                else None
            ),
        )


class TranslateCallRoom(BaseTranslateMappingModel[CallRoomMappingModel, CallRoom]):
    @staticmethod
    def translate(room: CallRoomMappingModel) -> CallRoom:
        return CallRoom(
            id=room.id,
            participants=[
                TranslateCallParticipant.translate(participant)
                for participant in room.participants
            ],
        )


class TranslateCallRooms(
    BaseTranslateMappingModel[GetCallRoomsResponseMappingModel, CallRooms]
):
    @staticmethod
    def translate(response: GetCallRoomsResponseMappingModel) -> CallRooms:
        return CallRooms(
            sequence=response.sequence,
            stamp=response.stamp,
            rooms=[TranslateCallRoom.translate(room) for room in response.rooms],
        )


class TranslateCallAcceptResult(
    BaseTranslateMappingModel[AcceptCallResponseMappingModel, CallAcceptResult]
):
    @staticmethod
    def translate(response: AcceptCallResponseMappingModel) -> CallAcceptResult:
        participants = [
            CallAcceptedParticipant(
                id=participant_id,
                type=(
                    response.participant_types[index]
                    if index < len(response.participant_types)
                    else None
                ),
                device_index=(
                    response.participant_device_idxs[index]
                    if index < len(response.participant_device_idxs)
                    else None
                ),
            )
            for index, participant_id in enumerate(response.participant_ids)
        ]
        return CallAcceptResult(
            sequence=response.sequence,
            stamp=response.stamp,
            participants=participants,
        )


class TranslateCallMediaSettingsChangeResult(
    BaseTranslateMappingModel[
        ChangeMediaSettingsResponseMappingModel,
        CallMediaSettingsChangeResult,
    ]
):
    @staticmethod
    def translate(
        response: ChangeMediaSettingsResponseMappingModel,
    ) -> CallMediaSettingsChangeResult:
        return CallMediaSettingsChangeResult(
            sequence=response.sequence,
            stamp=response.stamp,
        )


class TranslateCallDataTransmissionResult(
    BaseTranslateMappingModel[
        TransmitDataResponseMappingModel,
        CallDataTransmissionResult,
    ]
):
    @staticmethod
    def translate(
        response: TransmitDataResponseMappingModel,
    ) -> CallDataTransmissionResult:
        return CallDataTransmissionResult(
            sequence=response.sequence,
            stamp=response.stamp,
        )


class TranslateCallCustomDataResult(
    BaseTranslateMappingModel[CustomDataResponseMappingModel, CallCustomDataResult]
):
    @staticmethod
    def translate(response: CustomDataResponseMappingModel) -> CallCustomDataResult:
        return CallCustomDataResult(
            sequence=response.sequence,
            stamp=response.stamp,
        )


class TranslateCallDisplayLayoutResult(
    BaseTranslateMappingModel[
        UpdateDisplayLayoutResponseMappingModel,
        CallDisplayLayoutResult,
    ]
):
    @staticmethod
    def translate(
        response: UpdateDisplayLayoutResponseMappingModel,
    ) -> CallDisplayLayoutResult:
        return CallDisplayLayoutResult(
            sequence=response.sequence,
            stamp=response.stamp,
        )


class TranslateCallMediaSettings(
    BaseTranslateMappingModel[CallMediaSettingsMappingModel, CallMediaSettings]
):
    @staticmethod
    def translate(settings: CallMediaSettingsMappingModel) -> CallMediaSettings:
        return CallMediaSettings(
            is_audio_enabled=settings.is_audio_enabled,
            is_video_enabled=settings.is_video_enabled,
            is_screen_sharing_enabled=settings.is_screen_sharing_enabled,
            is_fast_screen_sharing_enabled=settings.is_fast_screen_sharing_enabled,
            is_audio_sharing_enabled=settings.is_audio_sharing_enabled,
            is_animoji_enabled=settings.is_animoji_enabled,
        )


class TranslateCallPeer(BaseTranslateMappingModel[CallPeerMappingModel, CallPeer]):
    @staticmethod
    def translate(peer: CallPeerMappingModel) -> CallPeer:
        return CallPeer(id=peer.id, type=peer.type)


class TranslateCallConnectionIceServer(
    BaseTranslateMappingModel[CallIceServerMappingModel, CallIceServer]
):
    @staticmethod
    def translate(server: CallIceServerMappingModel) -> CallIceServer:
        return CallIceServer(urls=server.urls)


class TranslateCallConnectionTurnServer(
    BaseTranslateMappingModel[CallTurnServerMappingModel, CallTurnServer]
):
    @staticmethod
    def translate(server: CallTurnServerMappingModel) -> CallTurnServer:
        return CallTurnServer(
            urls=server.urls,
            username=server.username,
            credential=server.credential,
        )


class TranslateCallConversationParams(
    BaseTranslateMappingModel[
        CallConversationParamsMappingModel,
        CallConversationParams,
    ]
):
    @staticmethod
    def translate(
        params: CallConversationParamsMappingModel,
    ) -> CallConversationParams:
        return CallConversationParams(
            turn=(
                TranslateCallConnectionTurnServer.translate(params.turn)
                if params.turn is not None
                else None
            ),
            stun=(
                TranslateCallConnectionIceServer.translate(params.stun)
                if params.stun is not None
                else None
            ),
            server_time=params.server_time,
            activity_timeout=params.activity_timeout,
        )


class TranslateCallMediaModifiers(
    BaseTranslateMappingModel[
        CallMediaModifiersMappingModel,
        CallMediaModifiers,
    ]
):
    @staticmethod
    def translate(modifiers: CallMediaModifiersMappingModel) -> CallMediaModifiers:
        return CallMediaModifiers(
            denoise=modifiers.denoise,
            denoise_ann=modifiers.denoise_ann,
        )


class TranslateCallVideoSettings(
    BaseTranslateMappingModel[CallVideoSettingsMappingModel, CallVideoSettings]
):
    @staticmethod
    def translate(settings: CallVideoSettingsMappingModel) -> CallVideoSettings:
        return CallVideoSettings(
            max_dimension=settings.max_dimension,
            max_bitrate_k=settings.max_bitrate_k,
            max_framerate=settings.max_framerate,
            degradation_preference=settings.degradation_preference,
        )


class TranslateCallNetworkThreshold(
    BaseTranslateMappingModel[
        CallNetworkThresholdMappingModel,
        CallNetworkThreshold,
    ]
):
    @staticmethod
    def translate(
        threshold: CallNetworkThresholdMappingModel,
    ) -> CallNetworkThreshold:
        return CallNetworkThreshold(rtt=threshold.rtt, loss=threshold.loss)


class TranslateCallNetworkSettings(
    BaseTranslateMappingModel[
        CallNetworkSettingsMappingModel,
        CallNetworkSettings,
    ]
):
    @staticmethod
    def translate(settings: CallNetworkSettingsMappingModel) -> CallNetworkSettings:
        return CallNetworkSettings(
            bad_net=(
                TranslateCallNetworkThreshold.translate(settings.bad_net)
                if settings.bad_net is not None
                else None
            ),
            good_net=(
                TranslateCallNetworkThreshold.translate(settings.good_net)
                if settings.good_net is not None
                else None
            ),
            data=dict(settings.model_extra or {}),
        )


class TranslateCallMarker(
    BaseTranslateMappingModel[CallMarkerMappingModel, CallMarker]
):
    @staticmethod
    def translate(marker: CallMarkerMappingModel) -> CallMarker:
        return CallMarker(rank=marker.rank, ts=marker.ts)


class TranslateCallConversationState(
    BaseTranslateMappingModel[
        CallConversationStateMappingModel,
        CallConversationState,
    ]
):
    @staticmethod
    def translate(
        conversation: CallConversationStateMappingModel,
    ) -> CallConversationState:
        return CallConversationState(
            id=conversation.id,
            state=conversation.state,
            topology=conversation.topology,
            participants=[
                TranslateCallParticipant.translate(participant)
                for participant in conversation.participants
            ],
            participants_limit=conversation.participants_limit,
            features=conversation.features,
            features_per_role=conversation.features_per_role,
            options=conversation.options,
            client_type=conversation.client_type,
            hand_count=conversation.hand_count,
        )


class TranslateCallConnectionUpdate(
    BaseTranslateMappingModel[
        CallConnectionUpdateMappingModel,
        CallConnectionUpdate,
    ]
):
    @staticmethod
    def translate(update: CallConnectionUpdateMappingModel) -> CallConnectionUpdate:
        return CallConnectionUpdate(
            stamp=update.stamp,
            peer=(
                TranslateCallPeer.translate(update.peer_id)
                if update.peer_id is not None
                else None
            ),
            endpoint=update.endpoint,
            conversation_params=(
                TranslateCallConversationParams.translate(
                    update.conversation_params
                )
                if update.conversation_params is not None
                else None
            ),
            conversation=(
                TranslateCallConversationState.translate(update.conversation)
                if update.conversation is not None
                else None
            ),
            is_concurrent=update.is_concurrent,
            media_modifiers=(
                TranslateCallMediaModifiers.translate(update.media_modifiers)
                if update.media_modifiers is not None
                else None
            ),
            data=dict(update.model_extra or {}),
        )


class TranslateCallSettingsUpdate(
    BaseTranslateMappingModel[CallSettingsUpdateMappingModel, CallSettingsUpdate]
):
    @staticmethod
    def translate(update: CallSettingsUpdateMappingModel) -> CallSettingsUpdate:
        return CallSettingsUpdate(
            stamp=update.stamp,
            camera=(
                TranslateCallVideoSettings.translate(update.camera)
                if update.camera is not None
                else None
            ),
            screen_sharing=(
                TranslateCallVideoSettings.translate(update.screen_sharing)
                if update.screen_sharing is not None
                else None
            ),
            settings=(
                TranslateCallNetworkSettings.translate(update.settings)
                if update.settings is not None
                else None
            ),
            data=dict(update.model_extra or {}),
        )


class TranslateCallTransmittedDataUpdate(
    BaseTranslateMappingModel[
        CallTransmittedDataUpdateMappingModel,
        CallTransmittedDataUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallTransmittedDataUpdateMappingModel,
    ) -> CallTransmittedDataUpdate:
        return CallTransmittedDataUpdate(
            stamp=update.stamp,
            data=update.data,
            peer=(
                TranslateCallPeer.translate(update.peer_id)
                if update.peer_id is not None
                else None
            ),
            participant_id=update.participant_id,
            participant_type=update.participant_type,
        )


class TranslateCallMediaSettingsChangedUpdate(
    BaseTranslateMappingModel[
        CallMediaSettingsChangedUpdateMappingModel,
        CallMediaSettingsChangedUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallMediaSettingsChangedUpdateMappingModel,
    ) -> CallMediaSettingsChangedUpdate:
        return CallMediaSettingsChangedUpdate(
            stamp=update.stamp,
            participant_id=update.participant_id,
            participant_type=update.participant_type,
            peer=(
                TranslateCallPeer.translate(update.peer_id)
                if update.peer_id is not None
                else None
            ),
            media_settings=TranslateCallMediaSettings.translate(
                update.media_settings
            ),
        )


class TranslateCallFeatureSetChangedUpdate(
    BaseTranslateMappingModel[
        CallFeatureSetChangedUpdateMappingModel,
        CallFeatureSetChangedUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallFeatureSetChangedUpdateMappingModel,
    ) -> CallFeatureSetChangedUpdate:
        return CallFeatureSetChangedUpdate(
            stamp=update.stamp,
            features=update.features,
        )


class TranslateCallFeaturesPerRoleChangedUpdate(
    BaseTranslateMappingModel[
        CallFeaturesPerRoleChangedUpdateMappingModel,
        CallFeaturesPerRoleChangedUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallFeaturesPerRoleChangedUpdateMappingModel,
    ) -> CallFeaturesPerRoleChangedUpdate:
        return CallFeaturesPerRoleChangedUpdate(
            stamp=update.stamp,
            features_per_role=update.features_per_role,
        )


class TranslateCallPeerRegisteredUpdate(
    BaseTranslateMappingModel[
        CallPeerRegisteredUpdateMappingModel,
        CallPeerRegisteredUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallPeerRegisteredUpdateMappingModel,
    ) -> CallPeerRegisteredUpdate:
        return CallPeerRegisteredUpdate(
            stamp=update.stamp,
            participant_id=update.participant_id,
            participant_type=update.participant_type,
            client_type=update.client_type,
            peer=(
                TranslateCallPeer.translate(update.peer_id)
                if update.peer_id is not None
                else None
            ),
        )


class TranslateCallHungUpUpdate(
    BaseTranslateMappingModel[CallHungUpUpdateMappingModel, CallHungUpUpdate]
):
    @staticmethod
    def translate(update: CallHungUpUpdateMappingModel) -> CallHungUpUpdate:
        return CallHungUpUpdate(
            stamp=update.stamp,
            participant_id=update.participant_id,
            participant_type=update.participant_type,
            peer=(
                TranslateCallPeer.translate(update.peer_id)
                if update.peer_id is not None
                else None
            ),
            markers={
                name: TranslateCallMarker.translate(marker)
                for name, marker in update.markers.items()
            },
            device_count=update.device_count,
            reason=update.reason,
            trace_id=update.trace_id,
            data=dict(update.model_extra or {}),
        )


class TranslateCallConversationClosedUpdate(
    BaseTranslateMappingModel[
        CallConversationClosedUpdateMappingModel,
        CallConversationClosedUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallConversationClosedUpdateMappingModel,
    ) -> CallConversationClosedUpdate:
        return CallConversationClosedUpdate(
            stamp=update.stamp,
            reason=update.reason,
        )


class TranslateUnknownCallSignalingUpdate(
    BaseTranslateMappingModel[
        CallSignalingNotificationMappingModel,
        UnknownCallSignalingUpdate,
    ]
):
    @staticmethod
    def translate(
        update: CallSignalingNotificationMappingModel,
    ) -> UnknownCallSignalingUpdate:
        return UnknownCallSignalingUpdate(
            kind=update.notification,
            stamp=update.stamp,
            data=dict(update.model_extra or {}),
        )


class TranslateIncomingCallSignalingConfig(
    BaseTranslateMappingModel[
        IncomingCallVcpMappingModel,
        IncomingCallSignalingConfig,
    ]
):
    @staticmethod
    def translate(
        config: IncomingCallVcpMappingModel,
    ) -> IncomingCallSignalingConfig:
        return IncomingCallSignalingConfig(
            token=config.signaling_token,
            endpoint=config.signaling_endpoint,
            stun_server=CallIceServer(
                urls=[config.stun_endpoint] if config.stun_endpoint else []
            ),
            turn_server=CallTurnServer(
                urls=[
                    endpoint
                    for endpoint in (config.turn_endpoints or "").split(",")
                    if endpoint
                ],
                username=config.turn_username or "",
                credential=config.turn_password or "",
            ),
            source_client=config.source_client,
            tenant_user_id=config.tenant_user_id,
            expires_at=config.expires_at,
            is_video=config.is_video,
            data=dict(config.model_extra or {}),
        )


class TranslateIncomingCallEvent(
    BaseTranslateMappingModel[IncomingCallUpdateMappingModel, IncomingCallEvent]
):
    @staticmethod
    def translate(update: IncomingCallUpdateMappingModel) -> IncomingCallEvent:
        return IncomingCallEvent(
            vcp=update.vcp,
            caller_id=update.caller_id,
            conversation_id=update.conversation_id,
            chat_id=update.chat_id,
            call_type=update.call_type,
            is_contact=update.is_contact,
            signaling=(
                TranslateIncomingCallSignalingConfig.translate(update.decoded_vcp)
                if update.decoded_vcp is not None
                else None
            ),
            decode_error=update.decode_error,
            data=dict(update.model_extra or {}),
        )


class TranslateCallToken(
    BaseTranslateMappingModel[GetCallsTokenResponse, CallToken]
):
    @staticmethod
    def translate(response: GetCallsTokenResponse) -> CallToken:
        return CallToken(
            token=response.token,
            token_lifetime_ts=response.token_lifetime_ts,
            token_refresh_ts=response.token_refresh_ts,
        )


class TranslateCallChatLinkResult(
    BaseTranslateMappingModel[LinkCallToChatResponse, CallChatLinkResult]
):
    @staticmethod
    def translate(response: LinkCallToChatResponse) -> CallChatLinkResult:
        return CallChatLinkResult(data=dict(response.model_extra or {}))


class TranslateCallSession(
    BaseTranslateMappingModel[CallAuthAnonymLoginResponse, CallSession]
):
    @staticmethod
    def translate(response: CallAuthAnonymLoginResponse) -> CallSession:
        return CallSession(
            uid=response.uid,
            session_key=response.session_key,
            session_secret_key=response.session_secret_key,
            api_server=response.api_server,
            external_user_id=response.external_user_id,
        )


class TranslateCallIceServer(
    BaseTranslateMappingModel[IceResponse, CallIceServer]
):
    @staticmethod
    def translate(server: IceResponse) -> CallIceServer:
        return CallIceServer(urls=server.urls)


class TranslateCallTurnServer(
    BaseTranslateMappingModel[TurnResponse, CallTurnServer]
):
    @staticmethod
    def translate(server: TurnResponse) -> CallTurnServer:
        return CallTurnServer(
            urls=server.urls,
            username=server.username,
            credential=server.credential,
        )


class TranslateCallConversation(
    BaseTranslateMappingModel[CreateConversationResponse, CallConversation]
):
    @staticmethod
    def translate(response: CreateConversationResponse) -> CallConversation:
        return CallConversation(
            token=response.token,
            endpoint=response.endpoint,
            websocket_endpoint=response.wt_endpoint,
            turn_server=TranslateCallTurnServer.translate(response.turn_server),
            stun_server=TranslateCallIceServer.translate(response.stun_server),
            client_type=response.client_type,
            device_index=response.device_idx,
            is_concurrent=response.is_concurrent,
            p2p_forbidden=response.p2p_forbidden,
        )


TRANSLATE_MAPPING_MODELS: dict[
    type[CamelCaseModel] | type[Enum], type[BaseTranslateMappingModel[Any, Any]]
] = {
    ContactMappingModel: TranslateContact,
    MessageMappingModel: TranslateMessage,
    ReactionInfoMappingModel: TranslateReactionInfo,
    ReadStateMappingModel: TranslateReadState,
    ChatMappingModel: TranslateChat,
    NameMappingModel: TranslateName,
    ProfileMappingModel: TranslateProfile,
    PresenceMappingModel: TranslatePresence,
    MemberMappingModel: TranslateMember,
    FolderMappingModel: TranslateFolder,
    FolderUpdateMappingModel: TranslateFolderUpdate,
    FolderListMappingModel: TranslateFolderList,
    SessionMappingModel: TranslateSession,
    PollAnswerMappingModel: TranslatePollAnswer,
    PollFlagsMappingModel: TranslatePollFlags,
    PollResultMappingModel: TranslatePollResult,
    PollStateMappingModel: TranslatePollState,
    PollVoteMappingModel: TranslatePollVote,
    PollMappingModel: TranslatePoll,
    CallExternalIdMappingModel: TranslateCallExternalId,
    CallParticipantMappingModel: TranslateCallParticipant,
    CallRoomMappingModel: TranslateCallRoom,
    GetCallRoomsResponseMappingModel: TranslateCallRooms,
    AcceptCallResponseMappingModel: TranslateCallAcceptResult,
    ChangeMediaSettingsResponseMappingModel: (
        TranslateCallMediaSettingsChangeResult
    ),
    TransmitDataResponseMappingModel: TranslateCallDataTransmissionResult,
    CustomDataResponseMappingModel: TranslateCallCustomDataResult,
    UpdateDisplayLayoutResponseMappingModel: TranslateCallDisplayLayoutResult,
    CallMediaSettingsMappingModel: TranslateCallMediaSettings,
    CallPeerMappingModel: TranslateCallPeer,
    CallIceServerMappingModel: TranslateCallConnectionIceServer,
    CallTurnServerMappingModel: TranslateCallConnectionTurnServer,
    CallConversationParamsMappingModel: TranslateCallConversationParams,
    CallMediaModifiersMappingModel: TranslateCallMediaModifiers,
    CallVideoSettingsMappingModel: TranslateCallVideoSettings,
    CallNetworkThresholdMappingModel: TranslateCallNetworkThreshold,
    CallNetworkSettingsMappingModel: TranslateCallNetworkSettings,
    CallMarkerMappingModel: TranslateCallMarker,
    CallConversationStateMappingModel: TranslateCallConversationState,
    CallConnectionUpdateMappingModel: TranslateCallConnectionUpdate,
    CallSettingsUpdateMappingModel: TranslateCallSettingsUpdate,
    CallTransmittedDataUpdateMappingModel: TranslateCallTransmittedDataUpdate,
    CallMediaSettingsChangedUpdateMappingModel: (
        TranslateCallMediaSettingsChangedUpdate
    ),
    CallFeatureSetChangedUpdateMappingModel: TranslateCallFeatureSetChangedUpdate,
    CallFeaturesPerRoleChangedUpdateMappingModel: (
        TranslateCallFeaturesPerRoleChangedUpdate
    ),
    CallPeerRegisteredUpdateMappingModel: TranslateCallPeerRegisteredUpdate,
    CallHungUpUpdateMappingModel: TranslateCallHungUpUpdate,
    CallConversationClosedUpdateMappingModel: TranslateCallConversationClosedUpdate,
    CallSignalingNotificationMappingModel: TranslateUnknownCallSignalingUpdate,
    GetCallsTokenResponse: TranslateCallToken,
    LinkCallToChatResponse: TranslateCallChatLinkResult,
    CallAuthAnonymLoginResponse: TranslateCallSession,
    IceResponse: TranslateCallIceServer,
    StunResponse: TranslateCallIceServer,
    TurnResponse: TranslateCallTurnServer,
    CreateConversationResponse: TranslateCallConversation,
    IncomingCallVcpMappingModel: TranslateIncomingCallSignalingConfig,
    IncomingCallUpdateMappingModel: TranslateIncomingCallEvent,
}


def translate_models(
    mapping_obj: CamelCaseModel, *args: Any, **kwargs: Any
) -> BaseMaxObject | BaseFileAttachment | CamelCaseModel:
    """Translate models.

    :param mapping_obj: CamelCaseModel instance to process.
    :type mapping_obj: CamelCaseModel
    :param args: Positional arguments forwarded to the wrapped callable.
    :type args: Any
    :param kwargs: Keyword arguments forwarded to the wrapped callable.
    :type kwargs: Any
    :returns: The resulting BaseMaxObject | BaseFileAttachment | CamelCaseModel value.
    :rtype: BaseMaxObject | BaseFileAttachment | CamelCaseModel
    """
    translate_model = TRANSLATE_MAPPING_MODELS.get(type(mapping_obj), None)
    if translate_model is None:
        return mapping_obj

    translated_obj = cast(
        BaseMaxObject | BaseFileAttachment | CamelCaseModel,
        translate_model.translate(mapping_obj, *args, **kwargs),
    )

    return translated_obj
# ruff: noqa: N999
