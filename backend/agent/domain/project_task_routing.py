from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task
from agent.domain.project_executable_operation import ProjectExecutableOperationBinding
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import (
    ProviderOrchestrationPolicy,
    ProviderRoutingCoordinator,
    ProviderRoutingOutcome,
)
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy, TaskRoutingRequirements


MAX_PROJECT_TASK_ROUTING_REQUIREMENTS = 256


@dataclass(frozen=True, slots=True)
class ProjectTaskRoutingRequirements:
    """Exact task-scoped capability/modality requirements for one project model."""

    plan_id: str
    project_id: str
    workspace_id: str
    requirements: tuple[TaskRoutingRequirements, ...]

    def __post_init__(self) -> None:
        for value, field_name in (
            (self.plan_id, "plan_id"),
            (self.project_id, "project_id"),
            (self.workspace_id, "workspace_id"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
            if len(value) > 128:
                raise ValueError(f"{field_name} exceeds maximum length")

        requirements = tuple(self.requirements)
        if not requirements:
            raise ValueError("requirements must not be empty")
        if len(requirements) > MAX_PROJECT_TASK_ROUTING_REQUIREMENTS:
            raise ValueError("requirements exceed maximum capacity")
        if any(not isinstance(item, TaskRoutingRequirements) for item in requirements):
            raise ValueError(
                "requirements must contain TaskRoutingRequirements instances"
            )

        task_ids = [item.task_id for item in requirements]
        if len(set(task_ids)) != len(task_ids):
            raise ValueError("requirements must not contain duplicate task ids")

        canonical = tuple(sorted(requirements, key=lambda item: item.task_id))
        if requirements != canonical:
            raise ValueError("requirements must be canonically ordered by task_id")
        object.__setattr__(self, "requirements", requirements)

    @classmethod
    def from_model(
        cls,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
        requirements: dict[str, TaskRoutingRequirements],
    ) -> "ProjectTaskRoutingRequirements":
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise ValueError("workspace_id must not be empty")
        if len(workspace_id) > 128:
            raise ValueError("workspace_id exceeds maximum length")
        if not isinstance(requirements, dict):
            raise ValueError("requirements must be a dict")

        task_ids = set(model.task_graph.task_ids)
        provided_ids = set(requirements)
        missing = task_ids - provided_ids
        unknown = provided_ids - task_ids
        if missing:
            raise ValueError(
                "requirements is missing task ids: " + ", ".join(sorted(missing))
            )
        if unknown:
            raise ValueError(
                "requirements contains unknown task ids: "
                + ", ".join(sorted(unknown))
            )

        ordered = tuple(requirements[task_id] for task_id in sorted(task_ids))
        for item in ordered:
            if item.task_id not in task_ids:
                raise ValueError("requirement task id is not in model")
        return cls(
            plan_id=model.plan_id,
            project_id=model.project_id,
            workspace_id=workspace_id,
            requirements=ordered,
        )

    def for_task(self, task: Task) -> TaskRoutingRequirements:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if task.project_id != self.project_id:
            raise ValueError("task project_id does not match routing requirements")
        for item in self.requirements:
            if item.task_id == task.id:
                return item
        raise ValueError(f"no routing requirements are defined for task: {task.id}")

    def matches_model(self, model: ProjectExecutionModel, workspace_id: str) -> bool:
        if not isinstance(model, ProjectExecutionModel):
            return False
        if self.plan_id != model.plan_id or self.project_id != model.project_id:
            return False
        if self.workspace_id != workspace_id:
            return False
        return tuple(item.task_id for item in self.requirements) == tuple(
            sorted(model.task_graph.task_ids)
        )


@dataclass(frozen=True, slots=True)
class ProjectTaskRoutingResult:
    """One bounded routing result tied to project/task/executable-operation identity."""

    model: ProjectExecutionModel
    task: Task
    operation_kind: str
    outcome: ProviderRoutingOutcome

    def __post_init__(self) -> None:
        if not isinstance(self.model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(self.task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(self.operation_kind, str) or not self.operation_kind.strip():
            raise ValueError("operation_kind must not be empty")
        if not isinstance(self.outcome, ProviderRoutingOutcome):
            raise ValueError("outcome must be a ProviderRoutingOutcome")
        graph_task = self.model.task_graph.get_task(self.task.id)
        if graph_task != self.task:
            raise ValueError("task must belong to model.task_graph")
        if self.task.project_id != self.model.project_id:
            raise ValueError("task project identity does not match model")
        if self.outcome.task_id != self.task.id:
            raise ValueError("routing outcome task identity mismatch")

    @property
    def selected_provider_id(self) -> str | None:
        return self.outcome.session.provider_id if self.outcome.session is not None else None

    @property
    def routable(self) -> bool:
        return self.outcome.session is not None


class ProjectTaskCapabilityRoutingBoundary:
    """Route one project Task through the existing capability-aware TaskRouter.

    This boundary owns neither provider execution nor Workspace mutation.
    Task requirements are explicit input; no provider-specific heuristic is
    introduced here.
    """

    def __init__(
        self,
        *,
        routing_coordinator: ProviderRoutingCoordinator | None = None,
    ) -> None:
        self._routing = routing_coordinator or ProviderRoutingCoordinator()

    def route_task(
        self,
        *,
        model: ProjectExecutionModel,
        operation_binding: ProjectExecutableOperationBinding,
        routing_requirements: ProjectTaskRoutingRequirements,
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
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(operation_binding, ProjectExecutableOperationBinding):
            raise ValueError(
                "operation_binding must be a ProjectExecutableOperationBinding"
            )
        if not isinstance(routing_requirements, ProjectTaskRoutingRequirements):
            raise ValueError(
                "routing_requirements must be ProjectTaskRoutingRequirements"
            )
        if not operation_binding.matches_model(model, routing_requirements.workspace_id):
            raise ValueError("operation_binding does not match model/workspace identity")
        if not routing_requirements.matches_model(model, routing_requirements.workspace_id):
            raise ValueError("routing_requirements do not match model/workspace identity")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        graph_task = model.task_graph.get_task(task.id)
        if graph_task != task:
            raise ValueError("task must belong to model.task_graph")
        operation = operation_binding.resolve(task)
        requirements = routing_requirements.for_task(task)

        outcome = self._routing.route_and_create_session(
            request_id=request_id,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            orchestration_policy=orchestration_policy,
            routing_policy=routing_policy,
            now=now,
            excluded_provider_ids=excluded_provider_ids,
            attempt_index=attempt_index,
        )
        return ProjectTaskRoutingResult(
            model=model,
            task=task,
            operation_kind=operation.kind.value,
            outcome=outcome,
        )
