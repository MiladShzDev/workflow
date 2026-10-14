from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.domain.intelligence import IntelligenceDecisionKind
from agent.domain.models import Mission, MissionStatus, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.providers.registry import ProviderRegistry
from agent.process_manager import ProcessManager
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationResult
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.task_runner import TaskRunner
from agent.workspace import WorkspaceManager
from agent.core.request_state import RequestStateManager


class _FakeIntentIntegration:
    def __init__(self, plan: ProjectPlan) -> None:
        self._plan = plan

    def evaluate(self, *, request_id: str, task: str):
        return ApplicationIntentIntegrationResult(
            handled=True,
            decision=SimpleNamespace(kind=IntelligenceDecisionKind.PROPOSE),
            plan=self._plan,
        )

    @staticmethod
    def summarize(result: ApplicationIntentIntegrationResult) -> dict[str, object]:
        return {
            "handled": True,
            "decision": "propose",
            "project_plan": {"id": result.plan.plan_id},
        }


class _FakeAsyncIntentIntegration(_FakeIntentIntegration):
    def __init__(self, plan: ProjectPlan) -> None:
        super().__init__(plan)
        self.async_called = False
        self.sync_called = False

    def evaluate(self, *, request_id: str, task: str):
        self.sync_called = True
        raise AssertionError("TaskRunner must use the async admission path")

    async def evaluate_async(self, *, request_id: str, task: str):
        self.async_called = True
        return ApplicationIntentIntegrationResult(
            handled=True,
            decision=SimpleNamespace(kind=IntelligenceDecisionKind.PROPOSE),
            plan=self._plan,
        )


class _FakeInitialization:
    def __init__(self, workspace_manager: WorkspaceManager, plan: ProjectPlan) -> None:
        self._workspace_manager = workspace_manager
        self._plan = plan

    def initialize(self, *, plan: ProjectPlan):
        workspace = self._workspace_manager.create_project_workspace(
            plan.project.id,
            plan.project.workspace_id,
        )
        return SimpleNamespace(
            project_id=plan.project.id,
            workspace_id=plan.project.workspace_id,
            workspace_path=str(workspace.root_path),
            workspace_created=True,
            project_initialized=True,
            succeeded=True,
            failure_reason=None,
            lifecycle_state=SimpleNamespace(stage=SimpleNamespace(value="ready")),
        )


