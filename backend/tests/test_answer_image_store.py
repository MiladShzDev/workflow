import base64
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference import answer_image_store as store_module
from agent.inference.answer_image_store import AnswerImageStore, ChatAssetError
from api.answer_images import router

_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/6XcAAAAASUVORK5CYII="
)
CONVERSATION = "c" * 32


class AnswerImageStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "app-state"
        self.root.mkdir(mode=0o700)
        self.store = AnswerImageStore(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def test_round_trip_is_conversation_bound(self):
        meta = self.store.create(_PNG, "image/png", conversation_id=CONVERSATION, request_id="r1")
        self.assertRegex(meta["asset_id"], r"^ans_[A-Za-z0-9_-]{32}$")
        image, media_type, _ = self.store.get_bytes(meta["asset_id"], conversation_id=CONVERSATION)
        self.assertEqual((image, media_type), (_PNG, "image/png"))
        with self.assertRaises(ChatAssetError) as other:
            self.store.get_bytes(meta["asset_id"], conversation_id="d" * 32)
        self.assertEqual(other.exception.code, "asset_not_found")

    def test_rejects_invalid_images_and_types(self):
        with self.assertRaises(ChatAssetError):
            self.store.create(b"not an image", "image/png", conversation_id=CONVERSATION, request_id="r1")
        with self.assertRaises(ChatAssetError) as gif:
            self.store.create(_PNG, "image/gif", conversation_id=CONVERSATION, request_id="r1")
        self.assertEqual(gif.exception.code, "unsupported_image_media_type")
        with self.assertRaises(ChatAssetError):
            self.store.create(_PNG, "image/png", conversation_id="../escape", request_id="r1")

    def test_conversation_quota_and_delete(self):
        with patch.object(store_module, "MAX_IMAGES_PER_CONVERSATION", 2):
            self.store.create(_PNG, "image/png", conversation_id=CONVERSATION, request_id="r1")
            self.store.create(_PNG, "image/png", conversation_id=CONVERSATION, request_id="r1")
            with self.assertRaises(ChatAssetError) as quota:
                self.store.create(_PNG, "image/png", conversation_id=CONVERSATION, request_id="r1")
        self.assertEqual(quota.exception.code, "answer_image_conversation_quota_exceeded")
        self.assertEqual(self.store.delete_conversation(CONVERSATION), 2)
        self.assertEqual(self.store.delete_conversation(CONVERSATION), 0)

    def test_tampered_bytes_fail_integrity(self):
        meta = self.store.create(_PNG, "image/png", conversation_id=CONVERSATION, request_id="r1")
        path = self.root / "answer_images" / CONVERSATION / (meta["asset_id"] + ".png")
        path.write_bytes(_PNG + b"x")
        with self.assertRaises(ChatAssetError) as failure:
            self.store.get_bytes(meta["asset_id"], conversation_id=CONVERSATION)
        self.assertEqual(failure.exception.code, "saved_asset_integrity_failed")


class AnswerImageApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "app-state"
        self.root.mkdir(mode=0o700)
        app = FastAPI()
        app.state.answer_image_store = AnswerImageStore(self.root)
        app.include_router(router)
        self.client = TestClient(app)
        self.auth_patch = patch("api.local_client_auth._LOCAL_CLIENT_TOKEN", "a" * 64)
        self.auth_patch.start()
        self.headers = {"Authorization": "Bearer " + "a" * 64}
        self.state = {
            "request_id": "req-1",
            "provider": "chatgpt",
            "status": "running",
            "conversation_id": CONVERSATION,
            "computer_use_enabled": False,
        }

    def tearDown(self):
        self.auth_patch.stop()
        self.temporary.cleanup()

    def _post(self, **overrides):
        body = {
            "provider_id": "chatgpt",
            "request_id": "req-1",
            "images": [{"media_type": "image/png", "image_base64": base64.b64encode(_PNG).decode()}],
        }
        body.update(overrides)
        request_manager = SimpleNamespace(
            get=lambda rid: dict(self.state) if rid == self.state["request_id"] else None
        )
        with patch("core.agent_container.container", SimpleNamespace(request_manager=request_manager)):
            return self.client.post("/api/v1/answer-images", headers=self.headers, json=body)

    def test_ingest_and_read_back(self):
        response = self._post()
        self.assertEqual(response.status_code, 201, response.text)
        asset_id = response.json()["asset_ids"][0]
        content = self.client.get(
            f"/api/v1/answer-images/{asset_id}/content",
            params={"conversation_id": CONVERSATION},
            headers=self.headers,
        )
        self.assertEqual(content.status_code, 200)
        self.assertEqual(content.content, _PNG)
        wrong = self.client.get(
            f"/api/v1/answer-images/{asset_id}/content",
            params={"conversation_id": "d" * 32},
            headers=self.headers,
        )
        self.assertEqual(wrong.status_code, 404)

    def test_request_binding_is_enforced(self):
        self.state["status"] = "completed"
        self.assertEqual(self._post().status_code, 404)
        self.state["status"] = "running"
        self.state["provider"] = "gemini"
        self.assertEqual(self._post().status_code, 404)
        self.state["provider"] = "chatgpt"
        self.state["computer_use_enabled"] = True
        self.assertEqual(self._post().status_code, 404)

    def test_rejects_bad_payloads_and_unauthenticated(self):
        self.assertEqual(self._post(images=[]).status_code, 422)
        self.assertEqual(self._post(provider_id="unknown").status_code, 422)
        self.assertEqual(
            self._post(images=[{"media_type": "image/gif", "image_base64": "AAAA"}]).status_code, 422
        )
        self.assertEqual(
            self._post(images=[{"media_type": "image/png", "image_base64": "!!!"}]).status_code, 422
        )
        unauth = self.client.post("/api/v1/answer-images", json={})
        self.assertIn(unauth.status_code, {401, 403})


if __name__ == "__main__":
    unittest.main()
