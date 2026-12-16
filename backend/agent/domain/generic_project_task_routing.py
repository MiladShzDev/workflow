"""Generic Project TaskGraph -> existing Provider routing composition for Phase 25.4.

This module is a thin composition boundary. It consumes a validated provider-backed
Project plan and delegates the actual provider decision to the existing
ProjectTaskCapabilityRoutingBoundary/ProviderRoutingCoordinator/TaskRouter stack.

It does not execute Tasks, mutate Workspace state, schedule work, or introduce a
second routing authority.
"""

from __future__ import annotations

from agent.domain.project_executable_operation import ProjectExecutableOperationBinding
from agent.domain.project_task_routing import (
    ProjectTaskCapabilityRoutingBoundary,
    ProjectTaskRoutingResult,
)
from agent.domain.provider_project_planning import ValidatedProviderProjectPlan
from agent.domain.models import Task
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import ProviderOrchestrationPolicy, ProviderRoutingCoordinator
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy


class GenericProjectTaskRoutingBoundary:
    """Compose a validated generic Project plan into the existing Task router."""

    def __init__(
        self,
        *,
        routing_boundary: ProjectTaskCapabilityRoutingBoundary | None = None,
    ) -> None:
        self._routing_boundary = routing_boundary or ProjectTaskCapabilityRoutingBoundary(
            routing_coordinator=ProviderRoutingCoordinator()
        )

    def route_task(
        self,
        *,
        validated_plan: ValidatedProviderProjectPlan,
        operation_binding: ProjectExecutableOperationBinding,
        task: Task,
        registry: ProviderRegistry,
        profiles: dict[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        request_id: str,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        now=None,
        excluded_provider_ids: frozenset[str] = frozenset(),
        attempt_index: int = 0,
    ) -> ProjectTaskRoutingResult:
        if not isinstance(validated_plan, ValidatedProviderProjectPlan):
            raise ValueError("validated_plan must be ValidatedProviderProjectPlan")
        if not isinstance(operation_binding, ProjectExecutableOperationBinding):
            raise ValueError(
                "operation_binding must be ProjectExecutableOperationBinding"
            )
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")

        model = validated_plan.execution_model
        routing_requirements = validated_plan.routing_requirements

        if not operation_binding.matches_model(
            model,
            routing_requirements.workspace_id,
        ):
            raise ValueError("operation_binding does not match validated Project plan")
        if not routing_requirements.matches_model(
            model,
            routing_requirements.workspace_id,
        ):
            raise ValueError("routing_requirements do not match validated Project plan")

        return self._routing_boundary.route_task(
            model=model,
            operation_binding=operation_binding,
            routing_requirements=routing_requirements,
            task=task,
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id=request_id,
            orchestration_policy=orchestration_policy,
            routing_policy=routing_policy,
            now=now,
            excluded_provider_ids=excluded_provider_ids,
            attempt_index=attempt_index,
        )
