import asyncio
import unittest
from types import SimpleNamespace

from agent.core.request_state import RequestStateManager
from agent.domain.project_execution_state import (
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
)
from agent.task_runner import TaskRunner


class GenericProjectExecutionResultShapeTests(unittest.TestCase):
    def test_task_runner_consumes_project_execution_loop_result_state(self):
        mission = SimpleNamespace(
            id="mission-1",
            title="Task management project",
            objective="Create a task management project",
            acceptance_criteria=("Project exists",),
        )
        task_graph = SimpleNamespace(
            id="graph-1",
            task_ids=("task-1",),
        )
        project = SimpleNamespace(
            id="project-1",
            name="Task management project",
            workspace_id="workspace-1",
        )
        plan = SimpleNamespace(
            plan_id="plan-1",
            project=project,
            task_graph=task_graph,
        )
        model = SimpleNamespace(
            phases=(SimpleNamespace(id="phase-1"),),
            batches=(SimpleNamespace(id="batch-1"),),
        )
        proposal = SimpleNamespace(
            mission=mission,
            project=project,
            project_plan=plan,
            execution_model=model,
        )
        autonomous = SimpleNamespace(
            handled=True,
            error=None,
            proposal=proposal,
            bootstrap=object(),
        )
        state = SimpleNamespace(
            status=ProjectExecutionStatus.COMPLETED,
            plan_id="plan-1",
            project_id="project-1",
            workspace_id="workspace-1",
            verification_status=ProjectExecutionVerificationStatus.VERIFIED,
            verification_reason=None,
            recovery_attempts=0,
            replan_attempts=0,
            tasks=(),
        )

        class FakeAutonomousIntegration:
            async def evaluate(self, *, request_id, task):
                return autonomous

        class FakeGenericExecutionApplication:
            async def run(self, *, plan, model, request_id):
                return SimpleNamespace(execution=SimpleNamespace(state=state))

        request_manager = RequestStateManager()
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=None,
            context=None,
            request_manager=request_manager,
            autonomous_project_intent_integration=FakeAutonomousIntegration(),
            generic_project_execution_application=FakeGenericExecutionApplication(),
        )

        result = asyncio.run(runner.run("یک پروژه برای مدیریت وظایف بساز"))

        self.assertTrue(result["success"], result)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["data"]["execution"]["plan_id"], "plan-1")


if __name__ == "__main__":
    unittest.main()
