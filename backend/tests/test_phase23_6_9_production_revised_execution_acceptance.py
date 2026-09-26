from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.models import Mission, MissionStatus, Project, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.recovery import RecoveryPolicy
from agent.domain.project_execution_state import ProjectExecutionVerificationStatus
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.semantic_planner import SemanticPlanner
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.registry import ProviderRegistry
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.process_manager import ProcessManager, ProcessResult
from agent.workspace import WorkspaceManager


class _ProductionProcessManager(ProcessManager):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[str, tuple[str, ...]]] = []
        self.analyze_calls = 0

    def run(self, executable: str, arguments: list[str], cwd: Path, timeout: int) -> ProcessResult:
        self.calls.append((executable, tuple(arguments)))
        if executable == "flutter" and arguments[:1] == ["create"]:
            project_root = cwd / arguments[1]
            (project_root / "lib").mkdir(parents=True, exist_ok=True)
            (project_root / "pubspec.yaml").write_text("name: counter\\n", encoding="utf-8")
            (project_root / "lib" / "main.dart").write_text(
                "void main() {}\\n",
                encoding="utf-8",
            )
            return ProcessResult(True, "created", "", "", 0)
        if executable == "flutter" and arguments[:1] == ["analyze"]:
            self.analyze_calls += 1
            if self.analyze_calls <= 2:
                return ProcessResult(False, "analysis failed", "", "synthetic failure", 1)
            return ProcessResult(True, "analysis ok", "", "", 0)
        return ProcessResult(True, "synthetic success", "", "", 0)


class _ReplanPlanner(SemanticPlanner):
    def __init__(self) -> None:
        self.calls: list[TaskReplanRequest] = []

    def plan(self, *, request):
        tasks = tuple(
            PlannedTaskSpec(
                id=f"task-{index}",
                title=title,
                description=title,
                acceptance_criteria=("complete",),
                depends_on=() if index == 0 else (f"task-{index - 1}",),
            )
            for index, title in enumerate(
                (
                    "Create Flutter project",
                    "Verify Flutter project",
                    "Open Android Studio",
                    "Run Flutter application",
                    "Verify application run",
                    "Execute revised action",
                )
            )
        )
        return SemanticPlannerProposal(
            mission_id=request.mission.id,
            project_id=request.project.id,
            tasks=tasks,
        )


class Phase2369ProductionRevisedExecutionAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    def make_plan(self) -> ProjectPlan:
        mission = Mission(
            id="mission-production-replan",
            project_id="project-production-replan",
            title="Flutter counter project",
            objective="Create and run a Flutter counter project.",
            acceptance_criteria=("complete",),
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id="project-production-replan",
            name="counter",
            workspace_id="workspace-production-replan",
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
            task = __import__("agent.domain.models", fromlist=["Task"]).Task(
                id=f"task-{index}",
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
            plan_id="plan-production-replan",
            mission=mission,
            project=project,
            tasks=tuple(tasks),
            max_tasks=8,
        )

    @staticmethod
    def registry() -> ProviderRegistry:
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                id="provider-production",
                display_name="Production Acceptance Provider",
                provider_type=ProviderType.WEB,
                capabilities=("coding",),
            )
        )
        return registry

    @staticmethod
    def revised_action_request(task) -> ActionRequest | None:
        if task.id != "task-5":
            return None
        return ActionRequest(
            "process",
            {
                "executable": "dart",
                "arguments": ["--version"],
                "cwd": ".",
                "timeout": 30,
            },
        )

    async def test_real_application_boundary_replans_and_executes_added_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace_manager = WorkspaceManager(project_workspaces_root=root / "workspaces")
            workspace_manager.create_project_workspace(
                "project-production-replan",
                "workspace-production-replan",
            )
            process_manager = _ProductionProcessManager()
            planner = _ReplanPlanner()
            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=process_manager,
                provider_registry=self.registry(),
                replan_planner=planner,
                revised_action_request_resolver=self.revised_action_request,
            )

            result = await boundary.run(
                plan=self.make_plan(),
                request_id="production-replan-acceptance",
            )

            self.assertEqual(result.execution.scheduling.status.value, "completed")
            self.assertEqual(result.execution.state.replan_attempts, 1)
            self.assertEqual(result.execution.state.plan_revision_id, result.execution.state.active_revision.revision_id)
            self.assertIn(("dart", ("--version",)), process_manager.calls)
            task5 = result.execution.state.task_state("task-5")
            self.assertEqual(task5.status, TaskStatus.COMPLETED)
            self.assertEqual(
                task5.verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )
            self.assertEqual(len(planner.calls), 0)

    async def test_production_revised_binding_failure_does_not_silently_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace_manager = WorkspaceManager(project_workspaces_root=root / "workspaces")
            workspace_manager.create_project_workspace(
                "project-production-replan",
                "workspace-production-replan",
            )
            process_manager = _ProductionProcessManager()
            planner = _ReplanPlanner()
            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=process_manager,
                provider_registry=self.registry(),
                replan_planner=planner,
                revised_action_request_resolver=lambda task: None,
            )

            result = await boundary.run(
                plan=self.make_plan(),
                request_id="production-replan-failure-acceptance",
            )

            task5 = result.execution.state.task_state("task-5")
            self.assertEqual(task5.status, TaskStatus.FAILED)
            self.assertNotEqual(
                task5.verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )
            self.assertNotIn(("dart", ("--version",)), process_manager.calls)


if __name__ == "__main__":
    unittest.main()
