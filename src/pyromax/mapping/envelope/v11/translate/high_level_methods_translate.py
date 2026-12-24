from __future__ import annotations

from collections.abc import Awaitable, Callable

# from functools import lru_cache
from typing import TYPE_CHECKING, Any

from .....methods import (
    AcceptCallMethod,
    AddAdminMethod,
    AddCommentReactionMethod,
    AddContactMethod,
    AddReactionMethod,
    ApproveQrLoginMethod,
    AuthenticateCallsMethod,
    BaseMaxApiMethod,
    BlockCommentAuthorMethod,
    ChangeCallMediaSettingsMethod,
    ChangeGroupProfileMethod,
    ChangeGroupSettingsMethod,
    ChangePasswordMethod,
    ChangeProfileMethod,
    ChangeProfileSettingsMethod,
    Check2FaMethod,
    CloseAllSessionsMethod,
    ConfirmJoinRequestsMethod,
    CreateCallConversationMethod,
    CreateCallMethod,
    CreateFolderMethod,
    CreateGroupMethod,
    CreatePollMethod,
    DeclineJoinRequestsMethod,
    DeleteChatMethod,
    DeleteCommentMethod,
    DeleteFoldersMethod,
    DeleteMessagesMethod,
    DeleteUserCommentsMethod,
    DownloadFileMethod,
    EditCommentMethod,
    EditMessageMethod,
    FetchChatsMethod,
    FetchCommentsMethod,
    ForwardMessageMethod,
    GetCallRoomsMethod,
    GetCallsTokenMethod,
    GetChatHistoryMethod,
    GetChatIdMethod,
    GetChatsMethod,
    GetCommentMethod,
    GetCommentsInfoMethod,
    GetCommentsMethod,
    GetFoldersMethod,
    GetJoinRequestsMethod,
    GetMembersByIdsMethod,
    GetMessagesMethod,
    GetReactionsMethod,
    GetSessionsMethod,
    GetUsersMethod,
    ImportContactsMethod,
    InviteUsersToGroupMethod,
    JoinChannelMethod,
    JoinGroupMethod,
    LeaveChannelMethod,
    LeaveGroupMethod,
    LinkCallToChatMethod,
    LogoutMethod,
    NextCallSignalingUpdateMethod,
    PinMessageMethod,
    ReadMessageMethod,
    Remove2FaMethod,
    RemoveCommentReactionMethod,
    RemoveContactMethod,
    RemoveReactionMethod,
    RemoveUsersFromGroupMethod,
    ResolveGroupByLinkMethod,
    RevokeInviteLinkMethod,
    SearchByPhoneMethod,
    SendCallCustomDataMethod,
    SendCommentMethod,
    SendMessageMethod,
    Set2FaMethod,
    SetChannelCommentsMethod,
    SetPresenceMethod,
    StartCallMethod,
    SubscribeCommentsMethod,
    TransmitCallDataMethod,
    UpdateCallDisplayLayoutMethod,
    UpdateFolderMethod,
    UploadFileMethod,
    VotePollMethod,
)

if TYPE_CHECKING:
    from ..Mapper import Mapper


