from __future__ import annotations

from typing import Any

from .....exceptions import CallSignalingServerError
from .....protocol.CallsSignaling import CallsSignalingResponse
from ..payloads.calls import (
    AcceptCallResponseMappingModel,
    CallConnectionUpdateMappingModel,
    CallConversationClosedUpdateMappingModel,
    CallFeatureSetChangedUpdateMappingModel,
    CallFeaturesPerRoleChangedUpdateMappingModel,
    CallHungUpUpdateMappingModel,
    CallMediaSettingsChangedUpdateMappingModel,
    CallPeerRegisteredUpdateMappingModel,
    CallSettingsUpdateMappingModel,
    CallSignalingMessageMappingModel,
    CallSignalingNotificationMappingModel,
    CallSignalingResponseMappingModel,
    CallTransmittedDataUpdateMappingModel,
    ChangeMediaSettingsResponseMappingModel,
    CustomDataResponseMappingModel,
    GetCallRoomsResponseMappingModel,
    TransmitDataResponseMappingModel,
    UpdateDisplayLayoutResponseMappingModel,
)

RESPONSE_MODELS: dict[str, type[CallSignalingMessageMappingModel]] = {
    "accept-call": AcceptCallResponseMappingModel,
    "get-rooms": GetCallRoomsResponseMappingModel,
    "change-media-settings": ChangeMediaSettingsResponseMappingModel,
    "transmit-data": TransmitDataResponseMappingModel,
    "custom-data": CustomDataResponseMappingModel,
    "update-display-layout": UpdateDisplayLayoutResponseMappingModel,
}

NOTIFICATION_MODELS: dict[str, type[CallSignalingMessageMappingModel]] = {
    "connection": CallConnectionUpdateMappingModel,
    "settings-update": CallSettingsUpdateMappingModel,
    "transmitted-data": CallTransmittedDataUpdateMappingModel,
    "media-settings-changed": CallMediaSettingsChangedUpdateMappingModel,
    "feature-set-changed": CallFeatureSetChangedUpdateMappingModel,
    "features-per-role-changed": CallFeaturesPerRoleChangedUpdateMappingModel,
    "registered-peer": CallPeerRegisteredUpdateMappingModel,
    "hungup": CallHungUpUpdateMappingModel,
    "closed-conversation": CallConversationClosedUpdateMappingModel,
}


def translate_calls_signaling_response(
    response: CallsSignalingResponse,
) -> CallSignalingMessageMappingModel:
    """Parse a wire frame into its concrete V11 mapping model."""
    frame = response.model_dump(by_alias=True, exclude_none=True)
    if response.type == "response":
        model = RESPONSE_MODELS.get(
            response.response or "",
            CallSignalingResponseMappingModel,
        )
    else:
        model = NOTIFICATION_MODELS.get(
            response.notification or "",
            CallSignalingNotificationMappingModel,
        )
    return model.model_validate(frame)


def translate_calls_signaling_error(
    response: CallsSignalingResponse,
) -> CallSignalingServerError:
    """Translate a ``type=error`` frame into a call-core exception."""
    frame: dict[str, Any] = response.model_dump(by_alias=True, exclude_none=True)
    message = str(frame.get("message") or "Signaling server error")
    code = frame.get("code")
    reason = frame.get("reason")
    return CallSignalingServerError(
        message,
        code=code if isinstance(code, int) else None,
        reason=str(reason) if reason is not None else None,
        data=frame,
    )
# ruff: noqa: N999
