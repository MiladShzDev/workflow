import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_project_lifecycle import SoftwareFactoryProjectLifecycleResult
from agent.domain.software_factory_verification import SoftwareFactoryVerificationResult
from agent.domain.verification import VerificationEvidence, VerificationResult, VerificationStatus
from agent.filesystem import FileSystemManager
from agent.project.project_lifecycle_composer import ProjectOperationResult
from agent.workspace import WorkspaceManager


class SoftwareFactoryArtifactBoundaryTests(unittest.TestCase):
    def _fixture(self, *, status=VerificationStatus.VERIFIED):
        mission = Mission("mission-1", "project-1", "Build", "Build a project", ("tests pass",))
        project = Project("project-1", "Demo", "workspace-1")
        task = Task("task-1", mission.id, project.id, "Implement", "Implement", ("tests pass",))
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1", mission=mission, project=project, tasks=(task,)
        )
        stages = (
            SoftwareFactoryStageResult(SoftwareFactoryStage.MISSION, mission.id, project.id, None, True),
            SoftwareFactoryStageResult(SoftwareFactoryStage.PROJECT, mission.id, project.id, None, True),
            SoftwareFactoryStageResult(SoftwareFactoryStage.TASK_GRAPH, mission.id, project.id, task.id, True),
            SoftwareFactoryStageResult(SoftwareFactoryStage.ROUTING, mission.id, project.id, task.id, True),
            SoftwareFactoryStageResult(SoftwareFactoryStage.PROVIDER_EXECUTION, mission.id, project.id, task.id, True),
            SoftwareFactoryStageResult(SoftwareFactoryStage.ACTION_EXECUTION, mission.id, project.id, task.id, True),
            SoftwareFactoryStageResult(SoftwareFactoryStage.PROJECT_LIFECYCLE, mission.id, project.id, task.id, True),
        )
        run = SoftwareFactoryRun("run-1", mission, project, plan, stages)

        operation = object.__new__(ProjectOperationResult)
        object.__setattr__(operation, "operation", ProjectLifecycleOperation.TEST)
        object.__setattr__(operation, "operation_id", "operation-1")
        object.__setattr__(
            operation,
            "state",
            ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
        )

        lifecycle = object.__new__(SoftwareFactoryProjectLifecycleResult)
        object.__setattr__(lifecycle, "run", run)
        object.__setattr__(lifecycle, "task", task)
        object.__setattr__(lifecycle, "action_execution", object.__new__(object))
        object.__setattr__(lifecycle, "operation", operation)

        verification = VerificationResult(
            status=status,
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            acceptance_criteria=task.acceptance_criteria,
            evidence=(VerificationEvidence("tests pass", True, "test-run"),),
            terminal_reason="all_acceptance_criteria_satisfied",
        )
        verification_stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.VERIFICATION,
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            success=status is VerificationStatus.VERIFIED,
            reason=verification.terminal_reason,
            recoverable=status is VerificationStatus.FAILED,
        )
        verification_run = run.append_stage(verification_stage)
        composed = SoftwareFactoryVerificationResult(
            run=verification_run,
            task=task,
            lifecycle=lifecycle,
            verification=verification,
        )
        return project, task, composed

    def _manager(self, root: Path, project: Project) -> ArtifactManager:
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        return ArtifactManager(
            ProjectLifecycleIdentity(project.id, project.workspace_id),
            FileSystemManager(workspace),
        )

    def test_registers_real_workspace_metadata_and_appends_artifact_stage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            content = b"test-report"
            (root / "reports").mkdir()
            (root / "reports" / "result.xml").write_bytes(content)
            project, task, verification = self._fixture()

            result = SoftwareFactoryArtifactBoundary(self._manager(root, project)).register_artifact(
                verification=verification,
                task=task,
                artifact_id="report-1",
                kind=ProjectArtifactKind.TEST_REPORT,
                relative_path="reports/result.xml",
            )

            self.assertTrue(result.run.stages[-1].success)
            self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.ARTIFACT)
            self.assertEqual(result.artifact.artifact_id, "report-1")
            self.assertEqual(result.artifact.operation_id, "operation-1")
            self.assertEqual(result.artifact.byte_size, len(content))
            self.assertEqual(result.artifact.sha256, hashlib.sha256(content).hexdigest())
            self.assertEqual(result.run.artifacts, (result.artifact,))
            self.assertIsNone(result.run.terminal_status)

    def test_registered_json_artifact_is_validated_before_registration(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "result.json").write_text('{"ok": true}', encoding="utf-8")
            project, task, verification = self._fixture()
            manager = self._manager(root, project)

            result = SoftwareFactoryArtifactBoundary(manager).register_artifact(
                verification=verification,
                task=task,
                artifact_id="json-result",
                kind=ProjectArtifactKind.SOURCE,
                relative_path="result.json",
            )

            self.assertTrue(result.run.stages[-1].success)
            self.assertEqual(result.artifact.byte_size, len(b'{"ok": true}'))
            self.assertEqual(
                result.artifact.sha256,
                hashlib.sha256(b'{"ok": true}').hexdigest(),
            )
            self.assertEqual(manager.get("json-result"), result.artifact)

    def test_invalid_registered_json_fails_artifact_stage_without_registration(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "result.json").write_text("{invalid json", encoding="utf-8")
            project, task, verification = self._fixture()
            manager = self._manager(root, project)

            result = SoftwareFactoryArtifactBoundary(manager).register_artifact(
                verification=verification,
                task=task,
                artifact_id="invalid-json-result",
                kind=ProjectArtifactKind.SOURCE,
                relative_path="result.json",
            )

            self.assertFalse(result.run.stages[-1].success)
            self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.ARTIFACT)
            self.assertEqual(
                result.run.terminal_status,
                SoftwareFactoryTerminalStatus.FAILED,
            )
            self.assertIsNone(result.artifact)
            self.assertEqual(manager.list(), ())

    def test_requires_successful_verification(self):
        project, task, verification = self._fixture(status=VerificationStatus.FAILED)
        failed_run = SoftwareFactoryRun(
            verification.run.run_id,
            verification.run.mission,
            verification.run.project,
            verification.run.project_plan,
            verification.run.stages[:-1] + (
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.VERIFICATION,
                    task.mission_id,
                    task.project_id,
                    task.id,
                    False,
                    None,
                    "acceptance_criterion_failed",
                    True,
                ),
            ),
        )
        failed = SoftwareFactoryVerificationResult(
            run=failed_run,
            task=task,
            lifecycle=verification.lifecycle,
            verification=verification.verification,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "report.xml").write_text("report", encoding="utf-8")
            manager = self._manager(root, project)
            with self.assertRaises(ValueError):
                SoftwareFactoryArtifactBoundary(manager).register_artifact(
                    verification=failed,
                    task=task,
                    artifact_id="report",
                    kind=ProjectArtifactKind.TEST_REPORT,
                    relative_path="report.xml",
                )
            self.assertEqual(manager.list(), ())

    def test_missing_artifact_is_terminal_artifact_failure(self):
        project, task, verification = self._fixture()
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = self._manager(Path(temp_dir), project)
            result = SoftwareFactoryArtifactBoundary(manager).register_artifact(
                verification=verification,
                task=task,
                artifact_id="missing",
                kind=ProjectArtifactKind.OTHER,
                relative_path="missing.txt",
            )
            self.assertFalse(result.run.stages[-1].success)
            self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.ARTIFACT)
            self.assertEqual(
                result.run.terminal_status,
                SoftwareFactoryTerminalStatus.FAILED,
            )
            self.assertIsNone(result.artifact)
            self.assertEqual(manager.list(), ())

    def test_identity_mismatch_is_rejected_before_registration(self):
        project, task, verification = self._fixture()
        other_project = Project("project-2", "Other", "workspace-2")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "report.xml").write_text("report", encoding="utf-8")
            manager = self._manager(root, other_project)
            with self.assertRaises(ValueError):
                SoftwareFactoryArtifactBoundary(manager).register_artifact(
                    verification=verification,
                    task=task,
                    artifact_id="report",
                    kind=ProjectArtifactKind.TEST_REPORT,
                    relative_path="report.xml",
                )
            self.assertEqual(manager.list(), ())

    def test_result_is_immutable_and_preserves_artifact_identity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "report.xml").write_text("report", encoding="utf-8")
            project, task, verification = self._fixture()
            result = SoftwareFactoryArtifactBoundary(self._manager(root, project)).register_artifact(
                verification=verification,
                task=task,
                artifact_id="report",
                kind=ProjectArtifactKind.TEST_REPORT,
                relative_path="report.xml",
            )
            with self.assertRaises(AttributeError):
                result.artifact = None
            self.assertEqual(result.artifact.identity.project_id, task.project_id)


if __name__ == "__main__":
    unittest.main()
