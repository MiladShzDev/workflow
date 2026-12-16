import base64
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.chat_asset_manager import ChatAssetManager
from agent.inference.provider_output_ingress import ingest_provider_generated_media
from api.chat_assets import router

_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/6XcAAAAASUVORK5CYII="
)


class ChatAssetApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "app-state"
        self.root.mkdir(mode=0o700)
        self.manager = ChatAssetManager(self.root)
        app = FastAPI()
        app.state.chat_asset_manager = self.manager
        app.include_router(router)
        self.client = TestClient(app)
        self.auth_patch = patch("api.local_client_auth._LOCAL_CLIENT_TOKEN", "a" * 64)
        self.auth_patch.start()
        self.headers = {"Authorization": "Bearer " + "a" * 64}

    def tearDown(self):
        self.auth_patch.stop()
        self.manager.close()
        self.temporary.cleanup()

    def test_authenticated_provider_output_ingress_uses_backend_request_binding(self):
        state = {
            "request_id": "provider-output-request",
            "provider": "chatgpt",
            "prompt": "Create an image of a red fox",
            "status": "running",
            "conversation_id": "c" * 32,
            "computer_use_enabled": False,
        }
        request_manager = SimpleNamespace(
            get=lambda request_id: dict(state) if request_id == state["request_id"] else None
        )
        with patch(
            "core.agent_container.container",
            SimpleNamespace(request_manager=request_manager),
        ):
            response = self.client.post(
                "/api/v1/chat-assets/provider-output",
                headers=self.headers,
                json={
                    "provider_id": "chatgpt",
                    "request_id": "provider-output-request",
                    "capture_generation": 9,
                    "generated_media": [{
                        "media_type": "image/png",
                        "image_base64": base64.b64encode(_PNG).decode("ascii"),
                    }],
                },
            )
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertEqual(result["provider_id"], "chatgpt")
        self.assertEqual(result["request_id"], "provider-output-request")
        self.assertEqual(result["capture_generation"], 9)
        self.assertEqual(len(result["asset_ids"]), 1)
        metadata = self.manager.get_metadata(
            result["asset_ids"][0],
            request_id="provider-output-request",
            conversation_id="c" * 32,
        )
        self.assertEqual(metadata["purpose"], "generated")
        self.assertEqual(metadata["capture_generation"], 9)

    def test_provider_output_ingress_accepts_each_image_capable_cloud_provider_id(self):
        providers = (
            "chatgpt", "gemini", "copilot", "perplexity",
            "chatgpt_web", "gemini_web", "copilot_web", "perplexity_web",
        )
        states = {}
        for index, provider_id in enumerate(providers, start=1):
            request_id = f"provider-output-{provider_id}"
            states[request_id] = {
                "request_id": request_id,
                "provider": provider_id,
                "prompt": "Create an image of a red fox",
                "status": "running",
                "conversation_id": f"{index:032x}",
                "computer_use_enabled": False,
            }
        request_manager = SimpleNamespace(
            get=lambda request_id: dict(states[request_id])
            if request_id in states else None
        )
        with patch(
            "core.agent_container.container",
            SimpleNamespace(request_manager=request_manager),
        ):
            for index, provider_id in enumerate(providers, start=1):
                request_id = f"provider-output-{provider_id}"
                response = self.client.post(
                    "/api/v1/chat-assets/provider-output",
                    headers=self.headers,
                    json={
                        "provider_id": provider_id,
                        "request_id": request_id,
                        "capture_generation": index,
                        "generated_media": [{
                            "media_type": "image/png",
                            "image_base64": base64.b64encode(_PNG).decode("ascii"),
                        }],
                    },
                )
                self.assertEqual(response.status_code, 201, response.text)
                result = response.json()
                self.assertEqual(result["provider_id"], provider_id)
                self.assertEqual(result["request_id"], request_id)
                self.assertEqual(result["capture_generation"], index)
                self.assertEqual(len(result["asset_ids"]), 1)
                metadata = self.manager.get_metadata(
                    result["asset_ids"][0],
                    request_id=request_id,
                    conversation_id=states[request_id]["conversation_id"],
                )
                self.assertEqual(metadata["purpose"], "generated")
                self.assertEqual(metadata["capture_generation"], index)

    def test_provider_output_cleanup_removes_only_the_failed_capture_generation(self):
        request_id = "provider-output-cleanup"
        conversation_id = "d" * 32
        first = self.manager.create_transient(
            _PNG,
            "image/png",
            purpose="generated",
            request_id=request_id,
            conversation_id=conversation_id,
            capture_generation=9,
        )
        self.assertEqual(first["capture_generation"], 9)
        second = self.manager.create_transient(
            _PNG,
            "image/png",
            purpose="generated",
            request_id=request_id,
            conversation_id=conversation_id,
            capture_generation=10,
        )
        state = {
            "request_id": request_id,
            "provider": "chatgpt",
            "prompt": "Create an image of a red fox",
            "status": "running",
            "conversation_id": conversation_id,
            "computer_use_enabled": False,
        }
        request_manager = SimpleNamespace(
            get=lambda value: dict(state) if value == request_id else None
        )
        with patch(
            "core.agent_container.container",
            SimpleNamespace(request_manager=request_manager),
        ):
            response = self.client.post(
                "/api/v1/chat-assets/provider-output/cleanup",
                headers=self.headers,
                json={
                    "provider_id": "chatgpt",
                    "request_id": request_id,
                    "capture_generation": 9,
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["cleared_count"], 1)
        self.assertEqual(len(self.manager._entries), 1)
        remaining = self.manager.get_metadata(
            second["asset_id"],
            request_id=request_id,
            conversation_id=conversation_id,
        )
        self.assertEqual(remaining["capture_generation"], 10)
        late_ingress = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id=request_id,
            raw_result={
                "success": True,
                "provider": "chatgpt",
                "request_id": request_id,
                "capture_generation": 9,
                "generated_media": [{
                    "media_type": "image/png",
                    "image_base64": base64.b64encode(_PNG).decode("ascii"),
                }],
            },
            request_manager=request_manager,
            asset_manager=self.manager,
        )
        self.assertEqual(late_ingress["asset_ids"], [])
        self.assertEqual(late_ingress["reason"], "provider_capture_cancelled")
        self.assertEqual(len(self.manager._entries), 1)

    def test_provider_output_ingress_rejects_terminal_request(self):
        state = {
            "request_id": "provider-output-request",
            "provider": "chatgpt",
            "prompt": "Create an image of a red fox",
            "status": "completed",
            "conversation_id": "c" * 32,
            "computer_use_enabled": False,
        }
        request_manager = SimpleNamespace(
            get=lambda request_id: dict(state) if request_id == state["request_id"] else None
        )
        with patch(
            "core.agent_container.container",
            SimpleNamespace(request_manager=request_manager),
        ):
            response = self.client.post(
                "/api/v1/chat-assets/provider-output",
                headers=self.headers,
                json={
                    "provider_id": "chatgpt",
                    "request_id": "provider-output-request",
                    "capture_generation": 9,
                    "generated_media": [{
                        "media_type": "image/png",
                        "image_base64": base64.b64encode(_PNG).decode("ascii"),
                    }],
                },
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "REQUEST_BINDING_REJECTED")
        self.assertEqual(self.manager._entries, {})

    def test_transient_upload_returns_opaque_metadata_and_content(self):
        response = self.client.post(
            "/api/v1/chat-assets/transient",
            headers=self.headers,
            json={
                "image_base64": base64.b64encode(_PNG).decode("ascii"),
                "media_type": "image/png",
                "request_id": "request-1",
                "conversation_id": "conversation-1",
            },
        )
        self.assertEqual(response.status_code, 201)
        metadata = response.json()
        self.assertEqual(metadata["purpose"], "input")
        self.assertFalse(metadata["saved"])
        self.assertNotIn("path", metadata)
        self.assertNotIn("image_base64", metadata)

        content = self.client.get(
            f"/api/v1/chat-assets/{metadata['asset_id']}/content",
            headers=self.headers,
            params={"request_id": "request-1", "conversation_id": "conversation-1"},
        )
        self.assertEqual(content.status_code, 200)
        self.assertEqual(content.content, _PNG)
        self.assertEqual(content.headers["cache-control"], "no-store")
        self.assertFalse((self.root / "assets").exists())

    def test_transient_input_save_endpoint_is_rejected(self):
        metadata = self.manager.create_transient(
            _PNG, "image/png", request_id="request-1", conversation_id="conversation-1"
        )
        response = self.client.post(
            f"/api/v1/chat-assets/{metadata['asset_id']}/save",
            headers=self.headers,
            json={"request_id": "request-1", "conversation_id": "conversation-1"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "ONLY_GENERATED_ASSETS_CAN_BE_SAVED",
        )

    def test_generated_asset_can_be_saved_only_by_explicit_endpoint(self):
        source = self.manager.create_transient(
            _PNG, "image/png", request_id="request-1", conversation_id="conversation-1"
        )
        generated = self.manager.create_transient(
            _PNG, "image/png", purpose="generated", source_asset_id=source["asset_id"],
            request_id="request-1", conversation_id="conversation-1",
        )
        self.assertFalse((self.root / "assets").exists())

        response = self.client.post(
            f"/api/v1/chat-assets/{generated['asset_id']}/save",
            headers=self.headers,
            json={"request_id": "request-1", "conversation_id": "conversation-1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["saved"])
        self.assertEqual(response.json()["source_asset_id"], source["asset_id"])

        listing = self.client.get("/api/v1/chat-assets", headers=self.headers)
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()["assets"]), 1)

    def test_invalid_base64_is_rejected_before_asset_creation(self):
        response = self.client.post(
            "/api/v1/chat-assets/transient",
            headers=self.headers,
            json={
                "image_base64": "not base64!", "media_type": "image/png",
                "request_id": "request-1", "conversation_id": "conversation-1",
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_IMAGE_ENCODING")

    def test_asset_endpoints_require_local_desktop_authentication(self):
        response = self.client.get("/api/v1/chat-assets")
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
