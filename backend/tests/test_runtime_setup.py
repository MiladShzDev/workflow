import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.runtime_setup import router


class RuntimeSetupFallbackApiTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)

    def test_diagnostics_never_claims_runtime_ready(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MYAGENT_RUNTIME_ACQUISITION_CONFIG", None)
            response = self.client.get("/api/v1/native-inference/runtime-setup/diagnostics")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["runtime_trust"]["signature_verified"])
        self.assertFalse(payload["runtime_trust"]["artifact_digest_verified"])
        self.assertFalse(payload["runtime_trust"]["real_inference_verified"])
        self.assertFalse(payload["runtime_trust"]["runtime_ready"])
        self.assertFalse(payload["source_build_fallback"]["installable"])
        self.assertEqual(payload["signed_runtime_catalog"]["status"], "not_configured")

    def test_build_tools_install_requires_exact_explicit_consent_shape(self):
        missing = self.client.post("/api/v1/native-inference/runtime/build-tools/install", json={})
        denied = self.client.post(
            "/api/v1/native-inference/runtime/build-tools/install",
            json={"consent_granted": False},
        )
        self.assertEqual(missing.status_code, 422)
        self.assertEqual(denied.status_code, 400)
        self.assertEqual(denied.json()["detail"]["code"], "EXPLICIT_BUILD_TOOLS_CONSENT_REQUIRED")

    def test_source_build_requires_immutable_revision(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime/build/source",
            json={"source_revision": "main", "backend": "cpu", "consent_granted": True},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "IMMUTABLE_SOURCE_REVISION_REQUIRED")

    def test_source_build_requires_explicit_consent(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime/build/source",
            json={
                "source_revision": "a" * 40,
                "backend": "cpu",
                "consent_granted": False,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "EXPLICIT_RUNTIME_BUILD_CONSENT_REQUIRED")

    def test_source_build_candidate_is_not_promoted_without_signed_release(self):
        # The preflight exits before touching the source tree because this test
        # environment does not provide the required build toolchain.
        with patch("api.runtime_setup.shutil.which", return_value=None):
            response = self.client.post(
                "/api/v1/native-inference/runtime/build/source",
                json={
                    "source_revision": "a" * 40,
                    "backend": "cpu",
                    "consent_granted": True,
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "BUILD_TOOLS_MISSING")


if __name__ == "__main__":
    unittest.main()
