from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import json
import logging
import re
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.command import CommandAction
from agent.actions.protocol import ActionProtocol
from agent.actions.ide import IdeAction
from agent.actions.process import ProcessAction
from agent.actions.create_file import CreateFileAction
from agent.actions.read_file import ReadFileAction
from agent.actions.write_file import WriteFileAction
from agent.actions.delete_file import DeleteFileAction
from agent.actions.move_file import MoveFileAction
from agent.actions.registry import ActionRegistry
from agent.domain.models import Task, TaskStatus
from agent.domain.planner import ProjectPlan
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
from agent.domain.durable_operation_execution import DurableOperationExecutionBoundary
from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_precondition import DirectoryPrecondition, FilePrecondition, MovePrecondition
from agent.domain.side_effect_reconciliation import (
    FilesystemSideEffectReconciler,
    PostconditionSideEffectReconciler,
    ReconciliationResult,
)
from agent.domain.project_replan_composition import (
    ExistingOperationBindingComposer,
    ExistingRoutingRequirementsComposer,
    ProjectProductionReplanComposition,
)
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.storage.project_revision_store import ProjectRevisionStore
from agent.domain.semantic_planner import SemanticPlanner
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.task_output_contract import TaskOutputContractBinding
from agent.domain.artifact_capability import (
    ArtifactRequirement,
    default_text_artifact_registry,
)
from agent.domain.project_execution_state import ProjectExecutionVerificationStatus
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.recovery import MAX_RECOVERY_ATTEMPTS, RecoveryPolicy
from agent.domain.verification import VerificationEngine, VerificationEvidence, VerificationInput
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.capability_profile_service import default_capability_profile_service
from agent.providers.quota import ProviderQuotaTracker
from agent.process_manager import ProcessManager
from agent.command_executor import CommandExecutor
from agent.providers.registry import ProviderRegistry
from agent.execution.provider_bridge import ProviderBridge
from agent.providers.runtime import ProviderRuntimeCoordinator
from agent.providers.routing import TaskRoutingRequirements
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager
from agent.filesystem import FileSystemManager


@dataclass(frozen=True, slots=True)
class ProjectExecutionApplicationResult:
    model: ProjectExecutionModel
    operation_binding: ProjectExecutableOperationBinding
    routing_requirements: ProjectTaskRoutingRequirements
    execution: object


