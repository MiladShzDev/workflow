import unittest

from agent.domain.diagnosis import (
    DiagnosisCategory,
    DiagnosisEngine,
    DiagnosisExecutionStatus,
    DiagnosisInput,
    DiagnosisResult,
)
from agent.domain.software_factory import SoftwareFactoryStage
from agent.domain.software_factory_diagnosis import (
    SoftwareFactoryDiagnosisBoundary,
)
from agent.domain.verification import VerificationEngine, VerificationEvidence, VerificationStatus
from tests.test_software_factory_verification import SoftwareFactoryVerificationBoundaryTests


class RecordingDiagnosisEngine(DiagnosisEngine):
    def __init__(self):
        self.calls = []

    def diagnose(self, diagnosis):
        self.calls.append(diagnosis)
        return super().diagnose(diagnosis)


class SoftwareFactoryDiagnosisBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _fixture(self):
        return await SoftwareFactoryVerificationBoundaryTests()._fixture()

    async def _verify(self, evidence):
        _, task, lifecycle = await self._fixture()
        from agent.domain.software_factory_verification import SoftwareFactoryVerificationBoundary

        return (
            task,
            SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
                lifecycle=lifecycle,
                task=task,
                evidence=evidence,
            ),
        )

    async def test_verified_result_diagnoses_as_none(self):
        task, verification = await self._verify(
            (VerificationEvidence("tests pass", True, "test-run"),)
        )
        result = SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()).diagnose_task(
            verification=verification,
            task=task,
        )
        self.assertEqual(result.diagnosis.category, DiagnosisCategory.NONE)
        self.assertEqual(result.diagnosis.reason, "verification_succeeded")
        self.assertIs(result.run, verification.run)

    async def test_failed_verification_diagnoses_verification_failed(self):
        task, verification = await self._verify(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        result = SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()).diagnose_task(
            verification=verification,
            task=task,
        )
        self.assertEqual(
            result.diagnosis.category,
            DiagnosisCategory.VERIFICATION_FAILED,
        )
        self.assertEqual(result.diagnosis.reason, "acceptance_criterion_failed")

    async def test_blocked_verification_diagnoses_verification_blocked(self):
        task, verification = await self._verify(())
        self.assertEqual(verification.verification.status, VerificationStatus.BLOCKED)
        result = SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()).diagnose_task(
            verification=verification,
            task=task,
        )
        self.assertEqual(
            result.diagnosis.category,
            DiagnosisCategory.VERIFICATION_BLOCKED,
        )

    async def test_operation_id_is_the_diagnosis_request_identity(self):
        task, verification = await self._verify(
            (VerificationEvidence("tests pass", True, "test-run"),)
        )
        result = SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()).diagnose_task(
            verification=verification,
            task=task,
        )
        self.assertEqual(
            result.diagnosis.request_id,
            verification.lifecycle.operation.operation_id,
        )

    async def test_engine_is_the_only_diagnosis_authority(self):
        task, verification = await self._verify(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        engine = RecordingDiagnosisEngine()
        result = SoftwareFactoryDiagnosisBoundary(engine).diagnose_task(
            verification=verification,
            task=task,
        )
        self.assertEqual(len(engine.calls), 1)
        self.assertIs(engine.calls[0].verification, verification.verification)
        self.assertEqual(
            result.diagnosis.category,
            DiagnosisCategory.VERIFICATION_FAILED,
        )

    async def test_identity_mismatch_is_rejected_before_engine(self):
        task, verification = await self._verify(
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
        engine = RecordingDiagnosisEngine()
        with self.assertRaises(ValueError):
            SoftwareFactoryDiagnosisBoundary(engine).diagnose_task(
                verification=verification,
                task=other_task,
            )
        self.assertEqual(engine.calls, [])

    async def test_stage_is_not_mutated_by_diagnosis(self):
        task, verification = await self._verify(
            (VerificationEvidence("tests pass", False, "test-run", "failed"),)
        )
        result = SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()).diagnose_task(
            verification=verification,
            task=task,
        )
        self.assertEqual(result.run, verification.run)
        self.assertEqual(
            result.run.stages[-1].stage,
            SoftwareFactoryStage.VERIFICATION,
        )

    async def test_result_requires_verification_run_identity(self):
        task, verification = await self._verify(
            (VerificationEvidence("tests pass", True, "test-run"),)
        )
        engine = DiagnosisEngine()
        diagnosis = engine.diagnose(
            __import__("agent.domain.diagnosis", fromlist=["DiagnosisInput"]).DiagnosisInput(
                request_id=verification.lifecycle.operation.operation_id,
                mission_id=task.mission_id,
                project_id=task.project_id,
                task_id=task.id,
                execution_status=__import__("agent.domain.diagnosis", fromlist=["DiagnosisExecutionStatus"]).DiagnosisExecutionStatus.COMPLETED,
                execution_reason="tests_passed",
                verification=verification.verification,
            )
        )
        from agent.domain.software_factory_diagnosis import SoftwareFactoryDiagnosisResult

        with self.assertRaises(ValueError):
            SoftwareFactoryDiagnosisResult(
                run=verification.run,
                task=task,
                verification=verification,
                diagnosis=DiagnosisResult(
                    category=diagnosis.category,
                    request_id=diagnosis.request_id,
                    mission_id=diagnosis.mission_id,
                    project_id=diagnosis.project_id,
                    task_id="other-task",
                    reason=diagnosis.reason,
                ),
            )


if __name__ == "__main__":
    unittest.main()
