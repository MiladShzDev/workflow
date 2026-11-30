import asyncio
import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

from agent.inference.multimodal_capabilities import (
    ManualCapabilitySelection,
    MultimodalTask,
)
from api.image_generation import (
    _activation_key,
    _await_with_disconnect,
    _update_image_progress,
    router,
)


class _FakeImageAdapter:
    async def edit(self, **kwargs):
        return {
            "status": "completed",
            "asset": {"asset_id": "ast_" + "a" * 32, "source_asset_id": "source-asset"},
            "saved": False,
            "source_asset_id": "source-asset",
            "model_id": "model-id",
            "runtime_id": "mlxgen_mlx",
            "mode": "edit",
            "inpainting": True,
        }


class ImageEditingApiTests(unittest.TestCase):
    def setUp(self):
        self.activation = {
            "runtime_id": "mlxgen_mlx",
            "model_id": "model-id",
            "runtime_fingerprint": "a" * 64,
            "model_fingerprint": "b" * 64,
            "repo_id": "org/model",
            "revision": "c" * 40,
            "image_editing": {
                "supported": True,
                "modes": ["edit"],
                "supports_mask": True,
            },
        }
        app = FastAPI()
        app.state.image_generation_activations = {
            _activation_key(
                self.activation["model_id"],
                self.activation["runtime_fingerprint"],
                self.activation["model_fingerprint"],
            ): self.activation,
        }
        app.include_router(router)
        self.app = app
        self.client = TestClient(app)
        self.auth_patch = patch("api.local_client_auth._LOCAL_CLIENT_TOKEN", "a" * 64)
        self.auth_patch.start()
        self.headers = {"Authorization": "Bearer " + "a" * 64}
        self.adapter_patch = patch("api.image_generation._adapter", return_value=_FakeImageAdapter())
        self.assets_patch = patch("api.image_generation._asset_manager", return_value=object())
        self.provider_guard_patch = patch(
            "api.image_generation._assert_image_provider_execution_allowed",
        )
        self.adapter_patch.start()
        self.assets_patch.start()
        self.provider_guard_patch.start()

    def tearDown(self):
        self.provider_guard_patch.stop()
        self.assets_patch.stop()
        self.adapter_patch.stop()
        self.auth_patch.stop()

    def test_progress_is_request_and_conversation_scoped(self):
        self.app.state.image_generation_progress = {
            "request-1": {
                "request_id": "request-1",
                "conversation_id": "conversation-1",
                "progress_percent": 41,
                "phase": "denoise",
                "status": "running",
                "step": 9,
                "total_steps": 22,
            },
        }
        response = self.client.get(
            "/api/v1/image-generation/progress/request-1",
            headers=self.headers,
            params={"conversation_id": "conversation-1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["progress_percent"], 41)
        self.assertEqual(response.json()["phase"], "denoise")
        self.assertEqual(response.json()["step"], 9)

        wrong_conversation = self.client.get(
            "/api/v1/image-generation/progress/request-1",
            headers=self.headers,
            params={"conversation_id": "another-conversation"},
        )
        self.assertEqual(wrong_conversation.status_code, 404)

    def test_progress_updates_are_monotonic_and_only_success_reaches_100(self):
        request = Request({"type": "http", "app": self.app})
        _update_image_progress(
            request,
            "request-1",
            "conversation-1",
            event={
                "type": "runtime",
                "phase": "denoise",
                "progress": 0.41,
                "step": 9,
                "total_steps": 22,
            },
        )
        _update_image_progress(
            request,
            "request-1",
            "conversation-1",
            event={
                "type": "runtime",
                "phase": "decode",
                "progress": 0.27,
                "step": 6,
                "total_steps": 22,
            },
        )
        entry = self.app.state.image_generation_progress["request-1"]
        self.assertEqual(entry["progress_percent"], 41)
        self.assertEqual(entry["phase"], "decode")

        _update_image_progress(
            request,
            "request-1",
            "conversation-1",
            status="failed",
        )
        self.assertEqual(entry["progress_percent"], 41)
        _update_image_progress(
            request,
            "request-1",
            "conversation-1",
            status="completed",
        )
        self.assertEqual(entry["progress_percent"], 100)

    def test_flux_step_only_events_update_monotonic_progress(self):
        request = Request({"type": "http", "app": self.app})
        _update_image_progress(
            request,
            "flux-request",
            "conversation-1",
            event={
                "type": "runtime",
                "model": "black-forest-labs/FLUX.2-klein-4B",
                "phase": "denoise",
                "step": 11,
                "total_steps": 22,
            },
        )
        entry = self.app.state.image_generation_progress["flux-request"]
        self.assertEqual(entry["progress_percent"], 50)
        self.assertEqual(entry["step"], 11)
        self.assertEqual(entry["total_steps"], 22)

        _update_image_progress(
            request,
            "flux-request",
            "conversation-1",
            event={
                "type": "runtime",
                "phase": "denoise",
                "step": 7,
                "total_steps": 22,
            },
        )
        self.assertEqual(entry["progress_percent"], 50)

        _update_image_progress(
            request,
            "flux-request",
            "conversation-1",
            event={
                "type": "runtime",
                "phase": "complete",
                "step": 22,
                "total_steps": 22,
            },
        )
        self.assertEqual(entry["progress_percent"], 99)

    def test_edit_requires_the_exact_request_shape(self):
        response = self.client.post(
            "/api/v1/image-generation/edit",
            headers=self.headers,
            json={"source_asset_id": "source-asset"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_IMAGE_EDIT_REQUEST")

    def test_successful_edit_registers_verified_task_and_keeps_output_transient(self):
        response = self.client.post(
            "/api/v1/image-generation/edit",
            headers=self.headers,
            json={
                "model_id": self.activation["model_id"],
                "runtime_fingerprint": self.activation["runtime_fingerprint"],
                "model_fingerprint": self.activation["model_fingerprint"],
                "prompt": "Replace the selected object",
                "request_id": "request-1",
                "conversation_id": "conversation-1",
                "source_asset_id": "source-asset",
                "mask_asset_id": "mask-asset",
                "mode": "edit",
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_asset_id"], "source-asset")
        self.assertFalse(body["saved"])
        self.assertEqual(body["capability_state"], "verified")
        self.assertEqual(self.activation["image_editing_state"], "verified")
        registry = self.app.state.multimodal_capability_registry
        from agent.inference.multimodal_capabilities import LocalModelRef
        model = LocalModelRef(
            "mlxgen_mlx", "model-id", "a" * 64, "b" * 64,
        )
        evidence = registry.resolve(
            ManualCapabilitySelection(model, MultimodalTask.IMAGE_EDITING),
        )
        self.assertEqual(evidence.source, "successful_local_image_edit")



class ImageRequestDisconnectTests(unittest.IsolatedAsyncioTestCase):
    async def test_client_disconnect_cancels_the_adapter_operation(self):
        class _DisconnectedRequest:
            async def is_disconnected(self):
                return True

        cancelled = asyncio.Event()

        async def operation():
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        with self.assertRaises(HTTPException) as raised:
            await _await_with_disconnect(_DisconnectedRequest(), operation())

        self.assertEqual(raised.exception.status_code, 499)
        self.assertEqual(raised.exception.detail["code"], "IMAGE_REQUEST_CANCELLED")
        self.assertTrue(cancelled.is_set())

    async def test_connected_request_returns_the_single_operation_result(self):
        class _ConnectedRequest:
            async def is_disconnected(self):
                return False

        calls = 0

        async def operation():
            nonlocal calls
            calls += 1
            return {"status": "completed"}

        result = await _await_with_disconnect(_ConnectedRequest(), operation())
        self.assertEqual(result, {"status": "completed"})
        self.assertEqual(calls, 1)


if __name__ == "__main__":
    unittest.main()
