import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.native_inference import router


class RuntimeCatalogCheckEndpointTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)

    def test_check_fails_closed_when_release_configuration_is_missing(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.post("/api/v1/native-inference/runtime-catalog/check")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")

    def test_check_fails_closed_when_application_state_root_is_missing(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": '{"schema_version":1}',
                "MYAGENT_APP_STATE_ROOT": "",
            }, clear=True):
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "APP_STATE_ROOT_NOT_CONFIGURED")

    def test_check_rejects_missing_or_unsafe_state_root_without_network_access(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": '{"schema_version":1}',
                "MYAGENT_APP_STATE_ROOT": os.path.join(root, "missing"),
            }, clear=True):
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_CONFIGURATION_INVALID")


if __name__ == "__main__":
    unittest.main()
