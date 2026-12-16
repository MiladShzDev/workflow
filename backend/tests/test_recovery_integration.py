import unittest

from agent.domain.diagnosis import DiagnosisCategory, DiagnosisResult
from agent.domain.recovery import (
    RecoveryBudgetConsumption,
    RecoveryInput,
    RecoveryManager,
    RecoveryStrategy,
)
from agent.domain.recovery_integration import (
    RecoveryIntegrationBoundary,
    RecoveryIntegrationStrategy,
)


class RecoveryIntegrationBoundaryTests(unittest.TestCase):
    def decision(self, strategy=RecoveryStrategy.RETRY):
        diagnosis = DiagnosisResult(
            DiagnosisCategory.EXECUTION_FAILED,
            "request-1",
            "mission-1",
            "project-1",
            "task-1",
            "provider_execution_failed",
        )
        if strategy is RecoveryStrategy.REPLAN:
            value = RecoveryManager().decide(
                RecoveryInput(
                    diagnosis,
                    RecoveryBudgetConsumption(2, 2, 0, 2),
                )
            )
        elif strategy is RecoveryStrategy.NONE:
            diagnosis = DiagnosisResult(
                DiagnosisCategory.NONE,
                "request-1",
                "mission-1",
                "project-1",
                "task-1",
                "verification_succeeded",
            )
            value = RecoveryManager().decide(RecoveryInput(diagnosis))
        elif strategy is RecoveryStrategy.BLOCKED:
            diagnosis = DiagnosisResult(
                DiagnosisCategory.EXECUTION_BLOCKED,
                "request-1",
                "mission-1",
                "project-1",
                "task-1",
                "routing_blocked",
            )
            value = RecoveryManager().decide(RecoveryInput(diagnosis))
        else:
            value = RecoveryManager().decide(RecoveryInput(diagnosis))
        return value

    def test_retry_maps_to_phase14_request_without_provider_selection(self):
        result = RecoveryIntegrationBoundary().integrate(
            self.decision(), next_attempt_index=1
        )
        self.assertEqual(result.strategy, RecoveryIntegrationStrategy.RETRY)
        self.assertIsNotNone(result.retry)
        self.assertEqual(result.retry.next_attempt_index, 1)
        self.assertEqual(result.retry.request_id, "request-1")
        self.assertFalse(hasattr(result.retry, "provider_id"))

    def test_replan_maps_to_phase13_request(self):
        result = RecoveryIntegrationBoundary().integrate(
            self.decision(RecoveryStrategy.REPLAN), replan_attempt=1
        )
        self.assertEqual(result.strategy, RecoveryIntegrationStrategy.REPLAN)
        self.assertIsNotNone(result.replan)
        self.assertEqual(result.replan.replan_attempt, 1)
        self.assertEqual(result.replan.task_id, "task-1")
        self.assertFalse(hasattr(result.replan, "provider_id"))

    def test_terminal_strategies_carry_no_dispatch(self):
        for strategy in (RecoveryStrategy.NONE, RecoveryStrategy.BLOCKED):
            result = RecoveryIntegrationBoundary().integrate(self.decision(strategy))
            self.assertEqual(result.strategy.value, strategy.value)
            self.assertIsNone(result.retry)
            self.assertIsNone(result.replan)

    def test_retry_requires_attempt_index(self):
        with self.assertRaises(ValueError):
            RecoveryIntegrationBoundary().integrate(self.decision())

    def test_replan_requires_attempt_number(self):
        with self.assertRaises(ValueError):
            RecoveryIntegrationBoundary().integrate(
                self.decision(RecoveryStrategy.REPLAN)
            )

    def test_integration_preserves_identity(self):
        result = RecoveryIntegrationBoundary().integrate(
            self.decision(), next_attempt_index=1
        )
        self.assertEqual(
            (result.request_id, result.mission_id, result.project_id, result.task_id),
            ("request-1", "mission-1", "project-1", "task-1"),
        )

    def test_decision_is_immutable(self):
        result = RecoveryIntegrationBoundary().integrate(
            self.decision(), next_attempt_index=1
        )
        with self.assertRaises(AttributeError):
            result.strategy = RecoveryIntegrationStrategy.BLOCKED


if __name__ == "__main__":
    unittest.main()
