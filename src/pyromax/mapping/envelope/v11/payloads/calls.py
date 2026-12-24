from __future__ import annotations

import base64
import json
from typing import Any, Literal

import lz4.block  # type: ignore[import-untyped]
from pydantic import ConfigDict, Field, model_validator

from .shared import CamelCaseModel, to_camel_case

CALLS_MAPPING_CONFIG = ConfigDict(
    alias_generator=to_camel_case,
    validate_by_name=True,
    extra="allow",
)


class CallsMappingModel(CamelCaseModel):
    """Mapping model which retains undocumented signaling extensions."""

    model_config = CALLS_MAPPING_CONFIG


class IncomingCallVcpMappingModel(CallsMappingModel):
    signaling_token: str = Field(validation_alias="tkn")
    signaling_endpoint: str = Field(validation_alias="wse")
    stun_endpoint: str | None = Field(default=None, validation_alias="stne")
    turn_endpoints: str | None = Field(default=None, validation_alias="trne")
    turn_username: str | None = Field(default=None, validation_alias="trnu")
    turn_password: str | None = Field(default=None, validation_alias="trnp")
    tenant_user_id: str | None = Field(default=None, validation_alias="u")
    source_client: str | None = Field(default=None, validation_alias="srcp")
    is_video: bool | None = Field(default=None, validation_alias="iv")
    expires_at: int | None = Field(default=None, validation_alias="et")


def decode_incoming_call_vcp(value: str) -> IncomingCallVcpMappingModel:
    """Decode the size-prefixed base64/LZ4 incoming-call configuration."""
    size_text, separator, encoded = value.partition(":")
    if not separator:
        raise ValueError("Invalid VCP format: size prefix is missing")
    try:
        uncompressed_size = int(size_text)
    except ValueError as error:
        raise ValueError("Invalid VCP uncompressed size") from error
    if not 0 < uncompressed_size <= 1024 * 1024:
        raise ValueError("VCP uncompressed size is outside the safe range")

    try:
        compressed = base64.b64decode(encoded, validate=True)
        raw = lz4.block.decompress(
            compressed,
            uncompressed_size=uncompressed_size,
        )
        decoded = json.loads(raw)
    except Exception as error:
        raise ValueError("Failed to decode incoming-call VCP") from error
    if not isinstance(decoded, dict):
        raise TypeError("Decoded VCP must contain a JSON object")
    return IncomingCallVcpMappingModel.model_validate(decoded)


class IncomingCallUpdateMappingModel(CallsMappingModel):
    vcp: str
    caller_id: int
    conversation_id: str
    chat_id: int = 0
    call_type: str | None = Field(default=None, validation_alias="type")
    is_contact: bool | None = None
    decoded_vcp: IncomingCallVcpMappingModel | None = Field(
        default=None,
        exclude=True,
    )
    decode_error: str | None = Field(default=None, exclude=True)

    @model_validator(mode="before")
    @classmethod
    def decode_vcp(cls, value: Any) -> Any:
        if not isinstance(value, dict) or "decoded_vcp" in value:
            return value
        data = dict(value)
        try:
            data["decoded_vcp"] = decode_incoming_call_vcp(str(data["vcp"]))
        except Exception as error:  # noqa: BLE001 - retained on the public event
            data["decode_error"] = str(error)
        return data


class CallExternalIdMappingModel(CallsMappingModel):
    id: str | int
    type: str | None = None


class CallParticipantMappingModel(CallsMappingModel):
    id: int
    external_id: CallExternalIdMappingModel | None = None
    participant_type: str | None = None
    state: str | None = None
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    media_settings: CallMediaSettingsMappingModel | None = None


class CallRoomMappingModel(CallsMappingModel):
    id: int | str | None = None
    participants: list[CallParticipantMappingModel] = Field(default_factory=list)


class CallMediaSettingsMappingModel(CallsMappingModel):
    is_audio_enabled: bool | None = None
    is_video_enabled: bool | None = None
    is_screen_sharing_enabled: bool | None = None
    is_fast_screen_sharing_enabled: bool | None = None
    is_audio_sharing_enabled: bool | None = None
    is_animoji_enabled: bool | None = None


class CallPeerMappingModel(CallsMappingModel):
    id: int
    type: str | None = None


class CallIceServerMappingModel(CallsMappingModel):
    urls: list[str] = Field(default_factory=list)


class CallTurnServerMappingModel(CallIceServerMappingModel):
    username: str
    credential: str


class CallConversationParamsMappingModel(CallsMappingModel):
    turn: CallTurnServerMappingModel | None = None
    stun: CallIceServerMappingModel | None = None
    server_time: int | None = None
    activity_timeout: int | None = None


class CallMediaModifiersMappingModel(CallsMappingModel):
    denoise: bool | None = None
    denoise_ann: bool | None = None


class CallConversationStateMappingModel(CallsMappingModel):
    id: str | None = None
    state: str | None = None
    topology: str | None = None
    participants: list[CallParticipantMappingModel] = Field(default_factory=list)
    participants_limit: int | None = None
    features: list[str] = Field(default_factory=list)
    features_per_role: dict[str, Any] = Field(default_factory=dict)
    options: list[str] = Field(default_factory=list)
    client_type: str | None = None
    hand_count: int | None = None


class CallVideoSettingsMappingModel(CallsMappingModel):
    max_dimension: int | None = None
    max_bitrate_k: int | None = None
    max_framerate: int | None = None
    degradation_preference: str | None = None


