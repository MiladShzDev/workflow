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


if __name__ == "__main__":
    unittest.main()
