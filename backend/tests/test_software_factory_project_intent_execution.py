import unittest
from unittest.mock import AsyncMock, Mock

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application_submission import (
    SoftwareFactoryApplicationSubmissionBoundary,
)
from agent.runtime.software_factory_project_intent_execution import (
    SoftwareFactoryProjectIntentExecutionBoundary,
)


class SoftwareFactoryProjectIntentExecutionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_admitted_plan_is_submitted_once_with_exact_identity(self):
        mission = Mission("mission-1", "project-1", "Build", "Build counter", ("project exists",))
        project = Project("project-1", "counter", "workspace-1")
        task = Task(
            "task-1",
            mission.id,
            project.id,
            "Create Flutter project",
            "Create counter",
            ("project exists",),
            status=TaskStatus.READY,
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=mission,
            project=project,
            tasks=(task,),
        )

        submission = Mock(spec=SoftwareFactoryApplicationSubmissionBoundary)
        application = Mock()
        application.task_ids = (task.id,)
        submission.submit_project = AsyncMock(return_value=application)

        factory = Mock(return_value={"task": task, "mission": mission, "project": project, "project_plan": plan})
        boundary = SoftwareFactoryProjectIntentExecutionBoundary(
            submission=submission,
            task_input_factory=factory,
        )

        result = await boundary.execute(
            request_id="request-1",
            mission=mission,
            project=project,
            project_plan=plan,
        )

        self.assertIs(result.application, application)
        submission.submit_project.assert_awaited_once()
        kwargs = submission.submit_project.await_args.kwargs
        self.assertEqual(kwargs["run_id_prefix"], "intent:request-1")
        self.assertIs(kwargs["mission"], mission)
        self.assertIs(kwargs["project"], project)
        self.assertIs(kwargs["project_plan"], plan)
        self.assertIs(kwargs["task_input_factory"], factory)

    async def test_identity_substitution_fails_closed_before_submission(self):
        mission = Mission("mission-1", "project-1", "Build", "Build counter", ("project exists",))
        project = Project("project-1", "counter", "workspace-1")
        other_project = Project("project-2", "other", "workspace-2")
        task = Task(
            "task-1",
            mission.id,
            project.id,
            "Create",
            "Create",
            ("project exists",),
            status=TaskStatus.READY,
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=mission,
            project=project,
            tasks=(task,),
        )
        submission = Mock(spec=SoftwareFactoryApplicationSubmissionBoundary)
        boundary = SoftwareFactoryProjectIntentExecutionBoundary(
            submission=submission,
            task_input_factory=lambda _: {},
        )

        with self.assertRaises(ValueError):
            await boundary.execute(
                request_id="request-2",
                mission=mission,
                project=other_project,
                project_plan=plan,
            )

        submission.submit_project.assert_not_called()


if __name__ == "__main__":
    unittest.main()
