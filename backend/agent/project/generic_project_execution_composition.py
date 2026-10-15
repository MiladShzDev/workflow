"""Generic durable Project -> existing ProjectExecutionLoop composition for Phase 25.5.

This boundary only loads an already-materialized Project plan, validates the
execution binding and delegates execution to the canonical ProjectExecutionLoop.
It does not create a Workspace, scheduler, executor, verifier, recovery engine,
or mutation authority.
"""

from __future__ import annotations

from dataclasses import dataclass

from agent.domain.project_executable_operation import ProjectExecutableOperationBinding
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectExecutionLoopResult,
    ProjectTaskExecutor,
    ProjectTaskVerifier,
)
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionActivation
from agent.domain.recovery import RecoveryPolicy
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import ProviderOrchestrationPolicy
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy
from agent.project.project_control_plane_materializer import ProjectControlPlaneMaterializer
from agent.project.task_output_contract_executor import (
    ProjectTaskContentProvider,
    TaskOutputContractExecutor,
)
from agent.actions.executor import ActionExecutor
from agent.filesystem import FileSystemManager
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


@dataclass(frozen=True, slots=True)
class GenericProjectExecutionRequest:
    """Validated execution inputs for one already-materialized generic Project."""

    project_id: str
    workspace_id: str
    operation_binding: ProjectExecutableOperationBinding
    request_id_prefix: str

    def __post_init__(self) -> None:
        for value, field_name in (
            (self.project_id, "project_id"),
            (self.workspace_id, "workspace_id"),
            (self.request_id_prefix, "request_id_prefix"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must not be empty")


class GenericProjectExecutionComposition:
    """Delegate durable generic Project execution to the existing loop."""

    def __init__(
        self,
        *,
        materializer: ProjectControlPlaneMaterializer,
        execution_loop: ProjectExecutionLoop | None = None,
    ) -> None:
        if not isinstance(materializer, ProjectControlPlaneMaterializer):
            raise TypeError("materializer must be ProjectControlPlaneMaterializer")
        if execution_loop is not None and not isinstance(execution_loop, ProjectExecutionLoop):
            raise TypeError("execution_loop must be ProjectExecutionLoop")
        self._materializer = materializer
        self._execution_loop = execution_loop or ProjectExecutionLoop()

    async def execute(
        self,
        *,
        request: GenericProjectExecutionRequest,
        state_store: ProjectExecutionStateStore,
        registry: ProviderRegistry,
        profiles: dict[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        executor: ProjectTaskExecutor | None = None,
        verifier: ProjectTaskVerifier,
        content_provider: ProjectTaskContentProvider | None = None,
        action_executor: ActionExecutor | None = None,
        filesystem_manager: FileSystemManager | None = None,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        recovery_policy: RecoveryPolicy | None = None,
        resume_task_id: str | None = None,
        plan_revision_id: str | None = None,
        replan_handler=None,
        revision_activation: ProjectRevisionExecutionActivation | None = None,
    ) -> ProjectExecutionLoopResult:
        if not isinstance(request, GenericProjectExecutionRequest):
            raise TypeError("request must be GenericProjectExecutionRequest")
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise TypeError("state_store must be ProjectExecutionStateStore")
        if not isinstance(registry, ProviderRegistry):
            raise TypeError("registry must be ProviderRegistry")
        if not isinstance(health, ProviderHealthTracker):
            raise TypeError("health must be ProviderHealthTracker")
        if not isinstance(quota, ProviderQuotaTracker):
            raise TypeError("quota must be ProviderQuotaTracker")
        if executor is not None and not isinstance(executor, ProjectTaskExecutor):
            raise TypeError("executor must implement ProjectTaskExecutor")
        if (content_provider is None) != (action_executor is None):
            raise ValueError("content_provider and action_executor must be supplied together")
        if content_provider is not None and not isinstance(content_provider, ProjectTaskContentProvider):
            raise TypeError("content_provider must implement ProjectTaskContentProvider")
        if action_executor is not None and not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be ActionExecutor")
        if filesystem_manager is not None and not isinstance(filesystem_manager, FileSystemManager):
            raise TypeError("filesystem_manager must be FileSystemManager")
        if filesystem_manager is not None and content_provider is None:
            raise ValueError("filesystem_manager is only valid with contract-backed content execution")
        if not isinstance(verifier, ProjectTaskVerifier):
            raise TypeError("verifier must implement ProjectTaskVerifier")

        validated = self._materializer.load(project_id=request.project_id)
        if validated is None:
            raise ValueError("durable generic Project plan is missing")

        model = validated.execution_model
        if model.project_id != request.project_id:
            raise ValueError("durable Project identity does not match execution request")
        if model.project_id != validated.plan.project.id:
            raise ValueError("durable Project plan identity is inconsistent")
        if validated.plan.project.workspace_id != request.workspace_id:
            raise ValueError("durable Workspace identity does not match execution request")
        if not request.operation_binding.matches_model(model, request.workspace_id):
            raise ValueError("operation binding does not match durable Project model")
        if not validated.routing_requirements.matches_model(model, request.workspace_id):
            raise ValueError("routing requirements do not match durable Project model")

        effective_executor = executor
        if content_provider is not None and action_executor is not None:
            if validated.output_contracts is None:
                raise ValueError("durable Task output contracts are required for contract-backed execution")
            effective_executor = TaskOutputContractExecutor(
                contracts=validated.output_contracts.contracts,
                content_provider=content_provider,
                action_executor=action_executor,
                filesystem_manager=filesystem_manager,
            )
        if not isinstance(effective_executor, ProjectTaskExecutor):
            raise ValueError("executor or the complete content_provider/action_executor pair is required")

        return await self._execution_loop.run(
            model=model,
            workspace_id=request.workspace_id,
            operation_binding=request.operation_binding,
            routing_requirements=validated.routing_requirements,
            state_store=state_store,
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            executor=effective_executor,
            verifier=verifier,
            request_id_prefix=request.request_id_prefix,
            orchestration_policy=orchestration_policy,
            routing_policy=routing_policy,
            recovery_policy=recovery_policy,
            resume_task_id=resume_task_id,
            plan_revision_id=plan_revision_id,
            replan_handler=replan_handler,
            revision_activation=revision_activation,
            stop_at_batch_checkpoint=True,
        )
