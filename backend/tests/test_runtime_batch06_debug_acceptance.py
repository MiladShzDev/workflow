from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import RuntimeRecord
from scripts.runtime_batch06_debug_acceptance import (
    RuntimeBatch06DebugAcceptanceError,
    exercise_debug_activation_and_rollback,
    load_debug_acquisition_config,
    load_debug_acquisition_config_text,
    provision_debug_replay_checkpoint,
    verify_fresh_process_recovery,
)


class _Controller:
    def __init__(self):
        self.active = {"runtime_id": "llama.cpp-cli", "version": "1.0.0"}
        self.previous_record = self._record("1.0.0", "previous")
        self.active_record = self.previous_record
        self.rollback_available = True
        self.activate_calls = []
        self.rollback_calls = 0
        self.mismatch_after_rollback = False

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @classmethod
    def _record(cls, version: str, salt: str):
        return RuntimeRecord(
            runtime_id="llama.cpp-cli",
            version=version,
            target=PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
            package_sha256=cls._digest(f"package:{salt}"),
            manifest_sequence=1 if version == "1.0.0" else 2,
            manifest_sha256=cls._digest(f"manifest:{salt}"),
            candidate_fingerprint=cls._digest(f"candidate:{salt}"),
            package_directory=f"llama.cpp-cli/{version}",
            entrypoint="bin/llama-cli",
            installed_at="2026-11-20T10:30:00+00:00",
            active=True,
        )

    def recover(self):
        return "active"

    def status(self):
        return {
            "active_runtime": self.active,
            "rollback_available": self.rollback_available,
        }

    def active_runtime(self):
        record = self.active_record
        if self.mismatch_after_rollback and self.rollback_calls:
            # Preserve runtime ID/version while changing the installed artifact identity.
            record = self._record("1.0.0", "unexpected-artifact")
        return record, Path("/managed-runtimes/llama.cpp-cli/bin/llama-cli")

    def activate(self, *, runtime_id, version):
        self.activate_calls.append((runtime_id, version))
        self.active = {"runtime_id": runtime_id, "version": version}
        self.active_record = self._record(version, f"candidate:{version}")
        return {"status": "active", "runtime_id": runtime_id, "version": version}

    def rollback(self):
        self.rollback_calls += 1
        self.active = {"runtime_id": "llama.cpp-cli", "version": "1.0.0"}
        self.active_record = self.previous_record
        return {"status": "rolled_back", "active_runtime": self.active}

