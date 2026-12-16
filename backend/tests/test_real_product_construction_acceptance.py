"""Real production-path acceptance for the admitted Flutter/Android Studio workflow.

This suite is intentionally opt-in because it launches real local processes.
It enters through the canonical task API and does not replace the production
execution loop, action boundary, provider routing, or state persistence.
"""

from __future__ import annotations

import os
import shutil
import unittest

from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from api.task import create_task
from core.agent_container import container


@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_PRODUCT_ACCEPTANCE") == "1",
    "set MYAGENT_REAL_PRODUCT_ACCEPTANCE=1 to launch the real product workflow",
)
class RealProductConstructionAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_task_api_constructs_runs_and_verifies_counter_project(self):
        self._require_executable("flutter")
        self._require_android_studio_launcher()
        self._require_coding_provider()

        response = await create_task(
            {
                "task": (
                    "Create and run a Flutter counter project in Android Studio "
                    "and launch the application."
                )
            }
        )

        self.assertTrue(response.get("success"), response)
        self.assertEqual(response.get("status"), "completed", response)

        execution = response.get("data", {}).get("execution", {})
        self.assertEqual(execution.get("status"), "completed", response)
        self.assertEqual(execution.get("verification_status"), "verified", response)

        project_id = execution.get("project_id")
        workspace_id = execution.get("workspace_id")
        plan_id = execution.get("plan_id")
        self.assertTrue(project_id, response)
        self.assertTrue(workspace_id, response)
        self.assertTrue(plan_id, response)

        workspace = container.workspace_manager.get_project_workspace(
            project_id,
            workspace_id,
        )
        try:
            project_root = workspace.root_path / "counter"

            self.assertTrue((project_root / "pubspec.yaml").is_file())
            self.assertTrue((project_root / "lib" / "main.dart").is_file())

            persisted = ProjectExecutionStateStore(workspace).load()
            self.assertIsNotNone(persisted)
            self.assertEqual(persisted.plan_id, plan_id)
            self.assertEqual(persisted.status.value, "completed")
            self.assertEqual(persisted.verification_status.value, "verified")
        finally:
            # The acceptance owns this generated project and must not leave a
            # developer workspace behind after the real-process probe.
            shutil.rmtree(workspace.root_path, ignore_errors=True)

    @staticmethod
    def _require_executable(name: str) -> None:
        if shutil.which(name) is None:
            raise AssertionError(
                f"real product acceptance requires executable: {name}"
            )

    @staticmethod
    def _require_android_studio_launcher() -> None:
        if shutil.which("android_studio") is None and shutil.which("studio") is None:
            raise AssertionError(
                "real product acceptance requires Android Studio launcher "
                "(android_studio or studio) on PATH"
            )

    @staticmethod
    def _require_coding_provider() -> None:
        providers = container.provider_registry.list(include_disabled=False)
        if not any("coding" in provider.capabilities for provider in providers):
            raise AssertionError(
                "real product acceptance requires an enabled provider declaring "
                "the coding capability"
            )


if __name__ == "__main__":
    unittest.main()
