import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime import RuntimeRegistry
from api.native_inference import router


class ManagedInferenceStorageApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        return TestClient(app)

    def test_status_does_not_create_storage(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            root.mkdir(mode=0o700)
            home = Path(temporary) / "home"
            home.mkdir()
            env = {"MYAGENT_APP_STATE_ROOT": str(root), "HOME": str(home),
                   "XDG_CONFIG_HOME": str(home / ".config")}
            with patch.dict(os.environ, env, clear=True):
                response = self._client().get("/api/v1/native-inference/storage/status")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["setup_required"])
            self.assertFalse((root / "runtimes").exists())
            self.assertFalse((root / "models").exists())

    def test_explicit_setup_creates_managed_storage_without_installing_runtime(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            root.mkdir(mode=0o700)
            home = Path(temporary) / "home"
            home.mkdir()
            env = {"MYAGENT_APP_STATE_ROOT": str(root), "HOME": str(home),
                   "XDG_CONFIG_HOME": str(home / ".config")}
            with patch.dict(os.environ, env, clear=True):
                response = self._client().post("/api/v1/native-inference/storage/setup")
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(body["status"], "storage_ready")
            self.assertFalse(body["setup_required"])
            self.assertFalse(body["runtime_downloaded"])
            self.assertFalse(body["runtime_installed"])
            self.assertFalse(body["runtime_activated"])
            self.assertTrue((root / "runtimes").is_dir())
            self.assertTrue((root / "models").is_dir())

    def test_storage_path_update_persists_and_does_not_move_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            home.mkdir()
            target = Path(temporary) / "chosen-model-storage"
            target.mkdir()
            sentinel = target / "existing.gguf"
            sentinel.write_bytes(b"existing-model")
            env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config")}
            with patch.dict(os.environ, env, clear=True):
                client = self._client()
                response = client.post("/api/v1/native-inference/storage/path", json={"app_state_root": str(target)})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["app_state_root"], str(target.resolve()))
                self.assertFalse(response.json()["files_moved"])
                status = client.get("/api/v1/native-inference/storage/status")
            self.assertEqual(status.status_code, 200)
            self.assertEqual(status.json()["model_root"], str(target.resolve() / "models"))
            self.assertEqual(sentinel.read_bytes(), b"existing-model")

    def test_model_and_runtime_locations_are_independent(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            home = base / "home"
            home.mkdir()
            state = base / "state"
            state.mkdir(mode=0o700)
            models = base / "models"
            runtimes = base / "runtimes"
            models.mkdir(mode=0o700)
            runtimes.mkdir(mode=0o700)
            env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                   "MYAGENT_APP_STATE_ROOT": str(state)}
            with patch.dict(os.environ, env, clear=True):
                client = self._client()
                a = client.post("/api/v1/native-inference/storage/location", json={"model_root": str(models)})
                b = client.post("/api/v1/native-inference/storage/location", json={"runtime_root": str(runtimes)})
                self.assertEqual(a.status_code, 200, a.text)
                self.assertEqual(b.status_code, 200, b.text)
                status = client.get("/api/v1/native-inference/storage/status").json()
            self.assertEqual(status["model_root"], str(models.resolve()))
            self.assertEqual(status["runtime_root"], str(runtimes.resolve()))
            self.assertFalse(a.json()["files_moved"])
            self.assertFalse(b.json()["files_moved"])

    def test_storage_location_rejects_multiple_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            response = self._client().post(
                "/api/v1/native-inference/storage/location",
                json={"model_root": temporary, "runtime_root": temporary},
            )
        self.assertEqual(response.status_code, 422)

    def test_storage_path_update_rejects_missing_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            home.mkdir()
            env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config")}
            with patch.dict(os.environ, env, clear=True):
                response = self._client().post(
                    "/api/v1/native-inference/storage/path",
                    json={"app_state_root": str(Path(temporary) / "missing")},
                )
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()["detail"]["code"], "STORAGE_PATH_NOT_WRITABLE")

    def test_storage_path_update_rejects_environment_override(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}):
                response = self._client().post("/api/v1/native-inference/storage/path", json={"app_state_root": str(root)})
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json()["detail"]["code"], "STORAGE_PATH_ENVIRONMENT_OVERRIDE")

    def test_setup_fails_closed_when_application_root_missing(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self._client().post("/api/v1/native-inference/storage/setup")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "APPLICATION_STATE_ROOT_UNAVAILABLE")



class LocalGGUFImportApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_imports_inspected_gguf_without_enabling_generation_or_deleting_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "models").mkdir()
            payload = b"test-gguf-stream"
            metadata = SimpleNamespace(version=3, tensor_count=10, metadata_kv_count=12, architecture="llama", model_name="Test model", context_length=4096, block_count=8, embedding_length=128)
            with (
                patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True),
                patch("agent.inference.local_model_importer.GGUFMetadataParser.parse", return_value=metadata) as parse,
            ):
                response = self._client().put("/api/v1/native-inference/models/import?filename=test-model.gguf", content=payload, headers={"content-type": "application/octet-stream"})
            self.assertEqual(response.status_code, 201, response.text)
            self.assertTrue(str(parse.call_args.args[0]).endswith(".partial.gguf"))
            result = response.json()
            self.assertEqual(result["status"], "imported_and_inspected")
            self.assertEqual(result["model"]["source_kind"], "local_file")
            self.assertEqual(result["model"]["size_bytes"], len(payload))
            self.assertFalse(result["generation_enabled"])
            self.assertFalse(result["model_loaded"])
            self.assertFalse(result["source_file_deleted"])
            self.assertEqual((root / "models" / "test-model.gguf").read_bytes(), payload)

    def test_rejects_path_like_filename(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "models").mkdir()
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True):
                response = self._client().put("/api/v1/native-inference/models/import?filename=..%2Foutside.gguf", content=b"not-a-model")
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()["detail"]["code"], "INVALID_MODEL_FILENAME")
            self.assertEqual(list((root / "models").iterdir()), [])

    def test_rejects_existing_destination_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / "models"
            models.mkdir()
            existing = models / "existing.gguf"
            existing.write_bytes(b"keep-me")
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True):
                response = self._client().put("/api/v1/native-inference/models/import?filename=existing.gguf", content=b"replacement")
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json()["detail"]["code"], "MODEL_ALREADY_EXISTS")
            self.assertEqual(existing.read_bytes(), b"keep-me")


if __name__ == "__main__":
    unittest.main()
