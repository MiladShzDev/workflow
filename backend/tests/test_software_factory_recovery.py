import unittest

from agent.domain.diagnosis import DiagnosisCategory, DiagnosisEngine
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
from agent.domain.software_factory import SoftwareFactoryStage
from agent.domain.software_factory_diagnosis import SoftwareFactoryDiagnosisBoundary
from agent.domain.software_factory_recovery import SoftwareFactoryRecoveryBoundary
from agent.domain.verification import VerificationEngine, VerificationEvidence

from tests.test_software_factory_verification import (
    SoftwareFactoryVerificationBoundaryTests,
)


class SoftwareFactoryRecoveryBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _fixture(self):
        return await SoftwareFactoryVerificationBoundaryTests()._fixture()

    async def _diagnose(self, evidence):
        _, task, lifecycle = await self._fixture()
        from agent.domain.software_factory_verification import (
            SoftwareFactoryVerificationBoundary,
        )

        verification = SoftwareFactoryVerificationBoundary(
            VerificationEngine()
        ).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=evidence,
        )
        diagnosis = SoftwareFactoryDiagnosisBoundary(
            DiagnosisEngine()
        ).diagnose_task(
            verification=verification,
            task=task,
        )
        return task, diagnosis

    def _boundary(self, manager=None):
        return SoftwareFactoryRecoveryBoundary(
            manager or RecoveryManager(),
            RecoveryIntegrationBoundary(),
        )

    async def test_failed_verification_maps_to_bounded_retry_intent(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        result = self._boundary().recover_task(
            diagnosis=diagnosis,
            task=task,
            next_attempt_index=1,
        )
        self.assertEqual(
            diagnosis.diagnosis.category,
            DiagnosisCategory.VERIFICATION_FAILED,
        )
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.RETRY)
        self.assertEqual(
            result.integration.strategy,
            RecoveryIntegrationStrategy.RETRY,
        )
        self.assertEqual(result.integration.retry.next_attempt_index, 1)
        self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.RECOVERY)
        self.assertTrue(result.run.stages[-1].success)

    async def test_retry_requires_explicit_attempt_index(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        with self.assertRaises(ValueError):
            self._boundary().recover_task(diagnosis=diagnosis, task=task)

    async def test_retry_budget_falls_back_to_replan_intent(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        result = self._boundary().recover_task(
            diagnosis=diagnosis,
            task=task,
            budget_consumption=RecoveryBudgetConsumption(2, 2, 0, 2),
            replan_attempt=1,
        )
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.REPLAN)
        self.assertEqual(
            result.integration.strategy,
            RecoveryIntegrationStrategy.REPLAN,
        )
        self.assertEqual(result.integration.replan.replan_attempt, 1)

    async def test_blocked_verification_cannot_enter_recovery(self):
        task, diagnosis = await self._diagnose(())
        self.assertEqual(
            diagnosis.diagnosis.category,
            DiagnosisCategory.VERIFICATION_BLOCKED,
        )
        self.assertTrue(diagnosis.run.is_terminal())
        with self.assertRaises(ValueError):
            self._boundary().recover_task(diagnosis=diagnosis, task=task)

    async def test_budget_exhaustion_is_terminal_recovery_evidence(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        result = self._boundary().recover_task(
            diagnosis=diagnosis,
            task=task,
            budget_consumption=RecoveryBudgetConsumption(3, 2, 1, 4),
        )
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.BLOCKED)
        self.assertEqual(
            result.integration.strategy,
            RecoveryIntegrationStrategy.BLOCKED,
        )
        self.assertFalse(result.run.stages[-1].success)
        self.assertEqual(
            result.run.stages[-1].terminal_status.value,
            "blocked",
        )

    async def test_no_recovery_diagnosis_is_rejected_by_boundary(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", True, "test-run"),)
        )
        self.assertEqual(diagnosis.diagnosis.category, DiagnosisCategory.NONE)
        with self.assertRaises(ValueError):
            self._boundary().recover_task(diagnosis=diagnosis, task=task)

    async def test_recovery_manager_is_sole_decision_authority(self):
        class RecordingRecoveryManager(RecoveryManager):
            def __init__(self):
                self.calls = []

            def decide(self, recovery, *, policy=None):
                self.calls.append((recovery, policy))
                return super().decide(recovery, policy=policy)

        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        manager = RecordingRecoveryManager()
        result = self._boundary(manager).recover_task(
            diagnosis=diagnosis,
            task=task,
            next_attempt_index=1,
        )
        self.assertEqual(len(manager.calls), 1)
        self.assertIs(manager.calls[0][0].diagnosis, diagnosis.diagnosis)
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.RETRY)

    async def test_policy_is_forwarded_without_new_policy_authority(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        policy = RecoveryPolicy(
            max_recovery_attempts=1,
            max_retry_attempts=0,
            max_replan_attempts=1,
            max_mission_recovery_attempts=1,
        )
        result = self._boundary().recover_task(
            diagnosis=diagnosis,
            task=task,
            policy=policy,
            replan_attempt=1,
        )
        self.assertEqual(result.recovery.strategy, RecoveryStrategy.REPLAN)

    async def test_identity_mismatch_is_rejected_before_recovery_manager(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", True, "test-run"),)
        )
        from agent.domain.models import Task

        other_task = Task(
            "other-task",
            task.mission_id,
            task.project_id,
            task.title,
            task.description,
            task.acceptance_criteria,
            status=task.status,
        )
        with self.assertRaises(ValueError):
            self._boundary().recover_task(
                diagnosis=diagnosis,
                task=other_task,
            )

    async def test_result_is_immutable_and_preserves_identity(self):
        task, diagnosis = await self._diagnose(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        result = self._boundary().recover_task(
            diagnosis=diagnosis,
            task=task,
            next_attempt_index=1,
        )
        self.assertIs(result.diagnosis, diagnosis)
        self.assertEqual(result.recovery.request_id, diagnosis.diagnosis.request_id)
        with self.assertRaises(AttributeError):
            result.recovery = result.recovery


if __name__ == "__main__":
    unittest.main()
