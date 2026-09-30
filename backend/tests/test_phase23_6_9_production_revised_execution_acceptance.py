from __future__ import annotations

from datetime import datetime, timezone
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.models import Mission, MissionStatus, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan, ReplanPolicy
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_executable_operation import ProjectExecutableOperationBinding, ProjectExecutableOperationKind
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.storage.project_revision_store import ProjectRevisionStore
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.registry import ProviderRegistry
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.runtime.project_execution_legacy_compatibility import LegacyProjectExecutionCompatibilityAdapter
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
            if self.analyze_calls <= 3:
                return ProcessResult(False, "analysis failed", "", "synthetic failure", 1)
            return ProcessResult(True, "analysis ok", "", "", 0)
        return ProcessResult(True, "synthetic success", "", "", 0)


class _ReplanPlanner:
    def __init__(self, *, second_generation: bool = False) -> None:
        self.calls = 0
        self.second_generation = second_generation

    def plan(self, *, request):
        self.calls += 1
        titles = [
            "Create Flutter project",
            "Verify Flutter project",
            "Open Android Studio",
            "Run Flutter application",
            "Verify application run",
            "Execute revised action",
        ]
        if self.calls >= (1 if self.second_generation else 2):
            titles.append("Execute second-generation revised action")
        tasks = tuple(
            PlannedTaskSpec(
                id=f"task-{index}",
                title=title,
                description=title,
                acceptance_criteria=("complete",),
                depends_on=() if index == 0 else (f"task-{index - 1}",),
            )
            for index, title in enumerate(titles)
        )
        return SemanticPlannerProposal(
            mission_id=request.mission.id,
            project_id=request.project.id,
            tasks=tasks,
        )


