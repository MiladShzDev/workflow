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
        self.discovery_result = RuntimeDiscoveryResult(
            results=({
                "runtime_id": "github:ollama/ollama",
                "name": "Ollama",
                "source_url": "https://github.com/ollama/ollama",
                "source_verified": True,
                "installable": False,
            },),
            source_status={"github_official_projects": "available"},
        )

    @staticmethod
    def _inventory_item(
        *,
        source_kind="hugging_face",
        model_id="org/gemma",
        revision="a" * 40,
        artifact_id="model.gguf",
        task=None,
        architecture="gemma3",
        storage_kind="managed_model_store",
        path=None,
    ):
        inventory_id = f"{source_kind}:{model_id}"
        if revision:
            inventory_id += f"@{revision}"
        if artifact_id:
            inventory_id += f"#{artifact_id}"
        return {
            "inventory_id": inventory_id,
            "source": {
                "kind": source_kind,
                "model_id": model_id,
                "revision": revision,
                "artifact_id": artifact_id,
                "trust_tier": "user_supplied",
            },
            "storage": {
                "kind": storage_kind,
                "artifact": {
                    "kind": "ollama_daemon_model" if source_kind == "ollama" else "managed_file",
                    "path": path,
                    "model_name": model_id if source_kind == "ollama" else None,
                },
            },
            "model": {
                "format": "gguf",
                "architecture": architecture,
                "task": task,
                "size_bytes": 4096,
            },
            "inspection": {
                "status": "not_inspected",
                "reason_code": "SOURCE_METADATA_ONLY",
            },
            "metadata": {"architecture": architecture} if architecture else {},
            "lifecycle": {"present": True, "ready": False, "generation_enabled": False},
        }

    def _get_inventory(self, item, *, ollama_status="available"):
        return {
            "schema_version": 1,
            "models": [item],
            "providers": {
                "hugging_face": {"status": "available"},
                "ollama": {"status": ollama_status},
            },
            "generation_enabled": False,
        }

    def test_search_works_when_hugging_face_model_task_is_unknown(self):
        item = self._inventory_item()
        with (
            patch(
                "api.native_inference.list_unified_model_inventory",
                new=AsyncMock(return_value=self._get_inventory(item)),
            ),
            patch(
                "api.runtime_discovery.RuntimeDiscoveryService.search",
                new=AsyncMock(return_value=self.discovery_result),
            ),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={
                    "model_id": "org/gemma",
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
            )
        self.assertEqual(response.status_code, 200)
        context = response.json()["model_context"]
        self.assertEqual(context["source_kind"], "hugging_face")
        self.assertEqual(context["model_id"], "org/gemma")
        self.assertEqual(context["task_status"], "unknown")
        self.assertEqual(context["architecture"], "gemma3")
        self.assertEqual(context["metadata"]["architecture"], "gemma3")
        self.assertEqual(response.json()["results"][0]["name"], "Ollama")
        self.assertTrue(response.json()["installation_policy"]["discovery_is_read_only"])

    def test_ollama_only_model_reaches_runtime_discovery_with_source_identity(self):
        digest = "sha256:" + "b" * 64
        item = self._inventory_item(
            source_kind="ollama",
            model_id="qwen2.5:7b",
            revision=digest,
            artifact_id=None,
            task=None,
            architecture=None,
            storage_kind="ollama_daemon",
        )
        with (
            patch(
                "api.native_inference.list_unified_model_inventory",
                new=AsyncMock(return_value=self._get_inventory(item)),
            ),
            patch(
                "api.runtime_discovery.RuntimeDiscoveryService.search",
                new=AsyncMock(return_value=self.discovery_result),
            ),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={
                    "model_id": "qwen2.5:7b",
                    "source_kind": "ollama",
                    "revision": digest,
                },
            )
        self.assertEqual(response.status_code, 200)
        context = response.json()["model_context"]
        self.assertEqual(context["source_kind"], "ollama")
        self.assertEqual(context["model_id"], "qwen2.5:7b")
        self.assertEqual(context["revision"], digest)
        self.assertIsNone(context["task"])
        self.assertEqual(context["task_status"], "unknown")
        self.assertEqual(context["format"], "gguf")

    def test_unavailable_ollama_is_reported_without_hiding_as_stale_model(self):
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new=AsyncMock(return_value=self._get_inventory(
                self._inventory_item(source_kind="hugging_face"),
                ollama_status="unavailable",
            )),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={"model_id": "qwen2.5:7b", "source_kind": "ollama"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "OLLAMA_DISCOVERY_UNAVAILABLE")

    def test_stale_model_reference_is_rejected(self):
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new=AsyncMock(return_value=self._get_inventory(self._inventory_item())),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={"model_id": "org/deleted-model", "source_kind": "hugging_face"},
            )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_REFERENCE_STALE_OR_NOT_FOUND")

    def test_task_must_match_canonical_inventory_metadata(self):
        item = self._inventory_item(task="text-generation")
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new=AsyncMock(return_value=self._get_inventory(item)),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={
                    "model_id": "org/gemma",
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                    "task": "image_generation",
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_TASK_MISMATCH")

    def test_ambiguous_model_reference_requires_revision_or_artifact(self):
        first = self._inventory_item()
        second = self._inventory_item(revision="c" * 40)
        inventory = self._get_inventory(first)
        inventory["models"].append(second)
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new=AsyncMock(return_value=inventory),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/search",
                params={"model_id": "org/gemma", "source_kind": "hugging_face"},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_REFERENCE_AMBIGUOUS")

    def test_main_app_registers_runtime_discovery_route(self):
        from main import app

        self.assertIn(
            "/api/v1/native-inference/runtime-discovery/search",
            app.openapi()["paths"],
        )

    def test_query_length_is_bounded_by_api_contract(self):
        response = self.client.get(
            "/api/v1/native-inference/runtime-discovery/search",
            params={
                "model_id": "model.gguf",
                "source_kind": "local_file",
                "q": "x" * 101,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_task_identifier_is_validated(self):
        response = self.client.get(
            "/api/v1/native-inference/runtime-discovery/search",
            params={
                "model_id": "org/gemma",
                "source_kind": "hugging_face",
                "task": "../text",
            },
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

    def test_upstream_asset_acquisition_requires_explicit_consent(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-discovery/releases/acquire",
            params={"repository": "ggml-org/llama.cpp"},
            json={"consent": False},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_UPSTREAM_CONSENT_REQUIRED",
        )

    def test_upstream_acquisition_requires_exact_review_fingerprint(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-discovery/releases/acquire",
            params={"repository": "ggml-org/llama.cpp"}, json={"consent": True},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_UPSTREAM_REVIEW_REQUIRED")

    def test_upstream_acquisition_rejects_malformed_review_fingerprint(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-discovery/releases/acquire",
            params={"repository": "ggml-org/llama.cpp"},
            json={"consent": True, "review_fingerprint": "not-a-digest"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_UPSTREAM_REVIEW_REQUIRED")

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
