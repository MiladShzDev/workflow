from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from agent.domain.models import Task
from agent.domain.project_execution_model import ProjectExecutionModel


MAX_PROJECT_EXECUTABLE_OPERATIONS = 256


class ProjectExecutableOperationKind(str, Enum):
    """Typed execution authority selected for one project task."""

    PROJECT_BOOTSTRAP = "project_bootstrap"
    ACTION_EXECUTION = "action_execution"
    PROJECT_VERIFICATION = "project_verification"
    IDE_OPEN = "ide_open"
    APPLICATION_RUN = "application_run"
    TEST_VERIFICATION = "test_verification"
    COMPUTER_USE = "computer_use"


@dataclass(frozen=True, slots=True)
class ProjectExecutableOperation:
    task_id: str
    project_id: str
    workspace_id: str
    kind: ProjectExecutableOperationKind

    def __post_init__(self) -> None:
        for value, field_name in (
            (self.task_id, "task_id"),
            (self.project_id, "project_id"),
            (self.workspace_id, "workspace_id"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
            if len(value) > 128:
                raise ValueError(f"{field_name} exceeds maximum length")
        if not isinstance(self.kind, ProjectExecutableOperationKind):
            raise ValueError("kind must be a ProjectExecutableOperationKind")


@dataclass(frozen=True, slots=True)
class ProjectExecutableOperationBinding:
    """Complete, explicit Task -> executable-operation binding for one model."""

    plan_id: str
    project_id: str
    workspace_id: str
    operations: tuple[ProjectExecutableOperation, ...]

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

        operations = tuple(self.operations)
        if not operations:
            raise ValueError("operations must not be empty")
        if len(operations) > MAX_PROJECT_EXECUTABLE_OPERATIONS:
            raise ValueError("operations exceed maximum capacity")

        task_ids = []
        for operation in operations:
            if not isinstance(operation, ProjectExecutableOperation):
                raise ValueError(
                    "operations must contain ProjectExecutableOperation instances"
                )
            if operation.project_id != self.project_id:
                raise ValueError("operation project_id does not match binding")
            if operation.workspace_id != self.workspace_id:
                raise ValueError("operation workspace_id does not match binding")
            task_ids.append(operation.task_id)

        if len(set(task_ids)) != len(task_ids):
            raise ValueError("operations must not contain duplicate task ids")

        canonical = tuple(sorted(operations, key=lambda item: item.task_id))
        if operations != canonical:
            raise ValueError("operations must be canonically ordered by task_id")
        object.__setattr__(self, "operations", operations)

    @classmethod
    def from_model(
        cls,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
        operation_kinds: dict[str, ProjectExecutableOperationKind],
    ) -> "ProjectExecutableOperationBinding":
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise ValueError("workspace_id must not be empty")
        if len(workspace_id) > 128:
            raise ValueError("workspace_id exceeds maximum length")
        if not isinstance(operation_kinds, dict):
            raise ValueError("operation_kinds must be a dict")

        task_ids = set(model.task_graph.task_ids)
        provided_ids = set(operation_kinds)
        missing = task_ids - provided_ids
        unknown = provided_ids - task_ids
        if missing:
            raise ValueError(
                "operation_kinds is missing task ids: "
                + ", ".join(sorted(missing))
            )
        if unknown:
            raise ValueError(
                "operation_kinds contains unknown task ids: "
                + ", ".join(sorted(unknown))
            )

        operations = tuple(
            ProjectExecutableOperation(
                task_id=task.id,
                project_id=model.project_id,
                workspace_id=workspace_id,
                kind=operation_kinds[task.id],
            )
            for task in sorted(model.task_graph.tasks, key=lambda item: item.id)
        )
        return cls(
            plan_id=model.plan_id,
            project_id=model.project_id,
            workspace_id=workspace_id,
            operations=operations,
        )

    def resolve(self, task: Task) -> ProjectExecutableOperation:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if task.project_id != self.project_id:
            raise ValueError("task project_id does not match binding")
        for operation in self.operations:
            if operation.task_id == task.id:
                return operation
        raise ValueError(f"no executable operation is bound to task: {task.id}")

    def matches_model(
        self,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> bool:
        if not isinstance(model, ProjectExecutionModel):
            return False
        if self.plan_id != model.plan_id or self.project_id != model.project_id:
            return False
        if self.workspace_id != workspace_id:
            return False
        return tuple(item.task_id for item in self.operations) == tuple(
            sorted(model.task_graph.task_ids)
        )
