from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.runtime_packages import PlatformTarget
from scripts.runtime_batch06_preflight import (
    RuntimeBatch06PreflightError,
    _read_bundled_config,
    verify_runtime_batch06_preflight,
)

_DEFAULT_PROBE_POLICY = object()


class RuntimeBatch06PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / "MyAgent.app"
        self.resources = self.bundle / "Contents" / "Resources"
        self.resources.mkdir(parents=True)
        self.config_path = self.resources / "runtime-acquisition-config.json"
        self.config_path.write_text('{"release":"fixture"}', encoding="utf-8")
        self.state_root = self.root / "app-state"
        self.state_root.mkdir()
        self.target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        signature_patch = patch(
            "scripts.runtime_batch06_preflight.subprocess.run",
            return_value=SimpleNamespace(returncode=0),
        )
        self.signature_run = signature_patch.start()
        self.addCleanup(signature_patch.stop)

    def _run_with_release_fixtures(self, *, probe_policy=_DEFAULT_PROBE_POLICY):
        config = SimpleNamespace(
            trust_store=SimpleNamespace(
                trust_domain="fixture-trust-domain",
                create_verifier=lambda: SimpleNamespace(
                    verify=lambda *_args, **_kwargs: SimpleNamespace(
                        manifest_sequence=12,
                        payload_sha256="a" * 64,
                    )
                ),
            ),
            allowed_hosts=frozenset({"runtime.example.test"}),
            fetch_manifest=lambda: SimpleNamespace(payload=b"{}", envelope={}),
        )
        replay_store = SimpleNamespace(load=lambda: object())
        owner = SimpleNamespace(open_existing=lambda: replay_store)
        package = SimpleNamespace(probe_policy=probe_policy)
        candidate = SimpleNamespace(
            review_metadata_complete=True,
            dependency_closure=(package,),
        )
        resolution = SimpleNamespace(candidates=(candidate,))
        profile = SimpleNamespace(os_name="Darwin", architecture="arm64")

        with (
            patch(
                "scripts.runtime_batch06_preflight."
                "RuntimeAcquisitionConfig.from_mapping",
                return_value=config,
            ),
            patch(
                "scripts.runtime_batch06_preflight.RuntimeManifestReplayStateOwner",
                return_value=owner,
            ) as owner_factory,
            patch(
                "scripts.runtime_batch06_preflight."
                "RuntimeManifestContract.from_json_bytes",
                return_value=object(),
            ),
            patch(
                "scripts.runtime_batch06_preflight.SystemProfiler.profile_system",
                return_value=profile,
            ),
            patch(
                "scripts.runtime_batch06_preflight.SystemProfiler._metal_support",
                return_value=True,
            ),
            patch(
                "scripts.runtime_batch06_preflight."
                "PlatformCapabilityDetector.detect_profile",
                return_value=self.target,
            ),
            patch(
                "scripts.runtime_batch06_preflight."
                "TrustedRuntimeCatalogResolver.resolve",
                return_value=resolution,
            ),
        ):
            result = verify_runtime_batch06_preflight(
                app_bundle=self.bundle,
                app_state_root=self.state_root,
                app_version="1.0.0",
            )
        owner_factory.assert_called_once_with(
            self.state_root.resolve(strict=True),
            trust_domain="fixture-trust-domain",
        )
        return result

    def test_verified_release_inputs_report_policy_and_keep_other_gates_open(self):
        result = self._run_with_release_fixtures()

        self.assertEqual(result["status"], "release_policy_inputs_verified")
        self.assertFalse(result["runtime_acquisition_enabled"])
        self.assertFalse(result["state_mutated"])
        self.assertEqual(result["manifest_sequence"], 12)
        self.assertEqual(result["signed_probe_policy_package_count"], 1)
        self.assertEqual(
            result["app_bundle_code_signature"],
            "verified_integrity_not_team_identity_or_notarization",
        )
        self.assertEqual(
            result["runtime_artifact_bytes"],
            "not_checked_by_this_preflight",
        )
        self.assertEqual(
            result["runtime_probe_execution"],
            "not_checked_by_this_preflight",
        )
        self.assertEqual(
            result["macos_hard_memory_isolation"],
            "not_provided_on_darwin",
        )
        self.assertFalse(result["managed_runtime_inference_routing"])
        self.assertEqual(
            result["batch06_acceptance"],
            "pending_packaged_install_probe_rollback_and_inference",
        )

    def test_invalid_app_bundle_code_signature_fails_closed(self):
        self.signature_run.return_value = SimpleNamespace(returncode=1)
        with self.assertRaisesRegex(
            RuntimeBatch06PreflightError,
            "runtime_release_app_bundle_signature_invalid",
        ):
            self._run_with_release_fixtures()

    def test_missing_signed_probe_policy_fails_closed(self):
        with self.assertRaisesRegex(
            RuntimeBatch06PreflightError,
            "runtime_release_signed_probe_policy_missing",
        ):
            self._run_with_release_fixtures(probe_policy=None)

    def test_empty_bundled_config_is_rejected(self):
        self.config_path.write_text("{}", encoding="utf-8")
        with (
            patch(
                "scripts.runtime_batch06_preflight.RuntimeAcquisitionConfig.from_mapping",
                side_effect=ValueError("empty release config"),
            ),
            self.assertRaisesRegex(
                RuntimeBatch06PreflightError,
                "runtime_release_config_invalid",
            ),
        ):
            verify_runtime_batch06_preflight(
                app_bundle=self.bundle,
                app_state_root=self.state_root,
                app_version="1.0.0",
            )

    def test_missing_app_state_root_fails_before_replay_access(self):
        # Supply a syntactically valid release config so this regression reaches
        # the app-state boundary instead of failing at config parsing.
        self.config_path.write_text("{}", encoding="utf-8")
        with (
            patch(
                "scripts.runtime_batch06_preflight.RuntimeAcquisitionConfig.from_mapping",
                return_value=SimpleNamespace(
                    trust_store=SimpleNamespace(
                        trust_domain="fixture-release-trust-domain"
                    )
                ),
            ),
            self.assertRaisesRegex(
                RuntimeBatch06PreflightError,
                "runtime_release_app_state_root_unavailable",
            ),
        ):
            verify_runtime_batch06_preflight(
                app_bundle=self.bundle,
                app_state_root=self.root / "missing-state",
                app_version="1.0.0",
            )


    def test_release_config_rejects_development_trust_domain(self):
        config = SimpleNamespace(
            trust_store=SimpleNamespace(trust_domain="myagent-debug-local-test")
        )
        with (
            patch(
                "scripts.runtime_batch06_preflight.RuntimeAcquisitionConfig.from_mapping",
                return_value=config,
            ),
            self.assertRaisesRegex(
                RuntimeBatch06PreflightError,
                "runtime_release_development_trust_domain_forbidden",
            ),
        ):
            _read_bundled_config(self.bundle)


if __name__ == "__main__":
    unittest.main()
