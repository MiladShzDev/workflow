import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.local_client_auth import require_local_desktop_client
from api.native_inference import router

ENTRY = {
    "model_id": "org/model@" + "a" * 40,
    "source": {"kind": "hugging_face", "model_id": "org/model", "revision": "a" * 40},
}


class EngineOnlineResolutionApiTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.client = TestClient(app)
        storage = SimpleNamespace(model_root=Path("/models"))
        patches = (
            patch("agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                  return_value=storage),
            patch("api.native_inference._get_hugging_face_download_token", return_value=None),
        )
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def _post(self, model_id, inventory, resolution=None):
        resolve = AsyncMock(return_value=resolution or {
            "status": "resolved", "engine_id": "llama.cpp-cli", "reason_code": "ENGINE_RESOLVED",
        })
        with (
            patch("api.native_inference.list_managed_gguf_models",
                  AsyncMock(return_value={"models": inventory})),
            patch("agent.inference.online_engine_resolution.resolve_engine_online", resolve),
        ):
            return self.client.post(
                "/api/v1/native-inference/models/engine-resolution/online", json={"model_id": model_id}
            ), resolve

    def test_resolves_from_the_server_owned_inventory_entry(self):
        response, resolve = self._post(ENTRY["model_id"], [ENTRY, {"model_id": "other"}])
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["model_id"], ENTRY["model_id"])
        self.assertEqual(body["required_engine_id"], "llama.cpp-cli")
        self.assertEqual(body["engine_resolution"]["status"], "resolved")
        # The repository and revision come from the inventory entry, not the caller.
        self.assertIs(resolve.await_args.args[0], ENTRY)

    def test_rejects_unknown_ambiguous_and_invalid_references(self):
        self.assertEqual(self._post("missing", [ENTRY])[0].status_code, 404)
        self.assertEqual(self._post(ENTRY["model_id"], [ENTRY, dict(ENTRY)])[0].status_code, 409)
        self.assertEqual(self._post("   ", [ENTRY])[0].status_code, 422)
        extra = self.client.post(
            "/api/v1/native-inference/models/engine-resolution/online",
            json={"model_id": "x", "repo_id": "evil/repo"},
        )
        self.assertEqual(extra.status_code, 422)


if __name__ == "__main__":
    unittest.main()
