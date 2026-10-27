import base64
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.native_inference import (
    _runtime_capability_rejection_reasons,
    _runtime_target_rejection_reasons,
    router,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore


class RuntimeTargetRejectionReasonTests(unittest.TestCase):
    def test_reports_each_exact_target_mismatch(self):
        target = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            backend="metal",
            abi="macos-arm64",
        )
        package = SimpleNamespace(
            os_name="windows",
            architecture="x86_64",
            backend="cuda",
            abi="windows-x64",
        )

        self.assertEqual(
            _runtime_target_rejection_reasons(target, package),
            [
                "operating_system_mismatch",
                "cpu_architecture_mismatch",
                "execution_backend_unavailable",
                "runtime_abi_mismatch",
            ],
        )

    def test_unknown_device_target_fails_closed_with_reason(self):
        package = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            backend="cpu",
            abi="generic",
        )
        self.assertEqual(
            _runtime_target_rejection_reasons(None, package),
            ["device_target_unavailable"],
        )

    def test_exact_target_has_no_rejection_reasons(self):
        target = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            backend="cpu",
            abi="generic",
        )
        package = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            backend="cpu",
            abi="generic",
        )
        self.assertEqual(_runtime_target_rejection_reasons(target, package), [])

    def test_unprobed_gpu_or_cpu_feature_capability_is_rejected(self):
        target = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            backend="cpu",
            abi="generic",
        )
        package = SimpleNamespace(required_capabilities=("metal", "avx2"))
        self.assertEqual(
            _runtime_capability_rejection_reasons(target, package),
            ["required_capability_unverified"],
        )

    def test_declared_cpu_capability_is_accepted_for_cpu_target(self):
        target = SimpleNamespace(
            os_name="windows",
            architecture="x86_64",
            backend="cpu",
            abi="generic",
        )
        package = SimpleNamespace(required_capabilities=("cpu",))
        self.assertEqual(_runtime_capability_rejection_reasons(target, package), [])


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

    def test_check_fails_closed_when_bundled_config_is_empty(self):
        # The macOS release resource currently contains "{}". It must not be
        # interpreted as usable release configuration or trigger a network fetch.
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}",
                "MYAGENT_APP_STATE_ROOT": root,
            }, clear=True):
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_CATALOG_CONFIGURATION_INVALID",
        )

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
            from agent.inference.runtime_packages import PlatformTarget, RuntimePackage

            target = PlatformTarget("darwin", "arm64", "cpu", "generic")
            package = RuntimePackage(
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
                "agent.inference.runtime_packages.PlatformCapabilityDetector.detect_profile",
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


    def test_v2_catalog_preserves_dependencies_but_never_marks_candidate_installable(self):
        from agent.inference.runtime_manifest_contract import RuntimeManifestContract
        from agent.inference.runtime_manifest_v2_dependencies import resolve_required_dependency_closure
        from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner

        with tempfile.TemporaryDirectory() as root:
            owner = RuntimeManifestReplayStateOwner(root, trust_domain="test-domain")
            owner.provision()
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
            target = SimpleNamespace(
                os_name="darwin", architecture="arm64", backend="cpu", abi="generic"
            )

            def package_document(runtime_id, version, dependencies, required_capabilities):
                return {
                    "runtime_id": runtime_id,
                    "version": version,
                    "release_id": f"release-{runtime_id}",
                    "os": "darwin",
                    "architecture": "arm64",
                    "backend": "cpu",
                    "abi": "generic",
                    "minimum_app_version": "1.0.0",
                    "artifact_url": f"https://runtime.example/{runtime_id}.zip",
                    "license_id": "MIT",
                    "source_url": "https://runtime.example/source",
                    "source_revision": "a" * 40,
                    "provenance_url": "https://runtime.example/provenance",
                    "archive": {
                        "format": "zip",
                        "size_bytes": 1024,
                        "sha256": "a" * 64,
                        "unpacked_size_bytes": 2048,
                        "max_entries": 100,
                        "allow_symlinks": False,
                    },
                    "entrypoint": {"path": "bin/runtime", "kind": "native_executable"},
                    "resources": {
                        "minimum_ram_bytes": 1024,
                        "download_bytes": 1024,
                        "unpacked_bytes": 2048,
                        "rollback_reserve_bytes": 1024,
                    },
                    "dependencies": dependencies,
                    "required_capabilities": required_capabilities,
                }

            contract = RuntimeManifestContract.from_dict({
                "schema_version": 2,
                "packages": [
                    package_document("runtime-base", "2.0.0", [], ["unverified-base-feature"]),
                    package_document("runtime-main", "3.1.0", [{
                        "runtime_id": "runtime-base",
                        "version": "2.0.0",
                        "required": True,
                    }], ["cpu"]),
                ],
            }, allowed_hosts={"runtime.example"})
            closure = resolve_required_dependency_closure(
                contract,
                runtime_id="runtime-main",
                target=("darwin", "arm64", "cpu", "generic"),
            )
            self.assertEqual([item.runtime_id for item in closure], ["runtime-base", "runtime-main"])

            accepted = SimpleNamespace(
                verified=SimpleNamespace(manifest_sequence=7, payload_sha256="b" * 64),
                contract=contract,
            )
            config = SimpleNamespace(
                trust_store=trust_store,
                allowed_hosts=frozenset({"runtime.example"}),
                fetch_manifest=Mock(
                    return_value=SimpleNamespace(payload=b'{"schema_version":2}', envelope={})
                ),
            )
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": '{"schema_version":1}',
                "MYAGENT_APP_STATE_ROOT": root,
            }, clear=True), patch(
                "agent.inference.runtime_manifest_fetcher.RuntimeAcquisitionConfig.from_mapping",
                return_value=config,
            ), patch(
                "agent.inference.runtime_manifest_v2_loader.TrustedRuntimeManifestV2Loader.load_and_verify",
                return_value=accepted,
            ), patch(
                "api.native_inference.SystemProfiler.profile_system",
                return_value=SimpleNamespace(available_ram_bytes=8 * 1024**3),
            ), patch(
                "agent.inference.runtime_packages.PlatformCapabilityDetector.detect_profile",
                return_value=target,
            ):
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")

            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(body["manifest_schema_version"], 2)
            self.assertFalse(body["installation_enabled"])
            self.assertTrue(body["catalog_review_only"])
            self.assertFalse(body["download_started"])
            self.assertFalse(body["installation_started"])
            self.assertEqual(body["candidates"], [])
            rejected = {item["runtime_id"]: item for item in body["rejected_candidates"]}
            self.assertIn("runtime_adapter_not_supported", rejected["runtime-main"]["reason_codes"])
            self.assertIn("required_capability_unverified", rejected["runtime-base"]["reason_codes"])
            config.fetch_manifest.assert_called_once_with()


    def test_check_rejects_duplicate_schema_version_before_loader_dispatch(self):
        from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner

        with tempfile.TemporaryDirectory() as root:
            owner = RuntimeManifestReplayStateOwner(root, trust_domain="test-domain")
            owner.provision()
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
                fetch_manifest=Mock(return_value=SimpleNamespace(
                    payload=b'{"schema_version":1,"schema_version":2}',
                    envelope={},
                )),
            )
            with patch.dict(os.environ, {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": '{"schema_version":1}',
                "MYAGENT_APP_STATE_ROOT": root,
            }, clear=True), patch(
                "agent.inference.runtime_manifest_fetcher.RuntimeAcquisitionConfig.from_mapping",
                return_value=config,
            ), patch(
                "agent.inference.runtime_manifest_loader.TrustedRuntimePackageManifestLoader.load_and_verify"
            ) as legacy_loader, patch(
                "agent.inference.runtime_manifest_v2_loader.TrustedRuntimeManifestV2Loader.load_and_verify"
            ) as v2_loader:
                response = self.client.post("/api/v1/native-inference/runtime-catalog/check")

            self.assertEqual(response.status_code, 503)
            self.assertEqual(
                response.json()["detail"]["code"],
                "RUNTIME_CATALOG_TRUST_OR_STATE_REJECTED",
            )
            legacy_loader.assert_not_called()
            v2_loader.assert_not_called()
            config.fetch_manifest.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
