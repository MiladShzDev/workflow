from __future__ import annotations

import asyncio
import json
import multiprocessing
import os
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path

from agent.domain.models import Mission, MissionStatus, Project, Task, TaskStatus
from agent.actions.create_file import CreateFileAction
from agent.actions.command import CommandAction
from agent.actions.models import ActionRequest
from agent.domain.planner import ProjectPlan
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputContractBinding, TaskOutputMode
from agent.domain.project_executable_operation import ProjectExecutableOperationKind
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.registry import ProviderRegistry
from agent.runtime.project_execution_application import (
    ProjectExecutionApplicationBoundary,
    _ProductionTaskExecutor,
    _ProductionTaskVerifier,
)
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.domain.operation_outcome import OperationOutcomeStatus
from agent.domain.operation_precondition import FilePrecondition
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.workspace import WorkspaceManager
from agent.filesystem import FileSystemManager
from agent.process_manager import ProcessManager, ProcessResult
from agent.command_executor import CommandExecutor



class _CrashOnceProcessManager(ProcessManager):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def run(self, executable, arguments, cwd, timeout):
        self.calls += 1
        if self.calls == 1:
            raise KeyboardInterrupt("simulated process crash after durable IN_PROGRESS")
        return ProcessResult(False, "unexpected execution after crash recovery", "", "", 1)


class _CountingProcessManager(ProcessManager):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def run(self, executable, arguments, cwd, timeout):
        self.calls += 1
        return ProcessResult(True, "unexpected duplicate execution", "", "", 0)




class _CrashAfterCreateFileAction(CreateFileAction):
    def execute(self, request):
        result = super().execute(request)
        if result.success:
            raise KeyboardInterrupt("simulated process crash after real filesystem mutation")
        return result


class _HardCrashAfterCreateFileAction(CreateFileAction):
    def execute(self, request):
        result = super().execute(request)
        if result.success:
            os._exit(86)
        return result


def _run_real_production_filesystem_crash(workspace_root: str) -> None:
    workspace_manager = WorkspaceManager(project_workspaces_root=Path(workspace_root).parent)
    execution_workspace = WorkspaceManager(project_workspaces_root=Path(workspace_root).parent)
    execution_workspace.set_workspace(workspace_root)
    (Path(workspace_root) / "recovery").mkdir()
    registry = ProviderRegistry()
    registry.add(ProviderDefinition(
        id="provider-production",
        display_name="Production",
        provider_type=ProviderType.WEB,
        capabilities=("code-generation",),
    ))
    def request_for(task):
        return ActionRequest("create_file", {
            "path": f"recovery/{task.id}.txt",
            "content": f"durable-effect:{task.id}",
        })
    plan = ProjectExecutionApplicationBoundaryTests().make_plan()
    boundary = _FilesystemProductionCrashBoundary(
        workspace_manager=workspace_manager,
        process_manager=ProcessManager(),
        provider_registry=registry,
        revised_action_request_resolver=request_for,
        action_overrides=(_HardCrashAfterCreateFileAction(FileSystemManager(execution_workspace)),),
    )
    asyncio.run(boundary.run(plan=plan, request_id="production-filesystem-real-process-crash"))
    raise AssertionError("hard-crash acceptance child unexpectedly returned")

class _HardCrashAfterTouchCommandAction(CommandAction):
    def execute(self, request):
        result = super().execute(request)
        if result.success:
            os._exit(86)
        return result


class _DuplicateExecutionForbiddenTouchCommandAction(CommandAction):
    def execute(self, request):
        command = request.parameters.get("command")
        if command == "touch recovery/task-0.txt":
            raise AssertionError("recreated production runtime must not re-execute a reconciled command")
        return super().execute(request)


