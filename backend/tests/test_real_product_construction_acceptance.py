"""Real production-path acceptance for the admitted Flutter/Android Studio workflow.

This suite intentionally does not mock ProjectExecutionLoop, ActionExecutor,
ProcessAction, IdeAction, or ProjectExecutionStateStore. It is an acceptance
harness for a developer machine with the required Flutter/Android Studio
toolchain and provider capability configured.

The test is opt-in because it launches real local processes.
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.runtime.project_execution_state import ProjectExecutionStateStatus, ProjectVerificationStatus
from core.agent_container import AgentContainer


@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_PRODUCT_ACCEPTANCE") == "1",
    "set MYAGENT_REAL_PRODUCT_ACCEPTANCE=1 to launch the real product workflow",
)
class RealProductConstructionAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    async def test_admitted_flutter_android_studio_workflow_completes_verified(self):
        container = AgentContainer()
        application = ProjectExecutionApplicationBoundary(
            workspace_manager=container.workspace_manager,
            process_manager=container.process_manager,
            provider_registry=container.provider_registry,
        )

        result = await application.run(
            plan=self._admitted_plan(),
            request_id="real-product-acceptance",
        )

        self.assertEqual(result.status, ProjectExecutionStateStatus.COMPLETED)
        self.assertEqual(result.verification_status, ProjectVerificationStatus.VERIFIED)

        project_root = Path(result.workspace_path) / "counter"
        self.assertTrue((project_root / "pubspec.yaml").is_file())
        self.assertTrue((project_root / "lib" / "main.dart").is_file())
        self.assertTrue(result.project_id)
        self.assertTrue(result.plan_id)

    @staticmethod
    def _admitted_plan():
        # Reuse the production application's admitted plan shape rather than
        # inventing a parallel acceptance-only task graph.
        from agent.runtime.project_execution_application import (
            ProjectExecutionApplicationBoundary as Boundary,
        )
        return Boundary.admitted_counter_plan()
