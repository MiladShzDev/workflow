"""Real production verification/recovery acceptance for Phase 22.4.

This suite is intentionally opt-in because it launches the real Flutter
process boundary. It uses the production intent, project initialization,
ProjectExecutionApplication, ProjectExecutionLoop, Action/Workspace/Process
authorities and persisted execution state.

The failure is induced by a deterministic real workspace precondition violation:
`counter` is created as a file before the production execution application
runs, so the real `flutter create counter` operation cannot use that path.
Recovery then exercises the real retry/replan path and fails closed when the
bounded recovery policy is exhausted; replan execution itself remains outside
this execution-loop boundary.
"""

from __future__ import annotations

import os
import shutil
import unittest

from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from core.agent_container import container


@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_PRODUCT_ACCEPTANCE") == "1",
    "set MYAGENT_REAL_PRODUCT_ACCEPTANCE=1 to launch the real verification/recovery probe",
)
class RealVerificationRecoveryAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_failure_recovery_is_persisted_and_fails_closed(self):
        self._require_executable("flutter")
        self._require_coding_provider()

        request_id = "phase22-4-real-failure-recovery"
        intent = container.application_intent_integration.evaluate(
            request_id=request_id,
            task=(
                "Create and run a Flutter counter project in Android Studio "
                "and launch the application."
            ),
        )
        self.assertTrue(intent.handled)
        self.assertEqual(intent.kind, "propose")
        self.assertIsNotNone(intent.plan)

        initialization = container.project_mission_initialization.initialize(
            plan=intent.plan,
        )
        self.assertTrue(initialization.succeeded, initialization)

        workspace = container.workspace_manager.get_project_workspace(
            initialization.project_id,
            initialization.workspace_id,
        )
        try:
            project_root = workspace.root_path / "counter"
            project_root.write_text(
                "intentional deterministic bootstrap conflict\n",
                encoding="utf-8",
            )

            execution = await container.project_execution_application.run(
                plan=intent.plan,
                request_id=request_id,
            )
            state = execution.execution.state

            self.assertEqual(state.status.value, "failed", state)
            self.assertEqual(state.verification_status.value, "failed", state)
            self.assertEqual(state.recovery_attempts, 3, state)
            self.assertEqual(state.replan_attempts, 1, state)

            task = next(iter(state.tasks))
            self.assertEqual(task.status.value, "failed", state)
            self.assertEqual(task.attempt_count, 3, state)
            self.assertTrue(task.last_error, state)
            self.assertTrue(task.verification_reason, state)

            strategies = [event.status.value for event in execution.execution.recovery_events]
            self.assertEqual(strategies, ["retry", "retry", "replan"], execution.execution.recovery_events)

            persisted = ProjectExecutionStateStore(workspace).load()
            self.assertIsNotNone(persisted)
            self.assertEqual(persisted.status.value, "failed")
            self.assertEqual(persisted.verification_status.value, "failed")
            self.assertEqual(persisted.recovery_attempts, state.recovery_attempts)
            self.assertEqual(persisted.replan_attempts, state.replan_attempts)
            self.assertEqual(persisted.tasks[0].attempt_count, task.attempt_count)
            self.assertEqual(persisted.tasks[0].last_error, task.last_error)
            self.assertEqual(
                persisted.tasks[0].verification_reason,
                task.verification_reason,
            )
        finally:
            shutil.rmtree(workspace.root_path, ignore_errors=True)

    @staticmethod
    def _require_executable(name: str) -> None:
        if shutil.which(name) is None:
            raise AssertionError(
                f"real verification/recovery acceptance requires executable: {name}"
            )

    @staticmethod
    def _require_coding_provider() -> None:
        providers = container.provider_registry.list(include_disabled=False)
        if not any("coding" in provider.capabilities for provider in providers):
            raise AssertionError(
                "real verification/recovery acceptance requires an enabled "
                "provider declaring the coding capability"
            )


if __name__ == "__main__":
    unittest.main()
