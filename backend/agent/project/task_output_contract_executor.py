"""Canonical executor adapter for provider-produced Task file content.

Provider output is treated as untrusted data. This adapter binds it to the
admitted TaskOutputContract and delegates all workspace mutation to the
existing ActionExecutor (ActionProtocol -> ActionValidator -> ActionExecutor).
"""

from __future__ import annotations

import hashlib
from typing import Protocol, runtime_checkable

from agent.actions.executor import ActionExecutor
from agent.domain.artifact_capability import (
    ArtifactCapabilityRegistry,
    ArtifactContentKind,
    ArtifactRequirement,
    default_text_artifact_registry,
)
from agent.domain.models import Task, TaskStatus
from agent.filesystem import FileSystemManager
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
        filesystem_manager: FileSystemManager | None = None,
        artifact_registry: ArtifactCapabilityRegistry | None = None,
    ) -> None:
        if not contracts or any(not isinstance(item, TaskOutputContract) for item in contracts):
            raise ValueError("contracts must contain TaskOutputContract entries")
        if not isinstance(content_provider, ProjectTaskContentProvider):
            raise TypeError("content_provider must implement ProjectTaskContentProvider")
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be ActionExecutor")
        if filesystem_manager is not None and not isinstance(filesystem_manager, FileSystemManager):
            raise TypeError("filesystem_manager must be FileSystemManager")
        self._contracts = {item.task_id: item for item in contracts}
        if len(self._contracts) != len(contracts):
            raise ValueError("each Task must have exactly one output contract")
        self._content_provider = content_provider
        self._action_executor = action_executor
        self._filesystem_manager = filesystem_manager
        self._artifact_registry = artifact_registry or default_text_artifact_registry()
        if not isinstance(self._artifact_registry, ArtifactCapabilityRegistry):
            raise TypeError("artifact_registry must be ArtifactCapabilityRegistry")
        self._format_by_task: dict[str, str] = {}
        for contract in contracts:
            format_id = contract.format_id or self._artifact_registry.infer_format(
                contract.relative_path
            )
            if format_id is None:
                continue
            capability = self._artifact_registry.resolve(
                format_id,
                contract.relative_path,
            )
            if capability.content_kind is not ArtifactContentKind.TEXT:
                raise ValueError(
                    "binary artifact production is not supported by the text content provider"
                )
            if not isinstance(filesystem_manager, FileSystemManager):
                raise ValueError(
                    "registered artifact formats require FileSystemManager for secure Workspace read-back"
                )
            if action_executor.workspace_manager is None:
                raise ValueError(
                    "registered artifact formats require ActionExecutor to be bound to a WorkspaceManager"
                )
            if filesystem_manager.workspace_manager is not action_executor.workspace_manager:
                raise ValueError(
                    "FileSystemManager and ActionExecutor must share the same WorkspaceManager"
                )
            self._format_by_task[contract.task_id] = capability.format_id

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
            format_id = self._format_by_task.get(task.id)
            requirement = None
            if format_id is not None:
                requirement = ArtifactRequirement(
                    task_id=task.id,
                    artifact_id=task.id,
                    relative_path=contract.relative_path,
                    format_id=format_id,
                )
                self._artifact_registry.validate(requirement, content)
            action = contract.bind_provider_output(content)
            result = self._action_executor.execute(action)
        except Exception as exc:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, str(exc)[:2048])

        if not result.success:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, result.message[:2048])

        if requirement is not None:
            try:
                filesystem_manager = self._filesystem_manager
                if filesystem_manager is None:
                    raise ValueError("registered artifact formats require FileSystemManager for secure Workspace read-back")
                observed = filesystem_manager.read_file(contract.relative_path)
                metadata = filesystem_manager.file_metadata(contract.relative_path)
                expected_bytes = content.encode("utf-8")
                expected_sha256 = hashlib.sha256(expected_bytes).hexdigest()
                if observed.get("content") != content:
                    raise ValueError("Workspace read-back content does not match provider output")
                if metadata.get("size") != len(expected_bytes):
                    raise ValueError("Workspace read-back byte size does not match provider output")
                if metadata.get("sha256") != expected_sha256:
                    raise ValueError("Workspace read-back SHA-256 does not match provider output")
                self._artifact_registry.validate(requirement, observed["content"])
            except Exception as exc:
                # Verification happens after the canonical Action mutation. This
                # reports the failure but does not claim transactional rollback.
                return ProjectTaskExecutionResult(TaskStatus.FAILED, str(exc)[:2048])

        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)
