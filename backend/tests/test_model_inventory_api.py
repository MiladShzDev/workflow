import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.ollama_discovery import OllamaDiscoveryError
from api.native_inference import router


class UnifiedModelInventoryApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_inventory_combines_managed_hugging_face_and_ollama_models(self):
        revision = "c" * 40
        managed = {
            "models": [{
                "model_id": f"org/model@{revision}",
                "source": {
                    "kind": "hugging_face",
                    "model_id": "org/model",
                    "revision": revision,
                    "trust_tier": "user_supplied",
                },
                "source_kind": "managed_model_package",
                "path": "/managed/models/model.safetensors",
                "format": "safetensors",
                "task": "text_generation",
                "size_bytes": 456,
            }]
        }
        ollama = [{
            "model_id": "llama3.2:latest",
            "source_kind": "ollama",
            "size_bytes": 789,
            "details": {"format": "gguf", "family": "llama"},
        }]
        with (
            patch("api.native_inference.list_managed_gguf_models", new=AsyncMock(return_value=managed)),
            patch("api.native_inference.OllamaDiscoveryService.list_models", new=AsyncMock(return_value=ollama)),
        ):
            response = self._client().get("/api/v1/native-inference/models/inventory")

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["schema_version"], 1)
        self.assertEqual(len(body["models"]), 2)
        self.assertEqual(body["providers"]["hugging_face"]["status"], "available")
        self.assertEqual(body["providers"]["ollama"]["status"], "available")
        by_source = {item["source"]["kind"]: item for item in body["models"]}
        self.assertEqual(by_source["hugging_face"]["source"]["revision"], revision)
        self.assertEqual(by_source["ollama"]["storage"]["kind"], "ollama_daemon")
        self.assertIsNone(by_source["ollama"]["model"]["task"])
        self.assertFalse(body["generation_enabled"])

    def test_unavailable_ollama_is_reported_without_failing_hugging_face_inventory(self):
        managed = {"models": [{
            "model_id": "local-model.gguf",
            "path": "/managed/models/local-model.gguf",
            "format": "gguf",
        }]}
        with (
            patch("api.native_inference.list_managed_gguf_models", new=AsyncMock(return_value=managed)),
            patch(
                "api.native_inference.OllamaDiscoveryService.list_models",
                new=AsyncMock(side_effect=OllamaDiscoveryError("daemon unavailable")),
            ),
        ):
            response = self._client().get("/api/v1/native-inference/models/inventory")

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(len(body["models"]), 1)
        self.assertEqual(body["providers"]["ollama"]["status"], "unavailable")
        self.assertEqual(
            body["providers"]["ollama"]["reason_code"],
            "OLLAMA_DISCOVERY_UNAVAILABLE",
        )


if __name__ == "__main__":
    unittest.main()
