from __future__ import annotations

from typing import Any

from ..models import (
    BaseCallSignalingUpdate,
    Call,
    CallConnectionUpdate,
    CallConversationClosedUpdate,
    CallFeatureSetChangedUpdate,
    CallFeaturesPerRoleChangedUpdate,
    CallHungUpUpdate,
    CallMediaSettingsChangedUpdate,
    CallPeerRegisteredUpdate,
    CallSettingsUpdate,
    CallSignalingUpdate,
    CallTransmittedDataUpdate,
    DataDict,
    UnknownCallSignalingUpdate,
)
from .event import (
    ResolvedUpdate,
    StandardMaxEventObserver,
    Update,
    UpdateMaxEventObserver,
)
from .Router import Router


class CallsRouter(Router):
    """Route translated signaling updates belonging to one or more calls."""

    def __init__(self, *, name: str | None = None) -> None:
        super().__init__(name=name)

        self.connection = StandardMaxEventObserver(
            self,
            "CALL_CONNECTION",
            type_of_update=CallConnectionUpdate,
        )
        self.settings_update = StandardMaxEventObserver(
            self,
            "CALL_SETTINGS_UPDATE",
            type_of_update=CallSettingsUpdate,
        )
        self.transmitted_data = StandardMaxEventObserver(
            self,
            "CALL_TRANSMITTED_DATA",
            type_of_update=CallTransmittedDataUpdate,
        )
        self.media_settings_changed = StandardMaxEventObserver(
            self,
            "CALL_MEDIA_SETTINGS_CHANGED",
            type_of_update=CallMediaSettingsChangedUpdate,
        )
        self.feature_set_changed = StandardMaxEventObserver(
            self,
            "CALL_FEATURE_SET_CHANGED",
            type_of_update=CallFeatureSetChangedUpdate,
        )
        self.features_per_role_changed = StandardMaxEventObserver(
            self,
            "CALL_FEATURES_PER_ROLE_CHANGED",
            type_of_update=CallFeaturesPerRoleChangedUpdate,
        )
        self.peer_registered = StandardMaxEventObserver(
            self,
            "CALL_PEER_REGISTERED",
            type_of_update=CallPeerRegisteredUpdate,
        )
        self.hungup = StandardMaxEventObserver(
            self,
            "CALL_HUNGUP",
            type_of_update=CallHungUpUpdate,
        )
        self.closed_conversation = StandardMaxEventObserver(
            self,
            "CALL_CLOSED_CONVERSATION",
            type_of_update=CallConversationClosedUpdate,
        )
        self.unknown_update = StandardMaxEventObserver(
            self,
            "CALL_UNKNOWN_UPDATE",
            type_of_update=UnknownCallSignalingUpdate,
        )
        self.unknown = self.unknown_update
        self.update = UpdateMaxEventObserver(
            self,
            "CALL_UPDATE",
            type_of_update=CallSignalingUpdate,
        )

        # Specific observers run before the catch-all observer. This lets a
        # handler subscribe either to one signaling event or to every event.
        self.events = {
            "CALL_CONNECTION": self.connection,
            "CALL_SETTINGS_UPDATE": self.settings_update,
            "CALL_TRANSMITTED_DATA": self.transmitted_data,
            "CALL_MEDIA_SETTINGS_CHANGED": self.media_settings_changed,
            "CALL_FEATURE_SET_CHANGED": self.feature_set_changed,
            "CALL_FEATURES_PER_ROLE_CHANGED": self.features_per_role_changed,
            "CALL_PEER_REGISTERED": self.peer_registered,
            "CALL_HUNGUP": self.hungup,
            "CALL_CLOSED_CONVERSATION": self.closed_conversation,
            "CALL_UNKNOWN_UPDATE": self.unknown_update,
            "CALL_UPDATE": self.update,
        }

    async def propagate(
        self,
        update: BaseCallSignalingUpdate,
        call: Call,
    ) -> Any:
        """Build handler context and propagate one signaling update."""
        max_api = call.max_api
        update.as_(max_api)
        data: dict[Any, Any] = {
            type(max_api): max_api,
            type(call): call,
            Call: call,
            type(update): update,
            BaseCallSignalingUpdate: update,
            CallsRouter: self,
            Update: update,
            ResolvedUpdate: update,
        }
        data.update(max_api.workflow_data)
        data[DataDict] = data
        return await self.notify(update, data=data)


async def _remember_call_update(
    update: BaseCallSignalingUpdate,
    call: Call,
) -> None:
    call.last_signaling_update = update


async def _close_finished_call(
    update: CallConversationClosedUpdate,
    call: Call,
) -> None:
    call.last_signaling_update = update
    await call.stop()

    if call.max_api.extra_config.recall_when_call_end:
        await call.start()


def create_default_calls_router() -> CallsRouter:
    """Create an isolated calls router with the library's safe defaults."""
    router = CallsRouter(name="default-calls-router")
    router.update.register(_remember_call_update)
    router.closed_conversation.register(_close_finished_call)
    return router


__all__ = ["CallsRouter", "create_default_calls_router"]
# ruff: noqa: N999
