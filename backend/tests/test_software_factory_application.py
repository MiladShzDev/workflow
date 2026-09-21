import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan, TaskGraph
from agent.domain.software_factory_project_e2e_composition import SoftwareFactoryProjectE2ECompositionResult
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationIntegrationBoundary,
    SoftwareFactoryApplicationRequest,
)
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeBoundary, SoftwareFactoryRuntimeResult

class _FakeRuntime(SoftwareFactoryRuntimeBoundary):
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def run_project(self, **kwargs):
        self.calls.append(kwargs)
        return self.result

def make_plan():
    mission = Mission(
        id='mission-app', project_id='project-app', title='Application integration',
        objective='Exercise the application boundary', acceptance_criteria=('complete',),
        status=MissionStatus.ACTIVE,
    )
    project = Project(id='project-app', name='Application project', workspace_id='workspace-app')
    task = Task(
        id='task-app', mission_id=mission.id, project_id=project.id,
        title='Run application boundary', description='Run one admitted task',
        acceptance_criteria=('complete',),
    )
    return mission, project, ProjectPlan(
        mission=mission, project=project, task_graph=TaskGraph(tasks=(task,))
    ), task

class SoftwareFactoryApplicationRequestTests(unittest.TestCase):
    def test_requires_exact_task_input_set(self):
        mission, project, plan, _ = make_plan()
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationRequest(
                run_id_prefix='app', mission=mission, project=project,
                project_plan=plan, task_inputs={}
            )

    def test_preserves_exact_task_identity(self):
        mission, project, plan, task = make_plan()
        request = SoftwareFactoryApplicationRequest(
            run_id_prefix='app', mission=mission, project=project, project_plan=plan,
            task_inputs={task.id: {'task': task, 'mission': mission, 'project': project, 'project_plan': plan}},
        )
        inputs = request.inputs_for(task)
        self.assertIs(inputs['task'], task)
        self.assertIs(inputs['mission'], mission)
        self.assertIs(inputs['project'], project)
        self.assertIs(inputs['project_plan'], plan)

class SoftwareFactoryApplicationIntegrationBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_delegates_exact_request_to_runtime(self):
        mission, project, plan, task = make_plan()
        composition = object.__new__(SoftwareFactoryProjectE2ECompositionResult)
        object.__setattr__(composition, 'run', object())
        object.__setattr__(composition, 'task', task)
        runtime_result = object.__new__(SoftwareFactoryRuntimeResult)
        object.__setattr__(runtime_result, 'composition', composition)
        runtime = _FakeRuntime(runtime_result)
        boundary = SoftwareFactoryApplicationIntegrationBoundary(runtime=runtime)
        request = SoftwareFactoryApplicationRequest(
            run_id_prefix='application', mission=mission, project=project, project_plan=plan,
            task_inputs={task.id: {'task': task, 'mission': mission, 'project': project, 'project_plan': plan}},
        )

        result = await boundary.run(request)

        self.assertIs(result.runtime, runtime_result)
        self.assertEqual(len(runtime.calls), 1)
        call = runtime.calls[0]
        self.assertEqual(call['run_id_prefix'], 'application')
        self.assertIs(call['mission'], mission)
        self.assertIs(call['project'], project)
        self.assertIs(call['project_plan'], plan)
        inputs = call['task_input_factory'](task)
        self.assertIs(inputs['task'], task)

if __name__ == '__main__':
    unittest.main()