def _run_real_production_command_crash(workspace_root: str) -> None:
    workspace_manager = WorkspaceManager(project_workspaces_root=Path(workspace_root).parent)
    execution_workspace = WorkspaceManager(project_workspaces_root=Path(workspace_root).parent)
    execution_workspace.set_workspace(workspace_root)
    (Path(workspace_root) / "recovery").mkdir()
    registry = ProviderRegistry()
    registry.add(ProviderDefinition(
        id="provider-production",
        display_name="Production",
        provider_type=ProviderType.WEB,
        capabilities=("code-generation",),
    ))

    def request_for(task):
        return ActionRequest(
            "command",
            {"command": f"touch recovery/{task.id}.txt", "cwd": "."},
        )

    plan = ProjectExecutionApplicationBoundaryTests().make_plan()
    boundary = _FilesystemProductionCrashBoundary(
        workspace_manager=workspace_manager,
        process_manager=ProcessManager(),
        provider_registry=registry,
        revised_action_request_resolver=request_for,
        action_overrides=(
            _HardCrashAfterTouchCommandAction(
                CommandExecutor(),
                execution_workspace,
            ),
        ),
    )
    asyncio.run(boundary.run(plan=plan, request_id="production-command-real-process-crash"))
    raise AssertionError("hard-crash acceptance child unexpectedly returned")


class _CrashBeforeCreateFileAction(CreateFileAction):
    def execute(self, request):
        raise KeyboardInterrupt("simulated crash before filesystem mutation")


class _CrashAfterUnexpectedCreateFileAction(CreateFileAction):
    def execute(self, request):
        path = request.parameters.get("path") or request.parameters.get("filename")
        if not isinstance(path, str):
            raise AssertionError("test action requires a filesystem path")
        self._filesystem.write_text(path, "unexpected-effect")
        raise KeyboardInterrupt("simulated crash after ambiguous filesystem mutation")


class _DuplicateExecutionForbiddenCreateFileAction(CreateFileAction):
    def execute(self, request):
        if request.parameters.get("path") == "recovery/task-0.txt":
            raise AssertionError("recreated production runtime must not re-execute a reconciled operation")
        return super().execute(request)


class _FilesystemProductionCrashBoundary(ProjectExecutionApplicationBoundary):
    @staticmethod
    def _operation_kinds(model):
        return {
            task_id: ProjectExecutableOperationKind.ACTION_EXECUTION
            for task_id in model.task_graph.task_ids
        }


