from __future__ import annotations

import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.native_inference import router


class LocalModelPackageApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    @staticmethod
    def _zip_bytes():
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("flux/config.json", '{"model_type":"flux"}')
            archive.writestr("flux/weights.safetensors", b"weights")
        return buffer.getvalue()

    def test_imports_package_and_lists_it_without_enabling_generation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            storage = SimpleNamespace(model_root=root)
            client = self._client()
            payload = self._zip_bytes()
            with patch(
                "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ):
                response = client.put(
                    "/api/v1/native-inference/models/packages/import?filename=flux.zip",
                    content=payload,
                    headers={"content-type": "application/zip", "content-length": str(len(payload))},
                )
                self.assertEqual(response.status_code, 201, response.text)
                body = response.json()
                self.assertEqual(body["status"], "imported_digest_verified")
                self.assertFalse(body["generation_enabled"])
                self.assertFalse(body["model_loaded"])
                self.assertFalse(body["source_file_deleted"])
                inventory = client.get("/api/v1/native-inference/models/local-packages")
            self.assertEqual(inventory.status_code, 200)
            packages = inventory.json()["packages"]
            self.assertEqual(len(packages), 1)
            self.assertEqual(packages[0]["package_id"], body["package"]["package_id"])
            self.assertNotIn("files", packages[0])
            self.assertFalse(packages[0]["generation_enabled"])

    def test_rejects_invalid_archive_without_creating_package(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            storage = SimpleNamespace(model_root=root)
            with patch(
                "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ):
                response = self._client().put(
                    "/api/v1/native-inference/models/packages/import?filename=broken.zip",
                    content=b"not a zip",
                    headers={"content-type": "application/zip", "content-length": "9"},
                )
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()["detail"]["code"], "INVALID_MODEL_PACKAGE_ARCHIVE")
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
