import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationEntryPoint,
    SoftwareFactoryApplicationRequest,
    SoftwareFactoryApplicationResult,
)
from agent.runtime.software_factory_application_caller import SoftwareFactoryApplicationCaller
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeResult


def make_request():
    mission = Mission(
        id="mission-caller", project_id="project-caller", title="Application caller",
        objective="Validate the application use-case caller",
        acceptance_criteria=("complete",), status=MissionStatus.ACTIVE,
    )
    project = Project(id="project-caller", name="Application caller project", workspace_id="workspace-caller")
    task = Task(
        id="task-caller", mission_id=mission.id, project_id=project.id,
        title="Caller task", description="Exercise the application caller",
        acceptance_criteria=("complete",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-caller", mission=mission, project=project, tasks=(task,)
    )
    return SoftwareFactoryApplicationRequest(
        run_id_prefix="caller", mission=mission, project=project, project_plan=plan,
        task_inputs={task.id: {
            "task": task, "mission": mission, "project": project, "project_plan": plan,
        }},
    )


class _FakeEntryPoint(SoftwareFactoryApplicationEntryPoint):
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def run(self, request):
        self.calls.append(request)
        return self.result


class SoftwareFactoryApplicationCallerTests(unittest.IsolatedAsyncioTestCase):
    async def test_invokes_entry_point_exactly_once_and_returns_exact_result(self):
        request = make_request()
        runtime = object.__new__(SoftwareFactoryRuntimeResult)
        result = object.__new__(SoftwareFactoryApplicationResult)
        object.__setattr__(result, "runtime", runtime)
        entry_point = _FakeEntryPoint(result)
        caller = SoftwareFactoryApplicationCaller(entry_point=entry_point)
        returned = await caller.run(request)
        self.assertIs(returned, result)
        self.assertEqual(entry_point.calls, [request])

    async def test_rejects_invalid_request_before_entry_point_execution(self):
        runtime = object.__new__(SoftwareFactoryRuntimeResult)
        result = object.__new__(SoftwareFactoryApplicationResult)
        object.__setattr__(result, "runtime", runtime)
        entry_point = _FakeEntryPoint(result)
        caller = SoftwareFactoryApplicationCaller(entry_point=entry_point)
        with self.assertRaises(ValueError):
            await caller.run(object())
        self.assertEqual(entry_point.calls, [])

    def test_requires_application_entry_point(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationCaller(entry_point=object())


if __name__ == "__main__":
    unittest.main()