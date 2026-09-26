from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest, ActionResult
from agent.domain.models import Project, Mission, Task, TaskStatus
from agent.domain.project_execution_state import (\n    ProjectExecutionState,\n    ProjectExecutionStatus,\n    ProjectExecutionVerificationStatus,\n    ProjectTaskExecutionState,\n)
from agent.domain.planner import ProjectPlan, ReplanPolicy\nfrom agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationKind,
)
from agent.domain.project_replan_composition import ExistingOperationBindingComposer
from agent.domain.project_revised_execution_activation import (
    ProjectRevisedExecutionModelComposer,
)
from agent.runtime.project_execution_application import (
    _ProductionTaskExecutor,
    _ProductionTaskVerifier,
)
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore\nfrom agent.workspace import WorkspaceManager


class _FakeActionExecutor:
    def __init__(self, result: ActionResult) -> None:
        self.result = result
        self.requests: list[ActionRequest] = []

    def execute(self, request: ActionRequest) -> ActionResult:
        self.requests.append(request)
        return self.result


class ProjectRevisedTaskExecutionBindingTests(unittest.IsolatedAsyncioTestCase):
    def _model(self):
        project = Project("project-23-6-9", "Binding Project", "workspace-23-6-9")
        mission = Mission(
            "mission-23-6-9",
            project.id,
            "Build",
            "Build a revised project",
            ("project works",),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-23-6-9",
            mission=mission,
            project=project,
            tasks=(
                Task(
                    "task-a",
                    mission.id,
                    project.id,
                    "A",
                    "A",
                    ("a works",),
                ),
            ),
            max_parallelism=1,
            replan_policy=ReplanPolicy(max_attempts=1, max_task_additions=1),
        )
        return project, ProjectRevisedExecutionModelComposer.compose(
            plan=plan,
            project_id=project.id,
        )

    def test_explicit_action_resolver_materializes_action_execution_binding(self):
        project, model = self._model()
        from agent.domain.project_executable_operation import (
            ProjectExecutableOperationBinding,
        )

        initial_binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=project.workspace_id,
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
            },
        )
        request = ActionRequest(
            "process",
            {
                "executable": "flutter",
                "arguments": ["--version"],
                "cwd": ".",
                "timeout": 30,
            },
        )
        binding = ExistingOperationBindingComposer(
            initial_binding,
            action_request_resolver=lambda task: request,
        ).compose(
            model=model,
            workspace_id=project.workspace_id,
        )

        operation = binding.resolve(model.task_graph.get_task("task-a"))
        self.assertEqual(operation.kind, ProjectExecutableOperationKind.ACTION_EXECUTION)
        self.assertEqual(operation.action_request, request)

    def test_action_request_cannot_attach_to_non_action_operation(self):
        project, _ = self._model()
        from agent.domain.project_executable_operation import ProjectExecutableOperation

        request = ActionRequest(
            "process",
            {
                "executable": "flutter",
                "arguments": ["--version"],
                "cwd": ".",
                "timeout": 30,
            },
        )
        with self.assertRaisesRegex(ValueError, "only valid for ACTION_EXECUTION"):
            ProjectExecutableOperation(
                task_id="task-a",
                project_id=project.id,
                workspace_id=project.workspace_id,
                kind=ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                action_request=request,
            )

    async def test_missing_action_binding_fails_closed_before_action_boundary(self):
        project, _ = self._model()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace.set_workspace(directory)
            action_executor = _FakeActionExecutor(ActionResult(True, "ok"))
            executor = _ProductionTaskExecutor(
                action_executor,
                workspace,
            )
            task = Task(
                "task-a",
                "mission-23-6-9",
                project.id,
                "A",
                "A",
                ("a works",),
            )
            from agent.domain.project_executable_operation import ProjectExecutableOperation

            operation = ProjectExecutableOperation(
                task_id=task.id,
                project_id=project.id,
                workspace_id=project.workspace_id,
                kind=ProjectExecutableOperationKind.ACTION_EXECUTION,
            )
            result = await executor.execute(
                task=task,
                operation=operation,
                routing=None,
            )

        self.assertEqual(result.status.value, "failed")
        self.assertEqual(action_executor.requests, [])

    def test_added_task_materializes_explicit_action_binding(self):
        project, model = self._model()
        added_task = Task(
            "task-b",
            "mission-23-6-9",
            project.id,
            "B",
            "B",
            ("b works",),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-23-6-9-revised",
            mission=Mission(
                "mission-23-6-9",
                project.id,
                "Build",
                "Build a revised project",
                ("project works",),
            ),
            project=project,
            tasks=(model.task_graph.get_task("task-a"), added_task),
            max_parallelism=1,
            replan_policy=ReplanPolicy(max_attempts=1, max_task_additions=1),
        )
        revised_model = ProjectRevisedExecutionModelComposer.compose(
            plan=plan,
            project_id=project.id,
        )
        from agent.domain.project_executable_operation import (
            ProjectExecutableOperationBinding,
        )

        initial_binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=project.workspace_id,
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
            },
        )
        request = ActionRequest(
            "process",
            {
                "executable": "flutter",
                "arguments": ["--version"],
                "cwd": ".",
                "timeout": 30,
            },
        )
        binding = ExistingOperationBindingComposer(
            initial_binding,
            action_request_resolver=lambda task: request,
        ).compose(
            model=revised_model,
            workspace_id=project.workspace_id,
        )

        operation = binding.resolve(added_task)
        self.assertEqual(operation.kind, ProjectExecutableOperationKind.ACTION_EXECUTION)
        self.assertEqual(operation.action_request, request)

    async def test_explicit_action_execution_result_flows_into_existing_verification(self):
        project, _ = self._model()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace.set_workspace(directory)
            action_executor = _FakeActionExecutor(ActionResult(True, "ok"))
            request = ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["--version"],
                    "cwd": ".",
                    "timeout": 30,
                },
            )
            executor = _ProductionTaskExecutor(
                action_executor,
                workspace,
            )
            task = Task(
                "task-a",
                "mission-23-6-9",
                project.id,
                "A",
                "A",
                ("a works",),
            )
            from agent.domain.project_executable_operation import ProjectExecutableOperation

            operation = ProjectExecutableOperation(
                task_id=task.id,
                project_id=project.id,
                workspace_id=project.workspace_id,
                kind=ProjectExecutableOperationKind.ACTION_EXECUTION,
                action_request=request,
            )
            execution = await executor.execute(
                task=task,
                operation=operation,
                routing=None,
            )
            verifier = _ProductionTaskVerifier(workspace, executor)
            verification = await verifier.verify(
                task=task,
                operation=operation,
                execution=execution,
            )

        self.assertEqual(execution.status.value, "completed")
        self.assertEqual(
            verification.status,
            ProjectExecutionVerificationStatus.VERIFIED,
        )


    async def test_explicit_action_binding_reaches_existing_action_executor(self):
        project, _ = self._model()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace.set_workspace(directory)
            action_executor = _FakeActionExecutor(ActionResult(True, "ok"))
            request = ActionRequest(
                "process",
                {
                    "executable": "flutter",
                    "arguments": ["--version"],
                    "cwd": ".",
                    "timeout": 30,
                },
            )
            executor = _ProductionTaskExecutor(
                action_executor,
                workspace,
                action_request_resolver=lambda task: request,
            )
            task = Task(
                "task-a",
                "mission-23-6-9",
                project.id,
                "A",
                "A",
                ("a works",),
            )
            from agent.domain.project_executable_operation import ProjectExecutableOperation

            operation = ProjectExecutableOperation(
                task_id=task.id,
                project_id=project.id,
                workspace_id=project.workspace_id,
                kind=ProjectExecutableOperationKind.ACTION_EXECUTION,
                action_request=request,
            )
            result = await executor.execute(
                task=task,
                operation=operation,
                routing=None,
            )

        self.assertEqual(result.status.value, "completed")
        self.assertEqual(action_executor.requests, [request])



    async def test_restarted_revised_state_reconstructs_deterministic_action_binding(self):
        project, model = self._model()
        request = ActionRequest(
            "process",
            {
                "executable": "flutter",
                "arguments": ["--version"],
                "cwd": ".",
                "timeout": 30,
            },
        )
        from agent.domain.project_executable_operation import (
            ProjectExecutableOperationBinding,
        )

        initial_binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=project.workspace_id,
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
            },
        )
        binding_before_restart = ExistingOperationBindingComposer(
            initial_binding,
            action_request_resolver=lambda task: request,
        ).compose(
            model=model,
            workspace_id=project.workspace_id,
        )

        parent = ProjectPlanRevision.initial(
            project_id=project.id,
            mission_id="mission-23-6-9",
            workspace_id=project.workspace_id,
            execution_lineage_id="execution-lineage-23-6-9",
            plan_id="plan-parent-23-6-9",
        )
        revision = ProjectPlanRevision.replan(
            parent=parent,
            plan_id=model.plan_id,
            triggering_task_id="task-a",
            triggering_request_id="restart-request",
            replan_attempt=1,
        )
        state = ProjectExecutionState(
            project_id=project.id,
            workspace_id=project.workspace_id,
            plan_id=model.plan_id,
            status=ProjectExecutionStatus.READY,
            current_phase_id=model.phases[0].id,
            current_batch_id=model.batches[0].id,
            active_task_id=None,
            tasks=tuple(
                ProjectTaskExecutionState(task.id, TaskStatus.PENDING)
                for task in model.task_graph.tasks
            ),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            recovery_attempts=1,
            replan_attempts=1,
            plan_revision_id=revision.revision_id,
            execution_lineage_id=revision.execution_lineage_id,
            active_revision=revision,
        )

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            restarted_state = store.load()
            self.assertEqual(restarted_state, state)

            restarted_binding = ExistingOperationBindingComposer(
                binding_before_restart,
                action_request_resolver=lambda task: request,
            ).compose(
                model=model,
                workspace_id=project.workspace_id,
            )
            operation = restarted_binding.resolve(model.task_graph.get_task("task-a"))
            action_executor = _FakeActionExecutor(ActionResult(True, "ok"))
            executor = _ProductionTaskExecutor(
                action_executor,
                workspace,
                action_request_resolver=lambda task: request,
            )
            result = await executor.execute(
                task=model.task_graph.get_task("task-a"),
                operation=operation,
                routing=None,
            )

        self.assertEqual(result.status.value, "completed")
        self.assertEqual(operation.action_request, request)
        self.assertEqual(action_executor.requests, [request])

if __name__ == "__main__":
    unittest.main()
