"""Production composition of canonical replan intent into the existing execution loop."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from hashlib import sha256

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.models import Task
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.project_execution_loop import ProjectExecutionReplanHandler
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import ProjectExecutionState
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_replan_admission import ProjectReplanAdmissionBoundary
from agent.domain.project_revised_execution_context_activation import (
    ProjectRevisedExecutionContext,
    ProjectRevisedExecutionContextActivationBoundary,
    RevisedOperationBindingComposer,
    RevisedRoutingRequirementsComposer,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.semantic_planner import SemanticPlanner
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_revision_control import ProjectVersionedState, RevisionVersionCandidate
from agent.domain.project_revision_transaction import ProjectRevisionTransactionBoundary
from agent.storage.project_revision_store import ProjectRevisionStore
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


class ProjectProductionReplanComposition(ProjectExecutionReplanHandler):
    """Compose existing replan authorities for the canonical ProjectExecutionLoop."""

    def __init__(
        self,
        *,
        planner: SemanticPlanner,
        state_store: ProjectExecutionStateStore,
        operation_binding_composer: RevisedOperationBindingComposer,
        routing_requirements_composer: RevisedRoutingRequirementsComposer,
        current_plan: ProjectPlan,
        revision_store: ProjectRevisionStore,
    ) -> None:
        if not isinstance(planner, SemanticPlanner):
            raise ValueError("planner must implement SemanticPlanner")
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ValueError("state_store must be ProjectExecutionStateStore")
        if not isinstance(operation_binding_composer, RevisedOperationBindingComposer):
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
        if not isinstance(current_plan, ProjectPlan):
            raise ValueError("current_plan must be ProjectPlan")
        if not isinstance(revision_store, ProjectRevisionStore):
            raise ValueError("revision_store must be ProjectRevisionStore")
        self._planner = planner
        self._state_store = state_store
        self._operation_binding_composer = operation_binding_composer
        self._routing_requirements_composer = routing_requirements_composer
        self._current_plan = current_plan
        self._revision_store = revision_store
        self._transaction_boundary = ProjectRevisionTransactionBoundary()

    async def replan(
        self,
        *,
        request: TaskReplanRequest,
        model: ProjectExecutionModel,
        state: ProjectExecutionState,
    ) -> ProjectRevisedExecutionContext:
        if not isinstance(request, TaskReplanRequest):
            raise ValueError("request must be a TaskReplanRequest")
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(state, ProjectExecutionState):
            raise ValueError("state must be a ProjectExecutionState")

        current_plan = self._current_plan
        if current_plan.plan_id != model.plan_id:
            raise ValueError("production replan composition plan does not match execution model")
        if current_plan.project.id != model.project_id:
            raise ValueError("production replan composition project does not match execution model")
        if state.plan_id != current_plan.plan_id:
            raise ValueError("production replan composition state does not match current plan")
        if state.active_revision is None:
            raise ValueError("production replan composition requires durable active revision lineage")

        plan_request = ProjectPlanRequest(
            mission=current_plan.mission,
            project=current_plan.project,
            architecture_rules=current_plan.architecture_rules,
            max_parallelism=current_plan.task_graph.max_parallelism,
            max_tasks=current_plan.task_graph.max_tasks,
            max_dependencies_per_task=current_plan.task_graph.max_dependencies_per_task,
            replan_policy=current_plan.replan_policy,
            architecture_plan=current_plan.architecture_plan,
        )
        admission = ProjectReplanAdmissionBoundary.admit(
            request=request,
            plan_request=plan_request,
            current_plan=current_plan,
            execution_state=state,
            parent_revision=state.active_revision,
            planner=self._planner,
        )
        if state.project_version is None or state.project_revision_id is None:
            raise ValueError(
                "production replan requires a project-version-bound execution state"
            )
        if self._revision_store.active_version(state.project_id) != state.project_version:
            raise ValueError("production replan active project version is stale")

        revision_digest = sha256(
            f"{request.request_id}|{state.project_version}|{admission.revision.revision_id}".encode(
                "utf-8"
            )
        ).hexdigest()
        project_revision_id = "project-revision-" + revision_digest
        version_digest = sha256(
            f"{project_revision_id}|{admission.candidate_plan.plan_id}".encode("utf-8")
        ).hexdigest()
        project_version = "project-version-" + version_digest
        candidate = RevisionVersionCandidate(
            revision_id=project_revision_id,
            parent_project_version=state.project_version,
            resulting_project_version=project_version,
            change_request_id=request.request_id,
            idempotency_key=request.request_id,
        )
        versioned_state = ProjectVersionedState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            project_version=project_version,
            parent_project_version=state.project_version,
            revision_id=project_revision_id,
            change_request_id=request.request_id,
            created_at=datetime.now(timezone.utc),
            state_snapshot=(
                ("execution_lineage_id", state.execution_lineage_id),
                ("plan_id", admission.candidate_plan.plan_id),
                ("plan_revision_id", admission.revision.revision_id),
            ),
            active_execution_lineage_id=state.execution_lineage_id,
        )

        transaction = self._transaction_boundary.stage(candidate, versioned_state)
        self._revision_store.stage(transaction)
        transaction = self._transaction_boundary.apply(transaction)
        self._revision_store.apply(transaction)
        transaction = self._transaction_boundary.verify(transaction)
        self._revision_store.verify(transaction)
        transaction = self._revision_store.commit(
            self._transaction_boundary.commit(transaction),
            current_project_version=state.project_version,
        )

        context = ProjectRevisedExecutionContextActivationBoundary.activate_committed_revision(
            current_model=model,
            current_state=state,
            admission=admission,
            committed=transaction,
            project_revision_id=project_revision_id,
            state_store=self._state_store,
            operation_binding_composer=self._operation_binding_composer,
            routing_requirements_composer=self._routing_requirements_composer,
        )
        self._current_plan = admission.candidate_plan
        return context


class ExistingOperationBindingComposer:
    """Reuse current operation kinds and use ACTION_EXECUTION for genuinely added tasks."""

    def __init__(
        self,
        binding: ProjectExecutableOperationBinding,
        *,
        action_request_resolver: Callable[[Task], ActionRequest | None] | None = None,
    ) -> None:
        if not isinstance(binding, ProjectExecutableOperationBinding):
            raise ValueError("binding must be ProjectExecutableOperationBinding")
        self._binding = binding
        self._action_request_resolver = action_request_resolver

    def compose(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> ProjectExecutableOperationBinding:
        kinds: dict[str, ProjectExecutableOperationKind] = {}
        action_requests: dict[str, ActionRequest] = {}
        for task in model.task_graph.tasks:
            try:
                operation = self._binding.resolve(task)
                kinds[task.id] = operation.kind
            except ValueError:
                kinds[task.id] = ProjectExecutableOperationKind.ACTION_EXECUTION
            if (
                kinds[task.id] is ProjectExecutableOperationKind.ACTION_EXECUTION
                and self._action_request_resolver is not None
            ):
                request = self._action_request_resolver(task)
                normalized = ActionProtocol.normalize(request)
                if normalized is None:
                    raise ValueError(f"no valid Action binding for revised task: {task.id}")
                action_requests[task.id] = normalized
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=workspace_id,
            operation_kinds=kinds,
            action_requests=action_requests,
        )


class ExistingRoutingRequirementsComposer:
    """Reuse current task capabilities and give added tasks the existing coding/text contract."""

    def __init__(self, requirements: ProjectTaskRoutingRequirements) -> None:
        if not isinstance(requirements, ProjectTaskRoutingRequirements):
            raise ValueError("requirements must be ProjectTaskRoutingRequirements")
        self._requirements = requirements

    def compose(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> ProjectTaskRoutingRequirements:
        requirements: dict[str, TaskRoutingRequirements] = {}
        for task in model.task_graph.tasks:
            try:
                requirements[task.id] = self._requirements.for_task(task)
            except ValueError:
                requirements[task.id] = TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=("coding",),
                    modality="text",
                )
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=workspace_id,
            requirements=requirements,
        )
