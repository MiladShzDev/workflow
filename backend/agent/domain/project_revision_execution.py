from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.project_execution_state import ProjectExecutionState, ProjectExecutionStatus
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleStage,
)
from agent.domain.project_revision_transaction import (
    ProjectRevisionTransaction,
    ProjectRevisionTransactionStage,
)
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.storage.project_revision_store import ProjectRevisionStore


class ProjectRevisionExecutionError(ValueError):
    """Raised when a revision cannot safely cross the execution pause boundary."""


class ProjectRevisionExecutionStage(StrEnum):
    PAUSED = "paused"
    REVISING = "revising"
    IMPACT_ANALYSIS = "impact_analysis"
    REPLAN_REGENERATE = "replan_regenerate"
    PREPARED = "prepared"


@dataclass(frozen=True, slots=True)
class ProjectRevisionExecutionContext:
    identity: ProjectLifecycleIdentity
    revision_id: str
    project_version: str
    stage: ProjectRevisionExecutionStage
    transaction_stage: ProjectRevisionTransactionStage
    execution_lineage_id: str
    checkpoint: ProjectLifecycleCheckpoint


class ProjectRevisionExecutionBoundary:
    """Durable bridge between the existing pause checkpoint and revision transaction."""

    def __init__(
        self,
        *,
        checkpoint_store: ProjectLifecycleCheckpointStore,
        revision_store: ProjectRevisionStore,
        execution_state_store: ProjectExecutionStateStore,
    ) -> None:
        self._checkpoint_store = checkpoint_store
        self._revision_store = revision_store
        self._execution_state_store = execution_state_store

    def bind_staged_revision(
        self,
        *,
        execution_state: ProjectExecutionState,
        checkpoint: ProjectLifecycleCheckpoint,
        transaction: ProjectRevisionTransaction,
    ) -> ProjectRevisionExecutionContext:
        self._require_paused_boundary(execution_state, checkpoint)
        if transaction.stage in {
            ProjectRevisionTransactionStage.COMMITTED,
            ProjectRevisionTransactionStage.ABORTED,
        }:
            raise ProjectRevisionExecutionError("only non-terminal revisions may cross the pause boundary")
        if transaction.state.project_id != execution_state.project_id:
            raise ProjectRevisionExecutionError("revision project does not match execution state")
        if transaction.state.workspace_id != execution_state.workspace_id:
            raise ProjectRevisionExecutionError("revision workspace does not match execution state")
        if transaction.state.active_execution_lineage_id not in {None, execution_state.execution_lineage_id}:
            raise ProjectRevisionExecutionError("revision execution lineage does not match")
        if execution_state.project_version is not None:
            if transaction.state.parent_project_version != execution_state.project_version:
                raise ProjectRevisionExecutionError("revision parent does not match active execution version")
        elif transaction.state.parent_project_version:
            raise ProjectRevisionExecutionError("unversioned execution cannot bind a versioned revision parent")

        bound = ProjectLifecycleCheckpoint(
            identity=checkpoint.identity,
            operation=checkpoint.operation,
            operation_id=checkpoint.operation_id,
            stage=ProjectLifecycleStage.PAUSED,
            step_index=checkpoint.step_index,
            total_steps=checkpoint.total_steps,
            resume_token=checkpoint.resume_token,
            revision_id=transaction.state.revision_id,
            revision_project_version=transaction.state.project_version,
            revision_stage=transaction.stage,
        )
        self._checkpoint_store.save(bound)
        return ProjectRevisionExecutionContext(
            identity=bound.identity,
            revision_id=transaction.state.revision_id,
            project_version=transaction.state.project_version,
            stage=ProjectRevisionExecutionStage.PAUSED,
            transaction_stage=transaction.stage,
            execution_lineage_id=execution_state.execution_lineage_id,
            checkpoint=bound,
        )

    def recover(self, identity: ProjectLifecycleIdentity) -> ProjectRevisionExecutionContext | None:
        checkpoint = self._checkpoint_store.load(identity)
        if checkpoint is None or checkpoint.stage is not ProjectLifecycleStage.PAUSED:
            return None
        execution_state = self._execution_state_store.load()
        if execution_state is None or execution_state.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectRevisionExecutionError("revision recovery requires paused durable execution state")
        if (
            execution_state.project_version is not None
            and checkpoint.revision_id is None
        ):
            raise ProjectRevisionExecutionError(
                "version-bound paused execution requires a revision-bound checkpoint"
            )
        if checkpoint.revision_id is None:
            return None
        transaction = self._revision_store.load_staged(identity.project_id, checkpoint.revision_id)
        if transaction is None:
            raise ProjectRevisionExecutionError("paused checkpoint references a missing staged revision")
        if transaction.stage in {ProjectRevisionTransactionStage.COMMITTED, ProjectRevisionTransactionStage.ABORTED}:
            raise ProjectRevisionExecutionError("paused checkpoint references a terminal revision")
        if transaction.state.project_version != checkpoint.revision_project_version:
            raise ProjectRevisionExecutionError("checkpoint revision version does not match staged revision")
        if transaction.stage is not checkpoint.revision_stage:
            raise ProjectRevisionExecutionError("checkpoint transaction stage does not match staged revision")
        if transaction.state.project_id != execution_state.project_id or transaction.state.workspace_id != execution_state.workspace_id:
            raise ProjectRevisionExecutionError("recovered revision identity does not match execution state")
        if transaction.state.active_execution_lineage_id not in {None, execution_state.execution_lineage_id}:
            raise ProjectRevisionExecutionError("recovered revision lineage does not match execution state")
        return ProjectRevisionExecutionContext(
            identity=identity,
            revision_id=transaction.state.revision_id,
            project_version=transaction.state.project_version,
            stage=ProjectRevisionExecutionStage.PAUSED,
            transaction_stage=transaction.stage,
            execution_lineage_id=execution_state.execution_lineage_id,
            checkpoint=checkpoint,
        )

    def mark_stage(
        self,
        context: ProjectRevisionExecutionContext,
        stage: ProjectRevisionExecutionStage,
    ) -> ProjectRevisionExecutionContext:
        transitions = {
            ProjectRevisionExecutionStage.PAUSED: {ProjectRevisionExecutionStage.REVISING},
            ProjectRevisionExecutionStage.REVISING: {ProjectRevisionExecutionStage.IMPACT_ANALYSIS},
            ProjectRevisionExecutionStage.IMPACT_ANALYSIS: {
                ProjectRevisionExecutionStage.REPLAN_REGENERATE,
                ProjectRevisionExecutionStage.PREPARED,
            },
            ProjectRevisionExecutionStage.REPLAN_REGENERATE: {ProjectRevisionExecutionStage.PREPARED},
            ProjectRevisionExecutionStage.PREPARED: set(),
        }
        if stage not in transitions.get(context.stage, set()):
            raise ProjectRevisionExecutionError(
                f"invalid revision execution transition: {context.stage.value} -> {stage.value}"
            )
        return ProjectRevisionExecutionContext(
            identity=context.identity,
            revision_id=context.revision_id,
            project_version=context.project_version,
            stage=stage,
            transaction_stage=context.transaction_stage,
            execution_lineage_id=context.execution_lineage_id,
            checkpoint=context.checkpoint,
        )

    def persist_transaction_stage(
        self,
        context: ProjectRevisionExecutionContext,
        transaction_stage: ProjectRevisionTransactionStage,
    ) -> ProjectRevisionExecutionContext:
        """Durably mirror the transaction stage into the existing lifecycle checkpoint."""
        if not isinstance(transaction_stage, ProjectRevisionTransactionStage):
            raise ProjectRevisionExecutionError("transaction_stage must be a ProjectRevisionTransactionStage")
        checkpoint = self._checkpoint_store.load(context.identity)
        if checkpoint is None:
            raise ProjectRevisionExecutionError("revision lifecycle checkpoint is missing")
        if checkpoint.revision_id != context.revision_id:
            raise ProjectRevisionExecutionError("checkpoint revision does not match revision context")
        if checkpoint.revision_project_version != context.project_version:
            raise ProjectRevisionExecutionError("checkpoint revision version does not match revision context")
        updated = ProjectLifecycleCheckpoint(
            identity=checkpoint.identity,
            operation=checkpoint.operation,
            operation_id=checkpoint.operation_id,
            stage=checkpoint.stage,
            step_index=checkpoint.step_index,
            total_steps=checkpoint.total_steps,
            resume_token=checkpoint.resume_token,
            revision_id=checkpoint.revision_id,
            revision_project_version=checkpoint.revision_project_version,
            revision_stage=transaction_stage,
        )
        self._checkpoint_store.save(updated)
        return ProjectRevisionExecutionContext(
            identity=context.identity,
            revision_id=context.revision_id,
            project_version=context.project_version,
            stage=context.stage,
            transaction_stage=transaction_stage,
            execution_lineage_id=context.execution_lineage_id,
            checkpoint=updated,
        )

    def rebind_after_commit(
        self,
        *,
        execution_state: ProjectExecutionState,
        committed: ProjectRevisionTransaction,
    ) -> ProjectExecutionState:
        if committed.stage is not ProjectRevisionTransactionStage.COMMITTED:
            raise ProjectRevisionExecutionError("execution state may bind only to a committed revision")
        if execution_state.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectRevisionExecutionError("execution state must remain paused until revision commit is complete")
        if committed.state.project_id != execution_state.project_id or committed.state.workspace_id != execution_state.workspace_id:
            raise ProjectRevisionExecutionError("committed revision identity does not match execution state")
        if committed.state.active_execution_lineage_id not in {None, execution_state.execution_lineage_id}:
            raise ProjectRevisionExecutionError("committed revision lineage does not match execution state")
        return ProjectExecutionState(
            project_id=execution_state.project_id,
            workspace_id=execution_state.workspace_id,
            plan_id=execution_state.plan_id,
            status=ProjectExecutionStatus.PAUSED,
            current_phase_id=execution_state.current_phase_id,
            current_batch_id=execution_state.current_batch_id,
            active_task_id=None,
            tasks=execution_state.tasks,
            verification_status=execution_state.verification_status,
            verification_reason=execution_state.verification_reason,
            recovery_attempts=execution_state.recovery_attempts,
            replan_attempts=execution_state.replan_attempts,
            plan_revision_id=execution_state.plan_revision_id,
            execution_lineage_id=execution_state.execution_lineage_id,
            active_revision=execution_state.active_revision,
            project_version=committed.state.project_version,
            project_revision_id=committed.state.revision_id,
        )

    @staticmethod
    def _require_paused_boundary(
        execution_state: ProjectExecutionState,
        checkpoint: ProjectLifecycleCheckpoint,
    ) -> None:
        if execution_state.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectRevisionExecutionError("revision during execution requires PAUSED execution state")
        if checkpoint.stage is not ProjectLifecycleStage.PAUSED:
            raise ProjectRevisionExecutionError("revision during execution requires durable PAUSED checkpoint")
        if checkpoint.identity.project_id != execution_state.project_id or checkpoint.identity.workspace_id != execution_state.workspace_id:
            raise ProjectRevisionExecutionError("checkpoint identity does not match execution state")
