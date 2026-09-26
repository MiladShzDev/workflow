import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionResult
from agent.domain.intake import ProjectBootstrapPlan, ProjectBootstrapRequest
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.verification import VerificationInput
from agent.filesystem import FileSystemManager
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.workspace import WorkspaceManager


class FakeActionExecutor(ActionExecutor):
    def __init__(self):
        self.requests = []

    def execute(self, request):
        self.requests.append(request)
        return ActionResult(True, "ok", {"return_code": 0})


class FakeVerificationIntegrator(ProjectVerificationIntegrator):
    def __init__(self):
        pass

    def verify(self, state, task, verification):
        self.calls = (state, task, verification)
        return "verified-by-existing-boundary"


class ProjectLifecycleComposerTests(unittest.TestCase):
    def _identity(self):
        return ProjectLifecycleIdentity("project-1", "workspace-1")

    def _composer(self, checkpoint_path):
        process_manager = ProcessManager()
        action_executor = FakeActionExecutor()
        checkpoint_store = ProjectLifecycleCheckpointStore(checkpoint_path)
        executor = ProjectLifecycleExecutor(action_executor, process_manager, checkpoint_store)
        verifier = FakeVerificationIntegrator()
        composer = ProjectLifecycleComposer(
            executor,
            ProjectLifecycleCheckpointStore(checkpoint_path),
            verifier,
        )
        return composer, action_executor, verifier

    def _ready_state(self):
        return ProjectLifecycleState(self._identity(), ProjectLifecycleStage.READY)

    def test_bootstrap_is_explicit_external_boundary(self):
        plan = ProjectBootstrapPlan(
            ProjectBootstrapRequest("project-1", "workspace-1", "Demo", "mission-1", "Build it")
        )
        state = ProjectLifecycleState(self._identity(), ProjectLifecycleStage.PLANNED)
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._composer(Path(directory) / "checkpoints.json")
            result = composer.bootstrap(plan, state)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.BOOTSTRAPPING)
            self.assertEqual(
                composer.complete_bootstrap(result.lifecycle_state, succeeded=True).stage,
                ProjectLifecycleStage.READY,
            )

    def test_bootstrap_does_not_create_workspace(self):
        plan = ProjectBootstrapPlan(
            ProjectBootstrapRequest("project-1", "workspace-1", "Demo", "mission-1", "Build it"),
            create_workspace=True,
        )
        state = ProjectLifecycleState(self._identity(), ProjectLifecycleStage.PLANNED)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "not-created"
            composer, _, _ = self._composer(Path(directory) / "checkpoints.json")
            composer.bootstrap(plan, state)
            self.assertFalse(target.exists())

    def test_execute_delegates_to_existing_executor(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, action_executor, _ = self._composer(Path(directory) / "checkpoints.json")
            result = composer.execute(self._ready_state(), ProjectLifecycleOperation.TEST, "op-1")
            self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(action_executor.requests[0].parameters["arguments"], ["test"])


    def test_resume_delegates_to_existing_executor(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint_path = Path(directory) / "checkpoints.json"
            composer, action_executor, _ = self._composer(checkpoint_path)
            identity = self._identity()
            composer.save_checkpoint(
                ProjectLifecycleCheckpoint(
                    identity=identity,
                    operation=ProjectLifecycleOperation.TEST,
                    operation_id="op-resume",
                    stage=ProjectLifecycleStage.PAUSED,
                    step_index=0,
                    total_steps=1,
                    resume_token="operation:op-resume",
                ),
                identity,
            )
            state = ProjectLifecycleState(
                identity,
                ProjectLifecycleStage.PAUSED,
                ProjectLifecycleOperation.TEST,
                "op-resume",
            )
            result = composer.resume(state, "op-resume")
            self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(action_executor.requests[0].parameters["arguments"], ["test"])

    def test_checkpoint_persistence_is_explicit_and_identity_scoped(self):
        checkpoint = ProjectLifecycleCheckpoint(
            identity=self._identity(),
            operation=ProjectLifecycleOperation.TEST,
            operation_id="op-1",
            stage=ProjectLifecycleStage.TESTING,
            step_index=1,
            total_steps=2,
            resume_token="resume-1",
        )
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._composer(Path(directory) / "checkpoints.json")
            composer.save_checkpoint(checkpoint, self._identity())
            self.assertEqual(composer.load_checkpoint(self._identity()), checkpoint)
            self.assertIsNone(composer.load_checkpoint(ProjectLifecycleIdentity("project-2", "workspace-1")))

    def test_checkpoint_identity_mismatch_is_rejected(self):
        checkpoint = ProjectLifecycleCheckpoint(
            identity=self._identity(),
            operation=ProjectLifecycleOperation.TEST,
            operation_id="op-1",
            stage=ProjectLifecycleStage.TESTING,
            step_index=0,
            total_steps=1,
            resume_token="resume-1",
        )
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._composer(Path(directory) / "checkpoints.json")
            with self.assertRaises(ValueError):
                composer.save_checkpoint(checkpoint, ProjectLifecycleIdentity("project-2", "workspace-1"))

    def test_artifact_registration_delegates_to_artifact_manager(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            filesystem = FileSystemManager(workspace)
            Path(directory, "build.txt").write_text("artifact", encoding="utf-8")
            manager = ArtifactManager(self._identity(), filesystem)
            with tempfile.TemporaryDirectory() as storage:
                composer, _, _ = self._composer(Path(storage) / "checkpoints.json")
                artifact = composer.register_artifact(
                    manager, self._identity(), "artifact-1", "op-1", ProjectArtifactKind.LOG, "build.txt"
                )
            self.assertEqual(artifact.artifact_id, "artifact-1")

    def test_artifact_identity_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            manager = ArtifactManager(ProjectLifecycleIdentity("project-2", "workspace-1"), FileSystemManager(workspace))
            with self.assertRaises(ValueError):
                ProjectLifecycleComposer.register_artifact(
                    manager, self._identity(), "artifact-1", "op-1", ProjectArtifactKind.LOG, "build.txt"
                )

    def test_verification_delegates_to_existing_integrator(self):
        from agent.domain.models import Task
        task = Task(
            id="task-1", mission_id="mission-1", project_id="project-1",
            title="Task", description="Verify", acceptance_criteria=("pass",),
        )
        verification = VerificationInput.from_task(task, ())
        with tempfile.TemporaryDirectory() as directory:
            composer, _, verifier = self._composer(Path(directory) / "checkpoints.json")
            result = composer.verify(self._ready_state(), task, verification)
            self.assertEqual(result, "verified-by-existing-boundary")
            self.assertEqual(verifier.calls[1], task)

if __name__ == "__main__": unittest.main()
