import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application_preparation import SoftwareFactoryApplicationPreparationBoundary
from agent.runtime.software_factory_application_preparation_invocation import SoftwareFactoryApplicationPreparationInvocationBoundary


def make_evidence():
    mission = Mission(id="mission-b29", project_id="project-b29", title="Batch 29", objective="Compose", acceptance_criteria=("complete",), status=MissionStatus.ACTIVE)
    project = Project(id="project-b29", name="Batch 29 project", workspace_id="workspace-b29")
    task = Task(id="task-b29", mission_id=mission.id, project_id=project.id, title="Task", description="Task", acceptance_criteria=("complete",))
    plan = ProjectPlan.from_tasks(plan_id="plan-b29", mission=mission, project=project, tasks=(task,))
    return mission, project, plan, {task.id: {"task": task, "mission": mission, "project": project}}


class SoftwareFactoryApplicationPreparationInvocationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.preparation = SoftwareFactoryApplicationPreparationBoundary()
        self.adapter = Mock()
        self.adapter.run = AsyncMock(return_value=object())
        self.boundary = SoftwareFactoryApplicationPreparationInvocationBoundary(
            preparation=self.preparation, invocation_adapter=self.adapter
        )

    def test_prepares_once_passes_prepared_object_and_returns_result(self):
        mission, project, plan, inputs = make_evidence()
        prepared = self.preparation.prepare(
            run_id_prefix="b29", mission=mission, project=project,
            project_plan=plan, task_inputs=inputs,
        )
        self.preparation.prepare = Mock(return_value=prepared)
        result = asyncio.run(self.boundary.run(
            run_id_prefix="b29", mission=mission, project=project,
            project_plan=plan, task_inputs=inputs,
        ))
        self.preparation.prepare.assert_called_once()
        self.adapter.run.assert_awaited_once_with(prepared)
        self.assertIs(result, self.adapter.run.return_value)

    def test_preparation_failure_short_circuits_invocation(self):
        mission, project, plan, inputs = make_evidence()
        self.preparation.prepare = Mock(side_effect=ValueError("invalid evidence"))
        with self.assertRaises(ValueError):
            asyncio.run(self.boundary.run(
                run_id_prefix="b29", mission=mission, project=project,
                project_plan=plan, task_inputs=inputs,
            ))
        self.adapter.run.assert_not_awaited()

    def test_invocation_failure_propagates(self):
        mission, project, plan, inputs = make_evidence()
        self.adapter.run = AsyncMock(side_effect=RuntimeError("invocation failed"))
        with self.assertRaises(RuntimeError):
            asyncio.run(self.boundary.run(
                run_id_prefix="b29", mission=mission, project=project,
                project_plan=plan, task_inputs=inputs,
            ))
        self.adapter.run.assert_awaited_once()

    def test_rejects_invalid_preparation_dependency(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationPreparationInvocationBoundary(
                preparation=object(), invocation_adapter=self.adapter
            )


if __name__ == "__main__":
    unittest.main()
