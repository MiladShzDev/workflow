import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.chat_asset_manager import ChatAssetManager
from agent.inference.image_generation_provider_store import ImageGenerationProviderStore
from api.chat_assets import router as chat_assets_router
from api.image_generation import router as image_generation_router

_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/6XcAAAAASUVORK5CYII="
)


class _LifecycleImageAdapter:
    async def generate(
        self, *, activation, prompt, request_id, conversation_id, asset_manager, **_kwargs,
    ):
        asset = asset_manager.create_transient(
            _PNG,
            "image/png",
            purpose="generated",
            request_id=request_id,
            conversation_id=conversation_id,
        )
        return {
            "status": "completed",
            "asset": asset,
            "saved": False,
            "model_id": activation["model_id"],
            "runtime_id": activation["runtime_id"],
            "quality_profile": "model_native_default",
        }

    async def edit(
        self, *, activation, source_asset_id, prompt, mode, request_id,
        conversation_id, asset_manager, **_kwargs,
    ):
        source_bytes, _media_type = asset_manager.get_bytes(
            source_asset_id,
            request_id=request_id,
            conversation_id=conversation_id,
        )
        asset = asset_manager.create_transient(
            source_bytes,
            "image/png",
            purpose="generated",
            source_asset_id=source_asset_id,
            request_id=request_id,
            conversation_id=conversation_id,
        )
        return {
            "status": "completed",
            "asset": asset,
            "saved": False,
            "source_asset_id": source_asset_id,
            "model_id": activation["model_id"],
            "runtime_id": activation["runtime_id"],
            "mode": mode,
            "inpainting": False,
        }


class MultimodalChatImageLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "app-state"
        self.root.mkdir(mode=0o700)
        self.manager = ChatAssetManager(self.root)
        self.activation = {
            "runtime_id": "mlxgen_mlx",
            "model_id": "model-id",
            "runtime_fingerprint": "a" * 64,
            "model_fingerprint": "b" * 64,
            "model_stat_fingerprint": "c" * 64,
            "repo_id": "org/model",
            "revision": "d" * 40,
            "capability_state": "declared",
            "image_editing": {
                "supported": True,
                "modes": ["edit"],
                "supports_mask": False,
            },
            "image_editing_state": "declared",
        }
        app = FastAPI()
        app.state.chat_asset_manager = self.manager
        app.state.image_generation_activations = {
            "model-id:" + "a" * 64 + ":" + "b" * 64: self.activation,
        }
        app.include_router(image_generation_router)
        app.include_router(chat_assets_router)
        self.app = app
        self.client = TestClient(app)
        self.auth_patch = patch("api.local_client_auth._LOCAL_CLIENT_TOKEN", "a" * 64)
        self.adapter_patch = patch(
            "api.image_generation._adapter",
            return_value=_LifecycleImageAdapter(),
        )
        self.asset_manager_patch = patch(
            "api.image_generation._asset_manager",
            return_value=self.manager,
        )
        self.provider_store_patch = patch(
            "api.image_generation._provider_store",
            return_value=ImageGenerationProviderStore(self.root),
        )
        self.auth_patch.start()
        self.adapter_patch.start()
        self.asset_manager_patch.start()
        self.provider_store_patch.start()
        self.headers = {"Authorization": "Bearer " + "a" * 64}
        self.identity = {
            "request_id": "acceptance-request",
            "conversation_id": "acceptance-conversation",
        }
        self.selection = {
            "model_id": self.activation["model_id"],
            "runtime_fingerprint": self.activation["runtime_fingerprint"],
            "model_fingerprint": self.activation["model_fingerprint"],
        }

    def tearDown(self):
        self.provider_store_patch.stop()
        self.asset_manager_patch.stop()
        self.adapter_patch.stop()
        self.auth_patch.stop()
        self.manager.close()
        self.temporary.cleanup()

    def test_generate_edit_explicit_save_and_restart_reload(self):
        generated_response = self.client.post(
            "/api/v1/image-generation/generate",
            headers=self.headers,
            json={
                **self.selection,
                **self.identity,
                "prompt": "Create a test image",
                "width": 64,
                "height": 64,
                "seed": 7,
            },
        )
        self.assertEqual(generated_response.status_code, 200)
        generated = generated_response.json()
        self.assertEqual(generated["capability_state"], "verified")
        self.assertFalse(generated["saved"])
        source_id = generated["asset"]["asset_id"]
        self.assertFalse((self.root / "assets").exists())

        edited_response = self.client.post(
            "/api/v1/image-generation/edit",
            headers=self.headers,
            json={
                **self.selection,
                **self.identity,
                "source_asset_id": source_id,
                "prompt": "Apply a deterministic test edit",
                "mode": "edit",
            },
        )
        self.assertEqual(edited_response.status_code, 200)
        edited = edited_response.json()
        self.assertEqual(edited["capability_state"], "verified")
        self.assertEqual(edited["source_asset_id"], source_id)
        self.assertEqual(edited["asset"]["source_asset_id"], source_id)
        self.assertFalse(edited["saved"])
        edited_id = edited["asset"]["asset_id"]

        original_bytes = self.client.get(
            f"/api/v1/chat-assets/{source_id}/content",
            headers=self.headers,
            params=self.identity,
        )
        self.assertEqual(original_bytes.status_code, 200)
        self.assertEqual(original_bytes.content, _PNG)

        unsaved_listing = self.client.get(
            "/api/v1/chat-assets",
            headers=self.headers,
        )
        self.assertEqual(unsaved_listing.status_code, 200)
        self.assertEqual(unsaved_listing.json()["assets"], [])

        save_response = self.client.post(
            f"/api/v1/chat-assets/{edited_id}/save",
            headers=self.headers,
            json=self.identity,
        )
        self.assertEqual(save_response.status_code, 200)
        self.assertTrue(save_response.json()["saved"])

        # A new manager instance models app restart: only explicitly saved
        # outputs survive; transient source/generated entries are gone.
        self.manager.close()
        restarted_manager = ChatAssetManager(self.root)
        self.app.state.chat_asset_manager = restarted_manager
        reloaded = restarted_manager.get_bytes(edited_id)
        self.assertEqual(reloaded, (_PNG, "image/png"))
        transient_after_restart = self.client.get(
            f"/api/v1/chat-assets/{source_id}/content",
            headers=self.headers,
            params=self.identity,
        )
        self.assertEqual(transient_after_restart.status_code, 404)
        saved_inventory = self.client.get(
            "/api/v1/chat-assets",
            headers=self.headers,
        )
        self.assertEqual(saved_inventory.status_code, 200)
        self.assertEqual(
            [item["asset_id"] for item in saved_inventory.json()["assets"]],
            [edited_id],
        )
        restarted_manager.close()


if __name__ == "__main__":
    unittest.main()
