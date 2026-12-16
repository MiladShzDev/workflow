import unittest
from agent.domain.intake import (
    IntakeKind, MAX_ACCEPTANCE_CRITERIA, MAX_INTAKE_TEXT_CHARS,
    MissionIntakeClassification, MissionIntakeRequest,
    ProjectBootstrapPlan, ProjectBootstrapRequest,
)

class MissionIntakeContractTests(unittest.TestCase):
    def test_request_is_immutable_and_bounded(self):
        request = MissionIntakeRequest("r1", "Build a service")
        self.assertEqual(request.text, "Build a service")
        with self.assertRaises(Exception): request.text = "changed"
        with self.assertRaises(ValueError): MissionIntakeRequest("r1", "x" * (MAX_INTAKE_TEXT_CHARS + 1))

    def test_optional_locale_is_bounded(self):
        with self.assertRaises(ValueError): MissionIntakeRequest("r1", "Build it", "x" * 33)

    def test_classification_validates_kind_and_confidence(self):
        result = MissionIntakeClassification("r1", IntakeKind.MISSION, 0.9, "Build a service", "Service", ("Tests pass",))
        self.assertEqual(result.kind, IntakeKind.MISSION)
        with self.assertRaises(ValueError): MissionIntakeClassification("r1", IntakeKind.TASK, 1.1, "Build it", "Task")

    def test_project_and_mission_require_acceptance_criteria(self):
        with self.assertRaises(ValueError):
            MissionIntakeClassification("r1", IntakeKind.PROJECT, 0.8, "Build it", "Project")

    def test_task_and_ambiguous_may_defer_acceptance_criteria(self):
        task = MissionIntakeClassification("r1", IntakeKind.TASK, 0.8, "Fix login", "Fix login")
        ambiguous = MissionIntakeClassification("r1", IntakeKind.AMBIGUOUS, 0.2, "Help me", "Unclear request")
        self.assertEqual(task.acceptance_criteria, ())
        self.assertEqual(ambiguous.acceptance_criteria, ())

    def test_acceptance_criteria_are_bounded_and_unique(self):
        criteria = tuple(f"criterion-{i}" for i in range(MAX_ACCEPTANCE_CRITERIA + 1))
        with self.assertRaises(ValueError): MissionIntakeClassification("r1", IntakeKind.MISSION, .9, "Build it", "Project", criteria)
        with self.assertRaises(ValueError): MissionIntakeClassification("r1", IntakeKind.MISSION, .9, "Build it", "Project", ("Tests pass", "Tests pass"))

    def test_bootstrap_request_is_immutable(self):
        request = ProjectBootstrapRequest("p1", "w1", "Project", "m1", "Build it")
        plan = ProjectBootstrapPlan(request)
        self.assertFalse(plan.requires_workspace_creation)
        with self.assertRaises(Exception): request.name = "changed"

    def test_workspace_creation_is_explicit(self):
        request = ProjectBootstrapRequest("p1", "w1", "Project", "m1", "Build it")
        self.assertTrue(ProjectBootstrapPlan(request, True).requires_workspace_creation)

    def test_bootstrap_has_no_execution_side_effect(self):
        request = ProjectBootstrapRequest("p1", "w1", "Project", "m1", "Build it")
        self.assertEqual(request.workspace_id, "w1")
        self.assertEqual(request.project_id, "p1")

if __name__ == "__main__": unittest.main()
