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
from agent.runtime.generic_project_orchestration import GenericProjectOrchestrationResult
from agent.runtime.project_execution_legacy_compatibility import LegacyProjectExecutionCompatibilityAdapter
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


class _FakeGenericProjectOrchestration:
    def __init__(self,state,materialization): self.calls=[]; self._state=state; self._materialization=materialization
    async def run(self,*,request_id,text):
        self.calls.append((request_id,text))
        return GenericProjectOrchestrationResult(handled=True,request_id=request_id,intent=SimpleNamespace(intent_kind=SimpleNamespace(value="PROJECT"),confidence=0.95,evidence=("goal",),classifier_id="test"),materialization=SimpleNamespace(materialization=self._materialization),execution=SimpleNamespace(execution=SimpleNamespace(state=self._state)))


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

        result = asyncio.run(
            runner.run("Build an unprefixed inventory application.")
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "intelligence_proposed")
        self.assertTrue(intent.async_called)
        self.assertFalse(intent.sync_called)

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
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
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
                    runner.run("Create and run a Flutter counter project.")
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


class GenericProjectTaskRunnerReconciliationTests(unittest.TestCase):
    def test_generic_project_is_routed_before_legacy_intent_path(self):
        from agent.domain.models import Mission, MissionStatus, Project, Task
        from agent.domain.planner import ProjectPlan
        from agent.domain.project_execution_state import ProjectExecutionStatus, ProjectExecutionVerificationStatus
        mission=Mission(id="mission-r1",project_id="project-r1",title="Generic",objective="Create artifact",acceptance_criteria=("complete",),status=MissionStatus.ACTIVE)
        project=Project(id="project-r1",name="generic",workspace_id="workspace-r1")
        task=Task(id="task-r1",mission_id=mission.id,project_id=project.id,title="Create artifact",description="Create artifact",acceptance_criteria=("complete",))
        plan=ProjectPlan.from_tasks(plan_id="plan-r1",mission=mission,project=project,tasks=(task,))
        state=SimpleNamespace(status=ProjectExecutionStatus.COMPLETED,plan_id=plan.plan_id,project_id=project.id,workspace_id=project.workspace_id,verification_status=ProjectExecutionVerificationStatus.VERIFIED,verification_reason=None,recovery_attempts=0,replan_attempts=0,tasks=())
        materialization=SimpleNamespace(project=project,mission=mission,plan=plan,execution_model=SimpleNamespace(plan_id=plan.plan_id,project_id=project.id))
        generic=_FakeGenericProjectOrchestration(state,materialization)
        request_manager=__import__("agent.core.request_state",fromlist=["RequestStateManager"]).RequestStateManager()
        runner=TaskRunner(workspace_manager=None,orchestrator=None,planner=None,request_worker=None,context=None,request_manager=request_manager,generic_project_orchestration=generic)
        result=__import__("asyncio").run(runner.run("Create a generic artifact project."))
        self.assertTrue(result["success"],result); self.assertEqual(result["status"],"completed"); self.assertEqual(generic.calls[0][1],"Create a generic artifact project."); self.assertEqual(result["data"]["project"]["id"],project.id); self.assertEqual(result["data"]["project_plan"]["id"],plan.plan_id)
