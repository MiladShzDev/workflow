from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task
from agent.domain.project_lifecycle import (
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationInput,
    VerificationResult,
    VerificationStatus,
)


@dataclass(frozen=True, slots=True)
class ProjectVerificationIntegrationResult:
    verification: VerificationResult
    lifecycle_state: ProjectLifecycleState


class ProjectVerificationIntegrator:
    """Integrate task verification with project lifecycle state.

    No command execution, filesystem access, task mutation, or provider
    selection is performed here. Evidence must already be produced by an
    authorized caller.
    """

    def __init__(self, engine: VerificationEngine | None = None) -> None:
        self._engine = engine or VerificationEngine()

    def verify(
        self,
        state: ProjectLifecycleState,
        task: Task,
        verification: VerificationInput,
    ) -> ProjectVerificationIntegrationResult:
        if not isinstance(state, ProjectLifecycleState):
            raise ValueError("state must be ProjectLifecycleState")
        if not isinstance(task, Task):
            raise ValueError("task must be Task")
        if not isinstance(verification, VerificationInput):
            raise ValueError("verification must be VerificationInput")
        if state.identity.project_id != task.project_id:
            raise ValueError("task project_id does not match lifecycle identity")
        if state.stage is not ProjectLifecycleStage.READY:
            raise ValueError("project verification requires READY lifecycle state")

        verifying_state = state.transition(
            ProjectLifecycleStage.VERIFYING,
            operation=ProjectLifecycleOperation.VERIFY,
            operation_id=task.id,
        )
        result = self._engine.verify(task, verification)
        target = (
            ProjectLifecycleStage.COMPLETED
            if result.status is VerificationStatus.VERIFIED
            else ProjectLifecycleStage.FAILED
        )
        return ProjectVerificationIntegrationResult(
            verification=result,
            lifecycle_state=verifying_state.transition(target),
        )
