import unittest

from agent.domain.diagnosis import (
    MAX_DIAGNOSIS_REASON_LENGTH,
    DiagnosisEngine,
    DiagnosisExecutionStatus,
)
from agent.domain.models import Task
from agent.domain.recovery import RecoveryManager
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.verification import VerificationEngine
from agent.domain.verification_diagnosis_recovery_loop import (
    VerificationDiagnosisRecoveryLoop,
)


class VerificationDiagnosisRecoveryReasonBoundsTests(unittest.TestCase):
    def test_oversized_execution_reason_is_bounded_at_loop_boundary(self):
        loop = VerificationDiagnosisRecoveryLoop(
            verification_engine=VerificationEngine(),
            diagnosis_engine=DiagnosisEngine(),
            recovery_manager=RecoveryManager(),
            recovery_integration=RecoveryIntegrationBoundary(),
        )
        task = Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Execute task",
            description="Bound execution diagnostics",
            acceptance_criteria=("artifact exists",),
        )

        result = loop.evaluate(
            request_id="request-1",
            task=task,
            execution_status=DiagnosisExecutionStatus.FAILED,
            execution_reason="x" * (MAX_DIAGNOSIS_REASON_LENGTH * 4),
        )

        self.assertEqual(
            result.diagnosis.reason,
            "x" * MAX_DIAGNOSIS_REASON_LENGTH,
        )


if __name__ == "__main__":
    unittest.main()
