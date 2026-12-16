import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_specification import (
    MissionPlanSpecification,
    MissionPlanSpecificationCompiler,
)


class MissionPlanSpecificationTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(id="project-1", name="Demo", workspace_id="ws-1")
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build",
            objective="Build demo",
            acceptance_criteria=("works",),
        )
        self.request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=3,
        )
        self.task_a = PlannedTaskSpec(
            id="task-a",
            title="A",
            description="Do A",
            acceptance_criteria=("A done",),
        )
        self.task_b = PlannedTaskSpec(
            id="task-b",
            title="B",
            description="Do B",
            acceptance_criteria=("B done",),
            depends_on=("task-a",),
        )

    def test_normalizes_and_preserves_order(self):
        specification = MissionPlanSpecification(tasks=[self.task_a, self.task_b])
        result = MissionPlanSpecificationCompiler.compile(
            request=self.request, specification=specification
        )
        self.assertEqual(result, (self.task_a, self.task_b))
        self.assertIsInstance(specification.tasks, tuple)

    def test_rejects_empty_specification(self):
        with self.assertRaises(ValueError):
            MissionPlanSpecification(tasks=())

    def test_rejects_duplicate_ids(self):
        with self.assertRaises(ValueError):
            MissionPlanSpecification(tasks=(self.task_a, self.task_a))

    def test_rejects_invalid_item(self):
        with self.assertRaises(ValueError):
            MissionPlanSpecification(tasks=("not-a-task",))

    def test_enforces_request_budget(self):
        request = ProjectPlanRequest(
            mission=self.mission, project=self.project, max_tasks=1
        )
        specification = MissionPlanSpecification(tasks=(self.task_a, self.task_b))
        with self.assertRaises(ValueError):
            MissionPlanSpecificationCompiler.compile(
                request=request, specification=specification
            )

    def test_rejects_invalid_contract_types(self):
        with self.assertRaises(ValueError):
            MissionPlanSpecificationCompiler.compile(
                request=self.request, specification="invalid"
            )


if __name__ == "__main__":
    unittest.main()