# @lru_cache
def get_registry_for_v11(
    mapper: Mapper,
) -> dict[type[BaseMaxApiMethod[Any]], dict[str, Callable[..., Awaitable[Any]]]]:
    """Retrieve registry.

    :param mapper: Mapper backend or mapper instance.
    :type mapper: Mapper
    :returns: The resulting dict[type[BaseMaxApiMethod[Any]], dict[str, Callable[..., Awaitable[Any]]]] value.
    :rtype: dict[type[BaseMaxApiMethod[Any]], dict[str, Callable[..., Awaitable[Any]]]]
    """
    high_methods_registry: dict[
        type[BaseMaxApiMethod[Any]], dict[str, Callable[..., Awaitable[Any]]]
    ] = {
        AcceptCallMethod: {
            "WEB": mapper.accept_call,
            "ANDROID": mapper.accept_call,
            "DESKTOP": mapper.accept_call,
        },
        ChangeCallMediaSettingsMethod: {
            "WEB": mapper.change_call_media_settings,
            "ANDROID": mapper.change_call_media_settings,
            "DESKTOP": mapper.change_call_media_settings,
        },
        CreateCallMethod: {
            "WEB": mapper.create_call,
            "ANDROID": mapper.create_call,
            "DESKTOP": mapper.create_call,
        },
        StartCallMethod: {
            "WEB": mapper.start_call,
            "ANDROID": mapper.start_call,
            "DESKTOP": mapper.start_call,
        },
        TransmitCallDataMethod: {
            "WEB": mapper.transmit_call_data,
            "ANDROID": mapper.transmit_call_data,
            "DESKTOP": mapper.transmit_call_data,
        },
        SendCallCustomDataMethod: {
            "WEB": mapper.send_call_custom_data,
            "ANDROID": mapper.send_call_custom_data,
            "DESKTOP": mapper.send_call_custom_data,
        },
        UpdateCallDisplayLayoutMethod: {
            "WEB": mapper.update_call_display_layout,
            "ANDROID": mapper.update_call_display_layout,
            "DESKTOP": mapper.update_call_display_layout,
        },
        AuthenticateCallsMethod: {
            "WEB": mapper.call_auth_anonym_login,
            "ANDROID": mapper.call_auth_anonym_login,
            "DESKTOP": mapper.call_auth_anonym_login,
        },
        CreateCallConversationMethod: {
            "WEB": mapper.create_conversation,
            "ANDROID": mapper.create_conversation,
            "DESKTOP": mapper.create_conversation,
        },
        GetCallRoomsMethod: {
            "WEB": mapper.get_call_rooms,
            "ANDROID": mapper.get_call_rooms,
            "DESKTOP": mapper.get_call_rooms,
        },
        NextCallSignalingUpdateMethod: {
            "WEB": mapper.next_call_signaling_update,
            "ANDROID": mapper.next_call_signaling_update,
            "DESKTOP": mapper.next_call_signaling_update,
        },
        GetCallsTokenMethod: {
            "WEB": mapper.get_calls_token,
            "ANDROID": mapper.get_calls_token,
            "DESKTOP": mapper.get_calls_token,
        },
        LinkCallToChatMethod: {
            "WEB": mapper.link_call_to_chat,
            "ANDROID": mapper.link_call_to_chat,
            "DESKTOP": mapper.link_call_to_chat,
        },
        SendMessageMethod: {
            "WEB": mapper.send_message,
            "ANDROID": mapper.send_message,
            # 'IOS': mapper.send_message,
            "DESKTOP": mapper.send_message,
        },
        ForwardMessageMethod: {
            "WEB": mapper.forward_message,
            "ANDROID": mapper.forward_message,
            "DESKTOP": mapper.forward_message,
        },
        GetMessagesMethod: {
            "WEB": mapper.get_messages,
            "DESKTOP": mapper.get_messages,
            "ANDROID": mapper.get_messages,
        },
        GetMembersByIdsMethod: {
            "WEB": mapper.get_members_by_ids,
            # 'IOS': mapper.get_member_by_id,
            "DESKTOP": mapper.get_members_by_ids,
            "ANDROID": mapper.get_members_by_ids,
        },
        DownloadFileMethod: {
            "WEB": mapper.download_file,
            # 'IOS': mapper.download_file,
            "DESKTOP": mapper.download_file,
            "ANDROID": mapper.download_file,
        },
        UploadFileMethod: {
            "WEB": mapper.upload_file,
            # 'IOS': mapper.upload_file,
            "DESKTOP": mapper.upload_file,
            "ANDROID": mapper.upload_file,
        },
        EditMessageMethod: {
            "WEB": mapper.edit_message,
            "ANDROID": mapper.edit_message,
            "DESKTOP": mapper.edit_message,
        },
        GetChatHistoryMethod: {
            "WEB": mapper.get_chat_history,
            "DESKTOP": mapper.get_chat_history,
            "ANDROID": mapper.get_chat_history,
        },
        DeleteMessagesMethod: {
            "WEB": mapper.delete_messages,
            "ANDROID": mapper.delete_messages,
            "DESKTOP": mapper.delete_messages,
        },
        PinMessageMethod: {
            "WEB": mapper.pin_message,
            "ANDROID": mapper.pin_message,
            "DESKTOP": mapper.pin_message,
        },
        AddReactionMethod: {
            "WEB": mapper.add_reaction,
            "ANDROID": mapper.add_reaction,
            "DESKTOP": mapper.add_reaction,
        },
        RemoveReactionMethod: {
            "WEB": mapper.remove_reaction,
            "ANDROID": mapper.remove_reaction,
            "DESKTOP": mapper.remove_reaction,
        },
        GetReactionsMethod: {
            "WEB": mapper.get_reactions,
            "ANDROID": mapper.get_reactions,
            "DESKTOP": mapper.get_reactions,
        },
        ReadMessageMethod: {
            "WEB": mapper.read_message,
            "ANDROID": mapper.read_message,
            "DESKTOP": mapper.read_message,
        },
        CreatePollMethod: {
            "WEB": mapper.create_poll,
            "ANDROID": mapper.create_poll,
            "DESKTOP": mapper.create_poll,
        },
        VotePollMethod: {
            "WEB": mapper.vote_poll,
            "ANDROID": mapper.vote_poll,
            "DESKTOP": mapper.vote_poll,
        },
        SendCommentMethod: {
            "WEB": mapper.send_comment,
            "ANDROID": mapper.send_comment,
            "DESKTOP": mapper.send_comment,
        },
        FetchCommentsMethod: {
            "WEB": mapper.fetch_comments,
            "ANDROID": mapper.fetch_comments,
            "DESKTOP": mapper.fetch_comments,
        },
        GetCommentsMethod: {
            "WEB": mapper.get_comments,
            "ANDROID": mapper.get_comments,
            "DESKTOP": mapper.get_comments,
        },
        GetCommentMethod: {
            "WEB": mapper.get_comment,
            "ANDROID": mapper.get_comment,
            "DESKTOP": mapper.get_comment,
        },
        EditCommentMethod: {
            "WEB": mapper.edit_comment,
            "ANDROID": mapper.edit_comment,
            "DESKTOP": mapper.edit_comment,
        },
        DeleteCommentMethod: {
            "WEB": mapper.delete_comment,
            "ANDROID": mapper.delete_comment,
            "DESKTOP": mapper.delete_comment,
        },
        AddCommentReactionMethod: {
            "WEB": mapper.add_comment_reaction,
            "ANDROID": mapper.add_comment_reaction,
            "DESKTOP": mapper.add_comment_reaction,
        },
        RemoveCommentReactionMethod: {
            "WEB": mapper.remove_comment_reaction,
            "ANDROID": mapper.remove_comment_reaction,
            "DESKTOP": mapper.remove_comment_reaction,
        },
        SubscribeCommentsMethod: {
            "WEB": mapper.subscribe_comments,
            "ANDROID": mapper.subscribe_comments,
            "DESKTOP": mapper.subscribe_comments,
        },
        GetCommentsInfoMethod: {
            "WEB": mapper.get_comments_info,
            "ANDROID": mapper.get_comments_info,
            "DESKTOP": mapper.get_comments_info,
        },
        DeleteUserCommentsMethod: {
            "WEB": mapper.delete_user_comments,
            "ANDROID": mapper.delete_user_comments,
            "DESKTOP": mapper.delete_user_comments,
        },
        CreateGroupMethod: {
            "WEB": mapper.create_group,
            "ANDROID": mapper.create_group,
            "DESKTOP": mapper.create_group,
        },
        InviteUsersToGroupMethod: {
            "WEB": mapper.invite_users_to_group,
            "ANDROID": mapper.invite_users_to_group,
            "DESKTOP": mapper.invite_users_to_group,
        },
        RemoveUsersFromGroupMethod: {
            "WEB": mapper.remove_users_from_group,
            "ANDROID": mapper.remove_users_from_group,
            "DESKTOP": mapper.remove_users_from_group,
        },
        ChangeGroupSettingsMethod: {
            "WEB": mapper.change_group_settings,
            "ANDROID": mapper.change_group_settings,
            "DESKTOP": mapper.change_group_settings,
        },
        ChangeGroupProfileMethod: {
            "WEB": mapper.change_group_profile,
            "ANDROID": mapper.change_group_profile,
            "DESKTOP": mapper.change_group_profile,
        },
        JoinGroupMethod: {
            "WEB": mapper.join_group,
            "ANDROID": mapper.join_group,
            "DESKTOP": mapper.join_group,
        },
        JoinChannelMethod: {
            "WEB": mapper.join_channel,
            "ANDROID": mapper.join_channel,
            "DESKTOP": mapper.join_channel,
        },
        ResolveGroupByLinkMethod: {
            "WEB": mapper.resolve_group_by_link,
            "ANDROID": mapper.resolve_group_by_link,
            "DESKTOP": mapper.resolve_group_by_link,
        },
        RevokeInviteLinkMethod: {
            "WEB": mapper.revoke_invite_link,
            "ANDROID": mapper.revoke_invite_link,
            "DESKTOP": mapper.revoke_invite_link,
        },
        GetChatsMethod: {
            "WEB": mapper.get_chats,
            "ANDROID": mapper.get_chats,
            "DESKTOP": mapper.get_chats,
        },
        LeaveGroupMethod: {
            "WEB": mapper.leave_group,
            "ANDROID": mapper.leave_group,
            "DESKTOP": mapper.leave_group,
        },
        LeaveChannelMethod: {
            "WEB": mapper.leave_channel,
            "ANDROID": mapper.leave_channel,
            "DESKTOP": mapper.leave_channel,
        },
        FetchChatsMethod: {
            "WEB": mapper.fetch_chats,
            "ANDROID": mapper.fetch_chats,
            "DESKTOP": mapper.fetch_chats,
        },
        GetJoinRequestsMethod: {
            "WEB": mapper.get_join_requests,
            "ANDROID": mapper.get_join_requests,
            "DESKTOP": mapper.get_join_requests,
        },
        ConfirmJoinRequestsMethod: {
            "WEB": mapper.confirm_join_requests,
            "ANDROID": mapper.confirm_join_requests,
            "DESKTOP": mapper.confirm_join_requests,
        },
        DeclineJoinRequestsMethod: {
            "WEB": mapper.decline_join_requests,
            "ANDROID": mapper.decline_join_requests,
            "DESKTOP": mapper.decline_join_requests,
        },
        DeleteChatMethod: {
            "WEB": mapper.delete_chat,
            "ANDROID": mapper.delete_chat,
            "DESKTOP": mapper.delete_chat,
        },
        AddAdminMethod: {
            "WEB": mapper.add_admin,
            "ANDROID": mapper.add_admin,
            "DESKTOP": mapper.add_admin,
        },
        SetChannelCommentsMethod: {
            "WEB": mapper.set_channel_comments,
            "ANDROID": mapper.set_channel_comments,
            "DESKTOP": mapper.set_channel_comments,
        },
        BlockCommentAuthorMethod: {
            "WEB": mapper.block_comment_author,
            "ANDROID": mapper.block_comment_author,
            "DESKTOP": mapper.block_comment_author,
        },
        Set2FaMethod: {
            "WEB": mapper.set_2fa,
            "ANDROID": mapper.set_2fa,
            "DESKTOP": mapper.set_2fa,
        },
        Remove2FaMethod: {
            "WEB": mapper.remove_2fa,
            "ANDROID": mapper.remove_2fa,
            "DESKTOP": mapper.remove_2fa,
        },
        ChangePasswordMethod: {
            "WEB": mapper.change_password,
            "ANDROID": mapper.change_password,
            "DESKTOP": mapper.change_password,
        },
        Check2FaMethod: {
            "WEB": mapper.check_2fa,
            "ANDROID": mapper.check_2fa,
            "DESKTOP": mapper.check_2fa,
        },
        ApproveQrLoginMethod: {
            # "WEB": mapper.approve_qr_login,
            "ANDROID": mapper.approve_qr_login,
            # "DESKTOP": mapper.approve_qr_login,
        },
        ChangeProfileMethod: {
            "WEB": mapper.change_profile,
            "ANDROID": mapper.change_profile,
            "DESKTOP": mapper.change_profile,
        },
        CreateFolderMethod: {
            "WEB": mapper.create_folder,
            "ANDROID": mapper.create_folder,
            "DESKTOP": mapper.create_folder,
        },
        GetFoldersMethod: {
            "WEB": mapper.get_folders,
            "ANDROID": mapper.get_folders,
            "DESKTOP": mapper.get_folders,
        },
        UpdateFolderMethod: {
            "WEB": mapper.update_folder,
            "ANDROID": mapper.update_folder,
            "DESKTOP": mapper.update_folder,
        },
        DeleteFoldersMethod: {
            "WEB": mapper.delete_folders,
            "ANDROID": mapper.delete_folders,
            "DESKTOP": mapper.delete_folders,
        },
        CloseAllSessionsMethod: {
            "WEB": mapper.close_all_sessions,
            "ANDROID": mapper.close_all_sessions,
            "DESKTOP": mapper.close_all_sessions,
        },
        LogoutMethod: {
            "WEB": mapper.logout,
            "ANDROID": mapper.logout,
            "DESKTOP": mapper.logout,
        },
        SetPresenceMethod: {
            "WEB": mapper.set_presence,
            "ANDROID": mapper.set_presence,
            "DESKTOP": mapper.set_presence,
        },
        ChangeProfileSettingsMethod: {
            "WEB": mapper.change_profile_settings,
            "ANDROID": mapper.change_profile_settings,
            "DESKTOP": mapper.change_profile_settings,
        },
        GetUsersMethod: {
            "WEB": mapper.get_users,
            "ANDROID": mapper.get_users,
            "DESKTOP": mapper.get_users,
        },
        SearchByPhoneMethod: {
            "WEB": mapper.search_by_phone,
            "ANDROID": mapper.search_by_phone,
            "DESKTOP": mapper.search_by_phone,
        },
        GetSessionsMethod: {
            "WEB": mapper.get_sessions,
            "ANDROID": mapper.get_sessions,
            "DESKTOP": mapper.get_sessions,
        },
        GetChatIdMethod: {
            "WEB": mapper.get_chat_id,
            "ANDROID": mapper.get_chat_id,
            "DESKTOP": mapper.get_chat_id,
        },
        AddContactMethod: {
            "WEB": mapper.add_contact,
            "ANDROID": mapper.add_contact,
            "DESKTOP": mapper.add_contact,
        },
        RemoveContactMethod: {
            "WEB": mapper.remove_contact,
            "ANDROID": mapper.remove_contact,
            "DESKTOP": mapper.remove_contact,
        },
        ImportContactsMethod: {
            "WEB": mapper.import_contacts,
            "ANDROID": mapper.import_contacts,
            "DESKTOP": mapper.import_contacts,
        },
    }

    return high_methods_registry
