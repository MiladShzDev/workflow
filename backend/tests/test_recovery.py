import unittest

from agent.domain.diagnosis import DiagnosisCategory, DiagnosisResult
from agent.domain.recovery import (
    MAX_RECOVERY_ATTEMPTS,
    RecoveryBudgetConsumption,
    RecoveryDecision,
    RecoveryInput,
    RecoveryManager,
    RecoveryPolicy,
    RecoveryStrategy,
)


class RecoveryManagerTests(unittest.TestCase):
    def diagnosis(self, category=DiagnosisCategory.EXECUTION_FAILED):
        return DiagnosisResult(category, "request-1", "mission-1", "project-1", "task-1", "failure")

    def test_failure_consumes_one_bounded_retry_budget(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis()))
        self.assertEqual(result.strategy, RecoveryStrategy.RETRY)
        self.assertEqual(result.budget_consumption.recovery_attempts, 1)
        self.assertEqual(result.budget_consumption.retry_attempts, 1)
        self.assertIsNone(result.provider_id)

    def test_failed_verification_retries_without_selecting_provider(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis(DiagnosisCategory.VERIFICATION_FAILED)))
        self.assertEqual(result.strategy, RecoveryStrategy.RETRY)
        self.assertIsNone(result.provider_id)

    def test_retry_budget_exhaustion_falls_back_to_replan(self):
        result = RecoveryManager().decide(
            RecoveryInput(
                self.diagnosis(),
                RecoveryBudgetConsumption(2, 2, 0, 2),
            )
        )
        self.assertEqual(result.strategy, RecoveryStrategy.REPLAN)
        self.assertEqual(result.budget_consumption.replan_attempts, 1)
        self.assertEqual(result.budget_consumption.recovery_attempts, 3)

    def test_all_recovery_budgets_exhausted_blocks(self):
        result = RecoveryManager().decide(
            RecoveryInput(self.diagnosis(), RecoveryBudgetConsumption(3, 2, 1, 4))
        )
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)
        self.assertEqual(result.reason, "recovery_attempt_budget_exhausted")

    def test_mission_budget_exhaustion_blocks(self):
        result = RecoveryManager().decide(
            RecoveryInput(self.diagnosis(), RecoveryBudgetConsumption(mission_recovery_attempts=4))
        )
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)

    def test_blocked_execution_does_not_retry(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis(DiagnosisCategory.EXECUTION_BLOCKED)))
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)

    def test_cancelled_execution_does_not_retry(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis(DiagnosisCategory.CANCELLED)))
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)

    def test_blocked_verification_does_not_retry(self):
        result = RecoveryManager().decide(
            RecoveryInput(self.diagnosis(DiagnosisCategory.VERIFICATION_BLOCKED))
        )
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)

    def test_diagnosis_blocked_does_not_retry(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis(DiagnosisCategory.DIAGNOSIS_BLOCKED)))
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)

    def test_success_requires_no_recovery(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis(DiagnosisCategory.NONE)))
        self.assertEqual(result.strategy, RecoveryStrategy.NONE)

    def test_retry_can_be_disabled(self):
        result = RecoveryManager().decide(
            RecoveryInput(self.diagnosis()), policy=RecoveryPolicy(allow_retry=False)
        )
        self.assertEqual(result.strategy, RecoveryStrategy.REPLAN)

    def test_replan_can_be_disabled_after_retry_exhaustion(self):
        result = RecoveryManager().decide(
            RecoveryInput(self.diagnosis(), RecoveryBudgetConsumption(2, 2, 0, 2)),
            policy=RecoveryPolicy(allow_replan=False),
        )
        self.assertEqual(result.strategy, RecoveryStrategy.BLOCKED)

    def test_policy_rejects_unbounded_values(self):
        with self.assertRaises(ValueError):
            RecoveryPolicy(max_recovery_attempts=MAX_RECOVERY_ATTEMPTS + 1)

    def test_budget_rejects_invalid_relationship(self):
        with self.assertRaises(ValueError):
            RecoveryBudgetConsumption(recovery_attempts=1, retry_attempts=2)

    def test_decision_is_immutable(self):
        result = RecoveryManager().decide(RecoveryInput(self.diagnosis()))
        with self.assertRaises(AttributeError):
            result.strategy = RecoveryStrategy.BLOCKED

    def test_input_requires_typed_diagnosis(self):
        with self.assertRaises(ValueError):
            RecoveryInput("invalid")

    def test_provider_selection_is_forbidden(self):
        with self.assertRaises(ValueError):
            RecoveryDecision(
                RecoveryStrategy.RETRY, "request-1", "mission-1", "project-1", "task-1",
                "retry", RecoveryBudgetConsumption(), "provider-1"
            )


if __name__ == "__main__":
    unittest.main()
