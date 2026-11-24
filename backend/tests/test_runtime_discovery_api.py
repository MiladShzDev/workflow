from __future__ import annotations

import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime_discovery import RuntimeDiscoveryResult
from api.local_client_auth import require_local_desktop_client
from api.runtime_discovery import router


class RuntimeDiscoveryApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.client = TestClient(self.app)

    def test_search_works_when_model_task_is_unknown(self):
        inventory = {
            "models": [{
                "model_id": "gemma.gguf",
                "path": "/managed/models/gemma.gguf",
                "format": "gguf",
                "source_kind": "managed_model_store",
                "size_bytes": 4096,
                "metadata": {"architecture": "gemma3"},
            }]
        }
        result = RuntimeDiscoveryResult(
            results=({
                "runtime_id": "github:ollama/ollama",
                "name": "Ollama",
                "source_url": "https://github.com/ollama/ollama",
                "source_verified": True,
                "installable": False,
            },),
            source_status={"github_official_projects": "available"},
        )
        with (
            patch("api.native_inference.list_managed_gguf_models", new=AsyncMock(return_value=inventory)),
            patch("api.runtime_discovery.RuntimeDiscoveryService.search", new=AsyncMock(return_value=result)),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={"model_id": "gemma.gguf"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["model_context"]["task_status"], "unknown")
        self.assertEqual(response.json()["model_context"]["architecture"], "gemma3")
        self.assertEqual(response.json()["model_context"]["metadata"]["architecture"], "gemma3")
        self.assertEqual(response.json()["results"][0]["name"], "Ollama")
        self.assertTrue(response.json()["installation_policy"]["discovery_is_read_only"])

    def test_main_app_registers_runtime_discovery_route(self):
        from main import app

        self.assertIn(
            "/api/v1/native-inference/runtime-discovery/search",
            app.openapi()["paths"],
        )

    def test_model_id_must_exist_in_managed_inventory(self):
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new=AsyncMock(return_value={"models": []}),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={"model_id": "missing.gguf"},
            )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "MANAGED_MODEL_NOT_FOUND")

    def test_query_length_is_bounded_by_api_contract(self):
        response = self.client.get(
            "/api/v1/native-inference/runtime-discovery/search",
            params={"model_id": "model.gguf", "q": "x" * 101},
        )
        self.assertEqual(response.status_code, 422)



    def test_latest_release_endpoint_exposes_official_release_metadata(self):
        result = {
            "repository": "ggml-org/llama.cpp",
            "release": {"tag_name": "b5000", "assets": [{"name": "llama-macos-arm64.zip", "target_assessment": "not_assessed"}]},
            "source_status": "available",
            "installation_policy": {
                "discovery_is_read_only": True,
                "assets_are_not_install_authorization": True,
                "publisher_digest_is_not_locally_verified": True,
            },
        }
        with patch("api.runtime_discovery.RuntimeDiscoveryService.latest_release", new=AsyncMock(return_value=result)):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/releases/latest",
                params={"repository": "ggml-org/llama.cpp"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["release"]["tag_name"], "b5000")
        self.assertTrue(response.json()["installation_policy"]["discovery_is_read_only"])

    def test_latest_release_endpoint_rejects_unverified_repository(self):
        with patch("api.runtime_discovery.RuntimeDiscoveryService.latest_release", new=AsyncMock(side_effect=ValueError("invalid"))):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/releases/latest",
                params={"repository": "community/fast-engine"},
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_DISCOVERY_REPOSITORY_INVALID")

if __name__ == "__main__":
    unittest.main()
