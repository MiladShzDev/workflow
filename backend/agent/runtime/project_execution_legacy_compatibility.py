from __future__ import annotations

from pathlib import Path

from agent.actions.models import ActionRequest, ActionResult
from agent.domain.models import Task
from agent.domain.project_executable_operation import ProjectExecutableOperation, ProjectExecutableOperationKind
from agent.domain.project_execution_model import ProjectExecutionModel


class LegacyProjectExecutionCompatibilityAdapter:
    """Explicit opt-in adapter for the legacy Flutter/counter workflow.

    Generic Project execution must not depend on this adapter. It exists only
    for backward-compatible legacy production scenarios.
    """

    def operation_kinds(
        self,
        model: ProjectExecutionModel,
    ) -> dict[str, ProjectExecutableOperationKind]:
        kinds = (
            ProjectExecutableOperationKind.PROJECT_BOOTSTRAP,
            ProjectExecutableOperationKind.PROJECT_VERIFICATION,
            ProjectExecutableOperationKind.IDE_OPEN,
            ProjectExecutableOperationKind.APPLICATION_RUN,
            ProjectExecutableOperationKind.TEST_VERIFICATION,
        )
        if len(model.task_graph.task_ids) != len(kinds):
            raise ValueError(
                "legacy Flutter production execution requires the canonical five-task workflow"
            )
        return dict(zip(model.task_graph.task_ids, kinds))

    def request_for(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
    ) -> ActionRequest | None:
        if operation.kind is ProjectExecutableOperationKind.PROJECT_BOOTSTRAP:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["create", self.project_name()],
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
                    "cwd": self.project_name(),
                    "timeout": 120,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.IDE_OPEN:
            return ActionRequest(
                "ide",
                {
                    "ide": "android_studio",
                    "project_path": self.project_name(),
                    "timeout": 30,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.APPLICATION_RUN:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["run", "--device-id", "macos", "--no-resident"],
                    "cwd": self.project_name(),
                    "timeout": 120,
                },
            )
        if operation.kind is ProjectExecutableOperationKind.TEST_VERIFICATION:
            return ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["test"],
                    "cwd": self.project_name(),
                    "timeout": 120,
                },
            )
        return None

    def routing_requirements(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ):
        from agent.domain.project_task_routing import (
            ProjectTaskRoutingRequirements,
            TaskRoutingRequirements,
        )

        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=workspace_id,
            requirements={
                task.id: TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=("coding",),
                    modality="text",
                )
                for task in model.task_graph.tasks
            },
        )

    def project_name(self) -> str:
        return "counter"

    def evidence_satisfied(
        self,
        *,
        operation: ProjectExecutableOperation,
        action_result: ActionResult | None,
        project_root: Path,
        application_run_succeeded: bool,
    ) -> bool:
        if operation.kind is ProjectExecutableOperationKind.PROJECT_BOOTSTRAP:
            return (
                action_result is not None
                and action_result.success
                and (project_root / "pubspec.yaml").is_file()
                and (project_root / "lib" / "main.dart").is_file()
            )
        if operation.kind is ProjectExecutableOperationKind.PROJECT_VERIFICATION:
            return action_result is not None and action_result.success
        if operation.kind is ProjectExecutableOperationKind.TEST_VERIFICATION:
            return (
                action_result is not None
                and action_result.success
                and application_run_succeeded
            )
        if operation.kind is ProjectExecutableOperationKind.IDE_OPEN:
            return (
                action_result is not None
                and action_result.success
                and project_root.is_dir()
            )
        if operation.kind is ProjectExecutableOperationKind.APPLICATION_RUN:
            return action_result is not None and action_result.success
        return False
