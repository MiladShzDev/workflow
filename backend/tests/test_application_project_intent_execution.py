import unittest
from unittest.mock import AsyncMock, Mock

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.runtime.application_project_intent_execution import (
    ApplicationProjectIntentExecutionBoundary,
)
from agent.runtime.software_factory_project_intent_execution import (
    ProjectIntentExecutionResult,
    SoftwareFactoryProjectIntentExecutionBoundary,
)


class ApplicationProjectIntentExecutionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_forwards_admitted_plan_without_replanning(self):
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
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=mission,
            project=project,
            tasks=(task,),
        )
        submission = Mock(spec=SoftwareFactoryProjectIntentExecutionBoundary)
        expected = Mock()
        submission.execute = AsyncMock(
            return_value=ProjectIntentExecutionResult(application=expected)
        )
        factory = Mock(return_value={"task": task})
        boundary = ApplicationProjectIntentExecutionBoundary(
            project_execution=submission,
            task_input_factory=factory,
        )

        result = await boundary.execute(request_id="request-1", plan=plan)

        self.assertIs(result.application, expected)
        submission.execute.assert_awaited_once_with(
            request_id="request-1",
            mission=mission,
            project=project,
            project_plan=plan,
        )

    async def test_rejects_missing_plan_identity(self):
        submission = Mock(spec=SoftwareFactoryProjectIntentExecutionBoundary)
        boundary = ApplicationProjectIntentExecutionBoundary(
            project_execution=submission,
            task_input_factory=lambda task: {},
        )
        with self.assertRaises(ValueError):
            await boundary.execute(request_id="request-2", plan=object())
        submission.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
