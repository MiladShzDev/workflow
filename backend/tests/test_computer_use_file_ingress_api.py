import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.computer_use.disclosure_store import ComputerUseDisclosureStore
from agent.computer_use.payload_store import ComputerUsePayloadStore
from api import computer_use_disclosures as disclosure_api
from api import local_client_auth


class ComputerUseFileIngressApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.payload_store = ComputerUsePayloadStore(self.temp.name + "/payloads")
        self.disclosure_store = ComputerUseDisclosureStore(self.temp.name + "/disclosures")
        self.token = "a" * 64
        self.auth_patch = patch.object(local_client_auth, "_LOCAL_CLIENT_TOKEN", self.token)
        self.auth_patch.start()
        self.addCleanup(self.auth_patch.stop)
        self.app = FastAPI()
        self.app.include_router(disclosure_api.router)
        self.client = TestClient(self.app, headers={"Authorization": "Bearer " + self.token})
        self.request_id = "local-file-ingress-1"
        self.conversation_id = "c" * 32
        self.provider_id = "provider-ollama"
        self.model_id = "qwen2.5:0.5b"
        self.state = {
            "computer_use_enabled": True, "status": "created",
            "provider": self.provider_id, "computer_use_model_id": self.model_id,
        }
        self.patches = [
            patch.object(disclosure_api.container, "computer_use_payload_store", self.payload_store),
            patch.object(disclosure_api.container, "computer_use_disclosure_store", self.disclosure_store),
            patch.object(disclosure_api.container.request_manager, "get", return_value=self.state),
            patch.object(disclosure_api.container.request_manager, "TERMINAL_STATUSES", {"completed", "failed", "cancelled"}),
            patch.object(disclosure_api.conversation_api.store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(disclosure_api.conversation_api.store, "find_request_conversation", return_value=self.conversation_id),
        ]
        for item in self.patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(self.patches)])

    def tearDown(self):
        self.payload_store.close()
        self.temp.cleanup()

    def _params(self, **overrides):
        values = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": self.provider_id,
            "model_id": self.model_id,
            "filename": "selected.txt",
        }
        values.update(overrides)
        return values

    def test_stages_selected_utf8_text_file_and_returns_only_opaque_metadata(self):
        content = b"bounded test text\n"
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(),
            content=content,
            headers={"Content-Type": "text/plain; charset=utf-8"},
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body["disclosure_approval_required"])
        self.assertEqual(body["ingress"]["media_type"], "text/plain")
        self.assertNotIn("payload_bytes", body)
        envelope = self.payload_store.describe(body["ingress"]["payload_ref"], request_id=self.request_id)
        self.assertEqual(self.payload_store.read(envelope.payload_ref, request_id=self.request_id), content)

    def test_rejects_extension_media_type_mismatch(self):
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(filename="selected.md"),
            content=b"text",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(response.json()["status"], "unsupported_file_type")

    def test_rejects_media_upload_before_reading_body(self):
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(filename="selected.png"),
            content=b"not-an-image",
            headers={"Content-Type": "image/png"},
        )
        self.assertEqual(response.json()["status"], "unsupported_file_type")

    def test_rejects_non_utf8_text_file(self):
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(),
            content=b"\xff\xfe",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(response.json()["status"], "file_encoding_invalid")

    def test_rejects_wrong_request_destination(self):
        self.state["provider"] = "another-provider"
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(),
            content=b"not image bytes",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(response.json()["status"], "request_destination_mismatch")


    def test_rejects_streamed_file_over_eight_mib(self):
        content = b"x" * (8 * 1024 * 1024 + 1)
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(),
            content=content,
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(response.json()["status"], "file_size_limit")

    def test_rejects_path_like_filename(self):
        response = self.client.post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(filename="../selected.txt"),
            content=b"safe text",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(response.json()["status"], "invalid_filename")

    def test_rejects_unauthenticated_file_upload(self):
        response = TestClient(self.app).post(
            "/api/v1/computer-use/ingress/text-file",
            params=self._params(),
            content=b"\x89PNG\r\n\x1a\n",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
