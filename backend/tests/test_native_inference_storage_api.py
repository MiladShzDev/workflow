import os
import tempfile
import unittest
from pathlib import Path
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
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}):
                response = self._client().get("/api/v1/native-inference/storage/status")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["setup_required"])
            self.assertFalse((root / "runtimes").exists())
            self.assertFalse((root / "models").exists())

    def test_explicit_setup_creates_managed_storage_without_installing_runtime(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            root.mkdir(mode=0o700)
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}):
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


if __name__ == "__main__":
    unittest.main()
