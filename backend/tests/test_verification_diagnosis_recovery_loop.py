import unittest

from agent.domain.diagnosis import DiagnosisEngine, DiagnosisExecutionStatus
from agent.domain.models import Task
from agent.domain.recovery import (
    RecoveryBudgetConsumption,
    RecoveryManager,
    RecoveryPolicy,
    RecoveryStrategy,
)
from agent.domain.recovery_integration import (
    RecoveryIntegrationBoundary,
    RecoveryIntegrationStrategy,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationEvidence,
)
from agent.domain.verification_diagnosis_recovery_loop import (
    VerificationDiagnosisRecoveryLoop,
    VerificationRecoveryLoopStatus,
)


class VerificationDiagnosisRecoveryLoopTests(unittest.TestCase):
    def setUp(self):
        self.task = Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Build",
            description="Build a bounded task",
            acceptance_criteria=("artifact exists",),
        )
        self.loop = VerificationDiagnosisRecoveryLoop(
            verification_engine=VerificationEngine(),
            diagnosis_engine=DiagnosisEngine(),
            recovery_manager=RecoveryManager(),
            recovery_integration=RecoveryIntegrationBoundary(),
        )

    def evidence(self, satisfied=True):
        return (
            VerificationEvidence(
                criterion="artifact exists",
                satisfied=satisfied,
                source="execution.result",
                detail="structured evidence",
            ),
        )

    def test_verified_execution_reaches_completed_without_recovery(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            evidence=self.evidence(),
        )
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.COMPLETED)
        self.assertEqual(result.integration.strategy, RecoveryIntegrationStrategy.NONE)
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.NONE)
        self.assertEqual(result.verification.status.value, "verified")

    def test_failed_verification_emits_bounded_retry(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            evidence=self.evidence(False),
        )
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.RETRY)
        self.assertEqual(result.integration.strategy, RecoveryIntegrationStrategy.RETRY)
        self.assertEqual(result.integration.retry.next_attempt_index, 1)
        self.assertIsNone(result.integration.replan)

    def test_retry_budget_exhaustion_emits_replan(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            evidence=self.evidence(False),
            budget_consumption=RecoveryBudgetConsumption(
                recovery_attempts=2,
                retry_attempts=2,
                replan_attempts=0,
                mission_recovery_attempts=2,
            ),
            policy=RecoveryPolicy(),
        )
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.REPLAN)
        self.assertEqual(result.integration.strategy, RecoveryIntegrationStrategy.REPLAN)
        self.assertEqual(result.integration.replan.replan_attempt, 1)

    def test_recovery_budget_exhaustion_blocks(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            evidence=self.evidence(False),
            budget_consumption=RecoveryBudgetConsumption(
                recovery_attempts=3,
                retry_attempts=2,
                replan_attempts=1,
                mission_recovery_attempts=3,
            ),
        )
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.BLOCKED)
        self.assertEqual(result.integration.strategy, RecoveryIntegrationStrategy.BLOCKED)

    def test_blocked_execution_is_terminal_without_verification(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.BLOCKED,
            execution_reason="routing_blocked",
        )
        self.assertIsNone(result.verification)
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.BLOCKED)
        self.assertEqual(result.diagnosis.reason, "routing_blocked")

    def test_failed_execution_emits_retry_without_verification(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.FAILED,
            execution_reason="provider_execution_failed",
        )
        self.assertIsNone(result.verification)
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.RETRY)
        self.assertEqual(result.integration.retry.next_attempt_index, 1)

    def test_cancelled_execution_is_terminal(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.CANCELLED,
            execution_reason="cancelled_by_request",
        )
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.BLOCKED)
        self.assertEqual(result.diagnosis.reason, "cancelled_by_request")

    def test_retry_can_be_disabled_and_replan_can_be_disabled(self):
        result = self.loop.evaluate(
            request_id="request-1",
            task=self.task,
            execution_status=DiagnosisExecutionStatus.COMPLETED,
            execution_reason="provider_execution_completed",
            evidence=self.evidence(False),
            policy=RecoveryPolicy(allow_retry=False, allow_replan=False),
        )
        self.assertEqual(result.status, VerificationRecoveryLoopStatus.BLOCKED)
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.BLOCKED)

    def test_loop_rejects_invalid_task(self):
        with self.assertRaises(ValueError):
            self.loop.evaluate(
                request_id="request-1",
                task="task-1",
                execution_status=DiagnosisExecutionStatus.FAILED,
                execution_reason="failure",
            )


if __name__ == "__main__":
    unittest.main()
