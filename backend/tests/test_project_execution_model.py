import unittest

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import (
    ProjectBatch,
    ProjectExecutionModel,
    ProjectPhase,
)
from agent.domain.task_graph import TaskGraph


class ProjectExecutionModelTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build demo",
            objective="Build a verifiable demo",
            acceptance_criteria=("demo works",),
        )

    def graph(self, tasks):
        return TaskGraph.from_tasks(
            graph_id="graph-1",
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=tasks,
            max_parallelism=min(2, len(tasks)),
        )

    def test_groups_every_task_into_ordered_phase_and_batch(self):
        graph = self.graph(
            (
                Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",)),
                Task("task-b", self.mission.id, self.project.id, "B", "B", ("B",), ("task-a",)),
                Task("task-c", self.mission.id, self.project.id, "C", "C", ("C",), ("task-b",)),
            )
        )
        model = ProjectExecutionModel(
            plan_id="plan-1",
            project_id=self.project.id,
            task_graph=graph,
            phases=(
                ProjectPhase("phase-2", 2, ("batch-2",)),
                ProjectPhase("phase-1", 1, ("batch-1",)),
            ),
            batches=(
                ProjectBatch("batch-2", "phase-2", 1, ("task-c",)),
                ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),
            ),
        )
        self.assertEqual(tuple(p.id for p in model.phases), ("phase-1", "phase-2"))
        self.assertEqual(tuple(b.id for b in model.batches), ("batch-1", "batch-2"))

    def test_rejects_task_dependency_in_later_batch(self):
        graph = self.graph(
            (
                Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",), ("task-b",)),
                Task("task-b", self.mission.id, self.project.id, "B", "B", ("B",)),
            )
        )
        with self.assertRaises(ValueError):
            ProjectExecutionModel(
                plan_id="plan-1",
                project_id=self.project.id,
                task_graph=graph,
                phases=(
                    ProjectPhase("phase-1", 1, ("batch-1",)),
                    ProjectPhase("phase-2", 2, ("batch-2",)),
                ),
                batches=(
                    ProjectBatch("batch-1", "phase-1", 1, ("task-a",)),
                    ProjectBatch("batch-2", "phase-2", 1, ("task-b",)),
                ),
            )

    def test_allows_task_dependency_within_same_batch(self):
        graph = self.graph(
            (
                Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",)),
                Task("task-b", self.mission.id, self.project.id, "B", "B", ("B",), ("task-a",)),
            )
        )
        model = ProjectExecutionModel(
            plan_id="plan-1",
            project_id=self.project.id,
            task_graph=graph,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),),
        )
        self.assertEqual(model.batches[0].task_ids, ("task-a", "task-b"))

    def test_rejects_incomplete_task_coverage(self):
        graph = self.graph(
            (
                Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",)),
                Task("task-b", self.mission.id, self.project.id, "B", "B", ("B",)),
            )
        )
        with self.assertRaises(ValueError):
            ProjectExecutionModel(
                plan_id="plan-1",
                project_id=self.project.id,
                task_graph=graph,
                phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
                batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a",)),),
            )

    def test_rejects_batch_from_wrong_phase(self):
        graph = self.graph(
            (Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",)),)
        )
        with self.assertRaises(ValueError):
            ProjectExecutionModel(
                plan_id="plan-1",
                project_id=self.project.id,
                task_graph=graph,
                phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
                batches=(ProjectBatch("batch-1", "phase-2", 1, ("task-a",)),),
            )

    def test_from_project_plan_preserves_canonical_task_graph(self):
        task = Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",))
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=self.mission,
            project=self.project,
            tasks=(task,),
        )
        model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a",)),),
        )
        self.assertIs(model.task_graph, plan.task_graph)
        self.assertEqual(model.plan_id, plan.plan_id)


if __name__ == "__main__":
    unittest.main()
