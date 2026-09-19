import unittest

from agent.domain.autonomous_runtime import AutonomousRuntimeIntegration
from agent.domain.diagnosis import DiagnosisExecutionStatus
from agent.domain.models import Task
from agent.domain.recovery import RecoveryBudgetConsumption, RecoveryPolicy, RecoveryStrategy
from agent.domain.recovery_integration import RecoveryIntegrationStrategy
from agent.domain.verification import VerificationEvidence, VerificationStatus
from agent.providers.orchestration import (
    ProviderBudgetConsumption,
    ProviderOrchestrationResult,
    ProviderOrchestrationStatus,
)


class AutonomousRuntimeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.task = Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Runtime integration",
            description="Connect Phase 14 outcome to Phase 15",
            acceptance_criteria=("completed",),
        )

    def _execution(self, status, reason="provider_execution_failed"):
        return ProviderOrchestrationResult(
            status=status,
            request_id="request-1",
            task_id=self.task.id,
            selected_provider_id=(
                "provider-a"
                if status is not ProviderOrchestrationStatus.BLOCKED
                else None
            ),
            attempts=(),
            terminal_reason=reason,
            budget_consumption=ProviderBudgetConsumption(),
        )

    def test_completed_phase14_outcome_enters_verification(self):
        execution = self._execution(
            ProviderOrchestrationStatus.COMPLETED,
            "provider_completed",
        )
        result = AutonomousRuntimeIntegration().evaluate(
            task=self.task,
            execution=execution,
            verification_evidence=(
                VerificationEvidence(
                    criterion="completed",
                    satisfied=True,
                    source="provider_orchestration",
                    detail="Phase 14 completed",
                ),
            ),
        )
        self.assertEqual(result.lifecycle.verification.status, VerificationStatus.VERIFIED)
        self.assertEqual(result.lifecycle.diagnosis.execution_status, DiagnosisExecutionStatus.COMPLETED)
        self.assertEqual(result.lifecycle.recovery.strategy, RecoveryStrategy.NONE)
        self.assertEqual(result.lifecycle.integration.strategy, RecoveryIntegrationStrategy.NONE)
        self.assertEqual(result.lifecycle.request_id, execution.request_id)

    def test_failed_phase14_outcome_produces_bounded_retry_intent(self):
        execution = self._execution(ProviderOrchestrationStatus.FAILED)
        result = AutonomousRuntimeIntegration().evaluate(
            task=self.task,
            execution=execution,
            recovery_policy=RecoveryPolicy(
                max_recovery_attempts=2,
                max_retry_attempts=1,
                max_replan_attempts=0,
                max_mission_recovery_attempts=2,
            ),
            next_attempt_index=1,
        )
        self.assertEqual(result.lifecycle.diagnosis.execution_status, DiagnosisExecutionStatus.FAILED)
        self.assertEqual(result.lifecycle.recovery.strategy, RecoveryStrategy.RETRY)
        self.assertEqual(result.lifecycle.integration.strategy, RecoveryIntegrationStrategy.RETRY)
        self.assertEqual(result.lifecycle.integration.retry.next_attempt_index, 1)
        self.assertEqual(result.lifecycle.integration.retry.request_id, "request-1")

    def test_failed_retry_budget_can_produce_replan_intent(self):
        execution = self._execution(ProviderOrchestrationStatus.FAILED)
        result = AutonomousRuntimeIntegration().evaluate(
            task=self.task,
            execution=execution,
            recovery_budget=RecoveryBudgetConsumption(
                recovery_attempts=1,
                retry_attempts=1,
                replan_attempts=0,
                mission_recovery_attempts=1,
            ),
            recovery_policy=RecoveryPolicy(
                max_recovery_attempts=2,
                max_retry_attempts=1,
                max_replan_attempts=1,
                max_mission_recovery_attempts=2,
            ),
            replan_attempt=1,
        )
        self.assertEqual(result.lifecycle.recovery.strategy, RecoveryStrategy.REPLAN)
        self.assertEqual(result.lifecycle.integration.strategy, RecoveryIntegrationStrategy.REPLAN)
        self.assertEqual(result.lifecycle.integration.replan.replan_attempt, 1)

    def test_blocked_phase14_outcome_is_terminal_without_dispatch(self):
        execution = self._execution(
            ProviderOrchestrationStatus.BLOCKED,
            "no_eligible_provider",
        )
        result = AutonomousRuntimeIntegration().evaluate(
            task=self.task,
            execution=execution,
        )
        self.assertEqual(result.lifecycle.diagnosis.execution_status, DiagnosisExecutionStatus.BLOCKED)
        self.assertEqual(result.lifecycle.recovery.strategy, RecoveryStrategy.BLOCKED)
        self.assertEqual(result.lifecycle.integration.strategy, RecoveryIntegrationStrategy.BLOCKED)
        self.assertIsNone(result.lifecycle.integration.retry)
        self.assertIsNone(result.lifecycle.integration.replan)

    def test_cancelled_phase14_outcome_is_terminal_without_dispatch(self):
        execution = self._execution(
            ProviderOrchestrationStatus.CANCELLED,
            "cancelled_by_request",
        )
        result = AutonomousRuntimeIntegration().evaluate(
            task=self.task,
            execution=execution,
        )
        self.assertEqual(result.lifecycle.diagnosis.execution_status, DiagnosisExecutionStatus.CANCELLED)
        self.assertEqual(result.lifecycle.recovery.strategy, RecoveryStrategy.BLOCKED)

    def test_completed_requires_verification_evidence(self):
        with self.assertRaises(ValueError):
            AutonomousRuntimeIntegration().evaluate(
                task=self.task,
                execution=self._execution(ProviderOrchestrationStatus.COMPLETED),
            )

    def test_non_completed_rejects_verification_evidence(self):
        with self.assertRaises(ValueError):
            AutonomousRuntimeIntegration().evaluate(
                task=self.task,
                execution=self._execution(ProviderOrchestrationStatus.FAILED),
                verification_evidence=(
                    VerificationEvidence(
                        criterion="completed",
                        satisfied=False,
                        source="test",
                    ),
                ),
            )

    def test_identity_mismatch_is_fail_closed(self):
        other_task = Task(
            id="task-2",
            mission_id="mission-1",
            project_id="project-1",
            title="Other",
            description="Other",
            acceptance_criteria=("completed",),
        )
        with self.assertRaises(ValueError):
            AutonomousRuntimeIntegration().evaluate(
                task=other_task,
                execution=self._execution(ProviderOrchestrationStatus.FAILED),
            )

    def test_retry_requires_explicit_attempt_index(self):
        with self.assertRaises(ValueError):
            AutonomousRuntimeIntegration().evaluate(
                task=self.task,
                execution=self._execution(ProviderOrchestrationStatus.FAILED),
            )

    def test_replan_requires_explicit_attempt_number(self):
        execution = self._execution(ProviderOrchestrationStatus.FAILED)
        with self.assertRaises(ValueError):
            AutonomousRuntimeIntegration().evaluate(
                task=self.task,
                execution=execution,
                recovery_budget=RecoveryBudgetConsumption(
                    recovery_attempts=1,
                    retry_attempts=1,
                    replan_attempts=0,
                    mission_recovery_attempts=1,
                ),
                recovery_policy=RecoveryPolicy(
                    max_recovery_attempts=2,
                    max_retry_attempts=1,
                    max_replan_attempts=1,
                    max_mission_recovery_attempts=2,
                ),
            )

    def test_execution_and_lifecycle_identity_are_preserved(self):
        execution = self._execution(ProviderOrchestrationStatus.FAILED)
        result = AutonomousRuntimeIntegration().evaluate(
            task=self.task,
            execution=execution,
            next_attempt_index=1,
        )
        self.assertEqual(
            (result.execution.request_id, result.execution.task_id),
            (result.lifecycle.request_id, result.lifecycle.task_id),
        )


if __name__ == "__main__":
    unittest.main()