class RuntimeBatch06DebugAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.state_root = self.root / "app-state"
        self.state_root.mkdir(mode=0o700)
        self.config_path = self.root / "runtime-acquisition-config.json"
        self._write_config("myagent-debug-local-acceptance")

    def _document(self, trust_domain: str):
        public_key = base64.urlsafe_b64encode(bytes(range(32))).decode("ascii").rstrip("=")
        return {
            "schema_version": 1,
            "manifest_endpoint": "https://runtime.example.test/v1/manifest",
            "allowed_hosts": ["runtime.example.test"],
            "trust_store": {
                "schema_version": 1,
                "trust_domain": trust_domain,
                "keys": [{
                    "key_id": "debug-key-1",
                    "algorithm": "Ed25519",
                    "public_key": public_key,
                }],
                "revoked_key_ids": [],
            },
        }

    def _write_config(self, trust_domain: str):
        self.config_path.write_text(
            json.dumps(self._document(trust_domain)),
            encoding="utf-8",
        )

    def test_cli_imports_backend_package_when_launched_by_script_path(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "runtime_batch06_debug_acceptance.py"
        with tempfile.TemporaryDirectory() as working_directory:
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=working_directory,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--operation", result.stdout)

    def test_loads_external_debug_trust_configuration(self):
        config = load_debug_acquisition_config(self.config_path)
        self.assertEqual(
            config.trust_store.trust_domain,
            "myagent-debug-local-acceptance",
        )

    def test_debug_config_text_handoff_requires_external_bundle_resource(self):
        bundle = self.root / "desktop.app"
        bundle.mkdir()
        raw = load_debug_acquisition_config_text(
            self.config_path,
            outside_bundle=bundle,
        )
        self.assertEqual(
            json.loads(raw)["trust_store"]["trust_domain"],
            "myagent-debug-local-acceptance",
        )

        bundled_config = bundle / "runtime-acquisition-config.json"
        bundled_config.write_text(
            self.config_path.read_text(encoding="utf-8"), encoding="utf-8"
        )
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_config_must_be_outside_app_bundle",
        ):
            load_debug_acquisition_config_text(
                bundled_config,
                outside_bundle=bundle,
            )

    def test_rejects_non_debug_trust_domain(self):
        self._write_config("production-runtime-domain")
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_trust_domain_not_isolated",
        ):
            load_debug_acquisition_config(self.config_path)

    def test_replay_provision_requires_confirmation_and_never_overwrites(self):
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_explicit_replay_confirmation_required",
        ):
            provision_debug_replay_checkpoint(
                config_path=self.config_path,
                app_state_root=self.state_root,
                confirm=False,
            )

        result = provision_debug_replay_checkpoint(
            config_path=self.config_path,
            app_state_root=self.state_root,
            confirm=True,
        )
        self.assertEqual(result["status"], "debug_replay_checkpoint_provisioned")
        store = RuntimeManifestReplayStateOwner(
            self.state_root,
            trust_domain="myagent-debug-local-acceptance",
        ).open_existing()
        checkpoint = store.path.read_bytes()
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_replay_checkpoint_provision_failed",
        ):
            provision_debug_replay_checkpoint(
                config_path=self.config_path,
                app_state_root=self.state_root,
                confirm=True,
            )
        self.assertEqual(store.path.read_bytes(), checkpoint)

    def test_activation_and_rollback_restore_exact_previous_identity(self):
        controller = _Controller()
        result = exercise_debug_activation_and_rollback(
            controller,
            runtime_id="llama.cpp-cli",
            version="2.0.0",
        )
        self.assertEqual(
            result["status"],
            "debug_runtime_activation_probe_rollback_verified",
        )
        self.assertEqual(
            result["restored_active_runtime"]["runtime_id"],
            "llama.cpp-cli",
        )
        self.assertEqual(result["restored_active_runtime"]["version"], "1.0.0")
        self.assertEqual(
            result["restored_active_runtime"]["candidate_fingerprint"],
            self._Controller._record("1.0.0", "previous").candidate_fingerprint,
        )
        self.assertEqual(
            result["restored_active_runtime"]["package_sha256"],
            self._Controller._record("1.0.0", "previous").package_sha256,
        )
        self.assertEqual(controller.activate_calls, [("llama.cpp-cli", "2.0.0")])
        self.assertEqual(controller.rollback_calls, 1)

    def test_requires_distinct_candidate_and_rollback_backup_before_mutation(self):
        controller = _Controller()
        controller.rollback_available = False
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_requires_distinct_active_lkg_and_candidate",
        ):
            exercise_debug_activation_and_rollback(
                controller,
                runtime_id="llama.cpp-cli",
                version="2.0.0",
            )
        self.assertEqual(controller.activate_calls, [])
        self.assertEqual(controller.rollback_calls, 0)

    def test_same_version_with_different_artifact_is_not_accepted_as_rollback(self):
        controller = _Controller()
        controller.mismatch_after_rollback = True
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_rollback_restore_mismatch",
        ):
            exercise_debug_activation_and_rollback(
                controller,
                runtime_id="llama.cpp-cli",
                version="2.0.0",
            )
        # The public status still reports the same runtime ID/version; only the
        # exact RuntimeRecord reveals that rollback restored a different artifact.
        self.assertEqual(controller.status()["active_runtime"]["version"], "1.0.0")
        self.assertNotEqual(
            controller.active_runtime()[0].candidate_fingerprint,
            controller.previous_record.candidate_fingerprint,
        )
        self.assertEqual(controller.rollback_calls, 2)


    def test_rejects_configuration_inside_repository(self):
        with self.assertRaisesRegex(
            RuntimeBatch06DebugAcceptanceError,
            "runtime_debug_config_must_be_external",
        ):
            load_debug_acquisition_config(Path(__file__).resolve())

    def test_fresh_process_check_runs_actual_backend_lifespan(self):
        previous = _Controller._record("1.0.0", "previous")
        child_result = {
            "recovery_status": "active",
            "recovery_error": None,
            "active_runtime": {
                "runtime_id": previous.runtime_id,
                "version": previous.version,
                "target": {
                    "os_name": previous.target.os_name,
                    "architecture": previous.target.architecture,
                    "backend": previous.target.backend,
                    "abi": previous.target.abi,
                },
                "package_sha256": previous.package_sha256,
                "manifest_sequence": previous.manifest_sequence,
                "manifest_sha256": previous.manifest_sha256,
                "candidate_fingerprint": previous.candidate_fingerprint,
                "package_directory": previous.package_directory,
                "entrypoint": previous.entrypoint,
                "installed_at": previous.installed_at,
            },
            "rollback_available": True,
        }
        with patch(
            "scripts.runtime_batch06_debug_acceptance.subprocess.run",
            return_value=SimpleNamespace(
                returncode=0,
                stdout=json.dumps(child_result),
                stderr="",
            ),
        ) as run:
            result = verify_fresh_process_recovery(
                config_path=self.config_path,
                app_state_root=self.state_root,
                app_version="1.0.0",
                runtime_id="llama.cpp-cli",
            )

        command = run.call_args.args[0]
        self.assertEqual(command[1], "-c")
        self.assertIn("app.router.lifespan_context(app)", command[2])
        self.assertEqual(
            result["status"],
            "debug_backend_fresh_process_recovery_verified",
        )
        self.assertEqual(result["recovery_result"], "active")
        self.assertEqual(
            run.call_args.kwargs["env"]["MYAGENT_RUNTIME_ACQUISITION_CONFIG"],
            self.config_path.read_text(encoding="utf-8"),
        )


if __name__ == "__main__":
    unittest.main()