class ProjectExecutionApplicationBoundaryTests(unittest.TestCase):
    def make_plan(self, task_count: int = 5) -> ProjectPlan:
        mission = Mission(
            id="mission-production",
            project_id="project-production",
            title="Flutter counter project",
            objective="Create and run a Flutter counter project.",
            acceptance_criteria=("complete",),
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id="project-production",
            name="counter",
            workspace_id="workspace-production",
        )
        tasks = []
        previous = None
        titles = (
            "Create Flutter project",
            "Verify Flutter project",
            "Open Android Studio",
            "Run Flutter application",
            "Verify application run",
        )
        for index in range(task_count):
            task = Task(
                id=f"task-{index}",
                mission_id=mission.id,
                project_id=project.id,
                title=titles[index],
                description=titles[index],
                acceptance_criteria=("complete",),
                depends_on=() if previous is None else (previous,),
            )
            tasks.append(task)
            previous = task.id
        return ProjectPlan.from_tasks(
            plan_id="plan-production",
            mission=mission,
            project=project,
            tasks=tuple(tasks),
        )

    def test_model_is_materialized_deterministically_from_admitted_plan(self):
        plan = self.make_plan()
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)

        self.assertIsInstance(model, ProjectExecutionModel)
        self.assertEqual(model.plan_id, plan.plan_id)
        self.assertEqual(model.project_id, plan.project.id)
        self.assertEqual(
            tuple(batch.task_ids[0] for batch in model.batches),
            plan.task_graph.topological_order(),
        )
        self.assertEqual(len(model.phases), 5)
        self.assertEqual(len(model.batches), 5)

    def test_supported_workflow_has_explicit_operation_binding(self):
        plan = self.make_plan()
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)
        kinds = ProjectExecutionApplicationBoundary._operation_kinds(model)

        self.assertEqual(
            tuple(kinds[task_id] for task_id in model.task_graph.topological_order()),
            (
                ProjectExecutableOperationKind.PROJECT_BOOTSTRAP,
                ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                ProjectExecutableOperationKind.IDE_OPEN,
                ProjectExecutableOperationKind.APPLICATION_RUN,
                ProjectExecutableOperationKind.TEST_VERIFICATION,
            ),
        )

    def test_unsupported_task_graph_fails_closed(self):
        plan = self.make_plan(task_count=1)
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)

        with self.assertRaisesRegex(ValueError, "five-task workflow"):
            ProjectExecutionApplicationBoundary._operation_kinds(model)


    def test_production_process_recreation_fails_closed_on_unknown_operation(self):
        plan = self.make_plan()
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace_manager.create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            registry = self._registry(
                ProviderDefinition(
                    id="provider-production",
                    display_name="Production",
                    provider_type=ProviderType.WEB,
                    capabilities=("code-generation",),
                )
            )
            first_process_manager = _CrashOnceProcessManager()
            first_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=first_process_manager,
                provider_registry=registry,
            )
            with self.assertRaises(KeyboardInterrupt):
                asyncio.run(
                    first_boundary.run(plan=plan, request_id="production-crash-1")
                )
            self.assertEqual(first_process_manager.calls, 1)

            second_process_manager = _CountingProcessManager()
            second_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=second_process_manager,
                provider_registry=registry,
            )
            second = asyncio.run(
                second_boundary.run(plan=plan, request_id="production-crash-2")
            )
            self.assertEqual(second.execution.scheduling.status.value, "blocked")
            self.assertEqual(second.execution.state.status.value, "blocked")
            self.assertEqual(second_process_manager.calls, 0)
            self.assertEqual(second.execution.state.active_task_id, None)

    def test_real_production_filesystem_crash_recovery_completes_without_duplicate_execution(self):
        plan = self.make_plan()
        request_for = lambda task: ActionRequest(
            "create_file",
            {
                "path": f"recovery/{task.id}.txt",
                "content": f"durable-effect:{task.id}",
            },
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            registry = self._registry(
                ProviderDefinition(
                    id="provider-production",
                    display_name="Production",
                    provider_type=ProviderType.WEB,
                    capabilities=("code-generation",),
                )
            )
            execution_workspace = WorkspaceManager(
                project_workspaces_root=workspace.root_path.parent,
            )
            execution_workspace.set_workspace(str(workspace.root_path))
            crashing_action = _CrashAfterCreateFileAction(FileSystemManager(execution_workspace))

            first = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(crashing_action,),
            )
            with self.assertRaises(KeyboardInterrupt):
                asyncio.run(first.run(plan=plan, request_id="production-filesystem-crash-1"))

            first_state = ProjectExecutionStateStore(workspace).load()
            self.assertIsNotNone(first_state)
            self.assertEqual(first_state.status.value, "running")
            self.assertEqual(first_state.task_state(plan.task_graph.topological_order()[0]).attempt_count, 1)
            self.assertTrue((workspace.root_path / "recovery" / "task-0.txt").is_file())

            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")
            operation_ids = intent_store._read_records()
            self.assertEqual(len(operation_ids), 1)
            original_intent = intent_store.load(next(iter(operation_ids)))
            self.assertIsNotNone(original_intent)
            self.assertEqual(
                outcome_store.load(original_intent.operation_id, original_intent.attempt).status,
                OperationOutcomeStatus.UNKNOWN,
            )

            second_execution_workspace = WorkspaceManager(
                project_workspaces_root=workspace.root_path.parent,
            )
            second_execution_workspace.set_workspace(str(workspace.root_path))
            second = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(
                    _DuplicateExecutionForbiddenCreateFileAction(
                        FileSystemManager(second_execution_workspace)
                    ),
                ),
            )
            recovered = asyncio.run(
                second.run(plan=plan, request_id="production-filesystem-crash-2")
            )

            self.assertEqual(recovered.execution.scheduling.status.value, "completed")
            self.assertEqual(recovered.execution.state.status.value, "completed")
            self.assertEqual(recovered.execution.state.task_state("task-0").attempt_count, 1)
            recovered_intent = intent_store.load(original_intent.operation_id)
            self.assertIsNotNone(recovered_intent)
            self.assertEqual(recovered_intent.operation_id, original_intent.operation_id)
            self.assertEqual(recovered_intent.attempt, original_intent.attempt)
            for task_id in plan.task_graph.topological_order():
                self.assertTrue((workspace.root_path / "recovery" / f"{task_id}.txt").is_file())

    def test_real_production_filesystem_crash_recreates_process_and_prevents_duplicate_execution(self):
        plan = self.make_plan()
        request_for = lambda task: ActionRequest(
            "create_file",
            {"path": f"recovery/{task.id}.txt", "content": f"durable-effect:{task.id}"},
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(plan.project.id, plan.project.workspace_id)
            context = multiprocessing.get_context("spawn")
            child = context.Process(target=_run_real_production_filesystem_crash, args=(str(workspace.root_path),))
            child.start()
            child.join(timeout=15)
            if child.is_alive():
                child.terminate()
                child.join(timeout=5)
                self.fail("production crash child did not terminate")
            self.assertEqual(child.exitcode, 86)
            effect_path = workspace.root_path / "recovery" / "task-0.txt"
            self.assertTrue(effect_path.is_file())
            self.assertEqual(effect_path.read_text(), "durable-effect:task-0")
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")
            operation_ids = intent_store._read_records()
            self.assertEqual(len(operation_ids), 1)
            original_intent = intent_store.load(next(iter(operation_ids)))
            self.assertIsNotNone(original_intent)
            original_outcome = outcome_store.load(original_intent.operation_id, original_intent.attempt)
            self.assertEqual(original_outcome.status, OperationOutcomeStatus.IN_PROGRESS)
            execution_workspace = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            execution_workspace.set_workspace(str(workspace.root_path))
            registry = self._registry(ProviderDefinition(
                id="provider-production", display_name="Production", provider_type=ProviderType.WEB, capabilities=("code-generation",)
            ))
            second = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(_DuplicateExecutionForbiddenCreateFileAction(FileSystemManager(execution_workspace)),),
            )
            recovered = asyncio.run(second.run(plan=plan, request_id="production-filesystem-real-process-recovery"))
            self.assertEqual(recovered.execution.scheduling.status.value, "completed")
            self.assertEqual(recovered.execution.state.status.value, "completed")
            self.assertEqual(recovered.execution.state.task_state("task-0").attempt_count, 1)
            self.assertEqual(effect_path.read_text(), "durable-effect:task-0")
    def test_real_production_command_touch_crash_recovery_completes_without_duplicate_execution(self):
        plan = self.make_plan()
        request_for = lambda task: ActionRequest(
            "command",
            {"command": f"touch recovery/{task.id}.txt", "cwd": "."},
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            context = multiprocessing.get_context("spawn")
            child = context.Process(
                target=_run_real_production_command_crash,
                args=(str(workspace.root_path),),
            )
            child.start()
            child.join(timeout=15)
            if child.is_alive():
                child.terminate()
                child.join(timeout=5)
                self.fail("production command crash child did not terminate")
            self.assertEqual(child.exitcode, 86)

            effect_path = workspace.root_path / "recovery" / "task-0.txt"
            self.assertTrue(effect_path.is_file())
            intent_store = OperationIntentStore(
                workspace.state_path / "operation-intents.json"
            )
            outcome_store = OperationOutcomeStore(
                workspace.state_path / "operation-outcomes.json"
            )
            operation_ids = intent_store._read_records()
            self.assertEqual(len(operation_ids), 1)
            original_intent = intent_store.load(next(iter(operation_ids)))
            self.assertIsNotNone(original_intent)
            self.assertIsInstance(
                original_intent.filesystem_precondition,
                FilePrecondition,
            )
            self.assertFalse(original_intent.filesystem_precondition.existed)
            original_outcome = outcome_store.load(
                original_intent.operation_id,
                original_intent.attempt,
            )
            self.assertEqual(
                original_outcome.status,
                OperationOutcomeStatus.IN_PROGRESS,
            )

            execution_workspace = WorkspaceManager(
                project_workspaces_root=workspace.root_path.parent,
            )
            execution_workspace.set_workspace(str(workspace.root_path))
            registry = self._registry(
                ProviderDefinition(
                    id="provider-production",
                    display_name="Production",
                    provider_type=ProviderType.WEB,
                    capabilities=("code-generation",),
                )
            )
            second = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(
                    _DuplicateExecutionForbiddenTouchCommandAction(
                        CommandExecutor(),
                        execution_workspace,
                    ),
                ),
            )
            recovered = asyncio.run(
                second.run(
                    plan=plan,
                    request_id="production-command-real-process-recovery",
                )
            )
            self.assertEqual(recovered.execution.scheduling.status.value, "completed")
            self.assertEqual(recovered.execution.state.status.value, "completed")
            self.assertEqual(
                recovered.execution.state.task_state("task-0").attempt_count,
                1,
            )
            self.assertTrue(effect_path.is_file())

    def test_real_production_filesystem_absent_recovery_uses_existing_retry_policy(self):
        plan = self.make_plan()
        request_for = lambda task: ActionRequest(
            "create_file",
            {
                "path": f"recovery/{task.id}.txt",
                "content": f"durable-effect:{task.id}",
            },
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            registry = self._registry(
                ProviderDefinition(
                    id="provider-production",
                    display_name="Production",
                    provider_type=ProviderType.WEB,
                    capabilities=("code-generation",),
                )
            )
            execution_workspace = WorkspaceManager(
                project_workspaces_root=workspace.root_path.parent,
            )
            execution_workspace.set_workspace(str(workspace.root_path))

            first = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(
                    _CrashBeforeCreateFileAction(
                        FileSystemManager(execution_workspace)
                    ),
                ),
            )
            with self.assertRaises(KeyboardInterrupt):
                asyncio.run(first.run(plan=plan, request_id="production-filesystem-absent-1"))

            self.assertFalse((workspace.root_path / "recovery" / "task-0.txt").exists())
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")
            operation_ids = intent_store._read_records()
            self.assertEqual(len(operation_ids), 1)
            original_intent = intent_store.load(next(iter(operation_ids)))
            self.assertIsNotNone(original_intent)
            self.assertEqual(
                outcome_store.load(original_intent.operation_id, original_intent.attempt).status,
                OperationOutcomeStatus.UNKNOWN,
            )

            second = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
            )
            recovered = asyncio.run(
                second.run(plan=plan, request_id="production-filesystem-absent-2")
            )

            self.assertEqual(recovered.execution.scheduling.status.value, "completed")
            self.assertEqual(recovered.execution.state.status.value, "completed")
            self.assertEqual(recovered.execution.state.task_state("task-0").attempt_count, 2)
            for task_id in plan.task_graph.topological_order():
                self.assertTrue((workspace.root_path / "recovery" / f"{task_id}.txt").is_file())


    def test_real_production_filesystem_ambiguous_recovery_fails_closed_without_duplicate_execution(self):
        plan = self.make_plan()
        request_for = lambda task: ActionRequest(
            "create_file",
            {
                "path": f"recovery/{task.id}.txt",
                "content": f"durable-effect:{task.id}",
            },
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            registry = self._registry(
                ProviderDefinition(
                    id="provider-production",
                    display_name="Production",
                    provider_type=ProviderType.WEB,
                    capabilities=("code-generation",),
                )
            )
            execution_workspace = WorkspaceManager(
                project_workspaces_root=workspace.root_path.parent,
            )
            execution_workspace.set_workspace(str(workspace.root_path))

            first = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(
                    _CrashAfterUnexpectedCreateFileAction(
                        FileSystemManager(execution_workspace)
                    ),
                ),
            )
            with self.assertRaises(KeyboardInterrupt):
                asyncio.run(first.run(plan=plan, request_id="production-filesystem-ambiguous-1"))

            effect_path = workspace.root_path / "recovery" / "task-0.txt"
            self.assertTrue(effect_path.is_file())
            self.assertEqual(effect_path.read_text(), "unexpected-effect")

            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")
            operation_ids = intent_store._read_records()
            self.assertEqual(len(operation_ids), 1)
            original_intent = intent_store.load(next(iter(operation_ids)))
            self.assertIsNotNone(original_intent)
            self.assertEqual(
                outcome_store.load(original_intent.operation_id, original_intent.attempt).status,
                OperationOutcomeStatus.UNKNOWN,
            )

            second = _FilesystemProductionCrashBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=registry,
                revised_action_request_resolver=request_for,
                action_overrides=(
                    _DuplicateExecutionForbiddenCreateFileAction(
                        FileSystemManager(execution_workspace)
                    ),
                ),
            )
            recovered = asyncio.run(
                second.run(plan=plan, request_id="production-filesystem-ambiguous-2")
            )

            self.assertEqual(recovered.execution.scheduling.status.value, "blocked")
            self.assertEqual(recovered.execution.state.status.value, "blocked")
            self.assertEqual(recovered.execution.state.task_state("task-0").attempt_count, 1)
            self.assertEqual(effect_path.read_text(), "unexpected-effect")


    def test_provider_response_is_bound_to_planned_output_contract_before_action_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                "project-acceptance",
                "workspace-acceptance",
            )
            execution_workspace = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            execution_workspace.set_workspace(str(workspace.root_path))
            registry = ActionRegistry()
            registry.register(CreateFileAction(FileSystemManager(execution_workspace)))
            executor = _ProductionTaskExecutor(
                ActionExecutor(
                    registry,
                    workspace_manager=execution_workspace,
                    command_executor=CommandExecutor(),
                ),
                execution_workspace,
                project_name="Batch25Acceptance",
                output_contract_binding=TaskOutputContractBinding(
                    contracts=(
                        TaskOutputContract(
                            task_id="task-create-readme",
                            relative_path="Batch25Acceptance/README.md",
                            mode=TaskOutputMode.CREATE_FILE,
                        ),
                    )
                ),
            )
            executor._provider_bridge = SimpleNamespace()

            class _Runtime:
                async def execute(self, **_):
                    return SimpleNamespace(
                        status=SimpleNamespace(value="completed"),
                        response={"result": "Batch 25.7 acceptance artifact."},
                        selected_provider_id="provider-production",
                        terminal_reason="",
                    )

            executor._provider_runtime = _Runtime()
            task = Task(
                id="task-create-readme",
                mission_id="mission-acceptance",
                project_id="project-acceptance",
                title="Create README.md",
                description="Create the requested README file.",
                acceptance_criteria=(
                    "Batch25Acceptance/README.md exists.",
                    "README.md contains exactly 'Batch 25.7 acceptance artifact.'",
                ),
            )
            routing = SimpleNamespace(outcome=SimpleNamespace(session=object()))

            result = asyncio.run(executor._execute_provider_task(task=task, routing=routing))

            self.assertEqual(result.status, TaskStatus.COMPLETED)
            path = workspace.root_path / "Batch25Acceptance" / "README.md"
            self.assertTrue(path.is_file())
            self.assertEqual(path.read_text(), "Batch 25.7 acceptance artifact.")
            provider_result = executor.provider_result_for(task.id)
            self.assertIsNotNone(provider_result)
            self.assertEqual(provider_result["requests"][0].parameters["path"], "Batch25Acceptance/README.md")

    def test_registered_json_artifact_is_rejected_before_workspace_mutation_when_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                "project-json-artifact",
                "workspace-json-artifact",
            )
            execution_workspace = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            execution_workspace.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(execution_workspace)
            registry = ActionRegistry()
            registry.register(CreateFileAction(filesystem))
            executor = _ProductionTaskExecutor(
                ActionExecutor(
                    registry,
                    workspace_manager=execution_workspace,
                    command_executor=CommandExecutor(),
                ),
                execution_workspace,
                project_name="project-json-artifact",
                output_contract_binding=TaskOutputContractBinding(
                    contracts=(
                        TaskOutputContract(
                            task_id="task-create-json",
                            relative_path="project-json-artifact/data/result.json",
                            mode=TaskOutputMode.CREATE_FILE,
                        ),
                    )
                ),
                filesystem_manager=filesystem,
            )
            executor._provider_bridge = SimpleNamespace()

            class _Runtime:
                async def execute(self, **_):
                    return SimpleNamespace(
                        status=SimpleNamespace(value="completed"),
                        response={"result": "{invalid json"},
                        selected_provider_id="provider-production",
                        terminal_reason="",
                    )

            executor._provider_runtime = _Runtime()
            task = Task(
                id="task-create-json",
                mission_id="mission-json-artifact",
                project_id="project-json-artifact",
                title="Create JSON artifact",
                description="Create a valid JSON document.",
                acceptance_criteria=("project-json-artifact/data/result.json exists.",),
            )
            routing = SimpleNamespace(outcome=SimpleNamespace(session=object()))

            result = asyncio.run(executor._execute_provider_task(task=task, routing=routing))

            self.assertEqual(result.status, TaskStatus.FAILED)
            self.assertFalse((workspace.root_path / "project-json-artifact" / "data" / "result.json").exists())
            self.assertIsNone(executor.provider_result_for(task.id))

    def test_provider_actions_are_rejected_when_path_does_not_match_acceptance_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                "project-acceptance",
                "workspace-acceptance",
            )
            execution_workspace = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            execution_workspace.set_workspace(str(workspace.root_path))
            executor = _ProductionTaskExecutor(
                ActionExecutor(
                    ActionRegistry(),
                    workspace_manager=execution_workspace,
                    command_executor=CommandExecutor(),
                ),
                execution_workspace,
                project_name="Batch25Acceptance",
            )
            task = Task(
                id="task-create-files",
                mission_id="mission-acceptance",
                project_id="project-acceptance",
                title="Create acceptance files",
                description="Create the requested acceptance files.",
                acceptance_criteria=(
                    "README.md exists under Batch25Acceptance.",
                    "README.md contains exactly 'Batch 25.7 acceptance artifact.'",
                    "acceptance.txt exists under Batch25Acceptance.",
                    "acceptance.txt contains exactly 'PROJECT_E2E_OKI.'",
                ),
            )
            malformed = (
                ActionRequest(
                    "create_file",
                    {
                        "path": '"Batch25Acceptance/README.md',
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                ),
                ActionRequest(
                    "create_file",
                    {
                        "path": "Batch25Acceptance/acceptance.txt",
                        "content": "PROJECT_E2E_OKI.",
                    },
                ),
            )
            self.assertFalse(executor._provider_actions_match_task(task, malformed))

            valid = (
                ActionRequest(
                    "create_file",
                    {
                        "path": "Batch25Acceptance/README.md",
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                ),
                ActionRequest(
                    "create_file",
                    {
                        "path": "Batch25Acceptance/acceptance.txt",
                        "content": "PROJECT_E2E_OKI.",
                    },
                ),
            )
            self.assertTrue(executor._provider_actions_match_task(task, valid))

    def test_provider_verification_checks_each_acceptance_criterion_against_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                "project-acceptance",
                "workspace-acceptance",
            )
            execution_workspace = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            execution_workspace.set_workspace(str(workspace.root_path))
            project_root = workspace.root_path / "Batch25Acceptance"
            project_root.mkdir()
            (project_root / "README.md").write_text("Batch 25.7 acceptance artifact.")
            malformed_root = workspace.root_path / '"Batch25Acceptance'
            malformed_root.mkdir()
            (malformed_root / "README.md").write_text("Batch 25.7 acceptance artifact.")
            executor = _ProductionTaskExecutor(
                ActionExecutor(
                    ActionRegistry(),
                    workspace_manager=execution_workspace,
                    command_executor=CommandExecutor(),
                ),
                execution_workspace,
                project_name="Batch25Acceptance",
            )
            task = Task(
                id="task-create-files",
                mission_id="mission-acceptance",
                project_id="project-acceptance",
                title="Create acceptance files",
                description="Create the requested acceptance files.",
                acceptance_criteria=(
                    "README.md exists under Batch25Acceptance.",
                    "README.md contains exactly 'Batch 25.7 acceptance artifact.'",
                    "acceptance.txt exists under Batch25Acceptance.",
                    "acceptance.txt contains exactly 'PROJECT_E2E_OKI.'",
                ),
            )
            requests = (
                ActionRequest(
                    "create_file",
                    {
                        "path": "Batch25Acceptance/README.md",
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                ),
                ActionRequest(
                    "create_file",
                    {
                        "path": '"Batch25Acceptance/README.md',
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                ),
            )
            verifier = _ProductionTaskVerifier(execution_workspace, executor)
            self.assertTrue(
                verifier._criterion_satisfied_by_workspace(
                    task=task,
                    criterion=task.acceptance_criteria[0],
                    requests=requests,
                )
            )
            self.assertTrue(
                verifier._criterion_satisfied_by_workspace(
                    task=task,
                    criterion=task.acceptance_criteria[1],
                    requests=requests,
                )
            )
            self.assertFalse(
                verifier._criterion_satisfied_by_workspace(
                    task=task,
                    criterion=task.acceptance_criteria[2],
                    requests=requests,
                )
            )
            self.assertFalse(
                verifier._criterion_satisfied_by_workspace(
                    task=task,
                    criterion=task.acceptance_criteria[3],
                    requests=requests,
                )
            )

    def test_provider_verifier_resolves_project_prefixed_paths_without_double_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace = workspace_manager.create_project_workspace(
                "project-acceptance",
                "workspace-acceptance",
            )
            execution_workspace = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            execution_workspace.set_workspace(str(workspace.root_path))
            project_root = workspace.root_path / "Batch25Acceptance"
            project_root.mkdir()
            (project_root / "README.md").write_text("Batch 25.7 acceptance artifact.")
            executor = _ProductionTaskExecutor(
                ActionExecutor(
                    ActionRegistry(),
                    workspace_manager=execution_workspace,
                    command_executor=CommandExecutor(),
                ),
                execution_workspace,
                project_name="Batch25Acceptance",
            )
            task = Task(
                id="task-create-readme",
                mission_id="mission-acceptance",
                project_id="project-acceptance",
                title="Create README.md",
                description="Create the requested README file.",
                acceptance_criteria=(
                    "Batch25Acceptance/README.md exists.",
                    "README.md contains exactly 'Batch 25.7 acceptance artifact.'",
                ),
            )
            requests = (
                ActionRequest(
                    "create_file",
                    {
                        "path": "Batch25Acceptance/README.md",
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                ),
            )
            verifier = _ProductionTaskVerifier(execution_workspace, executor)
            for criterion in task.acceptance_criteria:
                self.assertTrue(
                    verifier._criterion_satisfied_by_workspace(
                        task=task,
                        criterion=criterion,
                        requests=requests,
                    )
                )
    def test_provider_acceptance_parser_preserves_unquoted_terminal_punctuation(self):
        self.assertEqual(
            _ProductionTaskVerifier._file_expectation(
                "README.md contains exactly Batch 25.7 acceptance artifact."
            ),
            ("README.md", "Batch 25.7 acceptance artifact.", None),
        )
        self.assertEqual(
            _ProductionTaskVerifier._file_expectation(
                "acceptance.txt contains exactly PROJECT_E2E_OKI."
            ),
            ("acceptance.txt", "PROJECT_E2E_OKI.", None),
        )

    def test_provider_acceptance_parser_preserves_exact_file_content(self):
        self.assertEqual(
            _ProductionTaskVerifier._file_expectation(
                "README.md contains exactly 'Batch 25.7 acceptance artifact.'"
            ),
            ("README.md", "Batch 25.7 acceptance artifact.", None),
        )
        self.assertEqual(
            _ProductionTaskVerifier._file_expectation(
                "README.md exists under Batch25Acceptance."
            ),
            ("README.md", None, "Batch25Acceptance"),
        )

    def test_provider_task_prompt_preserves_exact_project_acceptance_requirements(self):
        task = Task(
            id="task-create-readme",
            mission_id="mission-production",
            project_id="project-production",
            title="Create README.md",
            description="Create the requested README file.",
            acceptance_criteria=("README.md exists.",),
        )

        prompt = _ProductionTaskExecutor._provider_prompt(
            task=task,
            project_name="Batch25Acceptance",
            mission_acceptance_criteria=(
                "README.md must contain exactly the sentence 'Batch 25.7 acceptance artifact.'",
                "acceptance.txt must contain exactly 'PROJECT_E2E_OK'",
            ),
        )
        payload = json.loads(prompt)

        self.assertEqual(payload["project_name"], "Batch25Acceptance")
        self.assertEqual(
            payload["mission_acceptance_criteria"],
            [
                "README.md must contain exactly the sentence 'Batch 25.7 acceptance artifact.'",
                "acceptance.txt must contain exactly 'PROJECT_E2E_OK'",
            ],
        )
        self.assertIn("mission_acceptance_criteria", payload["instruction"])
        self.assertIn("Do not ask for clarification", payload["instruction"])

    def test_provider_profile_does_not_invent_capabilities(self):
        workspace_manager = WorkspaceManager()
        boundary = ProjectExecutionApplicationBoundary(
            workspace_manager=workspace_manager,
            process_manager=ProcessManager(),
            provider_registry=self._registry(
                ProviderDefinition(
                    id="provider-empty",
                    display_name="Empty",
                    provider_type=ProviderType.WEB,
                    capabilities=(),
                )
            ),
        )

        self.assertEqual(boundary._profiles()["provider-empty"].capabilities, ("text-generation",))

    @staticmethod
    def _registry(*providers):
        from agent.providers.registry import ProviderRegistry

        registry = ProviderRegistry()
        for provider in providers:
            registry.add(provider)
        return registry


if __name__ == "__main__":
    unittest.main()