from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.core.request_state import RequestStateManager
from agent.domain.intelligence import IntelligenceDecisionKind
from agent.domain.models import Mission, MissionStatus, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import (
    ProjectBatch,
    ProjectExecutionModel,
    ProjectPhase,
)
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.process_manager import ProcessManager
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.providers.registry import ProviderRegistry
from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationResult,
)
from agent.runtime.project_execution_application import (
    ProjectExecutionApplicationBoundary,
)
from agent.storage.request_store import RequestStore
from agent.task_runner import TaskRunner
from agent.workspace import WorkspaceManager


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

        async def submit_and_drain():
            result = await runner.run("Build an unprefixed inventory application.")
            if runner._background_runs:
                await asyncio.gather(*tuple(runner._background_runs))
            return result

        result = asyncio.run(submit_and_drain())

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "queued")
        self.assertTrue(intent.async_called)
        self.assertFalse(intent.sync_called)

    def test_generic_project_stops_after_durable_plan_review_admission(self):
        plan = self.make_plan()
        provider_plan = SimpleNamespace(
            plan=plan,
            routing_requirements=None,
            execution_model=SimpleNamespace(phases=(), batches=()),
        )

        class Intent:
            @staticmethod
            async def evaluate_async(*, request_id, task):
                return ApplicationIntentIntegrationResult(
                    handled=True,
                    decision=SimpleNamespace(kind=IntelligenceDecisionKind.PROPOSE),
                    plan=plan,
                    provider_plan=provider_plan,
                )

            @staticmethod
            def summarize(result):
                return {"handled": True, "decision": "propose", "project_plan": {"id": plan.plan_id}}

        class Materializer:
            def __init__(self):
                self.statuses = []

            def materialize(self, *, validated_plan):
                if validated_plan is not provider_plan:
                    raise AssertionError("the validated provider plan must be materialized")
                return SimpleNamespace(materialized=provider_plan, created=True)

            def set_lifecycle_status(self, project_id, status):
                self.statuses.append((project_id, status))

        class ExecutionMustNotStart:
            async def run(self, **kwargs):
                raise AssertionError("implementation execution started before Resume Build")

        with tempfile.TemporaryDirectory() as temporary:
            workspace_manager = WorkspaceManager(
                project_workspaces_root=Path(temporary) / "projects",
            )
            request_manager = RequestStateManager()
            materializer = Materializer()
            runner = TaskRunner(
                workspace_manager=workspace_manager,
                orchestrator=None,
                planner=None,
                request_worker=None,
                context=None,
                request_manager=request_manager,
                intent_integration=Intent(),
                project_mission_initialization=_FakeInitialization(workspace_manager, plan),
                project_execution_application=ExecutionMustNotStart(),
                project_control_plane_materializer=materializer,
            )

            async def submit_and_drain():
                submitted = await runner.run("Build a generic inventory application.")
                await asyncio.gather(*tuple(runner._background_runs))
                return submitted

            submitted = asyncio.run(submit_and_drain())
            state = request_manager.get(submitted["id"])
            self.assertEqual(submitted["status"], "queued")
            self.assertEqual(state["status"], "planning_review_required")
            self.assertEqual(state["response"]["status"], "planning_review_required")
            self.assertEqual(
                materializer.statuses,
                [("project-production-path", "planning_review_required")],
            )

    def test_deferred_admission_reuses_the_original_request(self):
        class Intent:
            async def evaluate_async(self, *, request_id, task):
                return SimpleNamespace(
                    handled=False,
                    execution_intent=None,
                    resolved_intent={"intent_class": "CHAT"},
                )

        class Worker:
            async def submit(self, **kwargs):
                return kwargs["request_manager"].update_status(
                    kwargs["request_id"],
                    "queued",
                )

        with tempfile.TemporaryDirectory() as temporary:
            manager = RequestStateManager(
                store=RequestStore(str(Path(temporary) / "requests"))
            )
            request_id = "deferred-request-reuse"
            manager.create(request_id, "auto", "say hello")
            self.assertTrue(manager.update_status(request_id, "queued"))
            runner = TaskRunner(
                workspace_manager=None,
                orchestrator=None,
                planner=None,
                request_worker=Worker(),
                context=None,
                request_manager=manager,
                intent_integration=Intent(),
            )

            result = asyncio.run(
                runner.run(
                    "say hello",
                    _request_id=request_id,
                    _deferred=True,
                )
            )

            self.assertTrue(result["success"])
            self.assertEqual(result["id"], request_id)
            self.assertEqual(manager.get(request_id)["status"], "queued")
            self.assertEqual(manager.get(request_id)["prompt"], "say hello")

    def test_deferred_admission_stops_when_request_is_cancelled_during_nlu(self):
        class Intent:
            def __init__(self, manager):
                self.manager = manager

            async def evaluate_async(self, *, request_id, task):
                self.manager.cancel(request_id)
                return SimpleNamespace(
                    handled=False,
                    execution_intent=None,
                    resolved_intent={"intent_class": "CHAT"},
                )

        class Worker:
            def __init__(self):
                self.calls = 0

            async def submit(self, **kwargs):
                self.calls += 1
                return True

        with tempfile.TemporaryDirectory() as temporary:
            manager = RequestStateManager(
                store=RequestStore(str(Path(temporary) / "requests"))
            )
            request_id = "deferred-request-cancelled-during-nlu"
            manager.create(request_id, "auto", "say hello")
            self.assertTrue(manager.update_status(request_id, "queued"))
            worker = Worker()
            runner = TaskRunner(
                workspace_manager=None,
                orchestrator=None,
                planner=None,
                request_worker=worker,
                context=None,
                request_manager=manager,
                intent_integration=Intent(manager),
            )

            result = asyncio.run(
                runner.run(
                    "say hello",
                    _request_id=request_id,
                    _deferred=True,
                )
            )

            self.assertEqual(result["status"], "cancelled")
            self.assertEqual(manager.get(request_id)["status"], "cancelled")
            self.assertEqual(worker.calls, 0)

    def test_deferred_admission_rejects_mismatched_request_identity(self):
        class UnexpectedIntent:
            async def evaluate_async(self, *, request_id, task):
                raise AssertionError("mismatched deferred identity must fail before provider admission")

        with tempfile.TemporaryDirectory() as temporary:
            manager = RequestStateManager(
                store=RequestStore(str(Path(temporary) / "requests"))
            )
            request_id = "deferred-request-identity-mismatch"
            manager.create(request_id, "auto", "original prompt")
            self.assertTrue(manager.update_status(request_id, "queued"))
            runner = TaskRunner(
                workspace_manager=None,
                orchestrator=None,
                planner=None,
                request_worker=None,
                context=None,
                request_manager=manager,
                intent_integration=UnexpectedIntent(),
            )

            with self.assertRaisesRegex(RuntimeError, "identity does not match"):
                asyncio.run(
                    runner.run(
                        "different prompt",
                        _request_id=request_id,
                        _deferred=True,
                    )
                )

            self.assertEqual(manager.get(request_id)["prompt"], "original prompt")
            self.assertEqual(manager.get(request_id)["status"], "queued")

    def test_resume_build_delegates_to_existing_execution_application(self):
        plan = self.make_plan()
        execution_model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(
                ProjectPhase("phase-plan", 1, ("batch-plan",)),
                ProjectPhase("phase-build", 2, ("batch-build-2", "batch-build-3", "batch-build-4", "batch-build-5")),
            ),
            batches=(
                ProjectBatch("batch-plan", "phase-plan", 1, ("task-production-path-0",)),
                ProjectBatch("batch-build-2", "phase-build", 1, ("task-production-path-1",)),
                ProjectBatch("batch-build-3", "phase-build", 2, ("task-production-path-2",)),
                ProjectBatch("batch-build-4", "phase-build", 3, ("task-production-path-3",)),
                ProjectBatch("batch-build-5", "phase-build", 4, ("task-production-path-4",)),
            ),
        )
        validated = SimpleNamespace(
            plan=plan,
            routing_requirements=None,
            execution_model=execution_model,
        )

        class Materializer:
            def __init__(self):
                self.status = "planning_review_required"
                self.transitions = []

            def lifecycle_status(self, project_id):
                return self.status

            def load(self, *, project_id):
                return validated

            def reconcile_workspace_files(self, project_id):
                return validated

            def set_lifecycle_status(self, project_id, status):
                allowed = {
                    "planning_review_required": {"building"},
                    "building": {"completed", "failed"},
                }
                if status != self.status and status not in allowed.get(self.status, set()):
                    raise ValueError("invalid test lifecycle transition")
                self.status = status
                self.transitions.append(status)

        class Execution:
            def __init__(self):
                self.calls = 0
                self.execution_models = []

            async def run(self, **kwargs):
                self.calls += 1
                self.execution_models.append(kwargs.get("execution_model"))
                model = kwargs["plan"]
                tasks = tuple(
                    ProjectTaskExecutionState(
                        task_id=task.id,
                        status=TaskStatus.COMPLETED,
                        attempt_count=1,
                        verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                    )
                    for task in model.task_graph.tasks
                )
                state = ProjectExecutionState(
                    project_id=model.project.id,
                    workspace_id=model.project.workspace_id,
                    plan_id=model.plan_id,
                    status=ProjectExecutionStatus.COMPLETED,
                    current_phase_id=None,
                    current_batch_id=None,
                    active_task_id=None,
                    tasks=tasks,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                )
                return SimpleNamespace(execution=SimpleNamespace(state=state))

        materializer = Materializer()
        execution = Execution()
        request_manager = RequestStateManager()
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=None,
            context=None,
            request_manager=request_manager,
            project_control_plane_materializer=materializer,
            project_execution_application=execution,
        )

        async def resume_and_drain():
            accepted = runner.resume_project(plan.project.id)
            await asyncio.gather(*tuple(runner._background_runs))
            return accepted

        accepted = asyncio.run(resume_and_drain())
        state = request_manager.get(accepted["id"])
        self.assertEqual(accepted["status"], "queued")
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["response"]["execution"]["status"], "completed")
        self.assertEqual(execution.calls, 1)
        self.assertIs(execution.execution_models[0], execution_model)
        self.assertEqual(materializer.transitions, ["building", "completed"])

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
                    runner.run("project: Create and run a Flutter counter project.")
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


if __name__ == "__main__":
    unittest.main()
