from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
from scripts.runtime_batch06_acceptance import (
    RuntimeBatch06AcceptanceError,
    exercise_activation_and_rollback,
    main,
    provision_replay_checkpoint,
    run_bundled_inference_smoke,
    verify_fresh_process_recovery,
)


class _Controller:
    def __init__(self):
        self.active = {"runtime_id": "llama.cpp-cli", "version": "1.0.0"}
        self.rollback_available = True
        self.recovery_status = "not_run"
        self.activate_calls = []
        self.rollback_calls = 0
        self.recovery_result = "active"
        self.rollback_mismatch = False

    def status(self):
        active = self.active
        if self.rollback_mismatch and self.rollback_calls:
            active = {"runtime_id": "llama.cpp-cli", "version": "unexpected"}
        return {
            "active_runtime": active,
            "rollback_available": self.rollback_available,
            "recovery_status": self.recovery_status,
        }

    def activate(self, *, runtime_id, version):
        self.activate_calls.append((runtime_id, version))
        self.active = {"runtime_id": runtime_id, "version": version}
        return {"status": "active", "runtime_id": runtime_id, "version": version}

    def rollback(self):
        self.rollback_calls += 1
        self.active = {"runtime_id": "llama.cpp-cli", "version": "1.0.0"}
        return {"status": "rolled_back", "active_runtime": self.active}

    def recover(self):
        self.recovery_status = self.recovery_result
        return self.recovery_result


