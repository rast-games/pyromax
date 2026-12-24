from .AddAdmin import AddAdminMethod
from .AddCommentReaction import AddCommentReactionMethod
from .AddContact import AddContactMethod
from .AddReaction import AddReactionMethod
from .ApproveQrLogin import ApproveQrLoginMethod
from .Base import BaseMaxApiMethod
from .BlockCommentAuthor import BlockCommentAuthorMethod
from .Calls import (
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
from .ChangeGroupProfile import ChangeGroupProfileMethod
from .ChangeGroupSettings import ChangeGroupSettingsMethod
from .ChangePassword import ChangePasswordMethod
from .ChangeProfile import ChangeProfileMethod
from .ChangeProfileSettings import ChangeProfileSettingsMethod
from .Check2Fa import Check2FaMethod
from .CloseAllSessions import CloseAllSessionsMethod
from .ConfirmJoinRequests import ConfirmJoinRequestsMethod
from .CreateFolder import CreateFolderMethod
from .CreateGroup import CreateGroupMethod
from .CreatePoll import CreatePollMethod
from .DeclineJoinRequests import DeclineJoinRequestsMethod
from .DeleteChat import DeleteChatMethod
from .DeleteComment import DeleteCommentMethod
from .DeleteFolders import DeleteFoldersMethod
from .DeleteMessages import DeleteMessagesMethod
from .DeleteUserComments import DeleteUserCommentsMethod
from .DownloadFile import DownloadFileMethod
from .EditComment import EditCommentMethod
from .EditMessage import EditMessageMethod
from .FetchChats import FetchChatsMethod
from .FetchComments import FetchCommentsMethod
from .ForwardMessage import ForwardMessageMethod
from .GetChatHistory import GetChatHistoryMethod
from .GetChatId import GetChatIdMethod
from .GetChats import GetChatsMethod
from .GetComment import GetCommentMethod
from .GetComments import GetCommentsMethod
from .GetCommentsInfo import GetCommentsInfoMethod
from .GetFolders import GetFoldersMethod
from .GetJoinRequests import GetJoinRequestsMethod
from .GetMembersByIds import GetMembersByIdsMethod
from .GetMessages import GetMessagesMethod
from .GetReactions import GetReactionsMethod
from .GetSessions import GetSessionsMethod
from .GetUsers import GetUsersMethod
from .ImportContacts import ImportContactsMethod
from .InviteUsersToGroup import InviteUsersToGroupMethod
from .JoinGroup import JoinChannelMethod, JoinGroupMethod
from .LeaveGroup import LeaveChannelMethod, LeaveGroupMethod
from .Logout import LogoutMethod
from .PinMessage import PinMessageMethod
from .ReadMessage import ReadMessageMethod
from .Remove2Fa import Remove2FaMethod
from .RemoveCommentReaction import RemoveCommentReactionMethod
from .RemoveContact import RemoveContactMethod
from .RemoveReaction import RemoveReactionMethod
from .RemoveUsersFromGroup import RemoveUsersFromGroupMethod
from .ResolveGroupByLink import ResolveGroupByLinkMethod
from .RevokeInviteLink import RevokeInviteLinkMethod
from .SearchByPhone import SearchByPhoneMethod
from .SendComment import SendCommentMethod
from .SendMessage import SendMessageMethod
from .Set2Fa import Set2FaMethod
from .SetChannelComments import SetChannelCommentsMethod
from .SetPresence import SetPresenceMethod
from .SubscribeComments import SubscribeCommentsMethod
from .UpdateFolder import UpdateFolderMethod
from .UploadFile import UploadFileMethod
from .VotePoll import VotePollMethod

__all__ = [
    "AcceptCallMethod",
    "AddAdminMethod",
    "AddCommentReactionMethod",
    "AddContactMethod",
    "AddReactionMethod",
    "ApproveQrLoginMethod",
    "AuthenticateCallsMethod",
    "BaseMaxApiMethod",
    "BlockCommentAuthorMethod",
    "ChangeCallMediaSettingsMethod",
    "ChangeGroupProfileMethod",
    "ChangeGroupSettingsMethod",
    "ChangePasswordMethod",
    "ChangeProfileMethod",
    "ChangeProfileSettingsMethod",
    "Check2FaMethod",
    "CloseAllSessionsMethod",
    "ConfirmJoinRequestsMethod",
    "CreateCallConversationMethod",
    "CreateCallMethod",
    "CreateFolderMethod",
    "CreateGroupMethod",
    "CreatePollMethod",
    "DeclineJoinRequestsMethod",
    "DeleteChatMethod",
    "DeleteCommentMethod",
    "DeleteFoldersMethod",
    "DeleteMessagesMethod",
    "DeleteUserCommentsMethod",
    "DownloadFileMethod",
    "EditCommentMethod",
    "EditMessageMethod",
    "FetchChatsMethod",
    "FetchCommentsMethod",
    "ForwardMessageMethod",
    "GetCallRoomsMethod",
    "GetCallsTokenMethod",
    "GetChatHistoryMethod",
    "GetChatIdMethod",
    "GetChatsMethod",
    "GetCommentMethod",
    "GetCommentsInfoMethod",
    "GetCommentsMethod",
    "GetFoldersMethod",
    "GetJoinRequestsMethod",
    "GetMembersByIdsMethod",
    "GetMessagesMethod",
    "GetReactionsMethod",
    "GetSessionsMethod",
    "GetUsersMethod",
    "ImportContactsMethod",
    "InviteUsersToGroupMethod",
    "JoinChannelMethod",
    "JoinGroupMethod",
    "LeaveChannelMethod",
    "LeaveGroupMethod",
    "LinkCallToChatMethod",
    "LogoutMethod",
    "NextCallSignalingUpdateMethod",
    "PinMessageMethod",
    "ReadMessageMethod",
    "Remove2FaMethod",
    "RemoveCommentReactionMethod",
    "RemoveContactMethod",
    "RemoveReactionMethod",
    "RemoveUsersFromGroupMethod",
    "ResolveGroupByLinkMethod",
    "RevokeInviteLinkMethod",
    "SearchByPhoneMethod",
    "SendCallCustomDataMethod",
    "SendCommentMethod",
    "SendMessageMethod",
    "Set2FaMethod",
    "SetChannelCommentsMethod",
    "SetPresenceMethod",
    "StartCallMethod",
    "SubscribeCommentsMethod",
    "TransmitCallDataMethod",
    "UpdateCallDisplayLayoutMethod",
    "UpdateFolderMethod",
    "UploadFileMethod",
    "VotePollMethod",
]