class _ProductionTaskExecutor:
    """Execute admitted project operations through the canonical Action boundary."""

    def __init__(
        self,
        action_executor: ActionExecutor,
        workspace_manager: WorkspaceManager,
        action_request_resolver: Callable[[Task], ActionRequest | None] | None = None,
        project_name: str | None = None,
        mission_acceptance_criteria: tuple[str, ...] = (),
        output_contract_binding: TaskOutputContractBinding | None = None,
        filesystem_manager: FileSystemManager | None = None,
    ) -> None:
        self._logger = logging.getLogger(__name__)
        self._action_executor = action_executor
        self._workspace_manager = workspace_manager
        self._action_request_resolver = action_request_resolver
        self._project_name_value = project_name.strip() if isinstance(project_name, str) and project_name.strip() else None
        self._mission_acceptance_criteria = tuple(
            value.strip()
            for value in mission_acceptance_criteria
            if isinstance(value, str) and value.strip()
        )
        if output_contract_binding is not None and not isinstance(output_contract_binding, TaskOutputContractBinding):
            raise ValueError("output_contract_binding must be TaskOutputContractBinding")
        self._output_contract_binding = output_contract_binding
        if filesystem_manager is not None and not isinstance(filesystem_manager, FileSystemManager):
            raise TypeError("filesystem_manager must be FileSystemManager")
        self._artifact_registry = default_text_artifact_registry()
        self._filesystem = filesystem_manager or FileSystemManager(workspace_manager)
        self._last_results: dict[str, ActionResult] = {}
        self._provider_results: dict[str, dict] = {}
        self._application_run_succeeded = False
        self._provider_bridge: ProviderBridge | None = None
        self._provider_runtime = ProviderRuntimeCoordinator()

    def configure_provider_bridge(self, provider_bridge: ProviderBridge) -> None:
        if not isinstance(provider_bridge, ProviderBridge):
            raise ValueError("provider_bridge must be ProviderBridge")
        self._provider_bridge = provider_bridge

    async def execute(self, *, task: Task, operation: ProjectExecutableOperation, routing) -> ProjectTaskExecutionResult:
        if operation.kind is ProjectExecutableOperationKind.PROVIDER_EXECUTION:
            return await self._execute_provider_task(task=task, routing=routing)

        request = self._request_for(task, operation)
        if request is None:
            return ProjectTaskExecutionResult(
                TaskStatus.FAILED,
                "no executable Action binding is configured for revised task",
            )

        result = self._action_executor.execute(request)
        self._last_results[task.id] = result
        if operation.kind is ProjectExecutableOperationKind.APPLICATION_RUN and result.success:
            self._application_run_succeeded = True
        if not result.success:
            diagnostic = result.message
            return_code = result.data.get("return_code")
            stderr = result.data.get("stderr")
            if return_code is not None:
                diagnostic = f"{diagnostic} (return_code={return_code})"
            if isinstance(stderr, str) and stderr.strip():
                diagnostic = f"{diagnostic}: {stderr.strip()[-2048:]}"
            return ProjectTaskExecutionResult(TaskStatus.FAILED, diagnostic[:4096])
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)

    async def _execute_provider_task(self, *, task: Task, routing) -> ProjectTaskExecutionResult:
        if self._provider_bridge is None:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, "provider runtime bridge is not configured")
        if routing.outcome.session is None:
            return ProjectTaskExecutionResult(TaskStatus.BLOCKED, "task_not_routable")

        prompt = self._provider_prompt(
            task=task,
            project_name=self._project_name_value,
            mission_acceptance_criteria=self._mission_acceptance_criteria,
        )
        result = await self._provider_runtime.execute(
            outcome=routing.outcome,
            prompt=prompt,
            bridge=self._provider_bridge,
        )
        if result.status.value != "completed" or not isinstance(result.response, dict):
            return ProjectTaskExecutionResult(
                TaskStatus.FAILED,
                result.terminal_reason or "provider_execution_failed",
            )

        self._logger.info("E2E ACTION_PROTOCOL START task=%s provider=%s", task.id, result.selected_provider_id)
        contract = None
        content = None
        artifact_format_id = None
        try:
            if self._output_contract_binding is not None:
                contract = self._output_contract_binding.resolve(task.id)
                content = result.response.get("result")
                artifact_format_id = contract.format_id or self._artifact_registry.infer_format(
                    contract.relative_path
                )
                if artifact_format_id is not None:
                    self._artifact_registry.validate(
                        ArtifactRequirement(
                            task_id=task.id,
                            artifact_id=task.id,
                            relative_path=contract.relative_path,
                            format_id=artifact_format_id,
                        ),
                        content,
                    )
                action = contract.bind_provider_output(content)
                actions = (action,)
            else:
                actions = tuple(ActionProtocol.normalize_many_strict(result.response.get("actions", [])))
        except ValueError as exc:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, f"output contract binding failed: {exc}")
        self._logger.info("E2E ACTION_PROTOCOL COMPLETE task=%s actions=%s", task.id, len(actions))
        if not actions:
            return ProjectTaskExecutionResult(
                TaskStatus.FAILED,
                "provider returned no executable actions",
            )

        if not self._provider_actions_match_task(task, tuple(actions)):
            return ProjectTaskExecutionResult(
                TaskStatus.FAILED,
                "provider actions do not satisfy the task acceptance contract",
            )

        executed: list[ActionResult] = []
        for action in actions:
            action_result = self._action_executor.execute(action)
            executed.append(action_result)
            if not action_result.success:
                return ProjectTaskExecutionResult(
                    TaskStatus.FAILED,
                    action_result.message or f"provider action failed: {action.name}",
                )

        if contract is not None and artifact_format_id is not None:
            try:
                observed = self._filesystem.read_file(contract.relative_path)
                expected_bytes = content.encode("utf-8")
                metadata = self._filesystem.file_metadata(contract.relative_path)
                if observed.get("content") != content:
                    raise ValueError("Workspace read-back content does not match produced artifact")
                if metadata.get("size") != len(expected_bytes):
                    raise ValueError("Workspace read-back size does not match produced artifact")
                if metadata.get("sha256") != hashlib.sha256(expected_bytes).hexdigest():
                    raise ValueError("Workspace read-back SHA-256 does not match produced artifact")
                self._artifact_registry.validate(
                    ArtifactRequirement(
                        task_id=task.id,
                        artifact_id=task.id,
                        relative_path=contract.relative_path,
                        format_id=artifact_format_id,
                    ),
                    observed["content"],
                )
            except Exception as exc:
                return ProjectTaskExecutionResult(
                    TaskStatus.FAILED,
                    f"Workspace artifact read-back verification failed: {exc}"[:2048],
                )

        self._logger.info("E2E WORKSPACE_MUTATION task=%s action_names=%s", task.id, [action.name for action in actions])
        self._provider_results[task.id] = {
            "provider": result.selected_provider_id,
            "response": result.response,
            "requests": tuple(actions),
            "actions": tuple(executed),
        }
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)

    def _provider_actions_match_task(
        self,
        task: Task,
        actions: tuple[ActionRequest, ...],
    ) -> bool:
        for criterion in task.acceptance_criteria:
            normalized = criterion.strip().rstrip(".").lower()
            if normalized in {"keep the project small", "keep project small"}:
                continue
            expectation = _ProductionTaskVerifier._file_expectation(criterion)
            if expectation is None:
                continue
            path_text, expected_content, under_root = expectation
            normalized_path = path_text.replace("\\", "/").strip("/")
            normalized_project = (
                self._project_name_value.replace("\\", "/").strip("/")
                if self._project_name_value
                else None
            )
            if under_root:
                expected_path = f"{under_root}/{normalized_path}"
            elif normalized_project and normalized_path != normalized_project and not normalized_path.startswith(
                f"{normalized_project}/"
            ):
                expected_path = f"{normalized_project}/{normalized_path}"
            else:
                expected_path = normalized_path
            expected_path = expected_path.replace("\\", "/")
            matching = tuple(
                action
                for action in actions
                if action.name in {"create_file", "write_file", "verify_file"}
                and isinstance(action.parameters.get("path"), str)
                and action.parameters.get("path").replace("\\", "/") == expected_path
            )
            if not matching:
                return False
            if expected_content is not None:
                if not any(
                    action.parameters.get("content") == expected_content
                    or action.parameters.get("expected_content") == expected_content
                    for action in matching
                ):
                    return False
        return True

    @staticmethod
    def _provider_prompt(
        *,
        task: Task,
        project_name: str | None,
        mission_acceptance_criteria: tuple[str, ...],
    ) -> str:
        return json.dumps(
            {
                "task_id": task.id,
                "title": task.title,
                "description": task.description,
                "acceptance_criteria": list(task.acceptance_criteria),
                "project_name": project_name,
                "mission_acceptance_criteria": list(mission_acceptance_criteria),
                "instruction": (
                    "Execute this project task. Return only the executable actions "
                    "required to satisfy it. Use the mission_acceptance_criteria as "
                    "authoritative exact requirements when they provide literal "
                    "paths or file contents. Do not ask for clarification when the "
                    "required value is already present there. Do not claim workspace "
                    "changes unless the returned actions actually perform them."
                ),
            },
            ensure_ascii=False,
        )

    @property
    def project_name(self) -> str | None:
        return self._project_name_value

    def provider_result_for(self, task_id: str) -> dict | None:
        return self._provider_results.get(task_id)

    def provider_results(self) -> dict[str, dict]:
        return dict(self._provider_results)

    def request_for(self, task: Task, operation: ProjectExecutableOperation) -> ActionRequest | None:
        return self._request_for(task, operation)

    def result_for(self, task_id: str) -> ActionResult | None:
        return self._last_results.get(task_id)

    @property
    def application_run_succeeded(self) -> bool:
        return self._application_run_succeeded

    def _request_for(self, task: Task, operation: ProjectExecutableOperation) -> ActionRequest | None:
        if operation.kind is ProjectExecutableOperationKind.PROJECT_BOOTSTRAP:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["create", self._project_name()],
                    "cwd": ".",
                    "timeout": 180,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.PROJECT_VERIFICATION:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["analyze"],
                    "cwd": self._project_name(),
                    "timeout": 120,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.IDE_OPEN:
            return ActionRequest(
                "ide",
                {
                    "ide": "android_studio",
                    "project_path": self._project_name(),
                    "timeout": 30,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.APPLICATION_RUN:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["run", "--device-id", "macos", "--no-resident"],
                    "cwd": self._project_name(),
                    "timeout": 120,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.ACTION_EXECUTION:
            if operation.action_request is not None:
                normalized = ActionProtocol.normalize(operation.action_request)
                if normalized is None:
                    return None
                return normalized
            if self._action_request_resolver is None:
                return None
            request = self._action_request_resolver(task)
            normalized = ActionProtocol.normalize(request)
            if normalized is None:
                return None
            return normalized
        if operation.kind is ProjectExecutableOperationKind.TEST_VERIFICATION:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["test"],
                    "cwd": self._project_name(),
                    "timeout": 120,
                },
            )
        raise ValueError(f"unsupported production project operation: {operation.kind.value}")

    def _project_name(self) -> str:
        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            raise ValueError("project workspace is not configured")
        return "counter"


