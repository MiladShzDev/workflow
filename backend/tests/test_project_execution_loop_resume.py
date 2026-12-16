from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionResult
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationKind,
    ProjectExecutableOperationBinding,
)
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskVerificationResult,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.project.project_execution_restart_resume import ProjectExecutionRestartResumeComposer
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.task_graph import TaskGraph
from agent.domain.task_scheduler import TaskScheduleStatus
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_lifecycle_executor import (
    ProjectLifecycleExecutor,
    ProjectOperationResult,
)
from agent.project.project_lifecycle_resume_task_executor import (
    ProjectLifecycleResumeTaskExecutor,
)
from agent.workspace import WorkspaceManager


class _ResumeExecutor:
    def __init__(self, state_store: ProjectExecutionStateStore, *, cancelled: bool = False) -> None:
        self.state_store = state_store
        self.cancelled = cancelled
        self.calls: list[str] = []

    async def execute(self, *, task, operation, routing):
        self.calls.append(task.id)
        state = self.state_store.load()
        if state is None:
            raise AssertionError("state missing before resumed execution")
        if state.status is not ProjectExecutionStatus.RUNNING:
            raise AssertionError("resumed executor must observe RUNNING before execution")
        selected = state.task_state(task.id)
        tasks = tuple(
            ProjectTaskExecutionState(
                task_id=item.task_id,
                status=TaskStatus.RUNNING if item.task_id == task.id and not self.cancelled else item.status,
                attempt_count=item.attempt_count + (1 if item.task_id == task.id else 0),
                last_error=None if item.task_id == task.id else item.last_error,
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED
                if item.task_id == task.id and not self.cancelled
                else item.verification_status,
                verification_reason=None if item.task_id == task.id else item.verification_reason,
            )
            for item in state.tasks
        )
        if self.cancelled:
            tasks = tuple(
                ProjectTaskExecutionState(
                    task_id=item.task_id,
                    status=TaskStatus.READY if item.task_id == task.id else item.status,
                    attempt_count=item.attempt_count,
                    last_error=None if item.task_id == task.id else item.last_error,
                    verification_status=item.verification_status,
                    verification_reason=item.verification_reason,
                )
                for item in state.tasks
            )
            next_state = ProjectExecutionState(
                project_id=state.project_id,
                workspace_id=state.workspace_id,
                plan_id=state.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id=state.current_phase_id,
                current_batch_id=state.current_batch_id,
                active_task_id=None,
                tasks=tasks,
                verification_status=state.verification_status,
                verification_reason=state.verification_reason,
                recovery_attempts=state.recovery_attempts,
                replan_attempts=state.replan_attempts,
            )
            self.state_store.save(next_state)
            return ProjectTaskExecutionResult(TaskStatus.CANCELLED, "cancelled")

        running = ProjectExecutionState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            plan_id=state.plan_id,
            status=ProjectExecutionStatus.RUNNING,
            current_phase_id=state.current_phase_id,
            current_batch_id=state.current_batch_id,
            active_task_id=task.id,
            tasks=tasks,
            verification_status=state.verification_status,
            verification_reason=state.verification_reason,
            recovery_attempts=state.recovery_attempts,
            replan_attempts=state.replan_attempts,
        )
        self.state_store.save(running)
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)


class _Verifier:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def verify(self, *, task, operation, execution):
        self.calls.append(task.id)
        return ProjectTaskVerificationResult(ProjectExecutionVerificationStatus.VERIFIED)


class _ResumeComposer(ProjectExecutionRestartResumeComposer):
    def __init__(self, result: ProjectOperationResult) -> None:
        self.result = result
        self.calls = []

    def resume(self, **kwargs):
        self.calls.append(kwargs)
        return self.result


class _ResumeLifecycleExecutor(ProjectLifecycleExecutor):
    def __init__(self) -> None:
        pass