class CallNetworkThresholdMappingModel(CallsMappingModel):
    rtt: float | None = None
    loss: float | None = None


class CallNetworkSettingsMappingModel(CallsMappingModel):
    bad_net: CallNetworkThresholdMappingModel | None = None
    good_net: CallNetworkThresholdMappingModel | None = None


class CallMarkerMappingModel(CallsMappingModel):
    rank: int | None = None
    ts: int | None = None


class CallSignalingMessageMappingModel(CallsMappingModel):
    type: Literal["response", "notification"]
    stamp: int | None = None


class CallSignalingResponseMappingModel(CallSignalingMessageMappingModel):
    type: Literal["response"] = "response"
    response: str
    sequence: int


class GetCallRoomsResponseMappingModel(CallSignalingResponseMappingModel):
    response: Literal["get-rooms"] = "get-rooms"
    rooms: list[CallRoomMappingModel] = Field(default_factory=list)


class AcceptCallResponseMappingModel(CallSignalingResponseMappingModel):
    response: Literal["accept-call"] = "accept-call"
    participant_ids: list[int] = Field(default_factory=list)
    participant_types: list[str] = Field(default_factory=list)
    participant_device_idxs: list[int] = Field(default_factory=list)


class ChangeMediaSettingsResponseMappingModel(CallSignalingResponseMappingModel):
    response: Literal["change-media-settings"] = "change-media-settings"


class TransmitDataResponseMappingModel(CallSignalingResponseMappingModel):
    response: Literal["transmit-data"] = "transmit-data"


class CustomDataResponseMappingModel(CallSignalingResponseMappingModel):
    response: Literal["custom-data"] = "custom-data"


class UpdateDisplayLayoutResponseMappingModel(CallSignalingResponseMappingModel):
    response: Literal["update-display-layout"] = "update-display-layout"


class CallSignalingNotificationMappingModel(CallSignalingMessageMappingModel):
    type: Literal["notification"] = "notification"
    notification: str


class CallConnectionUpdateMappingModel(CallSignalingNotificationMappingModel):
    notification: Literal["connection"] = "connection"
    peer_id: CallPeerMappingModel | None = None
    endpoint: str | None = None
    conversation_params: CallConversationParamsMappingModel | None = None
    conversation: CallConversationStateMappingModel | None = None
    is_concurrent: bool | None = None
    media_modifiers: CallMediaModifiersMappingModel | None = None


class CallSettingsUpdateMappingModel(CallSignalingNotificationMappingModel):
    notification: Literal["settings-update"] = "settings-update"
    camera: CallVideoSettingsMappingModel | None = None
    screen_sharing: CallVideoSettingsMappingModel | None = None
    settings: CallNetworkSettingsMappingModel | None = None


class CallTransmittedDataUpdateMappingModel(CallSignalingNotificationMappingModel):
    notification: Literal["transmitted-data"] = "transmitted-data"
    data: Any = None
    peer_id: CallPeerMappingModel | None = None
    participant_id: int | None = None
    participant_type: str | None = None


class CallMediaSettingsChangedUpdateMappingModel(
    CallSignalingNotificationMappingModel
):
    notification: Literal["media-settings-changed"] = "media-settings-changed"
    participant_id: int
    participant_type: str | None = None
    peer_id: CallPeerMappingModel | None = None
    media_settings: CallMediaSettingsMappingModel = Field(
        default_factory=CallMediaSettingsMappingModel
    )


class CallFeatureSetChangedUpdateMappingModel(
    CallSignalingNotificationMappingModel
):
    notification: Literal["feature-set-changed"] = "feature-set-changed"
    features: list[str] = Field(default_factory=list)


class CallFeaturesPerRoleChangedUpdateMappingModel(
    CallSignalingNotificationMappingModel
):
    notification: Literal["features-per-role-changed"] = "features-per-role-changed"
    features_per_role: dict[str, Any] = Field(default_factory=dict)


class CallPeerRegisteredUpdateMappingModel(CallSignalingNotificationMappingModel):
    notification: Literal["registered-peer"] = "registered-peer"
    participant_id: int | None = None
    participant_type: str | None = None
    client_type: str | None = None
    peer_id: CallPeerMappingModel | None = None


class CallHungUpUpdateMappingModel(CallSignalingNotificationMappingModel):
    notification: Literal["hungup"] = "hungup"
    participant_id: int | None = None
    participant_type: str | None = None
    peer_id: CallPeerMappingModel | None = None
    markers: dict[str, CallMarkerMappingModel] = Field(default_factory=dict)
    device_count: int | None = None
    reason: str | None = None
    trace_id: str | None = None


class CallConversationClosedUpdateMappingModel(
    CallSignalingNotificationMappingModel
):
    notification: Literal["closed-conversation"] = "closed-conversation"
    reason: str | None = None


CallSignalingKnownUpdateMappingModel = (
    CallConnectionUpdateMappingModel
    | CallSettingsUpdateMappingModel
    | CallTransmittedDataUpdateMappingModel
    | CallMediaSettingsChangedUpdateMappingModel
    | CallFeatureSetChangedUpdateMappingModel
    | CallFeaturesPerRoleChangedUpdateMappingModel
    | CallPeerRegisteredUpdateMappingModel
    | CallHungUpUpdateMappingModel
    | CallConversationClosedUpdateMappingModel
)
