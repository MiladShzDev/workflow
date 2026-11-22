from __future__ import annotations

import unittest

from scripts.runtime_batch06_acceptance import (
    RuntimeBatch06AcceptanceError,
    exercise_activation_and_rollback,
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
