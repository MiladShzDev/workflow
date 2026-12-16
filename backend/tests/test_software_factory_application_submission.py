import asyncio
import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application_preparation_invocation import (
    SoftwareFactoryApplicationPreparationInvocationBoundary,
 )
from agent.runtime.software_factory_application_submission import (
    SoftwareFactoryApplicationSubmissionBoundary,
 )

def make_plan():
    mission = Mission(id="mission-submission", project_id="project-submission", title="Submission boundary", objective="Validate the application submission consumer", acceptance_criteria=("complete",), status=MissionStatus.ACTIVE)
    project = Project(id="project-submission", name="Submission project", workspace_id="workspace-submission")
    task = Task(id="task-submission", mission_id=mission.id, project_id=project.id, title="Submission task", description="Exercise the submission boundary", acceptance_criteria=("complete",))
    plan = ProjectPlan.from_tasks(plan_id="plan-submission", mission=mission, project=project, tasks=(task,))
    return mission, project, plan, task

class SoftwareFactoryApplicationSubmissionBoundaryTests(unittest.TestCase):
    def test_submit_delegates_once_and_preserves_result_identity(self):
        mission, project, plan, task = make_plan()
        result = object()

        class FakePreparationInvocation(SoftwareFactoryApplicationPreparationInvocationBoundary):
            def __init__(self): self.calls = []
            async def run(self, **kwargs): self.calls.append(kwargs); return result

        dependency = FakePreparationInvocation()
        boundary = SoftwareFactoryApplicationSubmissionBoundary(preparation_invocation=dependency)
        returned = asyncio.run(boundary.submit(run_id_prefix="submit", mission=mission, project=project, project_plan=plan, task_inputs={task.id: {"task": task}}))
        self.assertIs(returned, result)
        self.assertEqual(len(dependency.calls), 1)
        self.assertIs(dependency.calls[0]["mission"], mission)
        self.assertIs(dependency.calls[0]["project"], project)
        self.assertIs(dependency.calls[0]["project_plan"], plan)

    def test_submit_project_binds_taskgraph_inputs_before_submission(self):
        mission, project, plan, task = make_plan()
        result = object()

        class FakePreparationInvocation(SoftwareFactoryApplicationPreparationInvocationBoundary):
            def __init__(self):
                self.calls = []

            async def run(self, **kwargs):
                self.calls.append(kwargs)
                return result

        dependency = FakePreparationInvocation()
        boundary = SoftwareFactoryApplicationSubmissionBoundary(
            preparation_invocation=dependency,
        )

        returned = asyncio.run(
            boundary.submit_project(
                run_id_prefix="submit-project",
                mission=mission,
                project=project,
                project_plan=plan,
                task_input_factory=lambda current: {
                    "task": current,
                    "mission": mission,
                    "project": project,
                    "project_plan": plan,
                },
            )
        )

        self.assertIs(returned, result)
        self.assertEqual(len(dependency.calls), 1)
        task_inputs = dependency.calls[0]["task_inputs"]
        self.assertEqual(set(task_inputs), {task.id})
        self.assertIs(task_inputs[task.id]["task"], task)
        self.assertIs(task_inputs[task.id]["project_plan"], plan)

    def test_submit_propagates_dependency_failure(self):
        mission, project, plan, task = make_plan()
        class FailingPreparationInvocation(SoftwareFactoryApplicationPreparationInvocationBoundary):
            def __init__(self): pass
            async def run(self, **kwargs): raise RuntimeError("submission failure")
        boundary = SoftwareFactoryApplicationSubmissionBoundary(preparation_invocation=FailingPreparationInvocation())
        with self.assertRaisesRegex(RuntimeError, "submission failure"):
            asyncio.run(boundary.submit(run_id_prefix="submit", mission=mission, project=project, project_plan=plan, task_inputs={task.id: {"task": task}}))

    def test_invalid_dependency_is_rejected(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryApplicationSubmissionBoundary(preparation_invocation=object())

if __name__ == "__main__": unittest.main()
