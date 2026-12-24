import base64
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import lz4.block

from pyromax.mapping.envelope.constants import Opcode
from pyromax.mapping.envelope.v11.methods.immutable import LinkCallToChatMethod
from pyromax.mapping.envelope.v11.mixins.calls import CallsMixin
from pyromax.mapping.envelope.v11.payloads.calls import (
    AcceptCallResponseMappingModel,
    CallConnectionUpdateMappingModel,
    CallHungUpUpdateMappingModel,
    CallMediaSettingsChangedUpdateMappingModel,
    CallSettingsUpdateMappingModel,
    CallSignalingNotificationMappingModel,
    GetCallRoomsResponseMappingModel,
    IncomingCallUpdateMappingModel,
    IncomingCallVcpMappingModel,
)
from pyromax.mapping.envelope.v11.payloads.responses import (
    CallAuthAnonymLoginResponse,
    CreateConversationResponse,
    GetCallsTokenResponse,
    LinkCallToChatResponse,
    StunResponse,
)
from pyromax.mapping.envelope.v11.translate.CallsSignalingTranslate import (
    translate_calls_signaling_response,
)
from pyromax.mapping.envelope.v11.translate.ToDTO import (
    translate_models,
    update_translate,
)
from pyromax.mapping.envelope.v11.translate.ToDTO.ModelsTranslate import (
    TRANSLATE_MAPPING_MODELS,
    BaseTranslateMappingModel,
)
from pyromax.models import (
    CallAcceptResult,
    CallChatLinkResult,
    CallConnectionUpdate,
    CallConversation,
    CallHungUpUpdate,
    CallMediaSettingsChangedUpdate,
    CallRooms,
    CallSession,
    CallSettingsUpdate,
    CallToken,
    IncomingCallEvent,
    UnknownCallSignalingUpdate,
)
from pyromax.protocol import Envelope
from pyromax.protocol.CallsSignaling import CallsSignalingResponse


