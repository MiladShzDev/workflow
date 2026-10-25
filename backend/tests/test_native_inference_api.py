import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime import RuntimeRegistry
from api.native_inference import router


class NativeInferenceStatusTests(unittest.TestCase):
    def test_status_reports_runtime_unavailable_without_enabling_acquisition(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)

        response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["runtime"]["supported"])
        self.assertEqual(data["runtime"]["reason_code"], "RUNTIME_NOT_INSTALLED")
        self.assertFalse(data["generation_enabled"])
        self.assertFalse(data["runtime_acquisition_enabled"])
        self.assertIn("total_ram_bytes", data["system"])

    def test_status_fails_closed_when_registry_missing(self):
        app = FastAPI()
        app.include_router(router)

        response = TestClient(app, raise_server_exceptions=False).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 500)



    def test_hugging_face_review_returns_metadata_only(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService

        reviewed = {
            "repo_id": "org/model",
            "revision": "a" * 40,
            "filename": "model.gguf",
            "expected_sha256": "b" * 64,
            "license_id": "apache-2.0",
            "review_metadata_complete": True,
            "download_started": False,
            "generation_enabled": False,
        }
        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.return_value = reviewed
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), reviewed)
        review.assert_awaited_once_with("org/model", "a" * 40, "model.gguf")

    def test_hugging_face_review_maps_service_failure_to_502(self):
        from agent.inference.hugging_face_review import (
            HuggingFaceMetadataReviewService,
            HuggingFaceReviewError,
        )

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.side_effect = HuggingFaceReviewError("upstream unavailable")
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"]["code"], "HUGGING_FACE_REVIEW_FAILED")

    def test_hugging_face_review_requires_query_parameters(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review"
            )

        self.assertEqual(response.status_code, 422)
        review.assert_not_awaited()


class LocalGGUFInferenceApiTests(unittest.TestCase):
    def test_generate_gguf_returns_model_response(self):
        from agent.inference.gguf_inference import GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        expected = {
            "status": "completed",
            "model_id": "model.gguf",
            "model_path": "/tmp/model.gguf",
            "model_size_bytes": 100,
            "response": "hello",
            "generation_enabled": True,
            "model_loaded": True,
            "runtime_id": "llama.cpp-cli",
            "runtime_acquisition_enabled": False,
            "max_tokens": 512,
        }
        with patch.object(GGUFInferenceService, "generate", new_callable=AsyncMock) as generate:
            generate.return_value = expected
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        generate.assert_awaited_once_with(
            model_path="/tmp/model.gguf", prompt="hello", max_tokens=512
        )

    def test_generate_gguf_rejects_missing_fields(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        response = TestClient(app).post(
            "/api/v1/native-inference/gguf/generate", json={"prompt": "hello"}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_GGUF_INFERENCE_REQUEST")

    def test_generate_gguf_maps_runtime_missing_to_service_unavailable(self):
        from agent.inference.gguf_inference import GGUFInferenceError, GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        with patch.object(GGUFInferenceService, "generate", new_callable=AsyncMock) as generate:
            generate.side_effect = GGUFInferenceError("llama_cpp_runtime_not_configured")
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "LLAMA_CPP_RUNTIME_NOT_CONFIGURED")


class RuntimeCatalogConfigurationTests(unittest.TestCase):
    def test_catalog_check_fails_closed_when_config_is_missing(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post("/api/v1/native-inference/runtime-catalog/check")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")

    def test_catalog_check_fails_closed_when_config_is_invalid(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(
            os.environ,
            {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}",
                "MYAGENT_APP_STATE_ROOT": "/tmp",
            },
            clear=True,
        ):
            response = TestClient(app).post("/api/v1/native-inference/runtime-catalog/check")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_CATALOG_CONFIGURATION_INVALID",
        )


class ManagedGGUFModelInventoryTests(unittest.TestCase):
    def test_lists_only_regular_gguf_files_from_managed_store(self):
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / 'models'
            models.mkdir()
            (models / 'downloaded.gguf').write_bytes(b'gguf')
            (models / 'ignore.bin').write_bytes(b'other')
            try:
                (models / 'linked.gguf').symlink_to(models / 'downloaded.gguf')
            except OSError:
                pass
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {'MYAGENT_APP_STATE_ROOT': str(root)}, clear=True):
                response = TestClient(app).get('/api/v1/native-inference/models')
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual([item['model_id'] for item in payload['models']], ['downloaded.gguf'])
            self.assertEqual(payload['models'][0]['size_bytes'], 4)
            self.assertFalse(payload['generation_enabled'])

    def test_model_inventory_fails_closed_without_storage_root(self):
        import os
        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).get('/api/v1/native-inference/models')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['detail']['code'], 'APPLICATION_STATE_ROOT_UNAVAILABLE')


class RuntimeInstallApiGateTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_runtime_install_requires_explicit_consent(self):
        import os

        client = self._client()
        with patch.dict(os.environ, {}, clear=True):
            response = client.post("/api/v1/native-inference/runtime/install", json={
                "runtime_id": "llama.cpp-cli",
                "version": "1.0.0",
                "candidate_fingerprint": "a" * 64,
                "consent_granted": False,
            })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "EXPLICIT_RUNTIME_CONSENT_REQUIRED")

    def test_runtime_install_fails_closed_without_trusted_catalog_config(self):
        import os

        client = self._client()
        with patch.dict(os.environ, {}, clear=True):
            response = client.post("/api/v1/native-inference/runtime/install", json={
                "runtime_id": "llama.cpp-cli",
                "version": "1.0.0",
                "candidate_fingerprint": "a" * 64,
                "consent_granted": True,
            })
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")



class RuntimeSecuritySetupApiTests(unittest.TestCase):
    def test_runtime_security_setup_requires_explicit_consent(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post(
                "/api/v1/native-inference/runtime/security/setup",
                json={"consent_granted": False},
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"]["code"],
            "EXPLICIT_RUNTIME_SECURITY_SETUP_CONSENT_REQUIRED",
        )

    def test_runtime_security_setup_requires_trusted_configuration(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post(
                "/api/v1/native-inference/runtime/security/setup",
                json={"consent_granted": True},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")


if __name__ == "__main__":
    unittest.main()
