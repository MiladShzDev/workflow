import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_project_e2e_composition import SoftwareFactoryProjectE2ECompositionResult
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_caller import SoftwareFactoryApplicationCaller
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCase,
    SoftwareFactoryApplicationUseCaseInput,
)
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeResult


def make_input():
    mission = Mission(
        id="mission-use-case",
        project_id="project-use-case",
        title="Application use case",
        objective="Exercise application request construction",
        acceptance_criteria=("complete",),
        status=MissionStatus.ACTIVE,
    )
    project = Project(
        id="project-use-case",
        name="Use case project",
        workspace_id="workspace-use-case",
    )
    task = Task(
        id="task-use-case",
        mission_id=mission.id,
        project_id=project.id,
        title="Run use case",
        description="Run one admitted task",
        acceptance_criteria=("complete",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-use-case",
        mission=mission,
        project=project,
        tasks=(task,),
    )
    task_inputs = {task.id: {"task": task, "mission": mission, "project": project}}
    return mission, project, plan, task, task_inputs


class _FakeEntryPoint:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def run(self, request):
        self.calls.append(request)
        return self.result


def make_caller(entry_point):
    caller = object.__new__(SoftwareFactoryApplicationCaller)
    object.__setattr__(caller, "_entry_point", entry_point)
    return caller


class SoftwareFactoryApplicationUseCaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_constructs_request_and_calls_caller_once(self):
        mission, project, plan, task, task_inputs = make_input()
        composition = object.__new__(SoftwareFactoryProjectE2ECompositionResult)
        runtime_result = object.__new__(SoftwareFactoryRuntimeResult)
        object.__setattr__(runtime_result, "composition", composition)
        result = SoftwareFactoryApplicationResult(runtime=runtime_result)
        entry_point = _FakeEntryPoint(result)
        caller = make_caller(entry_point)
        use_case = SoftwareFactoryApplicationUseCase(caller=caller)
        inputs = SoftwareFactoryApplicationUseCaseInput(
            run_id_prefix="use-case",
            mission=mission,
            project=project,
            project_plan=plan,
            task_inputs=task_inputs,
        )

        actual = await use_case.run(inputs)

        self.assertIs(actual, result)
        self.assertEqual(len(entry_point.calls), 1)
        request = entry_point.calls[0]
        self.assertIs(request.mission, mission)
        self.assertIs(request.project, project)
        self.assertIs(request.project_plan, plan)
        self.assertIs(request.task_inputs, task_inputs)
        self.assertIs(request.inputs_for(task)["task"], task)

    async def test_invalid_input_is_rejected_before_caller(self):
        mission, project, plan, _, task_inputs = make_input()
        result = object.__new__(SoftwareFactoryApplicationResult)
        entry_point = _FakeEntryPoint(result)
        caller = make_caller(entry_point)
        use_case = SoftwareFactoryApplicationUseCase(caller=caller)

        with self.assertRaises(ValueError):
            await use_case.run(object())

        self.assertEqual(entry_point.calls, [])

    def test_rejects_mismatched_task_input_set(self):
        mission, project, plan, _, _ = make_input()
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationUseCaseInput(
                run_id_prefix="use-case",
                mission=mission,
                project=project,
                project_plan=plan,
                task_inputs={},
            )

    def test_requires_canonical_caller_type(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationUseCase(caller=object())


if __name__ == "__main__":
    unittest.main()
