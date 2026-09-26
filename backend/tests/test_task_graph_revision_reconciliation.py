import unittest

from agent.domain.models import Mission, Project, Task
from agent.domain.task_graph import TaskGraph
from agent.domain.task_graph_revision_reconciliation import (
    TaskGraphRevisionReconciliationBoundary,
    TaskReconciliationClassification,
)


class TaskGraphRevisionReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.project = Project("project-1", "Demo", "workspace-1")
        self.mission = Mission(
            "mission-1",
            self.project.id,
            "Build",
            "Build a demo",
            ("works",),
        )
        self.boundary = TaskGraphRevisionReconciliationBoundary()

    def graph(self, graph_id, *tasks):
        return TaskGraph.from_tasks(
            graph_id=graph_id,
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=tasks,
        )

    def task(self, task_id, *, title=None, description=None, criteria=("accepts",), depends_on=()):
        return Task(
            id=task_id,
            mission_id=self.mission.id,
            project_id=self.project.id,
            title=title or task_id,
            description=description or task_id,
            acceptance_criteria=criteria,
            depends_on=depends_on,
        )

    def test_classifies_all_five_reconciliation_categories_deterministically(self):
        old = self.graph(
            "old",
            self.task("unchanged"),
            self.task("modified", title="old"),
            self.task("dependency", depends_on=("unchanged",)),
            self.task("removed"),
            self.task("dependency-source"),
        )
        new = self.graph(
            "new",
            self.task("unchanged"),
            self.task("modified", title="new"),
            self.task("dependency", depends_on=("dependency-source",)),
            self.task("dependency-source"),
            self.task("added"),
        )

        first = self.boundary.reconcile(old, new)
        second = self.boundary.reconcile(old, new)

        self.assertEqual(first, second)
        self.assertEqual(first.unchanged_task_ids, ("unchanged",))
        self.assertEqual(first.modified_task_ids, ("modified",))
        self.assertEqual(first.dependency_changed_task_ids, ("dependency",))
        self.assertEqual(first.removed_task_ids, ("removed",))
        self.assertEqual(first.added_task_ids, ("added",))

    def test_status_is_not_part_of_semantic_fingerprint(self):
        old = self.graph("old", self.task("task"))
        new = self.graph("new", self.task("task"))
        result = self.boundary.reconcile(old, new)
        self.assertEqual(
            result.reconciliations[0].classification,
            TaskReconciliationClassification.UNCHANGED,
        )

    def test_only_unchanged_tasks_preserve_verification_evidence(self):
        old = self.graph(
            "old",
            self.task("unchanged"),
            self.task("modified"),
            self.task("dependency", depends_on=("unchanged",)),
        )
        new = self.graph(
            "new",
            self.task("unchanged"),
            self.task("modified", description="changed"),
            self.task("dependency", depends_on=()),
        )

        result = self.boundary.reconcile(old, new)

        self.assertEqual(result.evidence_preserved_task_ids, ("unchanged",))
        self.assertEqual(
            result.evidence_invalidated_task_ids,
            ("dependency", "modified"),
        )

    def test_added_and_removed_tasks_have_no_preserved_evidence(self):
        old = self.graph("old", self.task("removed"))
        new = self.graph("new", self.task("added"))

        result = self.boundary.reconcile(old, new)

        self.assertEqual(result.evidence_preserved_task_ids, ())
        self.assertEqual(result.evidence_invalidated_task_ids, ())
        self.assertEqual(result.added_task_ids, ("added",))
        self.assertEqual(result.removed_task_ids, ("removed",))

    def test_added_task_must_start_pending(self):
        from agent.domain.models import TaskStatus

        old = self.graph("old", self.task("existing"))
        new = self.graph(
            "new",
            self.task("existing"),
            Task(
                "added",
                self.mission.id,
                self.project.id,
                "added",
                "added",
                ("accepts",),
                status=TaskStatus.COMPLETED,
            ),
        )

        with self.assertRaises(ValueError):
            self.boundary.reconcile(old, new)

    def test_reconciliation_rejects_mission_change(self):
        old = self.graph("old", self.task("task"))
        other_mission = Mission(
            "mission-2",
            self.project.id,
            "Other",
            "Other",
            ("works",),
        )
        new = TaskGraph.from_tasks(
            graph_id="new",
            mission_id=other_mission.id,
            project_id=self.project.id,
            tasks=(
                Task(
                    "task",
                    other_mission.id,
                    self.project.id,
                    "task",
                    "task",
                    ("accepts",),
                ),
            ),
        )

        with self.assertRaises(ValueError):
            self.boundary.reconcile(old, new)

    def test_reconciliation_rejects_project_change(self):
        old = self.graph("old", self.task("task"))
        other_project = Project("project-2", "Other", "workspace-2")
        other_mission = Mission(
            "mission-2",
            other_project.id,
            "Other",
            "Other",
            ("works",),
        )
        new = TaskGraph.from_tasks(
            graph_id="new",
            mission_id=other_mission.id,
            project_id=other_project.id,
            tasks=(
                Task(
                    "task",
                    other_mission.id,
                    other_project.id,
                    "task",
                    "task",
                    ("accepts",),
                ),
            ),
        )

        with self.assertRaises(ValueError):
            self.boundary.reconcile(old, new)


if __name__ == "__main__":
    unittest.main()