class _ProductionTaskVerifier:
    """Verify concrete workspace evidence after an authorized operation."""

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        executor: _ProductionTaskExecutor,
    ) -> None:
        self._logger = logging.getLogger(__name__)
        self._workspace_manager = workspace_manager
        self._executor = executor
        self._filesystem = FileSystemManager(workspace_manager)
        self._engine = VerificationEngine()

    async def verify(self, *, task: Task, operation: ProjectExecutableOperation, execution: ProjectTaskExecutionResult) -> ProjectTaskVerificationResult:
        workspace = self._workspace_manager.get_workspace()
        project_root = workspace / (self._executor.project_name or "counter")
        evidence_items = tuple(
            self._criterion_evidence(
                task=task,
                operation=operation,
                criterion=criterion,
                project_root=project_root,
            )
            for criterion in task.acceptance_criteria
        )
        result = self._engine.verify(
            task,
            VerificationInput.from_task(task, evidence_items),
        )
        self._logger.info("E2E ARTIFACT_VERIFICATION task=%s criteria=%s", task.id, list(task.acceptance_criteria))
        if result.status.value == "verified":
            return ProjectTaskVerificationResult(
                ProjectExecutionVerificationStatus.VERIFIED,
                verification=result,
            )
        return ProjectTaskVerificationResult(
            ProjectExecutionVerificationStatus.FAILED,
            reason=result.terminal_reason or "project verification failed",
            verification=result,
        )

    def _filesystem_action_evidence(self, request: ActionRequest) -> bool:
        if request.name in {"create_file", "write_file"}:
            path = request.parameters.get("path") or request.parameters.get("filename")
            content = request.parameters.get("content")
            if not isinstance(path, str) or not path.strip() or not isinstance(content, str):
                return False
            try:
                metadata = self._filesystem.file_metadata(path)
            except (FileNotFoundError, OSError, ValueError):
                return False
            return (
                metadata["sha256"] == hashlib.sha256(content.encode("utf-8")).hexdigest()
                and metadata["size"] == len(content.encode("utf-8"))
            )
        if request.name == "delete_file":
            path = request.parameters.get("path")
            if not isinstance(path, str) or not path.strip():
                return False
            try:
                self._filesystem.file_metadata(path)
            except FileNotFoundError:
                return True
            except (OSError, ValueError):
                return False
            return False
        if request.name == "command":
            command = request.parameters.get("command")
            if not isinstance(command, str) or not command.strip():
                return False
            try:
                parts = __import__("shlex").split(command)
            except ValueError:
                return False
            if len(parts) != 2 or parts[0] not in {"touch", "mkdir"}:
                return False
            target = parts[1]
            if not target or target.startswith("-"):
                return False
            try:
                kind = self._filesystem.path_kind(target)
            except (OSError, ValueError):
                return False
            return (
                parts[0] == "touch" and kind == "file"
            ) or (
                parts[0] == "mkdir" and kind == "directory"
            )
        return False

    def _provider_execution_evidence(
        self,
        *,
        task: Task,
        provider_result: dict | None,
    ) -> bool:
        if provider_result is None:
            return False
        requests = tuple(provider_result.get("requests", ()))
        results = tuple(provider_result.get("actions", ()))
        if len(requests) != len(results):
            return False
        if any(not isinstance(result, ActionResult) or not result.success for result in results):
            return False
        return all(
            self._criterion_satisfied_by_workspace(
                task=task,
                criterion=criterion,
                requests=requests,
            )
            for criterion in task.acceptance_criteria
        )

    def _criterion_evidence(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
        criterion: str,
        project_root: Path,
    ) -> VerificationEvidence:
        if operation.kind is ProjectExecutableOperationKind.PROVIDER_EXECUTION:
            provider_result = self._executor.provider_result_for(task.id)
            requests = tuple(provider_result.get("requests", ())) if provider_result else ()
            satisfied = self._criterion_satisfied_by_workspace(
                task=task,
                criterion=criterion,
                requests=requests,
            )
            detail = f"{criterion}; project_root={project_root}"
        else:
            evidence = self._evidence(task, operation, project_root)
            satisfied = evidence.satisfied
            detail = evidence.detail
        return VerificationEvidence(
            criterion=criterion,
            satisfied=satisfied,
            source=f"project.execution.{operation.kind.value}",
            detail=detail,
        )

    def _criterion_satisfied_by_workspace(
        self,
        *,
        task: Task,
        criterion: str,
        requests: tuple[ActionRequest, ...],
    ) -> bool:
        normalized = criterion.strip().rstrip(".")
        if normalized.lower() in {"keep the project small", "keep project small"}:
            project_root = self._workspace_manager.get_workspace() / (self._executor.project_name or "counter")
            return project_root.is_dir() and sum(1 for path in project_root.rglob("*") if path.is_file()) <= 10

        expectation = self._file_expectation(criterion)
        if expectation is None:
            return False
        path_text, expected_content, under_root = expectation
        workspace_root = self._workspace_manager.get_workspace()
        project_name = self._executor.project_name or "counter"
        normalized_path = path_text.replace("\\", "/")
        project_prefix = f"{project_name}/"
        if under_root:
            base = workspace_root / under_root
        elif normalized_path == project_name or normalized_path.startswith(project_prefix):
            base = workspace_root
        else:
            base = workspace_root / project_name
        target = base / normalized_path
        try:
            relative_target = target.relative_to(workspace_root).as_posix()
        except ValueError:
            return False

        if expected_content is None:
            if not target.is_file():
                return False
        else:
            try:
                metadata = self._filesystem.file_metadata(relative_target)
            except (FileNotFoundError, OSError, ValueError):
                return False
            if (
                metadata["sha256"] != hashlib.sha256(expected_content.encode("utf-8")).hexdigest()
                or metadata["size"] != len(expected_content.encode("utf-8"))
            ):
                return False

        mutation_requests = tuple(
            request for request in requests
            if request.name in {"create_file", "write_file"}
        )
        if not mutation_requests:
            return True

        for request in mutation_requests:
            request_path = request.parameters.get("path") or request.parameters.get("filename")
            if not isinstance(request_path, str) or request_path.replace("\\", "/") != relative_target:
                continue
            if expected_content is None or request.parameters.get("content") == expected_content:
                return True
        return False

    @staticmethod
    def _file_expectation(criterion: str) -> tuple[str, str | None, str | None] | None:
        raw = criterion.strip()
        exists_criterion = raw.rstrip(".")
        match = re.fullmatch(r"(.+?)\s+exists(?:\s+under\s+(.+))?", exists_criterion, re.IGNORECASE)
        if match:
            return (
                match.group(1).strip().strip("'").strip('"'),
                None,
                match.group(2).strip().strip("'").strip('"') if match.group(2) else None,
            )
        match = re.fullmatch(r"(.+?)\s+must?\s+contain exactly\s+(.+)", raw, re.IGNORECASE)
        if not match:
            match = re.fullmatch(r"(.+?)\s+contains exactly\s+(.+)", raw, re.IGNORECASE)
        if match:
            content = match.group(2).strip()
            if len(content) >= 2 and content[0] == content[-1] and content[0] in {"'", '"'}:
                content = content[1:-1]
            return (match.group(1).strip().strip("'").strip('"'), content, None)
        return None

    def _evidence(self, task: Task, operation: ProjectExecutableOperation, project_root: Path) -> VerificationEvidence:
        action_result = self._executor.result_for(task.id)
        if operation.kind is ProjectExecutableOperationKind.PROJECT_BOOTSTRAP:
            satisfied = (
                action_result is not None
                and action_result.success
                and (project_root / "pubspec.yaml").is_file()
                and (project_root / "lib" / "main.dart").is_file()
            )
        elif operation.kind is ProjectExecutableOperationKind.PROJECT_VERIFICATION:
            satisfied = action_result is not None and action_result.success
        elif operation.kind is ProjectExecutableOperationKind.TEST_VERIFICATION:
            satisfied = (
                action_result is not None
                and action_result.success
                and self._executor.application_run_succeeded
            )
        elif operation.kind is ProjectExecutableOperationKind.IDE_OPEN:
            satisfied = (
                action_result is not None
                and action_result.success
                and project_root.is_dir()
            )
        elif operation.kind is ProjectExecutableOperationKind.APPLICATION_RUN:
            satisfied = action_result is not None and action_result.success
        elif operation.kind is ProjectExecutableOperationKind.ACTION_EXECUTION:
            satisfied = action_result is not None and action_result.success
            if action_result is None and operation.action_request is not None:
                satisfied = self._filesystem_action_evidence(operation.action_request)
        elif operation.kind is ProjectExecutableOperationKind.PROVIDER_EXECUTION:
            provider_result = self._executor.provider_result_for(task.id)
            satisfied = self._provider_execution_evidence(
                task=task,
                provider_result=provider_result,
            )
        else:
            satisfied = False
        return VerificationEvidence(
            criterion=task.acceptance_criteria[0],
            satisfied=satisfied,
            source=f"project.execution.{operation.kind.value}",
            detail=(
                str(project_root.relative_to(project_root.parent))
                if project_root.exists()
                else "counter"
            ),
        )


