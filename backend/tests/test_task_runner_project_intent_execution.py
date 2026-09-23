import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from agent.domain.intelligence import IntelligenceDecision, IntelligenceDecisionKind
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationResult
from agent.runtime.application_project_intent_execution import ApplicationProjectIntentExecutionBoundary
from agent.task_runner import TaskRunner


class ProjectIntentTaskRunnerExecutionTests(unittest.IsolatedAsyncioTestCase):
    def _plan(self):
        mission = Mission("mission-1", "project-1", "Build", "Build", ("done",))
        project = Project("project-1", "counter", "workspace-1")
        task = Task(
            "task-1",
            mission.id,
            project.id,
            "Create",
            "Create",
            ("done",),
            status=TaskStatus.READY,
        )
        return ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=mission,
            project=project,
            tasks=(task,),
        )

    async def test_admitted_project_is_executed_and_terminal_evidence_returned(self):
        plan = self._plan()
        integration = Mock()
        integration.evaluate.return_value = ApplicationIntentIntegrationResult(
            handled=True,
            decision=IntelligenceDecision(
                request_id="request-1",
                kind=IntelligenceDecisionKind.PROPOSE,
                reason=None,
                proposal=SimpleNamespace(),
            ),
            plan=plan,
        )
        completed_graph = SimpleNamespace(completed_task_ids=frozenset({"task-1"}), stopped_task_id=None, stop_reason=None)
        composition = SimpleNamespace(
            finalization=object(),
            mission_e2e=SimpleNamespace(task_graph_result=completed_graph),
        )
        execution = SimpleNamespace(
            application=SimpleNamespace(composition=composition),
            task_ids=("task-1",),
        )
        executor = Mock(spec=ApplicationProjectIntentExecutionBoundary)
        executor.execute = AsyncMock(return_value=execution)

        request_manager = Mock()
        request_manager.create = Mock()
        request_manager.get = Mock(
            return_value={
                "created_at": "2026-09-23T00:00:00",
                "response": {},
            }
        )
        runner = TaskRunner(
            workspace_manager=Mock(),
            orchestrator=Mock(),
            planner=Mock(),
            request_worker=Mock(),
            context=Mock(),
            request_manager=request_manager,
            intent_integration=integration,
            project_intent_execution=executor,
        )

        result = await runner.run("project: counter")

        executor.execute.assert_awaited_once_with(
            request_id=result["id"],
            plan=plan,
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["data"]["execution"]["task_ids"], ["task-1"])
        self.assertEqual(result["data"]["execution"]["completed_tasks"], 1)

    async def test_project_workflow_with_explicit_provider_override_is_rejected(self):
        plan = self._plan()
        integration = Mock()
        integration.evaluate.return_value = ApplicationIntentIntegrationResult(
            handled=True,
            decision=IntelligenceDecision(
                request_id="request-2",
                kind=IntelligenceDecisionKind.PROPOSE,
                reason=None,
                proposal=SimpleNamespace(),
            ),
            plan=plan,
        )
        executor = Mock(spec=ApplicationProjectIntentExecutionBoundary)
        request_manager = Mock()
        request_manager.create = Mock()
        request_manager.get = Mock(
            return_value={"created_at": "2026-09-23T00:00:00", "response": {}}
        )
        runner = TaskRunner(
            workspace_manager=Mock(),
            orchestrator=Mock(),
            planner=Mock(),
            request_worker=Mock(),
            context=Mock(),
            request_manager=request_manager,
            intent_integration=integration,
            project_intent_execution=executor,
        )

        result = await runner.run("project: counter", provider_name="provider-1")

        executor.execute.assert_not_called()
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
