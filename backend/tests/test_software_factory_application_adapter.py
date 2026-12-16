import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_project_e2e_composition import SoftwareFactoryProjectE2ECompositionResult
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_adapter import SoftwareFactoryApplicationInvocationAdapter
from agent.runtime.software_factory_application_invocation import SoftwareFactoryApplicationInvocationBoundary
from agent.runtime.software_factory_application_use_case import SoftwareFactoryApplicationUseCaseInput
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeResult


def make_input():
    mission = Mission(id='mission-adapter', project_id='project-adapter', title='Application adapter', objective='Exercise the application invocation adapter', acceptance_criteria=('complete',), status=MissionStatus.ACTIVE)
    project = Project(id='project-adapter', name='Adapter project', workspace_id='workspace-adapter')
    task = Task(id='task-adapter', mission_id=mission.id, project_id=project.id, title='Run adapter', description='Run one prepared task', acceptance_criteria=('complete',))
    plan = ProjectPlan.from_tasks(plan_id='plan-adapter', mission=mission, project=project, tasks=(task,))
    return SoftwareFactoryApplicationUseCaseInput(run_id_prefix='adapter', mission=mission, project=project, project_plan=plan, task_inputs={task.id: {'task': task}})


class _FakeInvocation:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def run(self, inputs):
        self.calls.append(inputs)
        return self.result


def make_adapter(invocation):
    adapter = object.__new__(SoftwareFactoryApplicationInvocationAdapter)
    object.__setattr__(adapter, "_invocation", invocation)
    return adapter


class SoftwareFactoryApplicationInvocationAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_delegates_prepared_input_once_and_preserves_result_identity(self):
        inputs = make_input()
        composition = object.__new__(SoftwareFactoryProjectE2ECompositionResult)
        runtime_result = object.__new__(SoftwareFactoryRuntimeResult)
        object.__setattr__(runtime_result, "composition", composition)
        result = SoftwareFactoryApplicationResult(runtime=runtime_result)
        invocation = _FakeInvocation(result)
        adapter = make_adapter(invocation)
        actual = await adapter.run(inputs)
        self.assertIs(actual, result)
        self.assertEqual(len(invocation.calls), 1)
        self.assertIs(invocation.calls[0], inputs)

    async def test_rejects_invalid_input_before_delegation(self):
        invocation = _FakeInvocation(object.__new__(SoftwareFactoryApplicationResult))
        adapter = make_adapter(invocation)
        with self.assertRaises(ValueError):
            await adapter.run(object())
        self.assertEqual(invocation.calls, [])

    def test_requires_canonical_invocation_boundary_type(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationInvocationAdapter(invocation=object())


if __name__ == '__main__':
    unittest.main()