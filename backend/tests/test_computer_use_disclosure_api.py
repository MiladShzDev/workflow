import tempfile
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.computer_use.data_envelope import (
    MAX_COMPUTER_USE_TEXT_FILE_BYTES,
    ComputerUseDataDirection,
    ComputerUseDataSensitivity,
)
from agent.computer_use.disclosure_store import ComputerUseDisclosureStore
from agent.computer_use.payload_store import ComputerUsePayloadStore
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.providers.models import ProviderDefinition, ProviderType
from api import computer_use_disclosures as disclosure_api
from api import local_client_auth


class ComputerUseDisclosureApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.disclosure_store = ComputerUseDisclosureStore(self.temp.name + "/disclosures")
        self.payload_store = ComputerUsePayloadStore(self.temp.name + "/payloads")
        self.session_store = ComputerUseSessionStore(self.temp.name + "/sessions")
        self.auth_token = "a" * 64
        self.auth_patch = patch.object(local_client_auth, "_LOCAL_CLIENT_TOKEN", self.auth_token)
        self.auth_patch.start()
        self.addCleanup(self.auth_patch.stop)
        self.app = FastAPI()
        self.app.include_router(disclosure_api.router)
        self.client = TestClient(self.app, headers={"Authorization": "Bearer " + self.auth_token})
        self.conversation_id = "c" * 32
        self.request_id = "request-disclosure-1"
        self.provider_id = "provider-local"
        self.model_id = "model-local"
        self.payload = self.payload_store.stage(
            data=b"approved text",
            direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type="text/plain",
            source="text:file:selection",
            destination=self.payload_store.provider_destination(self.provider_id, self.model_id),
            request_id=self.request_id,
            sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
        )
        self.body = {
            "schema_version": 1, "computer_use_enabled": True,
            "conversation_id": self.conversation_id, "request_id": self.request_id,
            "provider_id": self.provider_id, "model_id": self.model_id,
            "payload_ref": self.payload.payload_ref, "idempotency_key": "capture-1",
        }

    def tearDown(self):
        self.payload_store.close()
        self.temp.cleanup()

    def _patch_dependencies(self, state=None):
        if state is None:
            state = {
                "computer_use_enabled": True, "status": "running",
                "provider": self.provider_id, "computer_use_model_id": self.model_id,
            }
        return (
            patch.object(disclosure_api.container, "computer_use_payload_store", self.payload_store),
            patch.object(disclosure_api.container, "computer_use_disclosure_store", self.disclosure_store),
            patch.object(disclosure_api.container.request_manager, "get", return_value=state),
            patch.object(disclosure_api.container.request_manager, "TERMINAL_STATUSES", {"completed", "failed", "cancelled"}),
            patch.object(disclosure_api.conversation_api.store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(disclosure_api.conversation_api.store, "find_request_conversation", return_value=self.conversation_id),
        )

    def test_create_computer_use_session_persists_identity_and_is_idempotent(self):
        state = {
            "request_id": self.request_id, "status": "created",
            "computer_use_enabled": True, "provider": self.provider_id,
            "computer_use_model_id": self.model_id, "prompt": "inspect this window",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        provider = ProviderDefinition(
            id=self.provider_id,
            display_name="Local test provider",
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:11434",
            capabilities=("text",),
            enabled=True,
            configuration={"protocol": "ollama"},
        )
        patches = (
            patch.object(disclosure_api.conversation_api.store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(disclosure_api.conversation_api.store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(disclosure_api.container.request_manager, "get", return_value=state),
            patch.object(disclosure_api.container.provider_registry, "get", return_value=provider),
            patch.object(disclosure_api.container, "computer_use_session_store", self.session_store),
        )
        register_patch = patch.object(
            disclosure_api.container.request_manager,
            "register_local_computer_use_request",
            return_value=True,
        )
        register = register_patch.start()
        self.addCleanup(register_patch.stop)
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        body = {
            "schema_version": 1, "computer_use_enabled": True,
            "conversation_id": self.conversation_id, "request_id": self.request_id,
            "provider_id": self.provider_id, "model_id": self.model_id,
            "prompt": "inspect this window",
        }
        response = self.client.post("/api/v1/computer-use/sessions", json=body)
        self.assertEqual(response.status_code, 201, response.text)
        session = response.json()["session"]
        self.assertEqual(session["status"], "created")
        self.assertEqual(session["revision"], 1)
        self.assertEqual(session["request_id"], self.request_id)
        self.assertEqual(session["conversation_id"], self.conversation_id)
        self.assertEqual(session["provider_id"], self.provider_id)
        self.assertEqual(session["model_id"], self.model_id)
        self.assertEqual(len(session["provider_fingerprint"]), 64)

        repeated = self.client.post("/api/v1/computer-use/sessions", json=body)
        self.assertEqual(repeated.status_code, 201, repeated.text)
        self.assertEqual(repeated.json()["session"]["session_id"], session["session_id"])
        self.assertEqual(len(self.session_store.list_events(session["session_id"])), 1)
        fetched = self.client.get(
            f"/api/v1/computer-use/sessions/{session['session_id']}",
            params={"conversation_id": self.conversation_id},
        )
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["session"]["session_id"], session["session_id"])
        foreign = self.client.get(
            f"/api/v1/computer-use/sessions/{session['session_id']}",
            params={"conversation_id": "d" * 32},
        )
        self.assertEqual(foreign.json()["status"], "not_found")
        register.assert_any_call(
            request_id=self.request_id, provider=self.provider_id,
            prompt="inspect this window", model_id=self.model_id,
        )
        self.assertEqual(register.call_count, 2)

    def test_create_computer_use_session_rejects_unregistered_provider_identity(self):
        state = {
            "request_id": self.request_id, "status": "created",
            "computer_use_enabled": True, "provider": self.provider_id,
            "computer_use_model_id": self.model_id, "prompt": "inspect this window",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        patches = (
            patch.object(disclosure_api.conversation_api.store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(disclosure_api.conversation_api.store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(disclosure_api.container.request_manager, "get", return_value=state),
            patch.object(disclosure_api.container.provider_registry, "get", return_value=None),
        )
        register = patch.object(
            disclosure_api.container.request_manager,
            "register_local_computer_use_request",
            return_value=True,
        )
        register.start()
        self.addCleanup(register.stop)
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        response = self.client.post("/api/v1/computer-use/sessions", json={
            "schema_version": 1, "computer_use_enabled": True,
            "conversation_id": self.conversation_id, "request_id": self.request_id,
            "provider_id": self.provider_id, "model_id": self.model_id,
            "prompt": "inspect this window",
        })
        self.assertEqual(response.json()["status"], "provider_identity_unavailable")

    def test_text_file_ingress_enforces_64_kib_before_staging(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])

        params = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": self.provider_id,
            "model_id": self.model_id,
            "filename": "notes.txt",
        }
        oversized = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=params,
            content=b"a" * (MAX_COMPUTER_USE_TEXT_FILE_BYTES + 1),
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(oversized.json()["status"], "file_size_limit")
        self.assertEqual(len(self.payload_store._records), 1)

        boundary = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=params,
            content=b"a" * MAX_COMPUTER_USE_TEXT_FILE_BYTES,
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(boundary.status_code, 201, boundary.text)
        self.assertEqual(boundary.json()["ingress"]["byte_length"], MAX_COMPUTER_USE_TEXT_FILE_BYTES)

    def test_disclosure_requires_local_desktop_auth(self):
        response = TestClient(self.app).post("/api/v1/computer-use/disclosures", json=self.body)
        self.assertEqual(response.status_code, 401)

    def test_create_and_approve_disclosure_without_returning_payload_bytes(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        created = self.client.post("/api/v1/computer-use/disclosures", json=self.body)
        self.assertEqual(created.status_code, 201)
        record = created.json()["disclosure"]
        self.assertEqual(record["status"], "pending_approval")
        self.assertEqual(record["source"], "text:file:selection")
        self.assertNotIn("payload_bytes", created.json())
        approved = self.client.post(
            f"/api/v1/computer-use/disclosures/{record['disclosure_id']}/decision",
            json={"conversation_id": self.conversation_id, "digest": record["digest"], "decision": "approved"},
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["disclosure"]["status"], "approved")

    def test_payload_from_another_provider_is_rejected_before_record_creation(self):
        wrong_payload = self.payload_store.stage(
            data=b"approved text",
            direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type="text/plain",
            source="text:file:selection",
            destination=self.payload_store.provider_destination("provider-other", self.model_id),
            request_id=self.request_id,
            sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
        )
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        response = self.client.post(
            "/api/v1/computer-use/disclosures",
            json=dict(self.body, payload_ref=wrong_payload.payload_ref, idempotency_key="capture-other"),
        )
        self.assertEqual(response.json()["status"], "payload_destination_mismatch")
        self.assertEqual(self.disclosure_store._load_all(), {})

    def test_legacy_capture_and_window_discovery_routes_are_retired(self):
        responses = [
            self.client.get("/api/v1/computer-use/capture/applications", params={"request_id": self.request_id}),
            self.client.get("/api/v1/computer-use/capture/windows", params={"request_id": self.request_id, "application_id": "com.example.Editor"}),
            self.client.post("/api/v1/computer-use/capture/window", json={
                "schema_version": 1, "computer_use_enabled": True,
                "conversation_id": self.conversation_id, "request_id": self.request_id,
                "provider_id": self.provider_id, "model_id": self.model_id,
                "application_id": "com.example.Editor", "window_id": "42",
                "idempotency_key": "capture-window-1",
            }),
            self.client.post("/api/v1/computer-use/capture/file", params={
                "request_id": self.request_id, "conversation_id": self.conversation_id,
                "provider_id": self.provider_id, "model_id": self.model_id, "filename": "old.png",
            }, content=b"image", headers={"Content-Type": "image/png"}),
        ]
        self.assertTrue(all(response.status_code == 404 for response in responses))

    def test_wrong_request_identity_cannot_create_disclosure(self):
        patches = self._patch_dependencies(state={
            "computer_use_enabled": True, "status": "running",
            "provider": "other-provider", "computer_use_model_id": self.model_id,
        })
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        response = self.client.post("/api/v1/computer-use/disclosures", json=self.body)
        self.assertEqual(response.json()["status"], "request_destination_mismatch")


if __name__ == "__main__":
    unittest.main()
