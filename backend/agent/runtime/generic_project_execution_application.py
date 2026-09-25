from __future__ import annotations

from dataclasses import dataclass

from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskVerificationResult,
)
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.project_execution_state import ProjectExecutionVerificationStatus
from agent.domain.planner import ProjectPlan
from agent.domain.models import Task, TaskStatus
from agent.domain.verification import VerificationEngine, VerificationEvidence, VerificationInput
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager
from agent.execution.execution_engine import ExecutionEngine
from agent.actions.protocol import ActionProtocol


@dataclass(frozen=True, slots=True)
class GenericProjectExecutionResult:
    model: ProjectExecutionModel
    operation_binding: ProjectExecutableOperationBinding
    routing_requirements: ProjectTaskRoutingRequirements
    execution: object


class _GenericProjectTaskExecutor:
    def __init__(self, execution_engine: ExecutionEngine) -> None:
        self._execution_engine = execution_engine
        self._results: dict[str, dict] = {}

    async def execute(self, *, task: Task, operation: ProjectExecutableOperation, routing) -> ProjectTaskExecutionResult:
        if operation.kind is not ProjectExecutableOperationKind.ACTION_EXECUTION:
            raise ValueError("generic project execution only accepts ACTION_EXECUTION")
        session = routing.session
        provider_id = session.provider_id if session is not None else None
        if not provider_id:
            return ProjectTaskExecutionResult(TaskStatus.BLOCKED, "provider routing did not produce a session")

        capability = "coding"
        requirements = getattr(routing, "requirements", None)
        if requirements is not None and requirements.capabilities:
            capability = requirements.capabilities[0]

        result = await self._execution_engine.execute(
            project_id=task.project_id,
            capability=capability,
            task=task.description,
            request_id=f"{task.id}:{provider_id}",
            provider_name=provider_id,
        )
        self._results[task.id] = result
        if result.get("success") is True:
            return ProjectTaskExecutionResult(TaskStatus.COMPLETED)
        return ProjectTaskExecutionResult(
            TaskStatus.FAILED,
            str(result.get("reason") or result.get("message") or "project task execution failed")[:4096],
        )

    def result_for(self, task_id: str) -> dict | None:
        return self._results.get(task_id)


class _GenericProjectTaskVerifier:
    def __init__(self, executor: _GenericProjectTaskExecutor) -> None:
        self._executor = executor
        self._engine = VerificationEngine()

    async def verify(self, *, task: Task, operation: ProjectExecutableOperation, execution: ProjectTaskExecutionResult) -> ProjectTaskVerificationResult:
        result = self._executor.result_for(task.id)
        satisfied = isinstance(result, dict) and result.get("success") is True
        evidence = VerificationEvidence(
            criterion=task.acceptance_criteria[0],
            satisfied=satisfied,
            source="project.execution.action_execution",
            detail="canonical ExecutionEngine result",
        )
        verification = self._engine.verify(
            task,
            VerificationInput.from_task(task, (evidence,)),
        )
        if verification.status.value == "verified":
            return ProjectTaskVerificationResult(
                ProjectExecutionVerificationStatus.VERIFIED,
                verification=verification,
            )
        return ProjectTaskVerificationResult(
            ProjectExecutionVerificationStatus.FAILED,
            reason=verification.terminal_reason or "project task verification failed",
            verification=verification,
        )


class GenericProjectExecutionApplicationBoundary:
    """Execute arbitrary provider-planned projects through the existing canonical runtime."""

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        execution_engine: ExecutionEngine,
        provider_registry: ProviderRegistry,
    ) -> None:
        self._workspace_manager = workspace_manager
        self._execution_engine = execution_engine
        self._provider_registry = provider_registry

    async def run(
        self,
        *,
        plan: ProjectPlan,
        model: ProjectExecutionModel,
        request_id: str,
    ) -> GenericProjectExecutionResult:
        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be ProjectPlan")
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be ProjectExecutionModel")
        if model.plan_id != plan.plan_id or model.project_id != plan.project.id:
            raise ValueError("execution model does not match project plan")

        workspace = self._workspace()
        if workspace.project_id != plan.project.id or workspace.workspace_id != plan.project.workspace_id:
            raise ValueError("project execution workspace identity mismatch")

        operation_kinds = {
            task.id: ProjectExecutableOperationKind.ACTION_EXECUTION
            for task in model.task_graph.tasks
        }
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=plan.project.workspace_id,
            operation_kinds=operation_kinds,
        )
        requirements = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=plan.project.workspace_id,
            requirements={
                task.id: TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=task.required_capabilities,
                    modality=task.modality,
                )
                for task in model.task_graph.tasks
            },
        )

        profiles = {
            provider.id: CapabilityProfile(
                provider_id=provider.id,
                capabilities=tuple(provider.capabilities),
                specialization_confidence={capability: 1.0 for capability in provider.capabilities},
                modalities=("text",) if provider.capabilities else (),
                context_capacity=10000,
                reliability=1.0 if provider.capabilities else 0.0,
                latency_p50_ms=0.0,
                evidence_count=1 if provider.capabilities else 0,
            )
            for provider in self._provider_registry.list(include_disabled=False)
        }

        executor = _GenericProjectTaskExecutor(self._execution_engine)
        verifier = _GenericProjectTaskVerifier(executor)
        execution = await ProjectExecutionLoop().run(
            model=model,
            workspace_id=plan.project.workspace_id,
            operation_binding=binding,
            routing_requirements=requirements,
            state_store=ProjectExecutionStateStore(workspace),
            registry=self._provider_registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            executor=executor,
            verifier=verifier,
            request_id_prefix=request_id,
        )
        return GenericProjectExecutionResult(
            model=model,
            operation_binding=binding,
            routing_requirements=requirements,
            execution=execution,
        )

    def _workspace(self):
        if self._workspace_manager.has_selected_workspace():
            return self._workspace_manager.get_project_workspace_at(
                self._workspace_manager.get_workspace(),
                self._project_id_from_selected_workspace(),
                self._workspace_id_from_selected_workspace(),
            )
        raise FileNotFoundError("generic project execution requires an initialized project workspace")

    def _project_id_from_selected_workspace(self) -> str:
        metadata = self._workspace_manager.get_workspace() / ".myagent" / "project.json"
        import json
        return json.loads(metadata.read_text(encoding="utf-8"))["project"]["id"]

    def _workspace_id_from_selected_workspace(self) -> str:
        metadata = self._workspace_manager.get_workspace() / ".myagent" / "project.json"
        import json
        return json.loads(metadata.read_text(encoding="utf-8"))["project"]["workspace_id"]
