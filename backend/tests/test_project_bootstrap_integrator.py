from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agent.domain.intake import ProjectBootstrapPlan, ProjectBootstrapRequest
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_lifecycle_composer import ProjectBootstrapCompositionResult, ProjectLifecycleComposer
from agent.project.project_manager import ProjectManager
from agent.workspace import WorkspaceManager


def make_plan(*, create_workspace: bool = True) -> ProjectBootstrapPlan:
    return ProjectBootstrapPlan(
        project=ProjectBootstrapRequest(
            project_id="project-1",
            workspace_id="workspace-1",
            name="Demo",
            mission_id="mission-1",
            objective="Build the project",
        ),
        create_workspace=create_workspace,
    )


def make_state() -> ProjectLifecycleState:
    return ProjectLifecycleState(
        identity=ProjectLifecycleIdentity("project-1", "workspace-1"),
        stage=ProjectLifecycleStage.PLANNED,
    )


class FakeLifecycleComposer(ProjectLifecycleComposer):
    def __init__(self) -> None:
        pass

    def bootstrap(self, plan, state):
        result = ProjectLifecycleComposer.bootstrap(plan, state)
        return result

    def complete_bootstrap(self, state, *, succeeded):
        return ProjectLifecycleComposer.complete_bootstrap(
            state,
            succeeded=succeeded,
        )


class ProjectBootstrapIntegratorTests(unittest.TestCase):

    def _make_integrator(self, workspace_manager, project_manager):
        return ProjectBootstrapIntegrator(
            workspace_manager,
            project_manager,
            FakeLifecycleComposer(),
        )

    def test_initialize_project_honors_workspace_creation_flag(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            manager = self._make_integrator(
                WorkspaceManager(project_workspaces_root=root / "workspaces"),
                ProjectManager(base_path=str(root / "projects")),
            )

            result = manager.initialize_project(
                make_plan(create_workspace=False),
                make_state(),
            )

            self.assertTrue(result.succeeded)
            self.assertFalse(result.workspace_creation_requested)
            self.assertFalse(result.workspace_created)
            self.assertIsNone(result.workspace_path)
            self.assertTrue(result.project_initialized)
            self.assertFalse((root / "workspaces").exists())

    def test_creates_workspace_and_initializes_project(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "workspace"
            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )

            result = manager.bootstrap(
                make_plan(),
                make_state(),
                workspace_path=str(target),
            )

            self.assertTrue(result.succeeded)
            self.assertTrue(result.workspace_created)
            self.assertTrue(result.project_initialized)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(result.workspace_path, str(target.resolve()))
            self.assertTrue(target.is_dir())

    def test_existing_workspace_is_configured_without_creation(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "workspace"
            target.mkdir()
            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )

            result = manager.bootstrap(
                make_plan(create_workspace=False),
                make_state(),
                workspace_path=str(target),
            )

            self.assertTrue(result.succeeded)
            self.assertFalse(result.workspace_created)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.READY)

    def test_existing_workspace_is_not_silently_replaced(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "workspace"
            target.mkdir()
            (target / "marker.txt").write_text("keep", encoding="utf-8")
            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )

            result = manager.bootstrap(
                make_plan(),
                make_state(),
                workspace_path=str(target),
            )

            self.assertFalse(result.succeeded)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.FAILED)
            self.assertEqual(
                (target / "marker.txt").read_text(encoding="utf-8"),
                "keep",
            )

    def test_identity_mismatch_fails_before_workspace_mutation(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "workspace"
            state = ProjectLifecycleState(
                identity=ProjectLifecycleIdentity("other", "workspace-1"),
                stage=ProjectLifecycleStage.PLANNED,
            )
            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )

            with self.assertRaises(ValueError):
                manager.bootstrap(
                    make_plan(),
                    state,
                    workspace_path=str(target),
                )

            self.assertFalse(target.exists())

    def test_empty_workspace_path_fails_before_lifecycle_transition(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )

            with self.assertRaises(ValueError):
                manager.bootstrap(
                    make_plan(),
                    make_state(),
                    workspace_path="",
                )

    def test_symlink_workspace_creation_is_rejected(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            real_parent = root / "real"
            real_parent.mkdir()
            link_parent = root / "link"
            link_parent.symlink_to(real_parent, target_is_directory=True)
            target = link_parent / "workspace"

            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )

            result = manager.bootstrap(
                make_plan(),
                make_state(),
                workspace_path=str(target),
            )

            self.assertFalse(result.succeeded)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.FAILED)
            self.assertFalse((real_parent / "workspace").exists())

    def test_project_id_path_traversal_is_rejected(self):
        manager = ProjectManager(base_path=TemporaryDirectory().name)
        with self.assertRaises(ValueError):
            manager.create_project("../escape", "Unsafe")

    def test_require_ready_rejects_failed_result(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            manager = self._make_integrator(
                WorkspaceManager(),
                ProjectManager(base_path=str(root / "projects")),
            )
            result = manager.bootstrap(
                make_plan(),
                make_state(),
                workspace_path=str(root / "workspace"),
            )

            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.READY)
            self.assertIs(
                ProjectBootstrapIntegrator.require_ready(result),
                result.lifecycle_state,
            )


if __name__ == "__main__":
    unittest.main()
