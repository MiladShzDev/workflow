import unittest

from agent.domain.autonomous_lifecycle import (
    AutonomousExecutionLifecycle,
    AutonomousLifecycleInput,
)
from agent.domain.diagnosis import DiagnosisExecutionStatus
from agent.domain.models import Task
from agent.domain.recovery import RecoveryBudgetConsumption, RecoveryStrategy
from agent.domain.recovery_integration import RecoveryIntegrationStrategy
from agent.domain.verification import VerificationEvidence, VerificationInput


def make_task() -> Task:
    return Task(
        id="task-1",
        mission_id="mission-1",
        project_id="project-1",
        title="Implement feature",
        description="Implement and verify the feature.",
        acceptance_criteria=("tests_pass", "artifact_present"),
    )


def verified_input() -> VerificationInput:
    return VerificationInput.from_task(
        make_task(),
        (
            VerificationEvidence(
                criterion="tests_pass",
                satisfied=True,
                source="test-run",
                detail="All focused tests passed.",
            ),
            VerificationEvidence(
                criterion="artifact_present",
                satisfied=True,
                source="workspace-check",
                detail="Expected artifact is present.",
            ),
        ),
    )


def failed_verification_input() -> VerificationInput:
    return VerificationInput.from_task(
        make_task(),
        (
            VerificationEvidence(
                criterion="tests_pass",
                satisfied=False,
                source="test-run",
                detail="One test failed.",
            ),
            VerificationEvidence(
                criterion="artifact_present",
                satisfied=True,
                source="workspace-check",
                detail="Expected artifact is present.",
            ),
        ),
    )


class AutonomousExecutionLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.lifecycle = AutonomousExecutionLifecycle()
        self.task = make_task()

    def test_verified_execution_is_terminal_success(self) -> None:
        result = self.lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id="request-1",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.COMPLETED,
                execution_reason="execution_completed",
                verification=verified_input(),
            )
        )

        self.assertEqual(result.verification.status.value, "verified")
        self.assertEqual(result.diagnosis.category.value, "none")
        self.assertIs(result.recovery.strategy, RecoveryStrategy.NONE)
        self.assertIs(result.integration.strategy, RecoveryIntegrationStrategy.NONE)
        self.assertIsNone(result.integration.retry)
        self.assertIsNone(result.integration.replan)

    def test_execution_failure_becomes_bounded_retry_intent(self) -> None:
        result = self.lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id="request-2",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.FAILED,
                execution_reason="provider_execution_failed",
                next_attempt_index=1,
            )
        )

        self.assertIsNone(result.verification)
        self.assertEqual(result.diagnosis.category.value, "execution_failed")
        self.assertIs(result.recovery.strategy, RecoveryStrategy.RETRY)
        self.assertIs(result.integration.strategy, RecoveryIntegrationStrategy.RETRY)
        self.assertEqual(result.integration.retry.next_attempt_index, 1)
        self.assertEqual(result.integration.retry.request_id, "request-2")

    def test_verification_failure_becomes_retry_intent(self) -> None:
        result = self.lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id="request-3",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.COMPLETED,
                execution_reason="execution_completed",
                verification=failed_verification_input(),
                next_attempt_index=2,
            )
        )

        self.assertEqual(result.verification.status.value, "failed")
        self.assertEqual(result.diagnosis.category.value, "verification_failed")
        self.assertIs(result.recovery.strategy, RecoveryStrategy.RETRY)
        self.assertIs(result.integration.strategy, RecoveryIntegrationStrategy.RETRY)
        self.assertEqual(result.integration.retry.next_attempt_index, 2)

    def test_retry_budget_exhaustion_translates_to_replan(self) -> None:
        result = self.lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id="request-4",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.FAILED,
                execution_reason="provider_execution_failed",
                recovery_budget=RecoveryBudgetConsumption(
                    recovery_attempts=2,
                    retry_attempts=2,
                    replan_attempts=0,
                    mission_recovery_attempts=2,
                ),
                replan_attempt=1,
            )
        )

        self.assertIs(result.recovery.strategy, RecoveryStrategy.REPLAN)
        self.assertIs(result.integration.strategy, RecoveryIntegrationStrategy.REPLAN)
        self.assertEqual(result.integration.replan.replan_attempt, 1)

    def test_blocked_execution_has_no_dispatch(self) -> None:
        result = self.lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id="request-5",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.BLOCKED,
                execution_reason="execution_blocked",
            )
        )

        self.assertEqual(result.diagnosis.category.value, "execution_blocked")
        self.assertIs(result.recovery.strategy, RecoveryStrategy.BLOCKED)
        self.assertIs(result.integration.strategy, RecoveryIntegrationStrategy.BLOCKED)
        self.assertIsNone(result.integration.retry)
        self.assertIsNone(result.integration.replan)

    def test_completed_execution_requires_verification_input(self) -> None:
        with self.assertRaises(ValueError):
            AutonomousLifecycleInput(
                request_id="request-6",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.COMPLETED,
                execution_reason="execution_completed",
            )

    def test_non_completed_execution_rejects_verification_input(self) -> None:
        with self.assertRaises(ValueError):
            AutonomousLifecycleInput(
                request_id="request-7",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.FAILED,
                execution_reason="provider_execution_failed",
                verification=verified_input(),
            )

    def test_retry_requires_attempt_index_at_integration_boundary(self) -> None:
        with self.assertRaises(ValueError):
            self.lifecycle.evaluate(
                AutonomousLifecycleInput(
                    request_id="request-8",
                    task=self.task,
                    execution_status=DiagnosisExecutionStatus.FAILED,
                    execution_reason="provider_execution_failed",
                )
            )

    def test_replan_requires_attempt_number_at_integration_boundary(self) -> None:
        with self.assertRaises(ValueError):
            self.lifecycle.evaluate(
                AutonomousLifecycleInput(
                    request_id="request-9",
                    task=self.task,
                    execution_status=DiagnosisExecutionStatus.FAILED,
                    execution_reason="provider_execution_failed",
                    recovery_budget=RecoveryBudgetConsumption(
                        recovery_attempts=2,
                        retry_attempts=2,
                        replan_attempts=0,
                        mission_recovery_attempts=2,
                    ),
                )
            )

    def test_identity_is_preserved_across_all_boundaries(self) -> None:
        result = self.lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id="request-10",
                task=self.task,
                execution_status=DiagnosisExecutionStatus.COMPLETED,
                execution_reason="execution_completed",
                verification=verified_input(),
            )
        )

        for value in (
            result.diagnosis.request_id,
            result.recovery.request_id,
            result.integration.request_id,
        ):
            self.assertEqual(value, "request-10")
        self.assertEqual(result.mission_id, "mission-1")
        self.assertEqual(result.project_id, "project-1")
        self.assertEqual(result.task_id, "task-1")


if __name__ == "__main__":
    unittest.main()
