import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.managed_storage import ManagedInferenceStorage
from api import video_generation
from api.local_client_auth import require_local_desktop_client

MODEL_ID = "off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf"


class VideoGenerationProviderApiTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        self.state = root / "state"
        self.models = root / "models"
        self.state.mkdir()
        self.models.mkdir()
        storage = ManagedInferenceStorage(self.state, root / "runtimes", self.models)
        inventory = [{"model_id": MODEL_ID, "detected_capabilities": ["video-generation"]}]
        for patcher in (
            patch.object(video_generation, "_storage", return_value=storage),
            patch.object(video_generation, "_engine_installed", return_value=True),
            patch.object(video_generation, "_inventory_models", AsyncMock(return_value=inventory)),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        app = FastAPI()
        app.include_router(video_generation.router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.client = TestClient(app)
        self.url = "/api/v1/video-generation/providers"

    def test_missing_components_are_reported_with_the_target_folder(self):
        response = self.client.post(self.url, json={"model_id": MODEL_ID})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "VIDEO_COMPONENTS_MISSING")
        self.assertIn(str(self.models / "video-components"), response.json()["detail"]["message"])
        self.assertEqual(self.client.get(self.url).json(), {"providers": []})

    def test_add_disable_and_remove(self):
        folder = self.models / "video-components"
        folder.mkdir()
        (folder / "wan2.2_vae.safetensors").write_bytes(b"x")
        (folder / "umt5-xxl-encoder-Q8_0.gguf").write_bytes(b"x")

        created = self.client.post(self.url, json={"model_id": MODEL_ID})
        self.assertEqual(created.status_code, 201)
        provider_url = f"{self.url}/{created.json()['provider_id']}"
        listed = self.client.get(self.url).json()["providers"]
        self.assertTrue(listed[0]["enabled"] and listed[0]["components_ready"])

        disabled = self.client.patch(provider_url, json={"enabled": False})
        self.assertFalse(disabled.json()["enabled"])
        self.assertEqual(self.client.delete(provider_url).status_code, 204)
        self.assertEqual(self.client.get(self.url).json(), {"providers": []})

    def test_unknown_model_is_rejected(self):
        response = self.client.post(self.url, json={"model_id": "other.gguf"})
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
