"""Generic provider-backed Project orchestration for Phase 25.7.

This boundary composes the already-implemented Phase 25 generic contracts into
the production request path. It owns admission/planning/materialization/
operation-binding composition only. ProjectExecutionLoop and Action execution
remain existing authorities.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.generic_intent import (
    GenericIntentKind,
    GenericIntentRequest,
    GenericIntentResolution,
    GenericIntentResolver,
)
from agent.domain.generic_project_materialization import (
    GenericProjectControlPlane,
    GenericProjectMaterializationResult,
)
from agent.domain.generic_project_plan import (
    ProviderBackedGenericProjectPlanner,
    ValidatedGenericProjectPlan,
)
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.project.project_manager import ProjectManager
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.domain.models import Task
from agent.domain.generic_project_task_routing import GenericProjectTaskRoutingAdapter
from agent.project.generic_project_execution_composition import GenericProjectExecutionService
from agent.workspace import WorkspaceManager
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.models import SemanticOperation, StructuredIntent
from agent.semantic.nlu import NaturalLanguageIntentResolver


@dataclass(frozen=True, slots=True)
class GenericProjectOrchestrationResult:
    handled: bool
    request_id: str
    intent: GenericIntentResolution | None = None
    validated_plan: ValidatedGenericProjectPlan | None = None
    materialization: GenericProjectMaterializationResult | None = None
    execution: Any | None = None
    reason: str | None = None


class ProviderBackedGenericProjectActionResolver:
    """Resolve one planned Task into a canonical ActionRequest without execution."""

    def __init__(self, resolver: NaturalLanguageIntentResolver | None = None) -> None:
        self._resolver = resolver or NaturalLanguageIntentResolver()
        self._mapper = ActionMapper()

    async def resolve(self, *, task: Task, request_id: str) -> ActionRequest:
        if not isinstance(task, Task):
            raise TypeError("task must be Task")
        semantic = await self._resolver.resolve_async(task.description, request_id)
        operations = []
        for raw in semantic.operations:
            if not isinstance(raw, dict):
                continue
            name = raw.get("kind")
            parameters = raw.get("parameters", {})
            if not isinstance(name, str) or not name.strip():
                continue
            if not isinstance(parameters, dict):
                raise ValueError("planned task semantic operation parameters must be a mapping")
            operations.append(
                SemanticOperation(name=name, parameters=dict(parameters))
            )
        if not operations:
            raise ValueError(
                f"generic task has no executable semantic operation: {task.id}"
            )
        intent = StructuredIntent(
            intent="generic_project_task",
            requires_execution=True,
            operations=operations,
            explanation=semantic.goal,
            metadata={
                "request_id": request_id,
                "task_id": task.id,
            },
        )
        mapped = self._mapper.map(intent)
        normalized = ActionProtocol.normalize_many_strict(mapped)
        if len(normalized) != 1:
            raise ValueError(
                f"generic task must resolve to exactly one canonical ActionRequest: {task.id}"
            )
        return normalized[0]


class GenericProjectOrchestrationBoundary:
    """Production composition boundary for unprefixed generic PROJECT requests."""

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        project_manager: ProjectManager,
        bootstrap_integrator: ProjectBootstrapIntegrator,
        execution_service: GenericProjectExecutionService,
        intent_resolver: GenericIntentResolver | None = None,
        planner: ProviderBackedGenericProjectPlanner | None = None,
        action_request_resolver: ProviderBackedGenericProjectActionResolver | None = None,
    ) -> None:
        self._intent_resolver = intent_resolver or GenericIntentResolver()
        self._planner = planner or ProviderBackedGenericProjectPlanner()
        self._control_plane = GenericProjectControlPlane(
            workspace_manager=workspace_manager,
            project_manager=project_manager,
            bootstrap_integrator=bootstrap_integrator,
        )
        if execution_service is None:
            raise TypeError("execution_service must be provided")
        self._execution_service = execution_service
        self._action_request_resolver = (
            action_request_resolver or ProviderBackedGenericProjectActionResolver()
        )

    async def run(
        self,
        *,
        request_id: str,
        text: str,
    ) -> GenericProjectOrchestrationResult:
        request = GenericIntentRequest(request_id=request_id, text=text)
        intent = await self._intent_resolver.resolve(request=request)
        if intent.intent_kind is not GenericIntentKind.PROJECT:
            return GenericProjectOrchestrationResult(
                handled=False,
                request_id=request_id,
                intent=intent,
            )

        validated = await self._planner.plan(
            intent=intent,
            source_text=text,
        )
        materialization = self._control_plane.materialize(
            validated_plan=validated,
        )
        model = materialization.materialization.execution_model

        operation_kinds = {
            task.id: ProjectExecutableOperationKind.ACTION_EXECUTION
            for task in model.task_graph.tasks
        }
        action_requests: dict[str, ActionRequest] = {}
        for task in model.task_graph.tasks:
            action_requests[task.id] = await self._action_request_resolver.resolve(
                task=task,
                request_id=request_id,
            )

        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=materialization.materialization.project.workspace_id,
            operation_kinds=operation_kinds,
            action_requests=action_requests,
        )
        routing = GenericProjectTaskRoutingAdapter.requirements_for(
            validated_plan=validated,
            model=model,
            workspace_id=materialization.materialization.project.workspace_id,
        )
        execution = await self._execution_service.run(
            plan=materialization.materialization.plan,
            request_id=request_id,
            execution_model=model,
            operation_binding=binding,
            routing_requirements=routing,
        )
        return GenericProjectOrchestrationResult(
            handled=True,
            request_id=request_id,
            intent=intent,
            validated_plan=validated,
            materialization=materialization,
            execution=execution,
        )