class ProjectExecutionLoopResumeTests(unittest.IsolatedAsyncioTestCase):
    def _model(self) -> ProjectExecutionModel:
        project = Project("project-23-5", "Resume Project", "workspace-23-5")
        mission = Mission(
            "mission-23-5",
            project.id,
            "Resume",
            "Resume a project",
            ("complete",),
        )
        task_a = Task(
            "task-a",
            mission.id,
            project.id,
            "First",
            "First task",
            ("complete",),
        )
        task_b = Task(
            "task-b",
            mission.id,
            project.id,
            "Second",
            "Second task",
            ("complete",),
            depends_on=("task-a",),
        )
        graph = TaskGraph.from_tasks(
            graph_id="graph-23-5",
            mission_id=mission.id,
            project_id=project.id,
            tasks=(task_a, task_b),
            max_parallelism=1,
        )
        return ProjectExecutionModel(
            plan_id="plan-23-5",
            project_id=project.id,
            task_graph=graph,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),),
        )

    def _binding(self, model):
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-23-5",
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
                "task-b": ProjectExecutableOperationKind.TEST_VERIFICATION,
            },
        )

    def _requirements(self, model):
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-23-5",
            requirements={
                task.id: TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=("coding",),
                    modality="text",
                )
                for task in model.task_graph.tasks
            },
        )

    def _providers(self):
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                id="provider-coding",
                display_name="Coding",
                provider_type=ProviderType.WEB,
                enabled=True,
            )
        )
        return (
            registry,
            {"provider-coding": CapabilityProfile(
                provider_id="provider-coding",
                capabilities=("coding",),
                specialization_confidence={"coding": 1.0},
                modalities=("text",),
                reliability=1.0,
                latency_p50_ms=0.0,
            )},
            ProviderHealthTracker(),
            ProviderQuotaTracker(),
        )

    async def test_paused_execution_resumes_selected_task_and_reaches_completion(self):
        model = self._model()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                model.project_id, "workspace-23-5"
            )
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState(
                project_id=model.project_id,
                workspace_id="workspace-23-5",
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState(
                        "task-a",
                        TaskStatus.COMPLETED,
                        verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                    ),
                    ProjectTaskExecutionState("task-b", TaskStatus.READY),
                ),
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            )
            store.save(state)
            executor = _ResumeExecutor(store)
            verifier = _Verifier()
            registry, profiles, health, quota = self._providers()

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-23-5",
                operation_binding=self._binding(model),
                routing_requirements=self._requirements(model),
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="resume-23-5",
                resume_task_id="task-b",
            )

            self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
            self.assertEqual(executor.calls, ["task-b"])
            self.assertEqual(verifier.calls, ["task-b"])
            self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)

    async def test_paused_resume_requires_the_next_canonical_task(self):
        model = self._model()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                model.project_id, "workspace-23-5"
            )
            store = ProjectExecutionStateStore(workspace)
            store.save(ProjectExecutionState(
                project_id=model.project_id,
                workspace_id="workspace-23-5",
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState("task-a", TaskStatus.READY),
                    ProjectTaskExecutionState("task-b", TaskStatus.READY),
                ),
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            ))
            registry, profiles, health, quota = self._providers()
            with self.assertRaisesRegex(ValueError, "next canonical runnable task"):
                await ProjectExecutionLoop().run(
                    model=model,
                    workspace_id="workspace-23-5",
                    operation_binding=self._binding(model),
                    routing_requirements=self._requirements(model),
                    state_store=store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=_ResumeExecutor(store),
                    verifier=_Verifier(),
                    request_id_prefix="resume-23-5",
                    resume_task_id="task-b",
                )

    async def test_resumed_cancellation_remains_paused_and_resumable(self):
        model = self._model()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                model.project_id, "workspace-23-5"
            )
            store = ProjectExecutionStateStore(workspace)
            store.save(ProjectExecutionState(
                project_id=model.project_id,
                workspace_id="workspace-23-5",
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState(
                        "task-a",
                        TaskStatus.COMPLETED,
                        verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                    ),
                    ProjectTaskExecutionState("task-b", TaskStatus.READY),
                ),
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            ))
            registry, profiles, health, quota = self._providers()
            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-23-5",
                operation_binding=self._binding(model),
                routing_requirements=self._requirements(model),
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=_ResumeExecutor(store, cancelled=True),
                verifier=_Verifier(),
                request_id_prefix="resume-23-5",
                resume_task_id="task-b",
            )
            self.assertEqual(result.scheduling.status, TaskScheduleStatus.CANCELLED)
            self.assertEqual(result.state.status, ProjectExecutionStatus.PAUSED)
            self.assertEqual(result.state.task_state("task-b").status, TaskStatus.READY)

    def test_lifecycle_resume_adapter_delegates_explicit_binding(self):
        operation = ProjectLifecycleOperation.TEST
        lifecycle_state = ProjectLifecycleState(
            identity=ProjectLifecycleIdentity("project-23-5", "workspace-23-5"),
            stage=ProjectLifecycleStage.READY,
        )
        result = ProjectOperationResult(
            operation=operation,
            operation_id="op-23-5",
            state=lifecycle_state,
            action_result=ActionResult(True, "ok", {"return_code": 0}),
        )
        composer = _ResumeComposer(result)
        lifecycle_executor = _ResumeLifecycleExecutor()
        model = self._model()
        adapter = ProjectLifecycleResumeTaskExecutor(
            composer=composer,
            lifecycle_executor=lifecycle_executor,
            expected_identity=ProjectLifecycleIdentity(model.project_id, "workspace-23-5"),
            model=model,
            task_id="task-b",
            operation=operation,
            operation_id="op-23-5",
            resume_token="operation:op-23-5",
        )

        async def run():
            return await adapter.execute(
                task=model.task_graph.get_task("task-b"),
                operation=ProjectExecutableOperation(
                    "task-b",
                    model.project_id,
                    "workspace-23-5",
                    ProjectExecutableOperationKind.TEST_VERIFICATION,
                ),
                routing=None,
            )

        import asyncio
        value = asyncio.run(run())
        self.assertEqual(value.status, TaskStatus.COMPLETED)
        self.assertEqual(len(composer.calls), 1)
        self.assertEqual(composer.calls[0]["task_id"], "task-b")
        self.assertEqual(composer.calls[0]["operation_id"], "op-23-5")
        self.assertEqual(composer.calls[0]["expected_operation"], operation)
        self.assertEqual(composer.calls[0]["resume_token"], "operation:op-23-5")


if __name__ == "__main__":
    unittest.main()
