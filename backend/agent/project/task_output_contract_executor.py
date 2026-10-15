"""Canonical executor adapter for provider-produced Task file content.

Provider output is treated as untrusted data. This adapter binds it to the
admitted TaskOutputContract and delegates all workspace mutation to the
existing ActionExecutor (ActionProtocol -> ActionValidator -> ActionExecutor).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent.actions.executor import ActionExecutor
from agent.filesystem import FileSystemManager
from agent.domain.models import Task, TaskStatus
from agent.domain.artifact_capability import (
    ArtifactCapabilityRegistry,
    ArtifactRequirement,
    default_text_artifact_registry,
)
from agent.domain.project_execution_loop import (
    ProjectTaskExecutionResult,
    ProjectTaskExecutor,
)
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationKind,
)
from agent.domain.project_task_routing import ProjectTaskRoutingResult
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputMode


@runtime_checkable
class ProjectTaskContentProvider(Protocol):
    async def produce(
        self,
        *,
        task: Task,
        routing: ProjectTaskRoutingResult,
        contract: TaskOutputContract,
    ) -> str:
        ...


class TaskOutputContractExecutor(ProjectTaskExecutor):
    """Produce content, bind the admitted target, and execute the canonical action."""

    def __init__(
        self,
        *,
        contracts: tuple[TaskOutputContract, ...],
        content_provider: ProjectTaskContentProvider,
        action_executor: ActionExecutor,
        artifact_registry: ArtifactCapabilityRegistry | None = None,
        filesystem_manager: FileSystemManager | None = None,
    ) -> None:
        if not contracts or any(not isinstance(item, TaskOutputContract) for item in contracts):
            raise ValueError("contracts must contain TaskOutputContract entries")
        if not isinstance(content_provider, ProjectTaskContentProvider):
            raise TypeError("content_provider must implement ProjectTaskContentProvider")
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be ActionExecutor")
        self._contracts = {item.task_id: item for item in contracts}
        if len(self._contracts) != len(contracts):
            raise ValueError("each Task must have exactly one output contract")
        self._content_provider = content_provider
        self._action_executor = action_executor
        if artifact_registry is not None and not isinstance(artifact_registry, ArtifactCapabilityRegistry):
            raise TypeError("artifact_registry must be ArtifactCapabilityRegistry")
        if filesystem_manager is not None and not isinstance(filesystem_manager, FileSystemManager):
            raise TypeError("filesystem_manager must be FileSystemManager")
        self._artifact_registry = artifact_registry or default_text_artifact_registry()
        self._filesystem_manager = filesystem_manager
        needs_readback = any(
            item.format_id is not None
            or self._artifact_registry.infer_format(item.relative_path) is not None
            for item in contracts
        )
        if needs_readback and self._filesystem_manager is None:
            raise ValueError(
                "registered artifact formats require FileSystemManager for Workspace read-back verification"
            )

    async def execute(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
        routing: ProjectTaskRoutingResult,
    ) -> ProjectTaskExecutionResult:
        if not isinstance(task, Task):
            raise TypeError("task must be Task")
        if not isinstance(operation, ProjectExecutableOperation):
            raise TypeError("operation must be ProjectExecutableOperation")
        if not isinstance(routing, ProjectTaskRoutingResult):
            raise TypeError("routing must be ProjectTaskRoutingResult")
        if operation.task_id != task.id:
            raise ValueError("operation task identity does not match Task")
        if operation.project_id != task.project_id:
            raise ValueError("operation project identity does not match Task")
        if routing.task != task:
            raise ValueError("routing task identity does not match Task")
        if routing.model.project_id != operation.project_id:
            raise ValueError("routing model project identity does not match operation")
        if routing.operation_kind != operation.kind.value:
            raise ValueError("routing operation kind does not match operation")
        if operation.kind is not ProjectExecutableOperationKind.ACTION_EXECUTION:
            raise ValueError("Task output contract requires ACTION_EXECUTION")
        contract = self._contracts.get(task.id)
        if contract is None:
            raise ValueError(f"no output contract is bound to Task: {task.id}")
        if contract.mode not in (TaskOutputMode.CREATE_FILE, TaskOutputMode.REPLACE_FILE):
            return ProjectTaskExecutionResult(
                TaskStatus.BLOCKED,
                f"Unsupported Task output mode: {contract.mode.value}",
            )

        # Reject a conflicting prebound action before asking a provider to
        # produce content; the Task contract, not the provider, owns the target.
        expected_action_name = (
            "create_file"
            if contract.mode is TaskOutputMode.CREATE_FILE
            else "write_file"
        )
        if operation.action_request is not None:
            if operation.action_request.name != expected_action_name:
                return ProjectTaskExecutionResult(
                    TaskStatus.BLOCKED,
                    "prebound action conflicts with Task output contract",
                )
            if operation.action_request.parameters.get("path") != contract.relative_path:
                return ProjectTaskExecutionResult(
                    TaskStatus.BLOCKED,
                    "prebound action path conflicts with Task output contract",
                )

        try:
            content = await self._content_provider.produce(
                task=task,
                routing=routing,
                contract=contract,
            )
            # Reuse the single registry as the extension-to-format authority.
            # Explicit contract formats take precedence and are strictly checked;
            # known registered extensions are validated even when the caller did
            # not repeat the format ID. Unknown legacy source extensions retain
            # their existing text path. Binary formats fail closed here because
            # the provider/action contract is currently text-only.
            format_id = contract.format_id or self._artifact_registry.infer_format(
                contract.relative_path
            )
            if format_id is not None:
                self._artifact_registry.validate(
                    ArtifactRequirement(
                        task_id=task.id,
                        artifact_id=task.id,
                        relative_path=contract.relative_path,
                        format_id=format_id,
                    ),
                    content,
                )
            action = contract.bind_provider_output(content)
            result = self._action_executor.execute(action)
        except Exception as exc:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, str(exc)[:2048])

        if not result.success:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, result.message[:2048])

        if format_id is not None:
            # Read-back goes through the existing secure filesystem boundary.
            # Verify exact text equality plus the canonical on-disk size/hash;
            # never trust the ActionResult's success flag alone as artifact proof.
            try:
                if self._filesystem_manager is None:
                    raise RuntimeError("Workspace read-back verifier is unavailable")
                observed = self._filesystem_manager.read_file(contract.relative_path)
                expected_bytes = content.encode("utf-8")
                metadata = self._filesystem_manager.file_metadata(contract.relative_path)
                import hashlib
                expected_sha256 = hashlib.sha256(expected_bytes).hexdigest()
                if observed.get("content") != content:
                    raise ValueError("Workspace read-back content does not match produced artifact")
                if metadata.get("size") != len(expected_bytes) or metadata.get("sha256") != expected_sha256:
                    raise ValueError("Workspace read-back metadata does not match produced artifact")
                self._artifact_registry.validate(
                    ArtifactRequirement(
                        task_id=task.id,
                        artifact_id=task.id,
                        relative_path=contract.relative_path,
                        format_id=format_id,
                    ),
                    observed["content"],
                )
            except Exception as exc:
                return ProjectTaskExecutionResult(
                    TaskStatus.FAILED,
                    f"Workspace artifact read-back verification failed: {exc}"[:2048],
                )
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)
