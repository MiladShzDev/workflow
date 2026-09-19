import unittest

from agent.domain.models import Task
from agent.domain.verification import (
    MAX_VERIFICATION_EVIDENCE,
    VerificationEngine,
    VerificationEvidence,
    VerificationInput,
    VerificationStatus,
)


class VerificationEngineTests(unittest.TestCase):
    def task(self) -> Task:
        return Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Verify task",
            description="Run bounded verification",
            acceptance_criteria=("artifact exists", "artifact is valid"),
        )

    def evidence(self, *, valid: bool = True):
        return (
            VerificationEvidence(
                criterion="artifact exists",
                satisfied=valid,
                source="execution.result",
                detail="structured execution evidence",
            ),
            VerificationEvidence(
                criterion="artifact is valid",
                satisfied=valid,
                source="action.result",
                detail="validator accepted artifact",
            ),
        )

    def test_all_criteria_satisfied_verifies(self):
        task = self.task()
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, self.evidence()))
        self.assertEqual(result.status, VerificationStatus.VERIFIED)
        self.assertEqual(tuple(item.criterion for item in result.evidence), task.acceptance_criteria)

    def test_failed_criterion_is_terminal_failure(self):
        task = self.task()
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, self.evidence(valid=False)))
        self.assertEqual(result.status, VerificationStatus.FAILED)

    def test_incomplete_evidence_is_blocked_not_verified(self):
        task = self.task()
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, (self.evidence()[0],)))
        self.assertEqual(result.status, VerificationStatus.BLOCKED)
        self.assertEqual(result.terminal_reason, "incomplete_evidence")

    def test_identity_mismatch_is_blocked(self):
        task = self.task()
        verification = VerificationInput(
            mission_id="wrong-mission",
            project_id=task.project_id,
            task_id=task.id,
            acceptance_criteria=task.acceptance_criteria,
            evidence=self.evidence(),
        )
        result = VerificationEngine().verify(task, verification)
        self.assertEqual(result.status, VerificationStatus.BLOCKED)
        self.assertEqual(result.terminal_reason, "identity_mismatch")

    def test_acceptance_criteria_mismatch_is_blocked(self):
        task = self.task()
        verification = VerificationInput(
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            acceptance_criteria=("different requirement",),
            evidence=(VerificationEvidence("different requirement", True, "test"),),
        )
        result = VerificationEngine().verify(task, verification)
        self.assertEqual(result.status, VerificationStatus.BLOCKED)
        self.assertEqual(result.terminal_reason, "acceptance_criteria_mismatch")

    def test_duplicate_criterion_is_blocked(self):
        task = self.task()
        evidence = (self.evidence()[0], self.evidence()[0], self.evidence()[1])
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, evidence))
        self.assertEqual(result.status, VerificationStatus.BLOCKED)
        self.assertEqual(result.terminal_reason, "duplicate_criterion_evidence")

    def test_unknown_criterion_is_blocked(self):
        task = self.task()
        evidence = self.evidence() + (VerificationEvidence("unknown", True, "test"),)
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, evidence))
        self.assertEqual(result.status, VerificationStatus.BLOCKED)
        self.assertEqual(result.terminal_reason, "unknown_criterion")

    def test_evidence_budget_is_enforced(self):
        with self.assertRaises(ValueError):
            VerificationInput(
                mission_id="mission-1",
                project_id="project-1",
                task_id="task-1",
                acceptance_criteria=("criterion",),
                evidence=tuple(
                    VerificationEvidence(f"criterion-{index}", True, "test")
                    for index in range(MAX_VERIFICATION_EVIDENCE + 1)
                ),
            )

    def test_evidence_is_immutable(self):
        verification = VerificationInput.from_task(self.task(), self.evidence())
        with self.assertRaises(AttributeError):
            verification.task_id = "other-task"

    def test_malformed_evidence_cannot_be_verified(self):
        with self.assertRaises(ValueError):
            VerificationEvidence("artifact exists", "yes", "test")
        with self.assertRaises(ValueError):
            VerificationEvidence("artifact exists", True, "")

    def test_evidence_text_budgets_are_enforced(self):
        with self.assertRaises(ValueError):
            VerificationEvidence("criterion", True, "x" * 129)
        with self.assertRaises(ValueError):
            VerificationEvidence("criterion", True, "test", "x" * 2049)

    def test_evidence_order_is_deterministic_independent_of_input_order(self):
        task = self.task()
        evidence = tuple(reversed(self.evidence()))
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, evidence))
        self.assertEqual(
            tuple(item.criterion for item in result.evidence),
            task.acceptance_criteria,
        )

    def test_result_is_immutable(self):
        task = self.task()
        result = VerificationEngine().verify(task, VerificationInput.from_task(task, self.evidence()))
        with self.assertRaises(AttributeError):
            result.status = VerificationStatus.FAILED


if __name__ == "__main__":
    unittest.main()
