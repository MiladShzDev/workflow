"""Compose and durably activate the revised execution context without adding execution authority."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from agent.domain.project_executable_operation import ProjectExecutableOperationBinding
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import ProjectExecutionState, ProjectExecutionStatus
from agent.domain.project_replan_admission import ProjectReplanAdmissionResult
from agent.domain.project_revision_transaction import ProjectRevisionTransaction, ProjectRevisionTransactionStage
from agent.domain.project_revised_execution_activation import (
    ProjectRevisedExecutionActivation,
    ProjectRevisedExecutionStateMaterializer,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


@runtime_checkable
class RevisedOperationBindingComposer(Protocol):
    def compose(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> ProjectExecutableOperationBinding:
        ...


@runtime_checkable
class RevisedRoutingRequirementsComposer(Protocol):
    def compose(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> ProjectTaskRoutingRequirements:
        ...


@dataclass(frozen=True, slots=True)
class ProjectRevisedExecutionContext:
    """The complete execution context for one durably activated plan revision."""

    activation: ProjectRevisedExecutionActivation
    operation_binding: ProjectExecutableOperationBinding
    routing_requirements: ProjectTaskRoutingRequirements

    @property
    def model(self) -> ProjectExecutionModel:
        return self.activation.model

    @property
    def state(self) -> ProjectExecutionState:
        return self.activation.state

    def __post_init__(self) -> None:
        if not isinstance(self.activation, ProjectRevisedExecutionActivation):
            raise ValueError("context.activation must be a ProjectRevisedExecutionActivation")
        if not isinstance(self.operation_binding, ProjectExecutableOperationBinding):
            raise ValueError(
                "context.operation_binding must be ProjectExecutableOperationBinding"
            )
        if not isinstance(
            self.routing_requirements,
            ProjectTaskRoutingRequirements,
        ):
            raise ValueError(
                "context.routing_requirements must be ProjectTaskRoutingRequirements"
            )

        model = self.activation.model
        workspace_id = self.activation.state.workspace_id
        if not self.operation_binding.matches_model(model, workspace_id):
            raise ValueError(
                "revised operation binding does not match activated model/workspace"
            )
        if not self.routing_requirements.matches_model(model, workspace_id):
            raise ValueError(
                "revised routing requirements do not match activated model/workspace"
            )


class ProjectRevisedExecutionContextActivationBoundary:
    """Fail-closed composition of revision activation and canonical execution contracts.

    This boundary does not schedule, route, execute, verify, retry, or replan.
    Operation/routing composition remains delegated to the existing authorities
    supplied by the caller. Durable state is persisted only after both contracts
    have been materialized and validated against the revised model.
    """

    @staticmethod
    def activate_committed_revision(
        *,
        current_model: ProjectExecutionModel,
        current_state: ProjectExecutionState,
        admission: ProjectReplanAdmissionResult,
        committed: ProjectRevisionTransaction,
        project_revision_id: str,
        state_store: ProjectExecutionStateStore,
        operation_binding_composer: RevisedOperationBindingComposer,
        routing_requirements_composer: RevisedRoutingRequirementsComposer,
    ) -> ProjectRevisedExecutionContext:
        """Activate a project revision only after its project transaction is committed."""
        if not isinstance(committed, ProjectRevisionTransaction):
            raise ValueError("committed must be a ProjectRevisionTransaction")
        if committed.stage is not ProjectRevisionTransactionStage.COMMITTED:
            raise ValueError("project revision activation requires a committed transaction")
        if committed.state.project_id != current_state.project_id:
            raise ValueError("committed revision project does not match execution state")
        if committed.state.workspace_id != current_state.workspace_id:
            raise ValueError("committed revision workspace does not match execution state")
        if committed.state.parent_project_version != current_state.project_version:
            raise ValueError("committed revision parent does not match active project version")
        if not isinstance(project_revision_id, str) or not project_revision_id.strip():
            raise ValueError("project_revision_id must not be empty")
        if committed.state.revision_id != project_revision_id.strip():
            raise ValueError("committed revision does not match project revision")
        snapshot = dict(committed.state.state_snapshot)
        if snapshot.get("plan_id") != admission.candidate_plan.plan_id:
            raise ValueError("committed revision snapshot does not match admitted candidate plan")
        if committed.state.active_execution_lineage_id != current_state.execution_lineage_id:
            raise ValueError("committed revision lineage does not match execution state")
        context = ProjectRevisedExecutionContextActivationBoundary._compose_validated_context(
            current_model=current_model,
            current_state=current_state,
            admission=admission,
            operation_binding_composer=operation_binding_composer,
            routing_requirements_composer=routing_requirements_composer,
        )
        bound_state = ProjectExecutionState(
            project_id=context.state.project_id,
            workspace_id=context.state.workspace_id,
            plan_id=context.state.plan_id,
            status=context.state.status,
            current_phase_id=context.state.current_phase_id,
            current_batch_id=context.state.current_batch_id,
            active_task_id=context.state.active_task_id,
            tasks=context.state.tasks,
            verification_status=context.state.verification_status,
            verification_reason=context.state.verification_reason,
            recovery_attempts=context.state.recovery_attempts,
            replan_attempts=context.state.replan_attempts,
            plan_revision_id=context.state.plan_revision_id,
            execution_lineage_id=context.state.execution_lineage_id,
            active_revision=context.state.active_revision,
            project_version=committed.state.project_version,
            project_revision_id=committed.state.revision_id,
        )
        state_store.save(
            bound_state,
            model=context.model,
            operation_binding=context.operation_binding,
        )
        return ProjectRevisedExecutionContext(
            activation=ProjectRevisedExecutionActivation(
                revision=context.activation.revision,
                model=context.activation.model,
                state=bound_state,
                preserved_task_ids=context.activation.preserved_task_ids,
                invalidated_task_ids=context.activation.invalidated_task_ids,
                removed_task_ids=context.activation.removed_task_ids,
            ),
            operation_binding=context.operation_binding,
            routing_requirements=context.routing_requirements,
        )

    @staticmethod
    def activate_pending_committed_revision(
        *,
        current_state: ProjectExecutionState,
        committed: ProjectRevisionTransaction,
        project_revision_id: str,
        state_store: ProjectExecutionStateStore,
        routing_requirements_composer: RevisedRoutingRequirementsComposer,
    ) -> ProjectRevisedExecutionContext:
        if not isinstance(committed, ProjectRevisionTransaction):
            raise ValueError("committed must be a ProjectRevisionTransaction")
        if committed.stage is not ProjectRevisionTransactionStage.COMMITTED:
            raise ValueError("pending revision activation requires a committed transaction")
        if committed.state.project_id != current_state.project_id:
            raise ValueError("committed revision project does not match execution state")
        if committed.state.workspace_id != current_state.workspace_id:
            raise ValueError("committed revision workspace does not match execution state")
        if committed.state.parent_project_version != current_state.project_version:
            raise ValueError("committed revision parent does not match active execution version")
        if committed.state.revision_id != project_revision_id.strip():
            raise ValueError("committed revision does not match project revision")
        pending = state_store.load_pending_revision_activation()
        if pending is None:
            raise ValueError("pending revision activation is missing")
        if pending.state.project_version != committed.state.project_version:
            raise ValueError("pending revision version does not match committed revision")
        if pending.state.project_revision_id != committed.state.revision_id:
            raise ValueError("pending revision identity does not match committed revision")
        if pending.state.execution_lineage_id != current_state.execution_lineage_id:
            raise ValueError("pending revision lineage does not match execution state")
        if pending.state.status is not ProjectExecutionStatus.READY:
            raise ValueError("pending revision state must be READY")
        if not isinstance(routing_requirements_composer, RevisedRoutingRequirementsComposer):
            raise ValueError(
                "routing_requirements_composer must implement RevisedRoutingRequirementsComposer"
            )
        routing_requirements = routing_requirements_composer.compose(
            model=pending.model,
            workspace_id=pending.state.workspace_id,
        )
        activated = state_store.activate_pending_revision(
            expected_project_version=committed.state.project_version,
            expected_project_revision_id=committed.state.revision_id,
        )
        revision = activated.state.active_revision
        if revision is None:
            raise ValueError("pending revision state is missing active revision lineage")
        return ProjectRevisedExecutionContext(
            activation=ProjectRevisedExecutionActivation(
                revision=revision,
                model=activated.model,
                state=activated.state,
                preserved_task_ids=(),
                invalidated_task_ids=(),
                removed_task_ids=(),
            ),
            operation_binding=activated.operation_binding,
            routing_requirements=routing_requirements,
        )

    @staticmethod
    def activate(
        *,
        current_model: ProjectExecutionModel,
        current_state: ProjectExecutionState,
        admission: ProjectReplanAdmissionResult,
        state_store: ProjectExecutionStateStore,
        operation_binding_composer: RevisedOperationBindingComposer,
        routing_requirements_composer: RevisedRoutingRequirementsComposer,
    ) -> ProjectRevisedExecutionContext:
        if not isinstance(current_model, ProjectExecutionModel):
            raise ValueError("current_model must be a ProjectExecutionModel")
        if not isinstance(current_state, ProjectExecutionState):
            raise ValueError("current_state must be a ProjectExecutionState")
        if not isinstance(admission, ProjectReplanAdmissionResult):
            raise ValueError("admission must be a ProjectReplanAdmissionResult")
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ValueError("state_store must be ProjectExecutionStateStore")
        if not isinstance(
            operation_binding_composer,
            RevisedOperationBindingComposer,
        ):
            raise ValueError(
                "operation_binding_composer must implement RevisedOperationBindingComposer"
            )
        if not isinstance(
            routing_requirements_composer,
            RevisedRoutingRequirementsComposer,
        ):
            raise ValueError(
                "routing_requirements_composer must implement "
                "RevisedRoutingRequirementsComposer"
            )

        context = ProjectRevisedExecutionContextActivationBoundary._compose_validated_context(
            current_model=current_model,
            current_state=current_state,
            admission=admission,
            operation_binding_composer=operation_binding_composer,
            routing_requirements_composer=routing_requirements_composer,
        )
        state_store.save(
            context.state,
            model=context.model,
            operation_binding=context.operation_binding,
        )
        return context

    @staticmethod
    def _compose_validated_context(
        *,
        current_model: ProjectExecutionModel,
        current_state: ProjectExecutionState,
        admission: ProjectReplanAdmissionResult,
        operation_binding_composer: RevisedOperationBindingComposer,
        routing_requirements_composer: RevisedRoutingRequirementsComposer,
    ) -> ProjectRevisedExecutionContext:
        activation = ProjectRevisedExecutionStateMaterializer.materialize(
            current_model=current_model,
            current_state=current_state,
            admission=admission,
        )
        model = activation.model
        workspace_id = activation.state.workspace_id
        operation_binding = operation_binding_composer.compose(
            model=model,
            workspace_id=workspace_id,
        )
        routing_requirements = routing_requirements_composer.compose(
            model=model,
            workspace_id=workspace_id,
        )
        return ProjectRevisedExecutionContext(
            activation=activation,
            operation_binding=operation_binding,
            routing_requirements=routing_requirements,
        )