class ProjectExecutionApplicationBoundary:
    """Production composition seam for admitted autonomous project execution."""

    _logger = logging.getLogger(__name__)

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        process_manager: ProcessManager,
        provider_registry: ProviderRegistry,
        capability_profile_service=None,
        provider_bridge: ProviderBridge | None = None,
        replan_planner: SemanticPlanner | None = None,
        revised_action_request_resolver: Callable[[Task], ActionRequest | None] | None = None,
        filesystem_precondition_resolver: Callable[[OperationIntent], FilePrecondition | DirectoryPrecondition | MovePrecondition | None] | None = None,
        action_overrides: tuple[Action, ...] = (),
    ) -> None:
        if not isinstance(workspace_manager, WorkspaceManager):
            raise ValueError("workspace_manager must be WorkspaceManager")
        if not isinstance(process_manager, ProcessManager):
            raise ValueError("process_manager must be ProcessManager")
        if not isinstance(provider_registry, ProviderRegistry):
            raise ValueError("provider_registry must be ProviderRegistry")
        self._workspace_manager = workspace_manager
        self._process_manager = process_manager
        self._provider_registry = provider_registry
        self._provider_bridge = provider_bridge
        self._capability_profile_service = capability_profile_service or default_capability_profile_service()
        if replan_planner is not None and not isinstance(replan_planner, SemanticPlanner):
            raise ValueError("replan_planner must implement SemanticPlanner")
        self._replan_planner = replan_planner
        self._revised_action_request_resolver = revised_action_request_resolver
        if filesystem_precondition_resolver is not None and not callable(filesystem_precondition_resolver):
            raise ValueError("filesystem_precondition_resolver must be callable")
        self._filesystem_precondition_resolver = filesystem_precondition_resolver
        if not isinstance(action_overrides, tuple) or any(not isinstance(action, Action) for action in action_overrides):
            raise ValueError("action_overrides must be a tuple of Action instances")
        self._action_overrides = action_overrides

    async def run(
        self,
        *,
        plan: ProjectPlan,
        request_id: str,
        routing_requirements: ProjectTaskRoutingRequirements | None = None,
        execution_model: ProjectExecutionModel | None = None,
        resume_plan_revision_id: str | None = None,
        progress_callback: Callable[[str, str, bool], None] | None = None,
    ) -> ProjectExecutionApplicationResult:
        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be ProjectPlan")
        if execution_model is not None and not isinstance(execution_model, ProjectExecutionModel):
            raise ValueError("execution_model must be ProjectExecutionModel")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must not be empty")
        if resume_plan_revision_id is not None and (
            not isinstance(resume_plan_revision_id, str) or not resume_plan_revision_id.strip()
        ):
            raise ValueError("resume_plan_revision_id must not be empty")

        workspace = self._workspace_manager.get_project_workspace(
            plan.project.id,
            plan.project.workspace_id,
        )
        self._logger.info("E2E PROJECT_MATERIALIZATION request=%s project_id=%s project_name=%s workspace_id=%s workspace=%s", request_id, plan.project.id, plan.project.name, plan.project.workspace_id, workspace.root_path)
        state_store = ProjectExecutionStateStore(workspace)
        persisted_state = state_store.load()
        if persisted_state is not None:
            if persisted_state.project_id != plan.project.id:
                raise ValueError("persisted execution project does not match requested project")
            if persisted_state.workspace_id != plan.project.workspace_id:
                raise ValueError("persisted execution workspace does not match requested workspace")
            if resume_plan_revision_id is not None and persisted_state.plan_revision_id != resume_plan_revision_id:
                raise ValueError("resume plan revision does not match persisted active revision")
            if persisted_state.replan_attempts > 0:
                if resume_plan_revision_id is None:
                    raise ValueError("plan revision id is required for revised production resume")
                active_revision = persisted_state.active_revision
                if active_revision is None:
                    raise ValueError("revised execution state is missing active revision")
                if active_revision.project_id != plan.project.id:
                    raise ValueError("requested project does not match persisted revised execution lineage")
                if active_revision.workspace_id != plan.project.workspace_id:
                    raise ValueError("requested workspace does not match persisted revised execution lineage")
            elif persisted_state.plan_id != plan.plan_id:
                raise ValueError("persisted execution plan does not match requested plan")

        workspace = self._workspace_manager.get_project_workspace(
            plan.project.id,
            plan.project.workspace_id,
        )
        execution_workspace = WorkspaceManager(
            project_workspaces_root=workspace.root_path.parent,
        )
        execution_workspace.set_workspace(str(workspace.root_path))
        filesystem = FileSystemManager(execution_workspace)
        action_registry = ActionRegistry()
        command_executor = CommandExecutor()
        action_registry.register(ProcessAction(self._process_manager, execution_workspace))
        action_registry.register(CommandAction(command_executor, execution_workspace))
        action_registry.register(IdeAction(self._process_manager, execution_workspace))
        filesystem_actions = (
            CreateFileAction(filesystem),
            ReadFileAction(filesystem),
            WriteFileAction(filesystem),
            DeleteFileAction(filesystem),
            MoveFileAction(filesystem),
        )
        for action in filesystem_actions:
            action_registry.register(action)
        for action in self._action_overrides:
            action_registry.register(action)
        action_executor = ActionExecutor(
            action_registry,
            workspace_manager=execution_workspace,
            command_executor=command_executor,
        )

        is_revised_resume = persisted_state is not None and persisted_state.replan_attempts > 0
        if is_revised_resume:
            model = state_store.load_active_plan_model()
            binding = state_store.load_active_operation_binding()
            if model is None or binding is None:
                raise ValueError("durable revised execution context is incomplete")
            if model.plan_id != persisted_state.plan_id:
                raise ValueError("durable revised model plan does not match persisted execution state")
            if not binding.matches_model(model, plan.project.workspace_id):
                raise ValueError("durable revised operation binding does not match persisted model")
            current_plan = self._plan_from_active_model(
                requested_plan=plan,
                active_model=model,
            )
        else:
            if execution_model is None:
                model = self._execution_model_from_plan(plan)
            else:
                if execution_model.plan_id != plan.plan_id:
                    raise ValueError("supplied execution model plan does not match requested plan")
                if execution_model.project_id != plan.project.id:
                    raise ValueError("supplied execution model project does not match requested project")
                if execution_model.task_graph != plan.task_graph:
                    raise ValueError("supplied execution model TaskGraph does not match requested plan")
                model = execution_model
            if routing_requirements is not None:
                operation_kinds = self._operation_kinds(
                    model,
                    provider_planned=True,
                )
            else:
                operation_kinds = self._operation_kinds(model)
            action_requests = {}
            if self._revised_action_request_resolver is not None:
                for task in model.task_graph.tasks:
                    if operation_kinds[task.id] is ProjectExecutableOperationKind.ACTION_EXECUTION:
                        request = self._revised_action_request_resolver(task)
                        if request is None:
                            raise ValueError(
                                f"action execution task has no executable request: {task.id}"
                            )
                        action_requests[task.id] = ActionProtocol.normalize(request)
                        if action_requests[task.id] is None:
                            raise ValueError(
                                f"action execution task has an invalid executable request: {task.id}"
                            )
            binding = ProjectExecutableOperationBinding.from_model(
                model=model,
                workspace_id=plan.project.workspace_id,
                operation_kinds=operation_kinds,
                action_requests=action_requests,
            )
            current_plan = plan

        if routing_requirements is not None:
            if not isinstance(routing_requirements, ProjectTaskRoutingRequirements):
                raise ValueError("routing_requirements must be ProjectTaskRoutingRequirements")
            if not routing_requirements.matches_model(model, plan.project.workspace_id):
                raise ValueError(
                    "provider-planned routing requirements do not match the executable project model"
                )
            routing = routing_requirements
        else:
            routing = ProjectTaskRoutingRequirements.from_model(
                model=model,
                workspace_id=plan.project.workspace_id,
                requirements={
                    task.id: TaskRoutingRequirements(
                        task_id=task.id,
                        required_capabilities=("code-generation",),
                        modality="text",
                    )
                    for task in model.task_graph.tasks
                },
            )
        executor = _ProductionTaskExecutor(
            action_executor,
            execution_workspace,
            action_request_resolver=self._revised_action_request_resolver,
            project_name=plan.project.name,
            mission_acceptance_criteria=plan.mission.acceptance_criteria,
            output_contract_binding=(
                TaskOutputContractBinding(plan.output_contracts)
                if plan.output_contracts
                else None
            ),
            filesystem_manager=filesystem,
        )
        if self._provider_bridge is not None:
            executor.configure_provider_bridge(self._provider_bridge)
        intent_store = OperationIntentStore(
            workspace.state_path / "operation-intents.json"
        )
        outcome_store = OperationOutcomeStore(
            workspace.state_path / "operation-outcomes.json"
        )
        filesystem_reconciler = FilesystemSideEffectReconciler(filesystem)

        def snapshot_filesystem_precondition(intent: OperationIntent) -> FilePrecondition | DirectoryPrecondition | MovePrecondition | None:
            if intent.action_name in {"create_file", "write_file", "delete_file"}:
                parameters = json.loads(intent.parameters_json)
                path = parameters.get("path") or parameters.get("filename")
                if not isinstance(path, str) or not path.strip():
                    raise ValueError("filesystem action requires a valid path")
                try:
                    metadata = filesystem.file_metadata(path)
                except FileNotFoundError:
                    return FilePrecondition(existed=False)
                return FilePrecondition(
                    existed=True,
                    sha256=metadata["sha256"],
                    size=metadata["size"],
                )
            if intent.action_name == "command":
                parameters = json.loads(intent.parameters_json)
                command = parameters.get("command")
                if not isinstance(command, str) or not command.strip():
                    raise ValueError("command action requires a valid command")
                try:
                    parts = __import__("shlex").split(command)
                except ValueError as exc:
                    raise ValueError("command action has malformed command syntax") from exc
                if len(parts) != 2 or parts[0] not in {"touch", "mkdir"} or not parts[1] or parts[1].startswith("-"):
                    return None
                target_kind = filesystem.path_kind(parts[1])
                if parts[0] == "touch":
                    if target_kind == "missing":
                        return FilePrecondition(existed=False)
                    if target_kind != "file":
                        return None
                    metadata = filesystem.file_metadata(parts[1])
                    return FilePrecondition(
                        existed=True,
                        sha256=metadata["sha256"],
                        size=metadata["size"],
                    )
                if target_kind in {"missing", "directory"}:
                    return DirectoryPrecondition(existed=target_kind == "directory")
                return None
            if intent.action_name == "move_file":
                parameters = json.loads(intent.parameters_json)
                source = parameters.get("source")
                destination = parameters.get("destination")
                if not isinstance(source, str) or not source.strip() or not isinstance(destination, str) or not destination.strip():
                    raise ValueError("move action requires valid source and destination")
                return MovePrecondition(
                    source=_file_precondition(filesystem, source),
                    destination=_file_precondition(filesystem, destination),
                )
            return None

        def _file_precondition(filesystem_manager: FileSystemManager, path: str) -> FilePrecondition:
            try:
                metadata = filesystem_manager.file_metadata(path)
            except FileNotFoundError:
                return FilePrecondition(existed=False)
            return FilePrecondition(
                existed=True,
                sha256=metadata["sha256"],
                size=metadata["size"],
            )

        filesystem_precondition_resolver = (
            self._filesystem_precondition_resolver
            or snapshot_filesystem_precondition
        )
        process_reconciler = PostconditionSideEffectReconciler()

        def reconcile_unknown(intent: OperationIntent, outcome: object) -> ReconciliationResult:
            if intent.action_name in {"create_file", "write_file", "delete_file", "move_file", "command"}:
                precondition = intent.filesystem_precondition
                reconciliation = filesystem_reconciler.reconcile(
                    intent=intent,
                    outcome=outcome,
                    precondition=precondition,
                )
            else:
                reconciliation = process_reconciler.reconcile(
                    intent=intent,
                    outcome=outcome,
                    postcondition_present=None,
                )
            self._logger.info(
                "E2E OPERATION_RECONCILIATION task=%s action=%s effect=%s reason=%s",
                intent.task_id,
                intent.action_name,
                reconciliation.effect.value,
                reconciliation.reason,
            )
            return reconciliation

        durable_executor = DurableOperationExecutionBoundary(
            model=model,
            workspace_id=plan.project.workspace_id,
            state_store=state_store,
            intent_store=intent_store,
            outcome_store=outcome_store,
            executor=executor,
            request_resolver=executor.request_for,
            reconciliation_handler=reconcile_unknown,
            filesystem_precondition_resolver=filesystem_precondition_resolver,
        )
        verifier = _ProductionTaskVerifier(execution_workspace, executor)
        profiles = self._profiles()

        replan_handler = None
        if self._replan_planner is not None:
            revision_store = ProjectRevisionStore(
                workspace.state_path / "project-revisions"
            )
            checkpoint_store = ProjectLifecycleCheckpointStore(
                workspace.state_path / "project-lifecycle-checkpoints.json"
            )
            replan_handler = ProjectProductionReplanComposition(
                planner=self._replan_planner,
                state_store=state_store,
                operation_binding_composer=ExistingOperationBindingComposer(
                    binding,
                    action_request_resolver=self._revised_action_request_resolver,
                ),
                routing_requirements_composer=ExistingRoutingRequirementsComposer(routing),
                current_plan=current_plan,
                revision_store=revision_store,
                checkpoint_store=checkpoint_store,
            )

        self._logger.info("E2E PROJECT_EXECUTION_LOOP START request=%s plan_id=%s project_id=%s workspace_id=%s tasks=%s", request_id, model.plan_id, model.project_id, plan.project.workspace_id, len(model.task_graph.tasks))
        execution = await ProjectExecutionLoop().run(
            model=model,
            workspace_id=plan.project.workspace_id,
            operation_binding=binding,
            routing_requirements=routing,
            state_store=state_store,
            registry=self._provider_registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            executor=durable_executor,
            verifier=verifier,
            request_id_prefix=request_id,
            resume_task_id=(
                next(
                    (
                        task.task_id
                        for task in persisted_state.tasks
                        if task.status is TaskStatus.READY
                        and task.verification_status is ProjectExecutionVerificationStatus.NOT_STARTED
                    ),
                    None,
                )
                if is_revised_resume and persisted_state is not None
                else None
            ),
            plan_revision_id=(
                persisted_state.plan_revision_id
                if is_revised_resume and persisted_state is not None
                else None
            ),
            replan_handler=replan_handler,
            recovery_policy=self._recovery_policy_for_plan(current_plan),
            progress_callback=progress_callback,
        )
        self._logger.info("E2E PROJECT_EXECUTION_LOOP COMPLETE request=%s status=%s verification=%s recovery_attempts=%s replan_attempts=%s", request_id, execution.state.status.value, execution.state.verification_status.value, execution.state.recovery_attempts, execution.state.replan_attempts)
        result_model = model
        result_binding = binding
        result_routing = routing
        if execution.state.plan_id != model.plan_id:
            result_model = state_store.load_active_plan_model()
            result_binding = state_store.load_active_operation_binding()
            if result_model is None:
                raise ValueError("completed revised execution is missing its active plan snapshot")
            if result_binding is None:
                raise ValueError("completed revised execution is missing its active operation binding")
            if not result_binding.matches_model(result_model, plan.project.workspace_id):
                raise ValueError("completed revised execution active binding does not match active model")
            result_routing = ProjectTaskRoutingRequirements.from_model(
                model=result_model,
                workspace_id=plan.project.workspace_id,
                requirements={
                    task.id: TaskRoutingRequirements(
                        task_id=task.id,
                        required_capabilities=("code-generation",),
                        modality="text",
                    )
                    for task in result_model.task_graph.tasks
                },
            )
        return ProjectExecutionApplicationResult(
            model=result_model,
            operation_binding=result_binding,
            routing_requirements=result_routing,
            execution=execution,
        )

    @staticmethod
    def _recovery_policy_for_plan(plan: ProjectPlan) -> RecoveryPolicy:
        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be a ProjectPlan")
        max_replan_attempts = plan.replan_policy.max_attempts
        max_recovery_attempts = min(
            MAX_RECOVERY_ATTEMPTS,
            max(3, max_replan_attempts * 3),
        )
        return RecoveryPolicy(
            max_recovery_attempts=max_recovery_attempts,
            max_retry_attempts=2,
            max_replan_attempts=max_replan_attempts,
            max_mission_recovery_attempts=max(4, max_recovery_attempts),
            allow_retry=True,

            allow_replan=max_replan_attempts > 0,
        )

    @staticmethod
    def _plan_from_active_model(
        *,
        requested_plan: ProjectPlan,
        active_model: ProjectExecutionModel,
    ) -> ProjectPlan:
        if not isinstance(requested_plan, ProjectPlan):
            raise ValueError("requested_plan must be a ProjectPlan")
        if not isinstance(active_model, ProjectExecutionModel):
            raise ValueError("active_model must be a ProjectExecutionModel")
        if active_model.project_id != requested_plan.project.id:
            raise ValueError("active model project does not match requested project")
        return ProjectPlan(
            plan_id=active_model.plan_id,
            mission=requested_plan.mission,
            project=requested_plan.project,
            task_graph=active_model.task_graph,
            architecture_rules=requested_plan.architecture_rules,
            replan_policy=requested_plan.replan_policy,
            architecture_plan=requested_plan.architecture_plan,
            output_contracts=requested_plan.output_contracts,
        )

    @staticmethod
    def _operation_kinds(
        model: ProjectExecutionModel,
        *,
        provider_planned: bool = False,
    ) -> dict[str, ProjectExecutableOperationKind]:
        kinds = (
            ProjectExecutableOperationKind.PROJECT_BOOTSTRAP,
            ProjectExecutableOperationKind.PROJECT_VERIFICATION,
            ProjectExecutableOperationKind.IDE_OPEN,
            ProjectExecutableOperationKind.APPLICATION_RUN,
            ProjectExecutableOperationKind.TEST_VERIFICATION,
        )
        if provider_planned:
            return {
                task_id: ProjectExecutableOperationKind.PROVIDER_EXECUTION
                for task_id in model.task_graph.task_ids
            }
        if len(model.task_graph.task_ids) == len(kinds):
            return dict(zip(model.task_graph.task_ids, kinds))
        raise ValueError("unsupported project execution task graph; expected five-task workflow")

    def _profiles(self) -> dict[str, CapabilityProfile]:
        profiles: dict[str, CapabilityProfile] = {}
        for provider in self._provider_registry.list(include_disabled=False):
            try:
                profiles[provider.id] = self._capability_profile_service.initialize(provider)
            except Exception:
                continue
        return profiles

    @staticmethod
    def _model_from_plan(plan: ProjectPlan) -> ProjectExecutionModel:
        ordered = plan.task_graph.topological_order()
        phases = tuple(
            ProjectPhase(
                id=f"phase-production-{index + 1}",
                order=index + 1,
                batch_ids=(f"batch-production-{index + 1}",),
            )
            for index in range(len(ordered))
        )
        batches = tuple(
            ProjectBatch(
                id=f"batch-production-{index + 1}",
                phase_id=f"phase-production-{index + 1}",
                order=1,
                task_ids=(task_id,),
            )
            for index, task_id in enumerate(ordered)
        )
        return ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=phases,
            batches=batches,
        )

    @staticmethod
    def _execution_model_from_plan(plan: ProjectPlan) -> ProjectExecutionModel:
        task_ids = plan.task_graph.topological_order()
        phases = tuple(
            ProjectPhase(f"phase-{index}", index, (f"batch-{index}",))
            for index in range(1, len(task_ids) + 1)
        )
        batches = tuple(
            ProjectBatch(f"batch-{index}", f"phase-{index}", 1, (task_id,))
            for index, task_id in enumerate(task_ids, 1)
        )
        return ProjectExecutionModel.from_project_plan(plan=plan, phases=phases, batches=batches)
