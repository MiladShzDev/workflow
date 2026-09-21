import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionResult,
)
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_invocation import (
    SoftwareFactoryApplicationInvocationBoundary,
)
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCaseInput,
)
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeResult


def make_input():
    mission = Mission(
        id="mission-invocation",
        project_id="project-invocation",
        title="Application invocation",
        objective="Exercise the application invocation boundary",
        acceptance_criteria=("complete",),
        status=MissionStatus.ACTIVE,
    )
    project = Project(
        id="project-invocation",
        name="Invocation project",
        workspace_id="workspace-invocation",
    )
    task = Task(
        id="task-invocation",
        mission_id=mission.id,
        project_id=project.id,
        title="Run invocation",
        description="Run one prepared task",
        acceptance_criteria=("complete",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-invocation",
        mission=mission,
        project=project,
        tasks=(task,),
    )
    task_inputs = {task.id: {"task": task, "mission": mission, "project": project}}
    return SoftwareFactoryApplicationUseCaseInput(
        run_id_prefix="invocation",
        mission=mission,
        project=project,
        project_plan=plan,
        task_inputs=task_inputs,
    )


class _FakeUseCase:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def run(self, inputs):
        self.calls.append(inputs)
        return self.result


def make_boundary(use_case):
    boundary = object.__new__(SoftwareFactoryApplicationInvocationBoundary)
    object.__setattr__(boundary, "_use_case", use_case)
    return boundary


class SoftwareFactoryApplicationInvocationBoundaryTests(
    unittest.IsolatedAsyncioTestCase
):
    async def test_admits_prepared_input_and_delegates_once(self):
        inputs = make_input()
        composition = object.__new__(SoftwareFactoryProjectE2ECompositionResult)
        runtime_result = object.__new__(SoftwareFactoryRuntimeResult)
        object.__setattr__(runtime_result, "composition", composition)
        result = SoftwareFactoryApplicationResult(runtime=runtime_result)
        use_case = _FakeUseCase(result)
        boundary = make_boundary(use_case)

        actual = await boundary.run(inputs)

        self.assertIs(actual, result)
        self.assertEqual(len(use_case.calls), 1)
        self.assertIs(use_case.calls[0], inputs)

    async def test_rejects_invalid_input_before_delegation(self):
        use_case = _FakeUseCase(object.__new__(SoftwareFactoryApplicationResult))
        boundary = make_boundary(use_case)

        with self.assertRaises(ValueError):
            await boundary.run(object())

        self.assertEqual(use_case.calls, [])

    def test_requires_canonical_use_case_type(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationInvocationBoundary(use_case=object())


if __name__ == "__main__":
    unittest.main()