class RuntimeBatch06AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / "MyAgent.app"
        self.bundle.mkdir()
        self.state_root = self.root / "app-state"
        self.state_root.mkdir()

    def _release_config(self):
        return SimpleNamespace(
            trust_store=SimpleNamespace(trust_domain="reviewed-release-domain")
        )

    def _bundled_executable(self):
        executable = (
            self.bundle
            / "Contents"
            / "Frameworks"
            / "InferenceEngines"
            / "llama-cli"
        )
        executable.parent.mkdir(parents=True)
        executable.write_text("fixture executable", encoding="utf-8")
        executable.chmod(0o700)
        return executable

    def test_inference_smoke_requires_verified_bundle_and_real_response(self):
        executable = self._bundled_executable()
        service = SimpleNamespace(
            generate=AsyncMock(
                return_value={
                    "status": "completed",
                    "runtime_id": "llama.cpp-cli",
                    "model_id": "reviewed-model.gguf",
                    "model_size_bytes": 123456,
                    "response": "READY",
                }
            )
        )
        verification = SimpleNamespace(
            verified=True,
            signature_verified=True,
            artifact_digest_verified=True,
            architecture_verified=True,
            executable_is_bundled=True,
        )
        with (
            patch(
                "scripts.runtime_batch06_acceptance._verify_app_bundle_code_signature"
            ),
            patch(
                "scripts.runtime_batch06_acceptance.BundledRuntimeVerifier"
            ) as verifier_factory,
            patch(
                "scripts.runtime_batch06_acceptance.GGUFInferenceService",
                return_value=service,
            ) as service_factory,
        ):
            verifier_factory.return_value.verify.return_value = verification
            result = run_bundled_inference_smoke(
                app_bundle=self.bundle,
                model_path=self.root / "reviewed-model.gguf",
                prompt="Reply with READY.",
            )

        self.assertEqual(result["status"], "adr_066_real_model_inference_verified")
        self.assertEqual(result["response_characters"], 5)
        self.assertEqual(len(result["response_sha256"]), 64)
        self.assertTrue(result["artifact_digest_verified"])
        service_factory.assert_called_once()
        service.generate.assert_awaited_once()

    def test_inference_smoke_fails_closed_when_bundled_runtime_is_unverified(self):
        self._bundled_executable()
        with (
            patch(
                "scripts.runtime_batch06_acceptance._verify_app_bundle_code_signature"
            ),
            patch(
                "scripts.runtime_batch06_acceptance.BundledRuntimeVerifier"
            ) as verifier_factory,
            patch(
                "scripts.runtime_batch06_acceptance.GGUFInferenceService"
            ) as service_factory,
            self.assertRaisesRegex(
                RuntimeBatch06AcceptanceError,
                "runtime_acceptance_bundled_inference_runtime_unverified",
            ),
        ):
            verifier_factory.return_value.verify.return_value = SimpleNamespace(
                verified=False,
                signature_verified=False,
                artifact_digest_verified=False,
                architecture_verified=False,
                executable_is_bundled=False,
            )
            run_bundled_inference_smoke(
                app_bundle=self.bundle,
                model_path=self.root / "reviewed-model.gguf",
                prompt="Reply with READY.",
            )

        service_factory.assert_not_called()

    def test_explicit_replay_provision_creates_only_sequence_zero(self):
        with (
            patch(
                "scripts.runtime_batch06_acceptance._verify_app_bundle_code_signature"
            ) as verify_signature,
            patch(
                "scripts.runtime_batch06_acceptance._read_bundled_config",
                return_value=self._release_config(),
            ),
        ):
            result = provision_replay_checkpoint(
                app_bundle=self.bundle,
                app_state_root=self.state_root,
            )

        verify_signature.assert_called_once_with(self.bundle.resolve(strict=True))
        self.assertEqual(result["status"], "replay_checkpoint_provisioned")
        self.assertTrue(result["state_mutated"])
        owner = RuntimeManifestReplayStateOwner(
            self.state_root,
            trust_domain="reviewed-release-domain",
        )
        state = owner.open_existing().load()
        self.assertEqual(state.highest_sequence, 0)
        self.assertIsNone(state.last_payload_sha256)

    def test_replay_provision_cli_requires_explicit_confirmation(self):
        error_output = io.StringIO()
        with redirect_stderr(error_output):
            result = main([
                "--operation",
                "provision-replay",
                "--app-bundle",
                str(self.bundle),
                "--app-state-root",
                str(self.state_root),
            ])

        self.assertEqual(result, 2)
        self.assertIn(
            "runtime_acceptance_explicit_replay_confirmation_required",
            error_output.getvalue(),
        )
        self.assertFalse((self.state_root / "runtime-security").exists())

    def test_replay_provision_refuses_to_overwrite_existing_checkpoint(self):
        owner = RuntimeManifestReplayStateOwner(
            self.state_root,
            trust_domain="reviewed-release-domain",
        )
        store = owner.provision()
        checkpoint_bytes = store.path.read_bytes()

        with (
            patch(
                "scripts.runtime_batch06_acceptance._verify_app_bundle_code_signature"
            ),
            patch(
                "scripts.runtime_batch06_acceptance._read_bundled_config",
                return_value=self._release_config(),
            ),
            self.assertRaisesRegex(
                RuntimeBatch06AcceptanceError,
                "runtime_acceptance_replay_checkpoint_provision_failed",
            ),
        ):
            provision_replay_checkpoint(
                app_bundle=self.bundle,
                app_state_root=self.state_root,
            )

        self.assertEqual(store.path.read_bytes(), checkpoint_bytes)

    def test_activation_runs_then_restores_previous_known_good_runtime(self):
        controller = _Controller()

        result = exercise_activation_and_rollback(
            controller,
            runtime_id="llama.cpp-cli",
            version="2.0.0",
        )

        self.assertEqual(
            result["status"],
            "runtime_activation_probe_rollback_verified",
        )
        self.assertEqual(
            result["restored_active_runtime"],
            {"runtime_id": "llama.cpp-cli", "version": "1.0.0"},
        )
        self.assertEqual(controller.activate_calls, [("llama.cpp-cli", "2.0.0")])
        self.assertEqual(controller.rollback_calls, 1)
        self.assertFalse(result["native_inference_routing_changed"])

    def test_requires_known_good_backup_before_mutating_activation(self):
        controller = _Controller()
        controller.rollback_available = False

        with self.assertRaisesRegex(
            RuntimeBatch06AcceptanceError,
            "runtime_acceptance_requires_distinct_candidate_and_healthy_lkg_backup",
        ):
            exercise_activation_and_rollback(
                controller,
                runtime_id="llama.cpp-cli",
                version="2.0.0",
            )

        self.assertEqual(controller.activate_calls, [])
        self.assertEqual(controller.rollback_calls, 0)

    def test_failed_post_activation_assertion_attempts_safety_rollback(self):
        controller = _Controller()
        controller.rollback_mismatch = True

        with self.assertRaisesRegex(
            RuntimeBatch06AcceptanceError,
            "runtime_acceptance_rollback_restore_mismatch",
        ):
            exercise_activation_and_rollback(
                controller,
                runtime_id="llama.cpp-cli",
                version="2.0.0",
            )

        self.assertEqual(controller.rollback_calls, 2)

    def test_fresh_process_recovery_reports_controller_result(self):
        controller = _Controller()
        result = verify_fresh_process_recovery(controller)

        self.assertEqual(
            result["status"],
            "runtime_fresh_process_recovery_verified",
        )
        self.assertEqual(result["recovery_result"], "active")
        self.assertFalse(result["native_inference_routing_changed"])

    def test_invalid_recovery_result_fails_closed(self):
        controller = _Controller()
        controller.recovery_result = "unknown"

        with self.assertRaisesRegex(
            RuntimeBatch06AcceptanceError,
            "runtime_acceptance_recovery_result_invalid",
        ):
            verify_fresh_process_recovery(controller)


if __name__ == "__main__":
    unittest.main()
