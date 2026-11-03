import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
from agent.computer_use.disclosure_store import ComputerUseDisclosureStore
from agent.computer_use.payload_store import ComputerUsePayloadStore
from api import computer_use_disclosures as disclosure_api
from api import local_client_auth


class ComputerUseDisclosureApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.disclosure_store = ComputerUseDisclosureStore(self.temp.name + "/disclosures")
        self.payload_store = ComputerUsePayloadStore(self.temp.name + "/payloads")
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
            data=b"\x89PNG\r\n\x1a\n",
            direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type="image/png",
            source="screen:application:com.example.Editor",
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

    def test_create_computer_use_session_binds_prompt_provider_and_model(self):
        state = {
            "request_id": self.request_id, "status": "created",
            "computer_use_enabled": True, "provider": self.provider_id,
            "computer_use_model_id": self.model_id, "prompt": "inspect this window",
        }
        patches = (
            patch.object(disclosure_api.conversation_api.store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(disclosure_api.conversation_api.store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(disclosure_api.container.request_manager, "get", return_value=state),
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
        response = self.client.post("/api/v1/computer-use/sessions", json={
            "schema_version": 1, "computer_use_enabled": True,
            "conversation_id": self.conversation_id, "request_id": self.request_id,
            "provider_id": self.provider_id, "model_id": self.model_id,
            "prompt": "inspect this window",
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["session"]["status"], "created")
        register.assert_called_once_with(
            request_id=self.request_id, provider=self.provider_id,
            prompt="inspect this window", model_id=self.model_id,
        )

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
        self.assertEqual(record["source"], "screen:application:com.example.Editor")
        self.assertNotIn("payload_bytes", created.json())
        approved = self.client.post(
            f"/api/v1/computer-use/disclosures/{record['disclosure_id']}/decision",
            json={"conversation_id": self.conversation_id, "digest": record["digest"], "decision": "approved"},
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["disclosure"]["status"], "approved")

    def test_payload_from_another_provider_is_rejected_before_record_creation(self):
        wrong_payload = self.payload_store.stage(
            data=b"\x89PNG\r\n\x1a\n",
            direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type="image/png",
            source="screen:application:com.example.Editor",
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

    def test_capture_endpoint_returns_only_opaque_metadata_and_requires_disclosure(self):
        class CaptureStub:
            def capture_window(self, **kwargs):
                self.kwargs = kwargs
                return self.payload
        capture_stub = CaptureStub()
        capture_stub.payload = self.payload
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        capture_patch = patch.object(disclosure_api.container, "computer_use_capture_service", capture_stub)
        capture_patch.start()
        self.addCleanup(capture_patch.stop)
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        response = self.client.post("/api/v1/computer-use/capture/window", json={
            "schema_version": 1, "computer_use_enabled": True,
            "conversation_id": self.conversation_id, "request_id": self.request_id,
            "provider_id": self.provider_id, "model_id": self.model_id,
            "application_id": "com.example.Editor", "window_id": "42",
            "idempotency_key": "capture-window-1",
        })
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body["disclosure_approval_required"])
        self.assertEqual(body["capture"]["payload_ref"], self.payload.payload_ref)
        self.assertEqual(capture_stub.kwargs["idempotency_key"], "capture-window-1")
        self.assertNotIn("image_base64", body)
        self.assertNotIn("payload_bytes", body)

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
