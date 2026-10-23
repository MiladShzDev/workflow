import unittest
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


if __name__ == "__main__":
    unittest.main()
