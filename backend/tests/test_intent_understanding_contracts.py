import unittest

from agent.domain.intake import IntakeKind, MissionIntakeRequest
from agent.domain.intent_understanding import (
    DeterministicIntentUnderstanding,
    IntentUnderstandingBoundary,
)


class IntentUnderstandingContractTests(unittest.TestCase):
    def setUp(self):
        self.understanding = DeterministicIntentUnderstanding()

    def test_explicit_mission_is_understood_with_full_confidence(self):
        result = IntentUnderstandingBoundary.understand(
            understanding=self.understanding,
            request=MissionIntakeRequest(
                "r1",
                "mission: Build the service acceptance: tests pass; endpoint works",
            ),
        )
        self.assertEqual(result.request_id, "r1")
        self.assertEqual(result.kind, IntakeKind.MISSION)
        self.assertEqual(result.confidence, 1.0)
        self.assertEqual(result.normalized_objective, "Build the service")
        self.assertEqual(result.acceptance_criteria, ("tests pass", "endpoint works"))

    def test_uppercase_acceptance_marker_is_parsed_consistently(self):
        result = IntentUnderstandingBoundary.understand(
            understanding=self.understanding,
            request=MissionIntakeRequest(
                "r1",
                "mission: Build the service ACCEPTANCE: tests pass; endpoint works",
            ),
        )
        self.assertEqual(result.kind, IntakeKind.MISSION)
        self.assertEqual(result.normalized_objective, "Build the service")
        self.assertEqual(result.acceptance_criteria, ("tests pass", "endpoint works"))

    def test_unmarked_natural_language_is_conservatively_ambiguous(self):
        result = IntentUnderstandingBoundary.understand(
            understanding=self.understanding,
            request=MissionIntakeRequest("r1", "Build a service for invoices"),
        )
        self.assertEqual(result.kind, IntakeKind.AMBIGUOUS)
        self.assertEqual(result.confidence, 0.0)
        self.assertEqual(result.normalized_objective, "Build a service for invoices")

    def test_project_without_acceptance_criteria_is_ambiguous(self):
        result = IntentUnderstandingBoundary.understand(
            understanding=self.understanding,
            request=MissionIntakeRequest("r1", "project: Invoice service"),
        )
        self.assertEqual(result.kind, IntakeKind.AMBIGUOUS)
        self.assertEqual(result.acceptance_criteria, ())

    def test_task_does_not_require_acceptance_criteria(self):
        result = IntentUnderstandingBoundary.understand(
            understanding=self.understanding,
            request=MissionIntakeRequest("r1", "task: Fix login"),
        )
        self.assertEqual(result.kind, IntakeKind.TASK)
        self.assertEqual(result.acceptance_criteria, ())

    def test_whitespace_is_normalized(self):
        result = IntentUnderstandingBoundary.understand(
            understanding=self.understanding,
            request=MissionIntakeRequest("r1", "  task:   Fix   login  "),
        )
        self.assertEqual(result.normalized_objective, "Fix login")
        self.assertEqual(result.title, "Fix login")

    def test_invalid_implementation_output_is_rejected(self):
        class Invalid:
            def understand(self, *, request):
                return object()

        with self.assertRaises(ValueError):
            IntentUnderstandingBoundary.understand(
                understanding=Invalid(),
                request=MissionIntakeRequest("r1", "task: Fix login"),
            )

    def test_request_identity_cannot_change(self):
        understanding = self.understanding

        class WrongIdentity:
            def understand(self, *, request):
                return understanding.understand(
                    request=MissionIntakeRequest("other", request.text)
                )

        with self.assertRaises(ValueError):
            IntentUnderstandingBoundary.understand(
                understanding=WrongIdentity(),
                request=MissionIntakeRequest("r1", "task: Fix login"),
            )

    def test_explicit_empty_kind_is_rejected(self):
        with self.assertRaises(ValueError):
            self.understanding.understand(
                request=MissionIntakeRequest("r1", "mission:")
            )

    def test_duplicate_acceptance_criteria_are_rejected(self):
        with self.assertRaises(ValueError):
            self.understanding.understand(
                request=MissionIntakeRequest(
                    "r1",
                    "mission: Build it acceptance: tests pass; tests pass",
                )
            )


if __name__ == "__main__":
    unittest.main()
