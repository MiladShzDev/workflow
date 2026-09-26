import unittest

from agent.domain.project_plan_revision import ProjectPlanRevision


class ProjectPlanRevisionTests(unittest.TestCase):
    def test_initial_revision_is_deterministic_and_parentless(self):
        first = ProjectPlanRevision.initial(
            project_id="project-1",
            mission_id="mission-1",
            plan_id="plan-1",
        )
        second = ProjectPlanRevision.initial(
            project_id="project-1",
            mission_id="mission-1",
            plan_id="plan-1",
        )
        self.assertEqual(first, second)
        self.assertEqual(first.revision_number, 0)
        self.assertIsNone(first.parent_revision_id)
        self.assertIsNone(first.parent_plan_id)
        self.assertIsNone(first.triggering_task_id)
        self.assertEqual(first.replan_attempt, 0)

    def test_replan_revision_preserves_lineage_and_increments_revision(self):
        parent = ProjectPlanRevision.initial(
            project_id="project-1",
            mission_id="mission-1",
            plan_id="plan-1",
        )
        revised = ProjectPlanRevision.replan(
            parent=parent,
            plan_id="plan-2",
            triggering_task_id="task-failed",
            replan_attempt=1,
        )
        self.assertEqual(revised.project_id, parent.project_id)
        self.assertEqual(revised.mission_id, parent.mission_id)
        self.assertEqual(revised.parent_revision_id, parent.revision_id)
        self.assertEqual(revised.parent_plan_id, parent.plan_id)
        self.assertEqual(revised.revision_number, 1)
        self.assertEqual(revised.triggering_task_id, "task-failed")
        self.assertEqual(revised.replan_attempt, 1)

    def test_revision_id_rejects_mutated_lineage(self):
        parent = ProjectPlanRevision.initial(
            project_id="project-1",
            mission_id="mission-1",
            plan_id="plan-1",
        )
        revised = ProjectPlanRevision.replan(
            parent=parent,
            plan_id="plan-2",
            triggering_task_id="task-failed",
            replan_attempt=1,
        )
        with self.assertRaises(ValueError):
            ProjectPlanRevision(
                revision_id=revised.revision_id,
                project_id=revised.project_id,
                mission_id=revised.mission_id,
                parent_revision_id=revised.parent_revision_id,
                parent_plan_id="wrong-plan",
                plan_id=revised.plan_id,
                revision_number=revised.revision_number,
                triggering_task_id=revised.triggering_task_id,
                replan_attempt=revised.replan_attempt,
            )

    def test_revised_revision_requires_complete_parent_lineage(self):
        with self.assertRaises(ValueError):
            ProjectPlanRevision(
                revision_id="x",
                project_id="project-1",
                mission_id="mission-1",
                parent_revision_id=None,
                parent_plan_id="plan-1",
                plan_id="plan-2",
                revision_number=1,
                triggering_task_id="task-a",
                replan_attempt=1,
            )


if __name__ == "__main__":
    unittest.main()
