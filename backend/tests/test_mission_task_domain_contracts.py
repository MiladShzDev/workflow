import unittest

from agent.domain.models import (
    Mission,
    Project,
    Task,
    TaskStatus,
)
from agent.domain.task_graph import (
    DEFAULT_MAX_DEPENDENCIES_PER_TASK,
    DEFAULT_MAX_TASKS,
    TaskGraph,
)


def make_task(
    task_id: str,
    *,
    mission_id: str = "mission-1",
    project_id: str = "project-1",
    depends_on: tuple[str, ...] = (),
) -> Task:
    return Task(
        id=task_id,
        mission_id=mission_id,
        project_id=project_id,
        title=f"Task {task_id}",
        description=f"Execute {task_id}",
        acceptance_criteria=(f"{task_id} is verified",),
        depends_on=depends_on,
    )


class MissionProjectTaskContractTests(unittest.TestCase):
    def test_project_requires_workspace_scope(self):
        with self.assertRaises(ValueError):
            Project(id="p1", name="Project", workspace_id="")

    def test_mission_requires_acceptance_criteria(self):
        with self.assertRaises(ValueError):
            Mission(
                id="m1",
                project_id="p1",
                title="Mission",
                objective="Build it",
            )

    def test_task_is_independently_verifiable(self):
        task = make_task("t1")
        self.assertEqual(task.status, TaskStatus.PENDING)
        self.assertTrue(task.acceptance_criteria)

    def test_task_rejects_self_dependency(self):
        with self.assertRaises(ValueError):
            make_task("t1", depends_on=("t1",))


class TaskGraphInvariantTests(unittest.TestCase):
    def test_graph_requires_unique_task_ids(self):
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=(make_task("t1"), make_task("t1")),
            )

    def test_graph_requires_matching_mission_and_project(self):
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=(make_task("t1", mission_id="m2"),),
            )

    def test_graph_rejects_unknown_dependency(self):
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=(make_task("t1", depends_on=("missing",)),),
            )

    def test_graph_rejects_cycles(self):
        t1 = make_task("t1", depends_on=("t2",))
        t2 = make_task("t2", depends_on=("t1",))
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=(t1, t2),
            )

    def test_graph_provides_deterministic_topological_order(self):
        tasks = (
            make_task("t3", depends_on=("t1", "t2")),
            make_task("t2"),
            make_task("t1"),
        )
        graph = TaskGraph.from_tasks(
            graph_id="g1",
            mission_id="m1",
            project_id="p1",
            tasks=tasks,
        )
        self.assertEqual(
            graph.topological_order(),
            ("t1", "t2", "t3"),
        )

    def test_graph_ready_tasks_respect_dependencies(self):
        graph = TaskGraph.from_tasks(
            graph_id="g1",
            mission_id="m1",
            project_id="p1",
            tasks=(
                make_task("t1"),
                make_task("t2", depends_on=("t1",)),
                make_task("t3"),
            ),
        )
        self.assertEqual(graph.ready_task_ids(), ("t1", "t3"))
        self.assertEqual(
            graph.ready_task_ids({"t1"}),
            ("t2", "t3"),
        )

    def test_graph_rejects_unknown_completed_task(self):
        graph = TaskGraph.from_tasks(
            graph_id="g1",
            mission_id="m1",
            project_id="p1",
            tasks=(make_task("t1"),),
        )
        with self.assertRaises(ValueError):
            graph.ready_task_ids({"unknown"})

    def test_graph_bounds_parallelism(self):
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=(make_task("t1"),),
                max_parallelism=0,
            )

    def test_graph_rejects_parallelism_above_task_count(self):
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=(make_task("t1"),),
                max_parallelism=2,
            )

    def test_graph_bounds_task_count(self):
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=tuple(make_task(f"t{i}") for i in range(3)),
                max_tasks=2,
            )

    def test_graph_bounds_dependencies_per_task(self):
        tasks = tuple(make_task(f"t{i}") for i in range(3))
        dependent = make_task("t3", depends_on=("t0", "t1", "t2"))
        with self.assertRaises(ValueError):
            TaskGraph.from_tasks(
                graph_id="g1",
                mission_id="m1",
                project_id="p1",
                tasks=tasks + (dependent,),
                max_dependencies_per_task=2,
            )

    def test_contract_defaults_are_explicitly_bounded(self):
        self.assertEqual(DEFAULT_MAX_TASKS, 256)
        self.assertEqual(DEFAULT_MAX_DEPENDENCIES_PER_TASK, 64)
        self.assertGreaterEqual(DEFAULT_MAX_TASKS, 1)


if __name__ == "__main__":
    unittest.main()