class _SecondGenerationProcessManager(_ProductionProcessManager):
    def __init__(self) -> None:
        super().__init__()
        self.dart_calls = 0

    def run(self, executable: str, arguments: list[str], cwd: Path, timeout: int) -> ProcessResult:
        if executable == "dart":
            self.dart_calls += 1
            if self.dart_calls <= 3:
                self.calls.append((executable, tuple(arguments)))
                return ProcessResult(False, "synthetic second-generation failure", "", "replan", 1)
        return super().run(executable, arguments, cwd, timeout)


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
            task = Task(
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
            replan_policy=ReplanPolicy(max_attempts=1, max_task_additions=1),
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
    def seed_active_project_version(root: Path, project: Project, project_version: str, revision_id: str):
        revision_root = root / "workspaces" / project.id / ".myagent" / "state" / "project-revisions"
        store = ProjectRevisionStore(revision_root)
        store._write_json(
            store._version_path(project.id, project_version),
            {
                "project_id": project.id,
                "workspace_id": project.workspace_id,
                "project_version": project_version,
                "parent_project_version": None,
                "revision_id": revision_id,
                "change_request_id": "initial",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "state_snapshot": [["project", "initial"]],
                "active_execution_lineage_id": None,
            },
        )
        store._write_json(store._active_path(project.id), {"project_version": project_version})

    @staticmethod
    def bind_execution_state_to_project_version(
        root: Path,
        model: ProjectExecutionModel,
        workspace_id: str,
        project_version: str,
        project_revision_id: str,
    ):
        workspace_manager = WorkspaceManager(project_workspaces_root=root / "workspaces")
        workspace = workspace_manager.get_project_workspace(model.project_id, workspace_id)
        state_store = ProjectExecutionStateStore(workspace)
        initial = ProjectExecutionState.initial(model, workspace_id=workspace_id)
        bound = ProjectExecutionState(
            project_id=initial.project_id,
            workspace_id=initial.workspace_id,
            plan_id=initial.plan_id,
            status=initial.status,
            current_phase_id=initial.current_phase_id,
            current_batch_id=initial.current_batch_id,
            active_task_id=initial.active_task_id,
            tasks=initial.tasks,
            verification_status=initial.verification_status,
            verification_reason=initial.verification_reason,
            recovery_attempts=initial.recovery_attempts,
            replan_attempts=initial.replan_attempts,
            plan_revision_id=initial.plan_revision_id,
            execution_lineage_id=initial.execution_lineage_id,
            active_revision=initial.active_revision,
            project_version=project_version,
            project_revision_id=project_revision_id,
        )
        state_store.save(bound)

    @staticmethod
    def seed_paused_checkpoint(root: Path, project: Project, request_id: str, execution_lineage_id: str):
        checkpoint_store = ProjectLifecycleCheckpointStore(
            root / "workspaces" / project.id / ".myagent" / "state" / "project-lifecycle-checkpoints.json"
        )
        checkpoint_store.save(
            ProjectLifecycleCheckpoint(
                identity=ProjectLifecycleIdentity(project.id, project.workspace_id),
                operation=ProjectLifecycleOperation.BUILD,
                operation_id=request_id,
                stage=ProjectLifecycleStage.PAUSED,
                step_index=0,
                total_steps=1,
                resume_token=f"resume-{execution_lineage_id}-{request_id}",
            )
        )

    @staticmethod
    def revised_action_request(task) -> ActionRequest | None:
        if task.id not in {"task-5", "task-6"}:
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
            initial_model = ProjectExecutionApplicationBoundary._model_from_plan(self.make_plan())
            initial_state = __import__("agent.domain.project_execution_state", fromlist=["ProjectExecutionState"]).ProjectExecutionState.initial(
                initial_model, workspace_id="workspace-production-replan"
            )
            self.seed_active_project_version(root, self.make_plan().project, "project-version-initial", "project-revision-initial")
            self.bind_execution_state_to_project_version(
                root, initial_model, initial_state.workspace_id,
                "project-version-initial", "project-revision-initial",
            )
            self.seed_paused_checkpoint(root, self.make_plan().project, "production-replan-acceptance", initial_state.execution_lineage_id)
            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=process_manager,
                provider_registry=self.registry(),
                replan_planner=planner,
                revised_action_request_resolver=self.revised_action_request,
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
            )

            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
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

    async def test_process_recreation_rehydrates_durable_revised_model_and_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace_manager = WorkspaceManager(project_workspaces_root=root / "workspaces")
            workspace_manager.create_project_workspace(
                "project-production-replan",
                "workspace-production-replan",
            )
            parent_plan = self.make_plan()
            mission = parent_plan.mission
            project = parent_plan.project
            revised_tasks = tuple(parent_plan.task_graph.tasks) + (
                Task(
                    id="task-5",
                    mission_id=mission.id,
                    project_id=project.id,
                    title="Execute revised action",
                    description="Execute revised action",
                    acceptance_criteria=("complete",),
                    depends_on=("task-4",),
                ),
            )
            revised_plan = ProjectPlan.from_tasks(
                plan_id="plan-production-revised",
                mission=mission,
                project=project,
                tasks=revised_tasks,
                max_tasks=8,
                replan_policy=ReplanPolicy(max_attempts=1, max_task_additions=1),
            )
            parent_model = ProjectExecutionApplicationBoundary._model_from_plan(parent_plan)
            model = ProjectExecutionApplicationBoundary._model_from_plan(revised_plan)
            initial_state = __import__("agent.domain.project_execution_state", fromlist=["ProjectExecutionState"]).ProjectExecutionState.initial(
                parent_model, workspace_id=project.workspace_id
            )
            revision = ProjectPlanRevision.replan(
                parent=initial_state.active_revision,
                plan_id=model.plan_id,
                triggering_task_id="task-1",
                triggering_request_id="restart-replan",
                replan_attempt=1,
            )
            task_states = tuple(
                ProjectTaskExecutionState(
                    task_id=task.id,
                    status=TaskStatus.COMPLETED if task.id != "task-5" else TaskStatus.READY,
                    verification_status=(
                        ProjectExecutionVerificationStatus.VERIFIED
                        if task.id != "task-5"
                        else ProjectExecutionVerificationStatus.NOT_STARTED
                    ),
                )
                for task in model.task_graph.tasks
            )
            paused = __import__("agent.domain.project_execution_state", fromlist=["ProjectExecutionState"]).ProjectExecutionState(
                project_id=project.id,
                workspace_id=project.workspace_id,
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-production-6",
                current_batch_id="batch-production-6",
                active_task_id=None,
                tasks=task_states,
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                recovery_attempts=1,
                replan_attempts=1,
                plan_revision_id=revision.revision_id,
                execution_lineage_id=revision.execution_lineage_id,
                active_revision=revision,
            )
            binding = ProjectExecutableOperationBinding.from_model(
                model=model,
                workspace_id=project.workspace_id,
                operation_kinds={
                    **{
                        task.id: kind
                        for task, kind in zip(
                            model.task_graph.tasks[:5],
                            (
                                ProjectExecutableOperationKind.PROJECT_BOOTSTRAP,
                                ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                                ProjectExecutableOperationKind.IDE_OPEN,
                                ProjectExecutableOperationKind.APPLICATION_RUN,
                                ProjectExecutableOperationKind.TEST_VERIFICATION,
                            ),
                        )
                    },
                    "task-5": ProjectExecutableOperationKind.ACTION_EXECUTION,
                },
                action_requests={
                    "task-5": self.revised_action_request(model.task_graph.get_task("task-5")),
                },
            )
            store = ProjectExecutionStateStore(workspace_manager.get_project_workspace(
                project.id, project.workspace_id
            ))
            store.save(paused, model=model, operation_binding=binding)

            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=_ProductionProcessManager(),
                provider_registry=self.registry(),
                revised_action_request_resolver=self.revised_action_request,
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
            )
            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                result = await boundary.run(
                    plan=parent_plan,
                    request_id="production-restart",
                    resume_plan_revision_id=revision.revision_id,
                )

            self.assertEqual(result.model.plan_id, model.plan_id)
            self.assertEqual(result.operation_binding.resolve(model.task_graph.get_task("task-5")).kind, ProjectExecutableOperationKind.ACTION_EXECUTION)
            self.assertEqual(result.operation_binding.resolve(model.task_graph.get_task("task-5")).action_request, binding.resolve(model.task_graph.get_task("task-5")).action_request)
            self.assertEqual(result.execution.scheduling.status.value, "completed")

    async def test_process_recreation_can_replan_from_second_generation_active_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace_manager = WorkspaceManager(project_workspaces_root=root / "workspaces")
            workspace_manager.create_project_workspace(
                "project-production-replan",
                "workspace-production-replan",
            )
            parent_plan = ProjectPlan.from_tasks(
                plan_id="plan-production-replan-parent",
                mission=self.make_plan().mission,
                project=self.make_plan().project,
                tasks=self.make_plan().task_graph.tasks,
                max_tasks=8,
                replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=2),
            )
            model_parent = ProjectExecutionApplicationBoundary._model_from_plan(parent_plan)
            initial_state = __import__(
                "agent.domain.project_execution_state",
                fromlist=["ProjectExecutionState"],
            ).ProjectExecutionState.initial(
                model_parent,
                workspace_id=parent_plan.project.workspace_id,
            )

            revised_tasks = tuple(parent_plan.task_graph.tasks) + (
                Task(
                    id="task-5",
                    mission_id=parent_plan.mission.id,
                    project_id=parent_plan.project.id,
                    title="Execute revised action",
                    description="Execute revised action",
                    acceptance_criteria=("complete",),
                    depends_on=("task-4",),
                ),
            )
            revised_plan = ProjectPlan.from_tasks(
                plan_id="plan-production-revision-1",
                mission=parent_plan.mission,
                project=parent_plan.project,
                tasks=revised_tasks,
                max_tasks=8,
                replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=2),
            )
            model = ProjectExecutionApplicationBoundary._model_from_plan(revised_plan)
            revision = ProjectPlanRevision.replan(
                parent=initial_state.active_revision,
                plan_id=model.plan_id,
                triggering_task_id="task-1",
                triggering_request_id="revision-1",
                replan_attempt=1,
            )
            task_states = tuple(
                ProjectTaskExecutionState(
                    task_id=task.id,
                    status=TaskStatus.COMPLETED if task.id != "task-5" else TaskStatus.READY,
                    verification_status=(
                        ProjectExecutionVerificationStatus.VERIFIED
                        if task.id != "task-5"
                        else ProjectExecutionVerificationStatus.NOT_STARTED
                    ),
                )
                for task in model.task_graph.tasks
            )
            paused = __import__(
                "agent.domain.project_execution_state",
                fromlist=["ProjectExecutionState"],
            ).ProjectExecutionState(
                project_id=parent_plan.project.id,
                workspace_id=parent_plan.project.workspace_id,
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id=model.phases[-1].id,
                current_batch_id=model.batches[-1].id,
                active_task_id=None,
                tasks=task_states,
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                recovery_attempts=1,
                replan_attempts=1,
                plan_revision_id=revision.revision_id,
                execution_lineage_id=revision.execution_lineage_id,
                active_revision=revision,
            )
            binding = ProjectExecutableOperationBinding.from_model(
                model=model,
                workspace_id=parent_plan.project.workspace_id,
                operation_kinds={
                    **{
                        task.id: kind
                        for task, kind in zip(
                            model.task_graph.tasks[:5],
                            (
                                ProjectExecutableOperationKind.PROJECT_BOOTSTRAP,
                                ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                                ProjectExecutableOperationKind.IDE_OPEN,
                                ProjectExecutableOperationKind.APPLICATION_RUN,
                                ProjectExecutableOperationKind.TEST_VERIFICATION,
                            ),
                        )
                    },
                    "task-5": ProjectExecutableOperationKind.ACTION_EXECUTION,
                },
                action_requests={
                    "task-5": self.revised_action_request(model.task_graph.get_task("task-5")),
                },
            )
            store = ProjectExecutionStateStore(
                workspace_manager.get_project_workspace(
                    parent_plan.project.id,
                    parent_plan.project.workspace_id,
                )
            )
            self.seed_active_project_version(root, parent_plan.project, "project-version-revision-1", revision.revision_id)
            paused = ProjectExecutionState(
                project_id=paused.project_id,
                workspace_id=paused.workspace_id,
                plan_id=paused.plan_id,
                status=paused.status,
                current_phase_id=paused.current_phase_id,
                current_batch_id=paused.current_batch_id,
                active_task_id=paused.active_task_id,
                tasks=paused.tasks,
                verification_status=paused.verification_status,
                verification_reason=paused.verification_reason,
                recovery_attempts=paused.recovery_attempts,
                replan_attempts=paused.replan_attempts,
                plan_revision_id=paused.plan_revision_id,
                execution_lineage_id=paused.execution_lineage_id,
                active_revision=paused.active_revision,
                project_version="project-version-revision-1",
                project_revision_id=revision.revision_id,
            )
            store.save(paused, model=model, operation_binding=binding)

            planner = _ReplanPlanner(second_generation=True)
            self.seed_paused_checkpoint(root, parent_plan.project, "production-second-generation-restart", revision.execution_lineage_id)
            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=_SecondGenerationProcessManager(),
                provider_registry=self.registry(),
                replan_planner=planner,
                revised_action_request_resolver=self.revised_action_request,
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
            )

            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                result = await boundary.run(
                    plan=parent_plan,
                    request_id="production-second-generation-restart",
                    resume_plan_revision_id=revision.revision_id,
                )

            self.assertEqual(planner.calls, 1)
            self.assertEqual(result.execution.state.replan_attempts, 2)
            self.assertEqual(result.execution.state.active_revision.revision_number, 2)
            self.assertEqual(
                result.execution.state.active_revision.parent_revision_id,
                revision.revision_id,
            )
            self.assertEqual(
                result.execution.state.active_revision.parent_plan_id,
                model.plan_id,
            )
            self.assertEqual(
                result.execution.state.execution_lineage_id,
                revision.execution_lineage_id,
            )
            self.assertIn("task-6", result.model.task_graph.task_ids)
            self.assertEqual(
                result.operation_binding.resolve(result.model.task_graph.get_task("task-6")).kind,
                ProjectExecutableOperationKind.ACTION_EXECUTION,
            )
            self.assertEqual(
                result.execution.state.task_state("task-6").verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )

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
            initial_model = ProjectExecutionApplicationBoundary._model_from_plan(self.make_plan())
            initial_state = __import__("agent.domain.project_execution_state", fromlist=["ProjectExecutionState"]).ProjectExecutionState.initial(
                initial_model, workspace_id="workspace-production-replan"
            )
            self.seed_active_project_version(root, self.make_plan().project, "project-version-initial", "project-revision-initial")
            self.bind_execution_state_to_project_version(
                root, initial_model, initial_state.workspace_id,
                "project-version-initial", "project-revision-initial",
            )
            self.seed_paused_checkpoint(root, self.make_plan().project, "production-replan-failure-acceptance", initial_state.execution_lineage_id)
            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=process_manager,
                provider_registry=self.registry(),
                replan_planner=planner,
                revised_action_request_resolver=lambda task: None,
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
            )

            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                with self.assertRaisesRegex(ValueError, "no valid Action binding for revised task"):
                    await boundary.run(
                        plan=self.make_plan(),
                        request_id="production-replan-failure-acceptance",
                    )

            self.assertNotIn(("dart", ("--version",)), process_manager.calls)


if __name__ == "__main__":
    unittest.main()
