from __future__ import annotations

from agent.domain.project_executable_operation import ProjectExecutableOperationBinding
from agent.domain.project_execution_state import ProjectExecutionStatus
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionActivation
from agent.project.project_execution_state_persistence import (
    PendingRevisionActivation,
    ProjectExecutionStatePersistenceError,
    ProjectExecutionStateStore,
)


class ProjectRevisionExecutionActivationPersistenceError(ValueError):
    """Raised when durable revision activation cannot be safely persisted."""


class ProjectRevisionExecutionActivationPersistenceBoundary:
    """Durably activate a revision through the existing execution-state store."""

    def activate(
        self,
        *,
        activation: ProjectRevisionExecutionActivation,
        state_store: ProjectExecutionStateStore,
        operation_binding: ProjectExecutableOperationBinding,
    ) -> PendingRevisionActivation:
        self._validate_activation(activation, state_store, operation_binding)

        current = state_store.load()
        if current is None:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "durable revision activation requires an existing paused execution checkpoint"
            )

        if (
            current.project_id != activation.project_id
            or current.workspace_id != activation.workspace_id
            or current.plan_id != activation.plan_id
        ):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "current execution checkpoint identity does not match revision activation"
            )
        if current.execution_lineage_id != activation.execution_lineage_id:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "current execution lineage does not match revision activation"
            )
        if current.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "durable revision activation requires a paused execution checkpoint"
            )
        if (
            current.project_version == activation.project_version
            and current.project_revision_id == activation.revision_id
        ):
            if current != activation.execution_state:
                raise ProjectRevisionExecutionActivationPersistenceError(
                    "already-active revision state conflicts with requested activation"
                )
            return PendingRevisionActivation(
                state=current,
                model=activation.execution_model,
                operation_binding=operation_binding,
            )

        if current.project_version != activation.parent_project_version:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "current execution version does not match committed revision parent version"
            )

        pending = state_store.load_pending_revision_activation()
        if pending is not None:
            self._validate_pending(pending, activation, operation_binding)
        else:
            try:
                state_store.save_pending_revision_activation(
                    activation.execution_state,
                    model=activation.execution_model,
                    operation_binding=operation_binding,
                )
            except (TypeError, ValueError, ProjectExecutionStatePersistenceError) as exc:
                raise ProjectRevisionExecutionActivationPersistenceError(
                    "failed to durably stage revision activation"
                ) from exc

        try:
            return state_store.activate_pending_revision(
                expected_project_version=activation.project_version,
                expected_project_revision_id=activation.revision_id,
            )
        except ProjectExecutionStatePersistenceError as exc:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "failed to durably activate revision execution state"
            ) from exc

    @staticmethod
    def recover_pending(
        *,
        state_store: ProjectExecutionStateStore,
        current_state,
        model,
        operation_binding: ProjectExecutableOperationBinding,
    ) -> PendingRevisionActivation | None:
        pending = state_store.load_pending_revision_activation()
        if pending is None:
            return None
        if current_state is None:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision activation has no current execution checkpoint"
            )
        if pending.state.project_id != current_state.project_id or pending.state.workspace_id != current_state.workspace_id:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision activation identity does not match current execution checkpoint"
            )
        if pending.state.execution_lineage_id != current_state.execution_lineage_id:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision activation lineage does not match current execution checkpoint"
            )
        if pending.state.project_version == current_state.project_version:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision activation does not represent a new project version"
            )
        if pending.model.project_id != model.project_id or pending.model.plan_id != model.plan_id:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision activation model does not match execution invocation"
            )
        if not operation_binding.matches_model(model, current_state.workspace_id):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "execution invocation operation binding does not match current model"
            )
        if not pending.operation_binding.matches_model(pending.model, current_state.workspace_id):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision operation binding is invalid"
            )
        if pending.operation_binding != operation_binding:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "pending revision operation binding does not match execution invocation"
            )
        try:
            return state_store.activate_pending_revision(
                expected_project_version=pending.state.project_version,
                expected_project_revision_id=pending.state.project_revision_id,
            )
        except ProjectExecutionStatePersistenceError as exc:
            raise ProjectRevisionExecutionActivationPersistenceError(
                "failed to recover pending revision activation"
            ) from exc

    @staticmethod
    def _validate_activation(
        activation: ProjectRevisionExecutionActivation,
        state_store: ProjectExecutionStateStore,
        operation_binding: ProjectExecutableOperationBinding,
    ) -> None:
        if not isinstance(activation, ProjectRevisionExecutionActivation):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "activation must be ProjectRevisionExecutionActivation"
            )
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "state_store must be ProjectExecutionStateStore"
            )
        if not isinstance(operation_binding, ProjectExecutableOperationBinding):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "operation_binding must be ProjectExecutableOperationBinding"
            )
        if not operation_binding.matches_model(
            activation.execution_model,
            activation.workspace_id,
        ):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "operation binding does not match revision activation model"
            )

    @staticmethod
    def _validate_pending(
        pending: PendingRevisionActivation,
        activation: ProjectRevisionExecutionActivation,
        operation_binding: ProjectExecutableOperationBinding,
    ) -> None:
        if (
            pending.state != activation.execution_state
            or pending.model != activation.execution_model
            or pending.operation_binding != operation_binding
        ):
            raise ProjectRevisionExecutionActivationPersistenceError(
                "existing pending revision activation conflicts with requested activation"
            )