class CallsTranslateTest(unittest.TestCase):
    @staticmethod
    def make_vcp() -> str:
        raw = json.dumps(
            {
                "tkn": "signaling-token",
                "wse": "wss://signaling.test/ws2",
                "stne": "stun:stun.test:19302",
                "trne": "turn:one.test:19302,turn:two.test:19302",
                "trnu": "turn-user",
                "trnp": "turn-password",
                "srcp": "one_me",
                "iv": True,
            },
            separators=(",", ":"),
        ).encode()
        compressed = lz4.block.compress(raw, store_size=False)
        return f"{len(raw)}:{base64.b64encode(compressed).decode()}"

    def test_calls_models_use_default_translate_registry(self) -> None:
        for mapping_model in (
            GetCallRoomsResponseMappingModel,
            AcceptCallResponseMappingModel,
            CallSignalingNotificationMappingModel,
            CallMediaSettingsChangedUpdateMappingModel,
            GetCallsTokenResponse,
            LinkCallToChatResponse,
            CallAuthAnonymLoginResponse,
            CreateConversationResponse,
            StunResponse,
            IncomingCallVcpMappingModel,
            IncomingCallUpdateMappingModel,
        ):
            with self.subTest(mapping_model=mapping_model.__name__):
                translator = TRANSLATE_MAPPING_MODELS[mapping_model]
                self.assertTrue(issubclass(translator, BaseTranslateMappingModel))

    def test_get_rooms_wire_frame_maps_then_translates_to_domain(self) -> None:
        wire = CallsSignalingResponse(
            type="response",
            response="get-rooms",
            sequence=7,
            stamp=10,
            rooms=[
                {
                    "id": "main",
                    "participants": [
                        {
                            "id": 42,
                            "externalId": {"id": "100500"},
                            "participantType": "USER",
                        }
                    ],
                }
            ],
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, GetCallRoomsResponseMappingModel)

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallRooms)
        self.assertEqual(domain.sequence, 7)
        self.assertEqual(domain.rooms[0].id, "main")
        self.assertEqual(domain.rooms[0].participants[0].external_id.id, "100500")

    def test_known_notification_becomes_concrete_domain_update(self) -> None:
        wire = CallsSignalingResponse(
            type="notification",
            notification="media-settings-changed",
            stamp=123,
            participantId=42,
            participantType="USER",
            peerId={"id": 99, "type": "WEB_TRANSPORT"},
            mediaSettings={
                "isAudioEnabled": True,
                "isVideoEnabled": False,
            },
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, CallMediaSettingsChangedUpdateMappingModel)

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallMediaSettingsChangedUpdate)
        self.assertEqual(domain.participant_id, 42)
        self.assertEqual(domain.peer.id, 99)
        self.assertTrue(domain.media_settings.is_audio_enabled)
        self.assertFalse(domain.media_settings.is_video_enabled)

    def test_accept_call_parallel_arrays_become_participant_models(self) -> None:
        wire = CallsSignalingResponse(
            type="response",
            response="accept-call",
            sequence=1,
            stamp=0,
            participantIds=[1125899996294935, 1125899996294936],
            participantTypes=["USER"],
            participantDeviceIdxs=[0, 2],
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, AcceptCallResponseMappingModel)

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallAcceptResult)
        self.assertEqual(domain.participants[0].type, "USER")
        self.assertEqual(domain.participants[0].device_index, 0)
        self.assertIsNone(domain.participants[1].type)
        self.assertEqual(domain.participants[1].device_index, 2)

    def test_connection_notification_preserves_full_conference_state(self) -> None:
        wire = CallsSignalingResponse(
            type="notification",
            notification="connection",
            stamp=1781890375933000000,
            peerId={"id": 44831014303},
            endpoint="wss://calls.test/ws2",
            conversationParams={
                "turn": {
                    "urls": ["turn:turn.test:19302"],
                    "username": "turn-user",
                    "credential": "turn-password",
                },
                "stun": {"urls": ["stun:stun.test:19302"]},
                "serverTime": 1781890375933,
                "activityTimeout": 120000,
            },
            conversation={
                "id": "conversation-id",
                "state": "ACTIVE",
                "topology": "DIRECT",
                "participants": [
                    {
                        "id": 42,
                        "externalId": {"type": "ONE_ME", "id": "100500"},
                        "state": "ACCEPTED",
                        "roles": ["CREATOR"],
                        "permissions": ["MUTE_PARTICIPANTS"],
                        "mediaSettings": {"isAudioEnabled": True},
                    }
                ],
                "participantsLimit": 1500,
                "features": ["RECORD"],
                "featuresPerRole": {"CREATOR": ["RECORD"]},
                "options": ["FEEDBACK"],
                "clientType": "ONE_ME",
                "handCount": 0,
            },
            isConcurrent=False,
            mediaModifiers={"denoise": True, "denoiseAnn": True},
            futureConnectionField="kept",
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, CallConnectionUpdateMappingModel)
        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallConnectionUpdate)
        self.assertEqual(domain.peer.id, 44831014303)
        self.assertIsNone(domain.peer.type)
        self.assertEqual(domain.conversation_params.turn.username, "turn-user")
        self.assertEqual(domain.conversation.participants_limit, 1500)
        participant = domain.conversation.participants[0]
        self.assertEqual(participant.external_id.type, "ONE_ME")
        self.assertEqual(participant.roles, ["CREATOR"])
        self.assertTrue(participant.media_settings.is_audio_enabled)
        self.assertEqual(domain.data, {"futureConnectionField": "kept"})

    def test_unknown_notification_has_forward_compatible_domain_model(self) -> None:
        wire = CallsSignalingResponse(
            type="notification",
            notification="future-update",
            stamp=321,
            futureField="value",
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, CallSignalingNotificationMappingModel)

        domain = translate_models(mapped)
        self.assertIsInstance(domain, UnknownCallSignalingUpdate)
        self.assertEqual(domain.kind, "future-update")
        self.assertEqual(domain.data, {"futureField": "value"})

    def test_incoming_call_push_decodes_vcp_and_binds_api(self) -> None:
        api = object()
        envelope = Envelope(
            seq=5,
            cmd=1,
            opcode=Opcode.INCOMING_CALL_NOTIFICATION,
            payload={
                "vcp": self.make_vcp(),
                "chatId": 42,
                "conversationId": "conversation-id",
                "callerId": 100500,
                "type": "VIDEO",
                "isContact": True,
                "futureField": "kept",
            },
        )
        # The generic envelope knows only cmd semantics.  V11 mapping owns
        # the opcode-specific interpretation of this response-side push.
        self.assertFalse(envelope.is_update())

        event = update_translate(envelope, context={"max_api": api})

        self.assertIsInstance(event, IncomingCallEvent)
        assert isinstance(event, IncomingCallEvent)
        self.assertIs(event.bot, api)
        self.assertEqual(event.caller_id, 100500)
        self.assertEqual(event.chat_id, 42)
        self.assertTrue(event.is_video)
        self.assertEqual(event.data, {"futureField": "kept"})
        self.assertIsNotNone(event.signaling)
        assert event.signaling is not None
        self.assertEqual(event.signaling.token, "signaling-token")
        self.assertEqual(event.signaling.endpoint, "wss://signaling.test/ws2")
        self.assertEqual(
            event.signaling.turn_server.urls,
            ["turn:one.test:19302", "turn:two.test:19302"],
        )

    def test_malformed_vcp_still_produces_actionable_event(self) -> None:
        envelope = Envelope(
            seq=5,
            cmd=0,
            opcode=Opcode.INCOMING_CALL_NOTIFICATION,
            payload={
                "vcp": "not-vcp",
                "conversationId": "conversation-id",
                "callerId": 100500,
            },
        )

        event = update_translate(envelope, context={})

        self.assertIsInstance(event, IncomingCallEvent)
        assert isinstance(event, IncomingCallEvent)
        self.assertIsNone(event.signaling)
        self.assertIn("size prefix", event.decode_error or "")

    def test_settings_notification_has_typed_media_and_network_limits(self) -> None:
        wire = CallsSignalingResponse(
            type="notification",
            notification="settings-update",
            stamp=456,
            camera={
                "maxDimension": 1280,
                "maxBitrateK": 2000,
                "degradationPreference": "maintain-framerate",
            },
            screenSharing={
                "maxDimension": 1920,
                "maxBitrateK": 3000,
                "maxFramerate": 30,
                "degradationPreference": "maintain-resolution",
            },
            settings={
                "badNet": {"rtt": 1000, "loss": 7},
                "goodNet": {"rtt": 600, "loss": 0.5},
                "futureThreshold": 1,
            },
            serverMode="relay",
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, CallSettingsUpdateMappingModel)

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallSettingsUpdate)
        self.assertEqual(domain.camera.max_bitrate_k, 2000)
        self.assertEqual(domain.screen_sharing.max_framerate, 30)
        self.assertEqual(domain.settings.bad_net.loss, 7)
        self.assertEqual(domain.settings.good_net.loss, 0.5)
        self.assertEqual(domain.settings.data, {"futureThreshold": 1})
        self.assertEqual(domain.data, {"serverMode": "relay"})

    def test_hungup_notification_preserves_markers_and_trace(self) -> None:
        wire = CallsSignalingResponse(
            type="notification",
            notification="hungup",
            stamp=1781892804166000000,
            participantType="USER",
            participantId=42,
            peerId={"id": 99, "type": "WEB_TRANSPORT"},
            markers={
                "SIDE": {"rank": 258},
                "GRID": {"rank": 2, "ts": 1781892764924},
            },
            deviceCount=0,
            reason="HUNGUP",
            traceId="trace",
            futureHangupField=True,
        )

        mapped = translate_calls_signaling_response(wire)
        self.assertIsInstance(mapped, CallHungUpUpdateMappingModel)
        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallHungUpUpdate)
        self.assertEqual(domain.peer.type, "WEB_TRANSPORT")
        self.assertEqual(domain.markers["GRID"].ts, 1781892764924)
        self.assertEqual(domain.device_count, 0)
        self.assertEqual(domain.trace_id, "trace")
        self.assertEqual(domain.data, {"futureHangupField": True})

    def test_envelope_calls_token_translates_to_domain(self) -> None:
        mapped = GetCallsTokenResponse(
            token="token",
            tokenLifetimeTs=100,
            tokenRefreshTs=80,
        )

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallToken)
        self.assertEqual(domain.token_lifetime_ts, 100)

    def test_http_login_translates_to_domain(self) -> None:
        mapped = CallAuthAnonymLoginResponse(
            uid="uid",
            sessionKey="session",
            sessionSecretKey="secret",
            apiServer="https://calls.test",
            externalUserId="external",
        )

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallSession)
        self.assertEqual(domain.session_key, "session")

    def test_http_conversation_translates_nested_ice_servers(self) -> None:
        mapped = CreateConversationResponse(
            token="token",
            endpoint="wss://signaling.test",
            wtEndpoint="wss://transport.test",
            turnServer={
                "urls": ["turn:turn.test"],
                "username": "user",
                "credential": "password",
            },
            stunServer={"urls": ["stun:stun.test"]},
            clientType="ONE_ME",
            deviceIdx=1,
            isConcurrent=False,
            p2pForbidden=False,
        )

        domain = translate_models(mapped)
        self.assertIsInstance(domain, CallConversation)
        self.assertEqual(domain.websocket_endpoint, "wss://transport.test")
        self.assertEqual(domain.turn_server.username, "user")
        self.assertEqual(domain.stun_server.urls, ["stun:stun.test"])

    def test_http_conversation_accepts_optional_transport_metadata(self) -> None:
        mapped = CreateConversationResponse(
            endpoint="wss://signaling.test",
            turnServer={
                "urls": ["turn:turn.test"],
                "username": "user",
                "credential": "password",
            },
            stunServer={"urls": ["stun:stun.test"]},
        )

        domain = translate_models(mapped)
        self.assertIsNone(domain.token)
        self.assertIsNone(domain.websocket_endpoint)
        self.assertFalse(domain.is_concurrent)


