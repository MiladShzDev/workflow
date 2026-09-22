import unittest

from agent.domain.autonomous_repair import AutonomousRepairOrchestrator
from agent.domain.diagnosis import DiagnosisCategory
from agent.domain.models import Task
from agent.domain.recovery import RecoveryPolicy
from agent.domain.verification import VerificationEvidence, VerificationStatus
from agent.providers.orchestration import (
    ProviderAttemptEvidence,
    ProviderBudgetConsumption,
    ProviderOrchestrationResult,
    ProviderOrchestrationStatus,
    ProviderRoutingEvidence,
    ProviderSessionState,
)


def execution(task, request_id, status, reason, attempt):
    evidence = ProviderAttemptEvidence(
        session_id=f"session-{attempt}",
        request_id=request_id,
        task_id=task.id,
        provider_id="provider-a",
        attempt_index=attempt,
        terminal_state=(
            ProviderSessionState.COMPLETED
            if status is ProviderOrchestrationStatus.COMPLETED
            else ProviderSessionState.FAILED
        ),
        terminal_reason=reason,
        routing_evidence=ProviderRoutingEvidence(
            selected_provider_id="provider-a",
            candidate_provider_ids=("provider-a",),
        ),
        budget_consumed=ProviderBudgetConsumption(attempts=attempt + 1),
    )
    return ProviderOrchestrationResult(
        status=status,
        request_id=request_id,
        task_id=task.id,
        selected_provider_id="provider-a",
        attempts=(evidence,),
        terminal_reason=reason,
        budget_consumption=ProviderBudgetConsumption(attempts=attempt + 1),
    )


class AutonomousRepairOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.task = Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Repair Flutter project",
            description="Build, test, diagnose and repair",
            acceptance_criteria=("tests_pass", "artifact_present"),
        )

    def test_failure_is_reexecuted_and_then_verified(self):
        calls = []
        outcomes = [
            execution(self.task, "request-1", ProviderOrchestrationStatus.FAILED, "flutter_test_failed", 0),
            execution(self.task, "request-1", ProviderOrchestrationStatus.COMPLETED, "provider_completed", 1),
        ]

        def execute(attempt, diagnosis):
            calls.append((attempt, diagnosis))
            return outcomes[attempt]

        def verify(task, result):
            return (
                VerificationEvidence("tests_pass", True, "flutter_test", "flutter test passed"),
                VerificationEvidence("artifact_present", True, "workspace", "artifact exists"),
            )

        result = AutonomousRepairOrchestrator(
            policy=RecoveryPolicy(max_recovery_attempts=2, max_retry_attempts=1, max_replan_attempts=0)
        ).run(task=self.task, execute_attempt=execute, verify=verify)

        self.assertTrue(result.completed)
        self.assertEqual(len(result.attempts), 2)
        self.assertEqual(calls[1][0], 1)
        self.assertEqual(calls[1][1], "flutter_test_failed")
        self.assertEqual(result.terminal.lifecycle.verification.status, VerificationStatus.VERIFIED)

    def test_repeated_failure_stops_at_recovery_budget(self):
        calls = []
        outcomes = [
            execution(self.task, "request-2", ProviderOrchestrationStatus.FAILED, "flutter_test_failed", 0),
            execution(self.task, "request-2", ProviderOrchestrationStatus.FAILED, "flutter_test_failed", 1),
        ]

        def execute(attempt, diagnosis):
            calls.append(attempt)
            return outcomes[attempt]

        result = AutonomousRepairOrchestrator(
            policy=RecoveryPolicy(max_recovery_attempts=1, max_retry_attempts=1, max_replan_attempts=0)
        ).run(
            task=self.task,
            execute_attempt=execute,
            verify=lambda *_: (),
        )

        self.assertFalse(result.completed)
        self.assertEqual(len(result.attempts), 2)
        self.assertEqual(result.terminal.lifecycle.diagnosis.category, DiagnosisCategory.EXECUTION_FAILED)
        self.assertEqual(result.terminal.lifecycle.integration.strategy.value, "blocked")

    def test_replan_is_explicit_and_bounded(self):
        replans = []
        outcomes = [
            execution(self.task, "request-3", ProviderOrchestrationStatus.FAILED, "repair_required", 0),
            execution(self.task, "request-3", ProviderOrchestrationStatus.COMPLETED, "provider_completed", 1),
        ]

        def replan(task, attempt, reason):
            replans.append((task.id, attempt, reason))

        def execute(attempt, diagnosis):
            return outcomes[attempt]

        result = AutonomousRepairOrchestrator(
            policy=RecoveryPolicy(max_recovery_attempts=2, max_retry_attempts=0, max_replan_attempts=1)
        ).run(
            task=self.task,
            execute_attempt=execute,
            verify=lambda *_: (
                VerificationEvidence("tests_pass", True, "test", "pass"),
                VerificationEvidence("artifact_present", True, "workspace", "present"),
            ),
            replan=replan,
        )

        self.assertTrue(result.completed)
        self.assertEqual(replans, [("task-1", 1, "repair_required")])

    def test_provider_orchestration_identity_is_fail_closed(self):
        wrong = execution(self.task, "request-4", ProviderOrchestrationStatus.FAILED, "failure", 0)
        wrong = ProviderOrchestrationResult(
            status=wrong.status,
            request_id=wrong.request_id,
            task_id="other-task",
            selected_provider_id=wrong.selected_provider_id,
            attempts=wrong.attempts,
            terminal_reason=wrong.terminal_reason,
            budget_consumption=wrong.budget_consumption,
        )

        with self.assertRaises(ValueError):
            AutonomousRepairOrchestrator().run(
                task=self.task,
                execute_attempt=lambda *_: wrong,
                verify=lambda *_: (),
            )


if __name__ == "__main__":
    unittest.main()
