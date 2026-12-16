import json
import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.project.project_execution_state_persistence import (
    ProjectExecutionStatePersistenceError,
    ProjectExecutionStateStore,
)
from agent.workspace import WorkspaceManager


class ProjectExecutionStateTests(unittest.TestCase):
    def setUp(self):
        self.project = Project("project-1", "Demo", "workspace-1")
        self.mission = Mission("mission-1", self.project.id, "Build", "Build a demo", ("works",))
        tasks = (
            Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",)),
            Task("task-b", self.mission.id, self.project.id, "B", "B", ("B",), ("task-a",)),
        )
        plan = ProjectPlan.from_tasks(plan_id="plan-1", mission=self.mission, project=self.project, tasks=tasks)
        self.model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),),
        )
        self.parent_revision = ProjectPlanRevision.initial(
            project_id=self.project.id,
            mission_id=self.mission.id,
            workspace_id=self.project.workspace_id,
            execution_lineage_id="lineage-1",
            plan_id="plan-parent",
        )
        self.revised_revision = ProjectPlanRevision.replan(
            parent=self.parent_revision,
            plan_id="plan-1",
            triggering_task_id="task-a",
            triggering_request_id="request-1",
            replan_attempt=1,
        )

    def test_initial_state_binds_project_plan_workspace_and_task_coverage(self):
        state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
        self.assertEqual(state.status, ProjectExecutionStatus.INITIALIZED)
        self.assertEqual(state.plan_id, "plan-1")
        self.assertTrue(state.execution_lineage_id.startswith("execution-lineage-"))
        self.assertEqual(len(state.plan_revision_id), len("plan-revision-") + 64)
        self.assertEqual(state.current_phase_id, "phase-1")
        self.assertEqual(state.current_batch_id, "batch-1")
        self.assertTrue(state.matches_model(self.model, workspace_id="workspace-1"))
        self.assertEqual(tuple(item.task_id for item in state.tasks), ("task-a", "task-b"))

    def test_ready_state_is_nonterminal_and_has_no_active_task(self):
        state = ProjectExecutionState(
            "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.READY,
            "phase-1", "batch-1", None,
            (
                ProjectTaskExecutionState("task-a", TaskStatus.READY),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            ProjectExecutionVerificationStatus.NOT_STARTED,
        )
        self.assertEqual(state.status, ProjectExecutionStatus.READY)
        self.assertIsNone(state.active_task_id)

    def test_running_state_requires_exactly_one_active_running_task(self):
        state = ProjectExecutionState(
            "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.RUNNING,
            "phase-1", "batch-1", "task-a",
            (
                ProjectTaskExecutionState("task-a", TaskStatus.RUNNING),
                ProjectTaskExecutionState("task-b", TaskStatus.READY),
            ),
            ProjectExecutionVerificationStatus.NOT_STARTED,
        )
        self.assertEqual(state.task_state("task-a").status, TaskStatus.RUNNING)

    def test_rejects_unknown_active_task(self):
        with self.assertRaises(ValueError):
            ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.RUNNING,
                "phase-1", "batch-1", "missing",
                (ProjectTaskExecutionState("task-a", TaskStatus.RUNNING),),
                ProjectExecutionVerificationStatus.NOT_STARTED,
            )

    def test_completed_state_requires_all_tasks_verified(self):
        tasks = (
            ProjectTaskExecutionState("task-a", TaskStatus.COMPLETED, verification_status=ProjectExecutionVerificationStatus.VERIFIED),
            ProjectTaskExecutionState("task-b", TaskStatus.COMPLETED, verification_status=ProjectExecutionVerificationStatus.VERIFIED),
        )
        state = ProjectExecutionState(
            "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.COMPLETED,
            "phase-1", "batch-1", None, tasks,
            ProjectExecutionVerificationStatus.VERIFIED,
        )
        self.assertEqual(state.status, ProjectExecutionStatus.COMPLETED)

    def test_rejects_completed_state_with_unverified_task(self):
        with self.assertRaises(ValueError):
            ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.COMPLETED,
                "phase-1", "batch-1", None,
                (ProjectTaskExecutionState("task-a", TaskStatus.COMPLETED),),
                ProjectExecutionVerificationStatus.VERIFIED,
            )

    def test_bounds_recovery_and_replan_attempts(self):
        with self.assertRaises(ValueError):
            ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.INITIALIZED,
                "phase-1", "batch-1", None,
                (ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
                ProjectExecutionVerificationStatus.NOT_STARTED,
                recovery_attempts=33,
            )

    def test_workspace_persistence_round_trip_and_atomic_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace("project-1", "workspace-1")
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state)
            self.assertEqual(store.load(), state)
            self.assertEqual(store.load().execution_lineage_id, state.execution_lineage_id)
            running = ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.RUNNING,
                "phase-1", "batch-1", "task-a",
                (
                    ProjectTaskExecutionState("task-a", TaskStatus.RUNNING, attempt_count=1),
                    ProjectTaskExecutionState("task-b", TaskStatus.READY),
                ),
                ProjectExecutionVerificationStatus.NOT_STARTED,
            )
            store.save(running)
            self.assertEqual(store.load(), running)

    def test_revised_state_requires_explicit_plan_revision_id(self):
        with self.assertRaises(ValueError):
            ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.INITIALIZED,
                "phase-1", "batch-1", None,
                (ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
                ProjectExecutionVerificationStatus.NOT_STARTED,
                replan_attempts=1,
                execution_lineage_id="lineage-1",
            )

    def test_revised_state_requires_explicit_execution_lineage_id(self):
        with self.assertRaises(ValueError):
            ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.INITIALIZED,
                "phase-1", "batch-1", None,
                (ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
                ProjectExecutionVerificationStatus.NOT_STARTED,
                replan_attempts=1,
                plan_revision_id=self.revised_revision.revision_id,
            )

    def test_revised_state_rejects_empty_or_malformed_identity(self):
        base = dict(
            project_id="project-1", workspace_id="workspace-1", plan_id="plan-1",
            status=ProjectExecutionStatus.INITIALIZED, current_phase_id="phase-1",
            current_batch_id="batch-1", active_task_id=None,
            tasks=(ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            replan_attempts=1,
        )
        with self.assertRaises(ValueError):
            ProjectExecutionState(**base, plan_revision_id="", execution_lineage_id="lineage-1")
        with self.assertRaises(ValueError):
            ProjectExecutionState(**base, plan_revision_id=self.revised_revision.revision_id, execution_lineage_id="")
        with self.assertRaises(ValueError):
            ProjectExecutionState(**base, plan_revision_id=123, execution_lineage_id="lineage-1")
        with self.assertRaises(ValueError):
            ProjectExecutionState(**base, plan_revision_id=self.revised_revision.revision_id, execution_lineage_id=123)

    def test_revised_state_with_explicit_identity_remains_valid(self):
        state = ProjectExecutionState(
            "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.INITIALIZED,
            "phase-1", "batch-1", None,
            (ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
            ProjectExecutionVerificationStatus.NOT_STARTED,
            replan_attempts=1,
            plan_revision_id=self.revised_revision.revision_id,
            execution_lineage_id="lineage-1",
            active_revision=self.revised_revision,
        )
        self.assertEqual(state.plan_revision_id, self.revised_revision.revision_id)
        self.assertEqual(state.execution_lineage_id, "lineage-1")

    def test_revised_matches_model_requires_exact_requested_revision(self):
        state = ProjectExecutionState(
            "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.INITIALIZED,
            "phase-1", "batch-1", None,
            (
                ProjectTaskExecutionState("task-a", TaskStatus.PENDING),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            ProjectExecutionVerificationStatus.NOT_STARTED,
            replan_attempts=1,
            plan_revision_id=self.revised_revision.revision_id,
            execution_lineage_id="lineage-1",
            active_revision=self.revised_revision,
        )
        self.assertFalse(state.matches_model(self.model, workspace_id="workspace-1"))
        self.assertFalse(state.matches_model(self.model, workspace_id="workspace-1", plan_revision_id="stale-revision"))
        self.assertTrue(state.matches_model(self.model, workspace_id="workspace-1", plan_revision_id=self.revised_revision.revision_id))

    def test_revised_state_round_trip_preserves_explicit_revision_and_lineage(self):
        state = ProjectExecutionState(
            "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.INITIALIZED,
            "phase-1", "batch-1", None,
            (
                ProjectTaskExecutionState("task-a", TaskStatus.PENDING),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            ProjectExecutionVerificationStatus.NOT_STARTED,
            replan_attempts=1,
            plan_revision_id=self.revised_revision.revision_id,
            execution_lineage_id="lineage-1",
            active_revision=self.revised_revision,
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                "project-1", "workspace-1"
            )
            store = ProjectExecutionStateStore(workspace)
            store.save(state)
            loaded = store.load()
            self.assertEqual(loaded, state)
            self.assertEqual(loaded.plan_revision_id, self.revised_revision.revision_id)
            self.assertEqual(loaded.execution_lineage_id, "lineage-1")

    def test_rejects_revised_persisted_state_missing_plan_revision_id(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                "project-1", "workspace-1"
            )
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state)
            path = workspace.state_path / ProjectExecutionStateStore.FILE_NAME
            document = json.loads(path.read_text(encoding="utf-8"))
            document["state"]["replan_attempts"] = 1
            del document["state"]["plan_revision_id"]
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load()

    def test_rejects_revised_persisted_state_missing_active_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                "project-1", "workspace-1"
            )
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state)
            path = workspace.state_path / ProjectExecutionStateStore.FILE_NAME
            document = json.loads(path.read_text(encoding="utf-8"))
            document["state"]["replan_attempts"] = 1
            document["state"]["plan_revision_id"] = self.revised_revision.revision_id
            document["state"]["execution_lineage_id"] = self.revised_revision.execution_lineage_id
            document["state"]["plan_id"] = self.revised_revision.plan_id
            del document["state"]["active_revision"]
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load()

    def test_rejects_revised_persisted_state_missing_execution_lineage_id(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                "project-1", "workspace-1"
            )
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state)
            path = workspace.state_path / ProjectExecutionStateStore.FILE_NAME
            document = json.loads(path.read_text(encoding="utf-8"))
            document["state"]["replan_attempts"] = 1
            del document["state"]["execution_lineage_id"]
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load()

    def test_rejects_revised_persisted_state_with_null_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                "project-1", "workspace-1"
            )
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state)
            path = workspace.state_path / ProjectExecutionStateStore.FILE_NAME
            document = json.loads(path.read_text(encoding="utf-8"))
            document["state"]["replan_attempts"] = 1
            document["state"]["plan_revision_id"] = None
            document["state"]["execution_lineage_id"] = None
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load()

    def test_legacy_initial_persisted_state_without_revision_identity_remains_loadable(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
                "project-1", "workspace-1"
            )
            store = ProjectExecutionStateStore(workspace)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state)
            path = workspace.state_path / ProjectExecutionStateStore.FILE_NAME
            document = json.loads(path.read_text(encoding="utf-8"))
            del document["state"]["plan_revision_id"]
            del document["state"]["execution_lineage_id"]
            path.write_text(json.dumps(document), encoding="utf-8")
            loaded = store.load()
            self.assertEqual(loaded.replan_attempts, 0)
            self.assertEqual(loaded.project_id, state.project_id)
            self.assertEqual(loaded.plan_id, state.plan_id)

    def test_rejects_workspace_identity_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace("project-1", "workspace-1")
            store = ProjectExecutionStateStore(workspace)
            bad = ProjectExecutionState.initial(self.model, workspace_id="other-workspace")
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.save(bad)

    def test_corrupt_and_malformed_state_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace("project-1", "workspace-1")
            path = workspace.state_path / ProjectExecutionStateStore.FILE_NAME
            path.write_text("not-json", encoding="utf-8")
            store = ProjectExecutionStateStore(workspace)
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load()
            path.write_text(json.dumps({"schema_version": 1, "state": {"bad": True}}), encoding="utf-8")
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load()

    def test_rejects_state_artifact_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace("project-1", "workspace-1")
            target = Path(directory) / "outside.json"
            target.write_text("{}", encoding="utf-8")
            (workspace.state_path / ProjectExecutionStateStore.FILE_NAME).symlink_to(target)
            with self.assertRaises(ProjectExecutionStatePersistenceError):
                ProjectExecutionStateStore(workspace).load()


if __name__ == "__main__":
    unittest.main()
