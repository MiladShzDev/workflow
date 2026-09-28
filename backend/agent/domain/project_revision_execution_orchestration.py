from __future__ import annotations

from dataclasses import dataclass

from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import ProjectExecutionState, ProjectExecutionStatus
from agent.domain.project_revision_transaction import ProjectRevisionTransaction, ProjectRevisionTransactionStage


class ProjectRevisionExecutionOrchestrationError(ValueError):
    """Raised when a committed revision cannot safely enter execution orchestration."""


@dataclass(frozen=True, slots=True)
class ProjectRevisionExecutionActivation:
    """Side-effect-free activation contract for the existing project execution path."""

    project_id: str
    workspace_id: str
    revision_id: str
    project_version: str
    execution_lineage_id: str
    plan_id: str
    parent_project_version: str
    execution_state: ProjectExecutionState
    execution_model: ProjectExecutionModel

    def __post_init__(self) -> None:
        if not isinstance(self.execution_state, ProjectExecutionState):
            raise ProjectRevisionExecutionOrchestrationError("execution_state must be ProjectExecutionState")
        if not isinstance(self.execution_model, ProjectExecutionModel):
            raise ProjectRevisionExecutionOrchestrationError("execution_model must be ProjectExecutionModel")
        if self.execution_state.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectRevisionExecutionOrchestrationError("revision activation requires paused execution state")
        if self.project_id != self.execution_state.project_id or self.workspace_id != self.execution_state.workspace_id:
            raise ProjectRevisionExecutionOrchestrationError("activation identity does not match execution state")
        if self.plan_id != self.execution_state.plan_id:
            raise ProjectRevisionExecutionOrchestrationError("activation plan does not match execution state")
        if self.execution_model.project_id != self.project_id or self.execution_model.plan_id != self.plan_id:
            raise ProjectRevisionExecutionOrchestrationError("activation model identity does not match")
        if self.execution_state.project_version != self.project_version:
            raise ProjectRevisionExecutionOrchestrationError("activation version does not match execution state")
        if self.execution_state.project_revision_id != self.revision_id:
            raise ProjectRevisionExecutionOrchestrationError("activation revision does not match execution state")
        if self.execution_state.execution_lineage_id != self.execution_lineage_id:
            raise ProjectRevisionExecutionOrchestrationError("activation lineage does not match execution state")
        if not self.execution_state.matches_model(self.execution_model, workspace_id=self.workspace_id):
            raise ProjectRevisionExecutionOrchestrationError("activation execution state does not match canonical execution model")


class ProjectRevisionExecutionOrchestrationBoundary:
    """Validate COMMITTED -> existing execution binding without executing or mutating."""

    def prepare(self, *, committed: ProjectRevisionTransaction, execution_state: ProjectExecutionState,
                execution_model: ProjectExecutionModel) -> ProjectRevisionExecutionActivation:
        if not isinstance(committed, ProjectRevisionTransaction):
            raise ProjectRevisionExecutionOrchestrationError("committed must be ProjectRevisionTransaction")
        if committed.stage is not ProjectRevisionTransactionStage.COMMITTED:
            raise ProjectRevisionExecutionOrchestrationError("only a COMMITTED revision may enter execution orchestration")
        if not isinstance(execution_state, ProjectExecutionState):
            raise ProjectRevisionExecutionOrchestrationError("execution_state must be ProjectExecutionState")
        if not isinstance(execution_model, ProjectExecutionModel):
            raise ProjectRevisionExecutionOrchestrationError("execution_model must be ProjectExecutionModel")

        state = committed.state
        if state.project_id != execution_state.project_id or state.workspace_id != execution_state.workspace_id:
            raise ProjectRevisionExecutionOrchestrationError("committed revision identity does not match execution state")
        if execution_state.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectRevisionExecutionOrchestrationError("committed revision orchestration requires paused execution state")
        if state.active_execution_lineage_id not in {None, execution_state.execution_lineage_id}:
            raise ProjectRevisionExecutionOrchestrationError("committed revision execution lineage does not match")
        if execution_state.project_version is None or execution_state.project_revision_id is None:
            raise ProjectRevisionExecutionOrchestrationError("execution state must already be version/revision bound")
        if state.parent_project_version != execution_state.project_version:
            raise ProjectRevisionExecutionOrchestrationError("committed revision parent version does not match active execution version")
        rebound = ProjectExecutionState(
            project_id=execution_state.project_id, workspace_id=execution_state.workspace_id,
            plan_id=execution_state.plan_id, status=ProjectExecutionStatus.PAUSED,
            current_phase_id=execution_state.current_phase_id, current_batch_id=execution_state.current_batch_id,
            active_task_id=None, tasks=execution_state.tasks,
            verification_status=execution_state.verification_status, verification_reason=execution_state.verification_reason,
            recovery_attempts=execution_state.recovery_attempts, replan_attempts=execution_state.replan_attempts,
            plan_revision_id=execution_state.plan_revision_id, execution_lineage_id=execution_state.execution_lineage_id,
            active_revision=execution_state.active_revision, project_version=state.project_version,
            project_revision_id=state.revision_id,
        )
        return ProjectRevisionExecutionActivation(
            project_id=state.project_id, workspace_id=state.workspace_id,
            revision_id=state.revision_id, project_version=state.project_version,
            execution_lineage_id=execution_state.execution_lineage_id, plan_id=execution_state.plan_id,
            parent_project_version=state.parent_project_version,
            execution_state=rebound, execution_model=execution_model,
        )
