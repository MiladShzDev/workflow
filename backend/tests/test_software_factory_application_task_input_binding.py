import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application_task_input_binding import (
    SoftwareFactoryApplicationTaskInputBindingBoundary,
)


def make_plan():
    mission = Mission(
        id="mission-binding",
        project_id="project-binding",
        title="Task input binding",
        objective="Bind admitted TaskGraph inputs",
        acceptance_criteria=("complete",),
        status=MissionStatus.ACTIVE,
    )
    project = Project(
        id="project-binding",
        name="Binding project",
        workspace_id="workspace-binding",
    )
    task_a = Task(
        id="task-a",
        mission_id=mission.id,
        project_id=project.id,
        title="A",
        description="A",
        acceptance_criteria=("complete",),
    )
    task_b = Task(
        id="task-b",
        mission_id=mission.id,
        project_id=project.id,
        title="B",
        description="B",
        acceptance_criteria=("complete",),
        depends_on=("task-a",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-binding",
        mission=mission,
        project=project,
        tasks=(task_b, task_a),
    )
    return mission, project, plan, task_a, task_b


class SoftwareFactoryApplicationTaskInputBindingBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryApplicationTaskInputBindingBoundary()

    def test_binds_every_task_in_deterministic_graph_order(self):
        mission, project, plan, task_a, task_b = make_plan()
        calls = []

        def factory(task):
            calls.append(task)
            return {
                "task": task,
                "mission": mission,
                "project": project,
                "project_plan": plan,
            }

        result = self.boundary.bind(
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=factory,
        )

        self.assertEqual(tuple(result), ("task-a", "task-b"))
        self.assertEqual(calls, [task_a, task_b])
        self.assertIs(result["task-a"]["task"], task_a)
        self.assertIs(result["task-b"]["task"], task_b)
        self.assertIs(result["task-b"]["project_plan"], plan)

    def test_rejects_task_identity_substitution(self):
        mission, project, plan, task_a, task_b = make_plan()

        with self.assertRaisesRegex(ValueError, "admitted Task"):
            self.boundary.bind(
                mission=mission,
                project=project,
                project_plan=plan,
                task_input_factory=lambda task: {"task": task_b if task is task_a else task},
            )

    def test_rejects_non_mapping_factory_output(self):
        mission, project, plan, _, _ = make_plan()

        with self.assertRaises(ValueError):
            self.boundary.bind(
                mission=mission,
                project=project,
                project_plan=plan,
                task_input_factory=lambda task: object(),
            )

    def test_requires_callable_factory(self):
        mission, project, plan, _, _ = make_plan()

        with self.assertRaises(ValueError):
            self.boundary.bind(
                mission=mission,
                project=project,
                project_plan=plan,
                task_input_factory=None,
            )


if __name__ == "__main__":
    unittest.main()
