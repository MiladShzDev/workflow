import unittest

from agent.domain.diagnosis import (
    MAX_DIAGNOSIS_REASON_LENGTH,
    DiagnosisCategory,
    DiagnosisEngine,
    DiagnosisExecutionStatus,
    DiagnosisInput,
)
from agent.domain.models import Task
from agent.domain.verification import (
    VerificationEngine,
    VerificationEvidence,
    VerificationInput,
)


class DiagnosisEngineTests(unittest.TestCase):
    def task(self) -> Task:
        return Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Diagnose task",
            description="Run bounded diagnosis",
            acceptance_criteria=("artifact exists",),
        )

    def verification(self, satisfied: bool = True):
        task = self.task()
        evidence = (
            VerificationEvidence(
                criterion="artifact exists",
                satisfied=satisfied,
                source="execution.result",
                detail="structured evidence",
            ),
        )
        return VerificationEngine().verify(
            task,
            VerificationInput.from_task(task, evidence),
        )

    def diagnosis(self, status, reason="execution_result"):
        return DiagnosisInput(
            request_id="request-1",
            mission_id="mission-1",
            project_id="project-1",
            task_id="task-1",
            execution_status=status,
            execution_reason=reason,
        )

    def test_execution_failure_is_classified_without_recovery_decision(self):
        result = DiagnosisEngine().diagnose(
            self.diagnosis(DiagnosisExecutionStatus.FAILED, "provider_execution_failed")
        )
        self.assertEqual(result.category, DiagnosisCategory.EXECUTION_FAILED)
        self.assertEqual(result.request_id, "request-1")
        self.assertEqual(result.reason, "provider_execution_failed")

    def test_blocked_execution_is_classified(self):
        result = DiagnosisEngine().diagnose(
            self.diagnosis(DiagnosisExecutionStatus.BLOCKED, "routing_blocked")
        )
        self.assertEqual(result.category, DiagnosisCategory.EXECUTION_BLOCKED)

    def test_cancelled_execution_is_classified(self):
        result = DiagnosisEngine().diagnose(
            self.diagnosis(DiagnosisExecutionStatus.CANCELLED, "cancelled_by_request")
        )
        self.assertEqual(result.category, DiagnosisCategory.CANCELLED)

    def test_verified_execution_has_no_failure_category(self):
        input_value = DiagnosisInput(
            request_id="request-1",
            mission_id="mission-1",
            project_id="project-1",
            task_id="task-1",
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            verification=self.verification(),
        )
        result = DiagnosisEngine().diagnose(input_value)
        self.assertEqual(result.category, DiagnosisCategory.NONE)
        self.assertEqual(result.reason, "verification_succeeded")

    def test_failed_verification_is_classified(self):
        input_value = DiagnosisInput(
            request_id="request-1",
            mission_id="mission-1",
            project_id="project-1",
            task_id="task-1",
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            verification=self.verification(satisfied=False),
        )
        result = DiagnosisEngine().diagnose(input_value)
        self.assertEqual(result.category, DiagnosisCategory.VERIFICATION_FAILED)
        self.assertEqual(result.reason, "acceptance_criterion_failed")

    def test_blocked_verification_is_classified(self):
        task = self.task()
        verification = VerificationEngine().verify(
            task,
            VerificationInput.from_task(
                task,
                (),
            ),
        )
        input_value = DiagnosisInput(
            request_id="request-1",
            mission_id="mission-1",
            project_id="project-1",
            task_id="task-1",
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            verification=verification,
        )
        result = DiagnosisEngine().diagnose(input_value)
        self.assertEqual(result.category, DiagnosisCategory.VERIFICATION_BLOCKED)
        self.assertEqual(result.reason, "incomplete_evidence")

    def test_completed_execution_without_verification_is_fail_closed(self):
        result = DiagnosisEngine().diagnose(
            self.diagnosis(DiagnosisExecutionStatus.COMPLETED)
        )
        self.assertEqual(result.category, DiagnosisCategory.DIAGNOSIS_BLOCKED)
        self.assertEqual(result.reason, "verification_result_required")

    def test_identity_mismatch_is_fail_closed(self):
        verification = self.verification()
        input_value = DiagnosisInput(
            request_id="request-1",
            mission_id="mission-1",
            project_id="project-1",
            task_id="wrong-task",
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            verification=verification,
        )
        result = DiagnosisEngine().diagnose(input_value)
        self.assertEqual(result.category, DiagnosisCategory.DIAGNOSIS_BLOCKED)
        self.assertEqual(result.reason, "verification_identity_mismatch")

    def test_reason_budget_is_enforced(self):
        with self.assertRaises(ValueError):
            DiagnosisInput(
                request_id="request-1",
                mission_id="mission-1",
                project_id="project-1",
                task_id="task-1",
                execution_status=DiagnosisExecutionStatus.FAILED,
                execution_reason="x" * (MAX_DIAGNOSIS_REASON_LENGTH + 1),
            )

    def test_input_and_result_are_immutable(self):
        value = self.diagnosis(DiagnosisExecutionStatus.FAILED)
        with self.assertRaises(AttributeError):
            value.task_id = "other-task"

        result = DiagnosisEngine().diagnose(value)
        with self.assertRaises(AttributeError):
            result.category = DiagnosisCategory.NONE

    def test_invalid_execution_status_is_rejected(self):
        with self.assertRaises(ValueError):
            DiagnosisInput(
                request_id="request-1",
                mission_id="mission-1",
                project_id="project-1",
                task_id="task-1",
                execution_status="failed",
                execution_reason="failure",
            )


if __name__ == "__main__":
    unittest.main()