class TaskRunnerProjectExecutionCompositionTests(unittest.TestCase):
    @staticmethod
    def make_plan() -> ProjectPlan:
        mission = Mission(
            id="mission-production-path",
            project_id="project-production-path",
            title="Flutter counter project",
            objective="Create and run a Flutter counter project.",
            acceptance_criteria=("complete",),
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id="project-production-path",
            name="counter",
            workspace_id="workspace-production-path",
        )
        titles = (
            "Create Flutter project",
            "Verify Flutter project",
            "Open Android Studio",
            "Run Flutter application",
            "Verify application run",
        )
        tasks = []
        previous = None
        for index, title in enumerate(titles):
            task = Task(
                id=f"task-production-path-{index}",
                mission_id=mission.id,
                project_id=project.id,
                title=title,
                description=title,
                acceptance_criteria=("complete",),
                depends_on=() if previous is None else (previous,),
            )
            tasks.append(task)
            previous = task.id
        return ProjectPlan.from_tasks(
            plan_id="plan-production-path",
            mission=mission,
            project=project,
            tasks=tuple(tasks),
        )

    def test_task_runner_uses_async_phase25_admission_path(self):
        plan = self.make_plan()
        intent = _FakeAsyncIntentIntegration(plan)
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=None,
            context=None,
            request_manager=RequestStateManager(),
            intent_integration=intent,
            project_mission_initialization=None,
            project_execution_application=None,
        )

        async def submit_and_wait_for_admission():
            result = await runner.run("Build an unprefixed inventory application.")
            self.assertTrue(result["success"])
            self.assertEqual(result["status"], "queued")
            request_id = result["id"]
            for _ in range(100):
                state = runner.request_manager.get(request_id)
                if state and state.get("status") == "intelligence_proposed":
                    break
                await asyncio.sleep(0)
            state = runner.request_manager.get(request_id)
            self.assertIsNotNone(state)
            self.assertEqual(state["status"], "intelligence_proposed")
            return result

        result = asyncio.run(submit_and_wait_for_admission())

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "queued")
        self.assertTrue(intent.async_called)
        self.assertFalse(intent.sync_called)

    def test_cancel_during_deferred_semantic_admission_cancels_background_task(self):
        request_manager = RequestStateManager()

        class BlockingIntentIntegration:
            def __init__(self):
                self.started = asyncio.Event()
                self.cancelled = asyncio.Event()

            async def evaluate_async(self, *, request_id: str, task: str):
                self.started.set()
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    self.cancelled.set()
                    raise

        class RequestCancellationWorker:
            def cancel(self, request_id, manager):
                return manager.cancel(request_id, "cancelled by test")

        intent = BlockingIntentIntegration()
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=RequestCancellationWorker(),
            context=None,
            request_manager=request_manager,
            intent_integration=intent,
            project_mission_initialization=None,
            project_execution_application=None,
        )

        async def submit_then_cancel():
            result = await runner.run("Summarize the current workspace.")
            request_id = result["id"]
            await intent.started.wait()
            deferred_handle = runner._deferred_runs[request_id]
            self.assertTrue(runner.cancel(request_id))
            await asyncio.sleep(0)
            return result, request_id, deferred_handle

        result, request_id, deferred_handle = asyncio.run(submit_then_cancel())
        state = request_manager.get(request_id)

        self.assertEqual(result["status"], "queued")
        self.assertTrue(intent.cancelled.is_set())
        self.assertEqual(state["status"], "cancelled")
        self.assertTrue(deferred_handle.cancelled())
        self.assertNotIn(request_id, runner._deferred_runs)

    def test_late_semantic_admission_result_cannot_initialize_terminal_request(self):
        plan = self.make_plan()
        request_manager = RequestStateManager()

        class TerminalDuringAdmissionIntent(_FakeAsyncIntentIntegration):
            async def evaluate_async(self, *, request_id: str, task: str):
                request_manager.set_response(
                    request_id,
                    {
                        "success": False,
                        "status": "failed",
                        "reason": "request timed out during semantic admission",
                    },
                )
                return ApplicationIntentIntegrationResult(
                    handled=True,
                    decision=SimpleNamespace(kind=IntelligenceDecisionKind.PROPOSE),
                    plan=self._plan,
                )

        class RecordingInitialization:
            def __init__(self):
                self.calls = 0

            def initialize(self, *, plan):
                self.calls += 1
                raise AssertionError("terminal request must not initialize a project")

        initialization = RecordingInitialization()
        intent = TerminalDuringAdmissionIntent(plan)
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=None,
            context=None,
            request_manager=request_manager,
            intent_integration=intent,
            project_mission_initialization=initialization,
            project_execution_application=None,
        )

        async def submit_and_wait():
            result = await runner.run("Build an unprefixed inventory application.")
            await asyncio.gather(*list(runner._background_runs))
            return result

        result = asyncio.run(submit_and_wait())
        state = request_manager.get(result["id"])

        self.assertEqual(result["status"], "queued")
        self.assertIsNotNone(state)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(initialization.calls, 0)

    def test_task_runner_reaches_production_execution_boundary_and_persists_state(self):
        plan = self.make_plan()

        with tempfile.TemporaryDirectory() as temporary:
            workspace_root = Path(temporary)
            workspace_manager = WorkspaceManager(
                project_workspaces_root=workspace_root / "projects",
            )
            request_manager = RequestStateManager()
            execution_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=ProcessManager(),
                provider_registry=ProviderRegistry(),
            )
            runner = TaskRunner(
                workspace_manager=workspace_manager,
                orchestrator=None,
                planner=None,
                request_worker=None,
                context=None,
                request_manager=request_manager,
                intent_integration=_FakeIntentIntegration(plan),
                project_mission_initialization=_FakeInitialization(
                    workspace_manager,
                    plan,
                ),
                project_execution_application=execution_boundary,
            )

            async def fake_execution_loop_run(self_loop, **kwargs):
                model = kwargs["model"]
                state_store = kwargs["state_store"]
                self.assertIsInstance(state_store, ProjectExecutionStateStore)
                completed_tasks = tuple(
                    ProjectTaskExecutionState(
                        task_id=task.id,
                        status=TaskStatus.COMPLETED,
                        attempt_count=1,
                        verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                    )
                    for task in model.task_graph.tasks
                )
                state = ProjectExecutionState(
                    project_id=model.project_id,
                    workspace_id=kwargs["workspace_id"],
                    plan_id=model.plan_id,
                    status=ProjectExecutionStatus.COMPLETED,
                    current_phase_id=None,
                    current_batch_id=None,
                    active_task_id=None,
                    tasks=completed_tasks,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                )
                state_store.save(state)
                return SimpleNamespace(state=state)

            with patch(
                "agent.runtime.project_execution_application.ProjectExecutionLoop.run",
                new=fake_execution_loop_run,
            ):
                result = asyncio.run(
                    runner.run("mission: Create and run a Flutter counter project.")
                )

            self.assertTrue(result["success"], result)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(
                result["data"]["execution"]["plan_id"],
                plan.plan_id,
            )

            workspace = workspace_manager.get_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            persisted = ProjectExecutionStateStore(workspace).load()
            self.assertIsNotNone(persisted)
            self.assertEqual(persisted.status, ProjectExecutionStatus.COMPLETED)
            self.assertEqual(
                persisted.verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )
            self.assertEqual(persisted.plan_id, plan.plan_id)

            request_state = request_manager.get(result["id"])
            self.assertIsNotNone(request_state)
            self.assertEqual(request_state["status"], "completed")
            self.assertEqual(
                request_state["response"]["execution"]["project_id"],
                plan.project.id,
            )


    def test_unexecutable_resolved_intent_is_not_forwarded_to_request_worker(self):
        class CapturingRequestWorker:
            def __init__(self):
                self.kwargs = None

            async def submit(self, **kwargs):
                self.kwargs = kwargs
                return True

        class IntentIntegration:
            async def evaluate_async(self, *, request_id, task):
                return ApplicationIntentIntegrationResult(
                    handled=False,
                    resolved_intent=SimpleNamespace(
                        phase25_kind="TASK",
                        operations=[],
                    ),
                    execution_intent=None,
                )

        worker = CapturingRequestWorker()
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=worker,
            context=None,
            request_manager=RequestStateManager(),
            intent_integration=IntentIntegration(),
            project_mission_initialization=None,
            project_execution_application=None,
        )

        result = asyncio.run(
            runner.run("Create an acceptance file.", _deferred=True)
        )

        self.assertTrue(result["success"], result)
        self.assertIsNotNone(worker.kwargs)
        self.assertIsNone(worker.kwargs["semantic_intent"])


if __name__ == "__main__":
    unittest.main()
