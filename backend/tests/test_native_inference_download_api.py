import os
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.model_artifact_downloader import ModelArtifactDownloadError, HuggingFaceModelArtifactDownloader
from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService
from api.native_inference import router


class NativeInferenceModelDownloadApiTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.payload = {"repo_id": "org/model", "revision": "a" * 40,
                        "filename": "model.gguf", "expected_sha256": "b" * 64,
                        "consent_granted": True}
        self.path = "/api/v1/native-inference/hugging-face/download"

    def _configured_model_store(self, root: Path) -> dict[str, str]:
        """Build the current app-managed storage contract for download-route tests."""
        (root / "models").mkdir()
        return {"MYAGENT_APP_STATE_ROOT": str(root)}

    def test_requires_explicit_consent(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.post(self.path, json={**self.payload, "consent_granted": False})
        self.assertEqual(response.status_code, 400)

    def test_fails_closed_without_model_store(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.post(self.path, json=self.payload)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_STORE_NOT_CONFIGURED")

    def test_fails_closed_when_model_directory_is_not_ready(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(
                os.environ, {"MYAGENT_APP_STATE_ROOT": temp}, clear=True
            ):
                response = self.client.post(self.path, json=self.payload)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_STORE_NOT_READY")

    def test_rejects_unknown_request_fields(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.post(self.path, json={**self.payload, "extra": "no"})
        self.assertEqual(response.status_code, 422)

    def test_delegates_explicit_download(self):
        with tempfile.TemporaryDirectory() as temp:
            expected = {"status": "downloaded_and_digest_verified", "generation_enabled": False}
            with patch.dict(os.environ, self._configured_model_store(Path(temp)), clear=True):
                with patch.object(HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock) as review:
                    review.return_value = {"review_metadata_complete": True, "expected_sha256": "b" * 64}
                    with patch.object(HuggingFaceModelArtifactDownloader, "download", new_callable=AsyncMock) as download:
                        download.return_value = expected
                        response = self.client.post(self.path, json=self.payload)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), expected)
            download.assert_awaited_once_with(
                repo_id="org/model", revision="a" * 40, filename="model.gguf",
                expected_sha256="b" * 64, model_store_root=(Path(temp) / "models").resolve(strict=True), consent_granted=True)

    def test_rejects_digest_not_confirmed_by_reviewed_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, self._configured_model_store(Path(temp)), clear=True):
                with patch.object(HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock) as review:
                    review.return_value = {"review_metadata_complete": True, "expected_sha256": "c" * 64}
                    with patch.object(HuggingFaceModelArtifactDownloader, "download", new_callable=AsyncMock) as download:
                        response = self.client.post(self.path, json=self.payload)
                        download.assert_not_awaited()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_DIGEST_NOT_CONFIRMED_BY_SOURCE_METADATA")

    def test_rejects_incomplete_review_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, self._configured_model_store(Path(temp)), clear=True):
                with patch.object(HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock) as review:
                    review.return_value = {"review_metadata_complete": False, "expected_sha256": None}
                    with patch.object(HuggingFaceModelArtifactDownloader, "download", new_callable=AsyncMock) as download:
                        response = self.client.post(self.path, json=self.payload)
                        download.assert_not_awaited()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_DIGEST_NOT_CONFIRMED_BY_SOURCE_METADATA")

    def test_maps_download_rejection(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, self._configured_model_store(Path(temp)), clear=True):
                with patch.object(HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock) as review:
                    review.return_value = {"review_metadata_complete": True, "expected_sha256": "b" * 64}
                    with patch.object(HuggingFaceModelArtifactDownloader, "download", new_callable=AsyncMock) as download:
                        download.side_effect = ModelArtifactDownloadError("model_artifact_digest_mismatch")
                        response = self.client.post(self.path, json=self.payload)
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_ARTIFACT_DIGEST_MISMATCH")


if __name__ == "__main__":
    unittest.main()
