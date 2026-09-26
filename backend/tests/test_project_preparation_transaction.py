import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.domain.intake import ProjectBootstrapPlan, ProjectBootstrapRequest
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.process_manager import ProcessManager
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_manager import ProjectManager
from agent.project.project_preparation_transaction import (
    ProjectPreparationTransactionError,
)
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.workspace import WorkspaceManager


class FailingProjectManager(ProjectManager):
    def initialize_bootstrap_metadata(self, *args, **kwargs):
        raise OSError("metadata write failed")


class ProjectPreparationTransactionTests(unittest.TestCase):
    def _composer(self, root: Path) -> ProjectLifecycleComposer:
        executor = ProjectLifecycleExecutor(
            ActionExecutor(ActionRegistry()),
            ProcessManager(),
            ProjectLifecycleCheckpointStore(root / "checkpoints.json"),
        )
        return ProjectLifecycleComposer(
            executor,
            ProjectLifecycleCheckpointStore(root / "checkpoints.json"),
            ProjectVerificationIntegrator(),
        )

    def _plan(self) -> ProjectBootstrapPlan:
        return ProjectBootstrapPlan(
            project=ProjectBootstrapRequest(
                project_id="project-23-1",
                workspace_id="workspace-23-1",
                name="Phase 23.1",
                mission_id="mission-23-1",
                objective="Prepare project atomically",
            ),
            create_workspace=True,
        )

    def _state(self) -> ProjectLifecycleState:
        return ProjectLifecycleState(
            identity=ProjectLifecycleIdentity(
                "project-23-1",
                "workspace-23-1",
            ),
            stage=ProjectLifecycleStage.PLANNED,
        )

    def test_success_commits_workspace_metadata_and_ready_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace_manager = WorkspaceManager(root / "workspaces")
            project_manager = ProjectManager(root / "projects")
            integrator = ProjectBootstrapIntegrator(
                workspace_manager,
                project_manager,
                self._composer(root),
            )

            result = integrator.initialize_project(
                self._plan(),
                self._state(),
            )

            self.assertTrue(result.succeeded)
            self.assertTrue(result.workspace_created)
            self.assertTrue(result.project_initialized)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.READY)
            self.assertTrue(
                workspace_manager.project_workspace_path("project-23-1").is_dir()
            )
            self.assertTrue(project_manager.exists("project-23-1"))

    def test_failure_rolls_back_workspace_and_project_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace_manager = WorkspaceManager(root / "workspaces")
            project_manager = FailingProjectManager(root / "projects")
            integrator = ProjectBootstrapIntegrator(
                workspace_manager,
                project_manager,
                self._composer(root),
            )

            result = integrator.initialize_project(
                self._plan(),
                self._state(),
            )

            self.assertFalse(result.succeeded)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.FAILED)
            self.assertFalse(
                workspace_manager.project_workspace_path("project-23-1").exists()
            )
            self.assertFalse(project_manager.exists("project-23-1"))

    def test_rollback_failure_is_not_reported_as_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace_manager = WorkspaceManager(root / "workspaces")
            project_manager = FailingProjectManager(root / "projects")
            integrator = ProjectBootstrapIntegrator(
                workspace_manager,
                project_manager,
                self._composer(root),
            )

            original_delete = workspace_manager.delete_project_workspace

            def fail_delete(*args, **kwargs):
                raise OSError("rollback failed")

            workspace_manager.delete_project_workspace = fail_delete

            with self.assertRaises(ProjectPreparationTransactionError):
                integrator.initialize_project(
                    self._plan(),
                    self._state(),
                )

            workspace_manager.delete_project_workspace = original_delete


if __name__ == "__main__":
    unittest.main()
