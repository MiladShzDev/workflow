from __future__ import annotations

import unittest
from unittest.mock import AsyncMock

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionBoundary,
    SoftwareFactoryProjectE2ECompositionResult,
)
from agent.runtime.software_factory_runtime import (
    SoftwareFactoryRuntimeBoundary,
    SoftwareFactoryRuntimeResult,
)


class SoftwareFactoryRuntimeBoundaryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.mission = Mission(
            id="mission-1",
            project_id="project-1",
            title="Runtime",
            objective="Run the project",
            acceptance_criteria=("project completes",),
        )
        self.project = Project(
            id="project-1",
            name="Runtime Project",
            workspace_id="workspace-1",
        )
        task = Task(
            id="task-1",
            mission_id=self.mission.id,
            project_id=self.project.id,
            title="Task",
            description="Complete task",
            acceptance_criteria=("done",),
        )
        self.plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=self.mission,
            project=self.project,
            tasks=(task,),
        )

    async def test_delegates_exact_inputs_and_wraps_result(self) -> None:
        composition = object.__new__(SoftwareFactoryProjectE2ECompositionResult)
        project_e2e = object.__new__(SoftwareFactoryProjectE2ECompositionBoundary)
        project_e2e.run_project = AsyncMock(return_value=composition)
        boundary = SoftwareFactoryRuntimeBoundary.__new__(
            SoftwareFactoryRuntimeBoundary
        )
        boundary._project_e2e = project_e2e

        result = await boundary.run_project(
            run_id_prefix="run-1",
            mission=self.mission,
            project=self.project,
            project_plan=self.plan,
            task_input_factory=lambda task: {"task": task},
        )

        self.assertIsInstance(result, SoftwareFactoryRuntimeResult)
        self.assertIs(result.composition, composition)
        project_e2e.run_project.assert_awaited_once()
        call = project_e2e.run_project.await_args.kwargs
        self.assertIs(call["mission"], self.mission)
        self.assertIs(call["project"], self.project)
        self.assertIs(call["project_plan"], self.plan)


    async def test_supports_request_scoped_project_e2e_factory(self) -> None:
        composition = object.__new__(SoftwareFactoryProjectE2ECompositionResult)
        project_e2e = object.__new__(SoftwareFactoryProjectE2ECompositionBoundary)
        project_e2e.run_project = AsyncMock(return_value=composition)
        calls = []

        def factory(**kwargs):
            calls.append(kwargs)
            return project_e2e

        boundary = SoftwareFactoryRuntimeBoundary(project_e2e_factory=factory)
        result = await boundary.run_project(
            run_id_prefix="run-factory",
            mission=self.mission,
            project=self.project,
            project_plan=self.plan,
            task_input_factory=lambda task: {"task": task},
        )

        self.assertIs(result.composition, composition)
        self.assertEqual(len(calls), 1)
        self.assertIs(calls[0]["mission"], self.mission)
        self.assertIs(calls[0]["project"], self.project)
        self.assertIs(calls[0]["project_plan"], self.plan)

    async def test_rejects_invalid_runtime_inputs(self) -> None:
        project_e2e = object.__new__(type("StubProjectE2E", (), {}))
        boundary = SoftwareFactoryRuntimeBoundary.__new__(
            SoftwareFactoryRuntimeBoundary
        )
        boundary._project_e2e = project_e2e

        with self.assertRaises(ValueError):
            await boundary.run_project(
                run_id_prefix=" ",
                mission=self.mission,
                project=self.project,
                project_plan=self.plan,
                task_input_factory=lambda task: {},
            )

        with self.assertRaises(ValueError):
            await boundary.run_project(
                run_id_prefix="run-1",
                mission=self.mission,
                project=self.project,
                project_plan=self.plan,
                task_input_factory=None,
            )


if __name__ == "__main__":
    unittest.main()
