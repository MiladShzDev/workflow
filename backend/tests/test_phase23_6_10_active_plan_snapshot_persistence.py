import tempfile
from agent.actions.models import ActionRequest
from agent.domain.project_executable_operation import ProjectExecutableOperation, ProjectExecutableOperationBinding, ProjectExecutableOperationKind
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import ProjectExecutionState
from agent.project.project_execution_state_persistence import (
    ProjectExecutionStatePersistenceError,
    ProjectExecutionStateStore,
)
from agent.workspace import WorkspaceManager


class ActivePlanSnapshotPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.project = Project("project-1", "Demo", "workspace-1")
        self.mission = Mission("mission-1", self.project.id, "Build", "Build a demo", ("works",))
        self.tasks = (
            Task("task-a", self.mission.id, self.project.id, "A", "A", ("A",)),
            Task("task-b", self.mission.id, self.project.id, "B", "B", ("B",), ("task-a",)),
            Task("task-c", self.mission.id, self.project.id, "C", "C", ("C",), ("task-b",)),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-revised",
            mission=self.mission,
            project=self.project,
            tasks=self.tasks,
        )
        self.model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(
                ProjectPhase("phase-1", 1, ("batch-1",)),
                ProjectPhase("phase-2", 2, ("batch-2",)),
            ),
            batches=(
                ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),
                ProjectBatch("batch-2", "phase-2", 1, ("task-c",)),
            ),
        )

    def _store(self, directory):
        workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(
            "project-1", "workspace-1"
        )
        return ProjectExecutionStateStore(workspace)

    def test_active_plan_snapshot_round_trips_exact_revised_model(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state, model=self.model)

            restored = store.load_active_plan_model()

            self.assertEqual(restored, self.model)
            self.assertEqual(restored.plan_id, "plan-revised")
            self.assertEqual(restored.task_graph.task_ids, ("task-a", "task-b", "task-c"))

    def test_subsequent_state_write_preserves_active_plan_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state, model=self.model)

            progressed = ProjectExecutionState(
                state.project_id,
                state.workspace_id,
                state.plan_id,
                state.status,
                state.current_phase_id,
                state.current_batch_id,
                state.active_task_id,
                state.tasks,
                state.verification_status,
                state.verification_reason,
                state.recovery_attempts + 1,
                state.replan_attempts,
                state.plan_revision_id,
                state.execution_lineage_id,
                state.active_revision,
            )
            store.save(progressed)

            self.assertEqual(store.load_active_plan_model(), self.model)

    def test_model_identity_mismatch_is_rejected_before_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state, model=self.model)
            other_plan = ProjectPlan.from_tasks(
                plan_id="other-plan",
                mission=self.mission,
                project=self.project,
                tasks=self.tasks,
            )
            other_model = ProjectExecutionModel.from_project_plan(
                plan=other_plan,
                phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
                batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b", "task-c")),),
            )

            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.save(state, model=other_model)

            self.assertEqual(store.load_active_plan_model(), self.model)

    def test_active_operation_binding_round_trips_explicit_action_request(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            binding = ProjectExecutableOperationBinding.from_model(
                model=self.model,
                workspace_id="workspace-1",
                operation_kinds={task.id: ProjectExecutableOperationKind.ACTION_EXECUTION for task in self.tasks},
                action_requests={
                    "task-b": ActionRequest(
                        "process",
                        {"executable": "dart", "arguments": ["--version"], "cwd": ".", "timeout": 30},
                    )
                },
            )
            store.save(state, model=self.model, operation_binding=binding)
            restored = store.load_active_operation_binding()
            self.assertEqual(restored, binding)
            self.assertEqual(restored.resolve(self.tasks[1]).action_request, binding.resolve(self.tasks[1]).action_request)

    def test_malformed_active_plan_snapshot_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            state = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            store.save(state, model=self.model)
            path = store._path
            document = __import__("json").loads(path.read_text(encoding="utf-8"))
            document["active_plan_snapshot"]["task_graph"]["tasks"][1]["depends_on"] = ["missing-task"]
            path.write_text(__import__("json").dumps(document), encoding="utf-8")

            with self.assertRaises(ProjectExecutionStatePersistenceError):
                store.load_active_plan_model()


if __name__ == "__main__":
    unittest.main()
