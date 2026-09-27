"""Compose and durably activate the revised execution context without adding execution authority."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from agent.domain.project_executable_operation import ProjectExecutableOperationBinding
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import ProjectExecutionState
from agent.domain.project_replan_admission import ProjectReplanAdmissionResult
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

        context = ProjectRevisedExecutionContext(
            activation=activation,
            operation_binding=operation_binding,
            routing_requirements=routing_requirements,
        )

        state_store.save(context.state, model=context.model, operation_binding=context.operation_binding)
        return context