class CallsMapperMethodsTest(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def _bind(value: object) -> object:
        return value

    async def test_envelope_methods_return_domain_models(self) -> None:
        mapper = SimpleNamespace(
            send=AsyncMock(
                return_value=SimpleNamespace(
                    payload={
                        "token": "token",
                        "tokenLifetimeTs": 100,
                        "tokenRefreshTs": 80,
                    }
                )
            ),
            bind_api_instance=self._bind,
        )

        token = await CallsMixin.get_calls_token(mapper)  # type: ignore[arg-type]
        self.assertIsInstance(token, CallToken)

        mapper.send.reset_mock()
        raw_payload = {"callId": "call", "serverExtension": {"value": 1}}
        mapper.send.return_value = SimpleNamespace(payload=raw_payload)
        result = await CallsMixin.link_call_to_chat(  # type: ignore[arg-type]
            mapper,
            chat_id=1,
            conversation_id="conversation",
            is_video=True,
        )
        self.assertIsInstance(result, CallChatLinkResult)
        self.assertEqual(result.data, raw_payload)
        sent_method = mapper.send.await_args.kwargs["method"]
        self.assertIsInstance(sent_method, LinkCallToChatMethod)

    async def test_http_methods_return_domain_models(self) -> None:
        mapper = SimpleNamespace(
            _http_calls_api=AsyncMock(
                side_effect=[
                    {
                        "uid": "uid",
                        "session_key": "session",
                        "session_secret_key": "secret",
                        "api_server": "https://calls.test",
                        "external_user_id": "external",
                    },
                    {
                        "token": "token",
                        "endpoint": "wss://signaling.test",
                        "wt_endpoint": "wss://transport.test",
                        "turn_server": {
                            "urls": ["turn:turn.test"],
                            "username": "user",
                            "credential": "password",
                        },
                        "stun_server": {"urls": ["stun:stun.test"]},
                        "client_type": "ONE_ME",
                        "device_idx": 1,
                        "is_concurrent": False,
                        "p2p_forbidden": False,
                    },
                ]
            ),
            bind_api_instance=self._bind,
        )

        session = await CallsMixin.call_auth_anonym_login(  # type: ignore[arg-type]
            mapper,
            auth_calls_token="calls-token",
            device_id="device",
        )
        conversation = await CallsMixin.create_conversation(  # type: ignore[arg-type]
            mapper,
            session_key=session.session_key,
            conversation_id="conversation",
            external_ids=[123],
        )

        self.assertIsInstance(session, CallSession)
        self.assertIsInstance(conversation, CallConversation)


if __name__ == "__main__":
    unittest.main()
