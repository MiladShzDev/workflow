import base64
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.native_inference import router
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore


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


    def test_check_requires_canonical_provisioned_replay_state_before_fetch(self):
        with tempfile.TemporaryDirectory() as root:
            config = SimpleNamespace(
                trust_store=SimpleNamespace(trust_domain="test-domain"),
                allowed_hosts=frozenset({"runtime.example"}),
                fetch_manifest=Mock(),
            )
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": '{"schema_version":1}',
                "MYAGENT_APP_STATE_ROOT": root,
            }, clear=True), patch(
                "agent.inference.runtime_manifest_fetcher.RuntimeAcquisitionConfig.from_mapping",
                return_value=config,
            ):
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")

            self.assertEqual(response.status_code, 503)
            self.assertEqual(
                response.json()["detail"]["code"],
                "RUNTIME_CATALOG_TRUST_OR_STATE_REJECTED",
            )
            config.fetch_manifest.assert_not_called()
            self.assertFalse(os.path.exists(os.path.join(root, "native-runtime-manifest-replay.json")))
            self.assertFalse(os.path.exists(os.path.join(root, "runtime-security")))

    def test_check_uses_canonical_replay_owner_path_without_creating_legacy_state(self):
        from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner

        with tempfile.TemporaryDirectory() as root:
            owner = RuntimeManifestReplayStateOwner(root, trust_domain="test-domain")
            owner.provision()
            # The loader validates concrete trust-store and replay-store types
            # in its constructor even when load_and_verify is mocked below.
            trust_store = RuntimeManifestTrustStore.from_mapping({
                "schema_version": 1,
                "trust_domain": "test-domain",
                "keys": [{
                    "key_id": "unit-test-key",
                    "algorithm": "Ed25519",
                    "public_key": base64.urlsafe_b64encode(bytes(range(32))).decode("ascii").rstrip("="),
                }],
                "revoked_key_ids": [],
            })
            config = SimpleNamespace(
                trust_store=trust_store,
                allowed_hosts=frozenset({"runtime.example"}),
                fetch_manifest=Mock(
                    return_value=SimpleNamespace(payload=b"{}", envelope={})
                ),
            )
            from agent.inference.runtime_packages import PlatformTarget

            target = PlatformTarget("darwin", "arm64", "cpu", "generic")
            package = SimpleNamespace(
                target=target,
                runtime_id="llama-cpp",
                version="1.0.0",
                os_name="darwin",
                architecture="arm64",
                backend="cpu",
                abi="generic",
                url="https://runtime.example/llama.tar.gz",
                size_bytes=1024,
                sha256="b" * 64,
                minimum_app_version=None,
                license_id="MIT",
                source_url="https://runtime.example/source",
                provenance_url="https://runtime.example/provenance",
                source_revision="a" * 40,
                has_review_metadata=True,
            )
            accepted = SimpleNamespace(
                verified=SimpleNamespace(manifest_sequence=1, payload_sha256="a" * 64),
                packages=SimpleNamespace(packages=[package]),
            )
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": '{"schema_version":1}',
                "MYAGENT_APP_STATE_ROOT": root,
            }, clear=True), patch(
                "agent.inference.runtime_manifest_fetcher.RuntimeAcquisitionConfig.from_mapping",
                return_value=config,
            ), patch(
                "agent.inference.runtime_manifest_loader.TrustedRuntimePackageManifestLoader.load_and_verify",
                return_value=accepted,
            ), patch(
                "agent.inference.runtime_packages.PlatformCapabilityDetector.detect",
                return_value=target,
            ):
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "verified")
            self.assertFalse(response.json()["installation_enabled"])
            self.assertTrue(response.json()["catalog_review_only"])
            self.assertFalse(response.json()["candidates"][0]["installable"])
            self.assertIn(
                "runtime_dependency_schema_incomplete",
                response.json()["candidates"][0]["installability_reason_codes"],
            )
            self.assertTrue(owner.store_path.is_file())
            self.assertFalse(os.path.exists(os.path.join(root, "native-runtime-manifest-replay.json")))
            config.fetch_manifest.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
