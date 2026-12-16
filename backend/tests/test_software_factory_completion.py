import tempfile
import unittest
from pathlib import Path

from agent.domain.project_artifact import ProjectArtifactKind
from agent.domain.software_factory import SoftwareFactoryStage
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_completion import SoftwareFactoryCompletionBoundary
from agent.filesystem import FileSystemManager
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.workspace import WorkspaceManager
from agent.domain.project_artifact import ArtifactManager
from tests.test_software_factory_artifact import SoftwareFactoryArtifactBoundaryTests


class SoftwareFactoryCompletionBoundaryTests(unittest.TestCase):
    def _artifact_result(self, root: Path):
        fixture = SoftwareFactoryArtifactBoundaryTests()
        project, task, verification = fixture._fixture()
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        manager = ArtifactManager(
            ProjectLifecycleIdentity(project.id, project.workspace_id),
            FileSystemManager(workspace),
        )
        result = SoftwareFactoryArtifactBoundary(manager).register_artifact(
            verification=verification,
            task=task,
            artifact_id="report-1",
            kind=ProjectArtifactKind.TEST_REPORT,
            relative_path="report.xml",
        )
        return task, result

    def test_admits_successful_artifact_to_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.xml").write_text("report", encoding="utf-8")
            task, artifact_result = self._artifact_result(root)
            result = SoftwareFactoryCompletionBoundary().complete(
                artifact_result=artifact_result,
                task=task,
            )
            self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.COMPLETION)
            self.assertTrue(result.run.stages[-1].success)
            self.assertEqual(result.run.terminal_status.value, "completed")
            self.assertEqual(result.artifact_result, artifact_result)

    def test_rejects_missing_artifact_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task, artifact_result = self._artifact_result(Path(directory))
            self.assertIsNone(artifact_result.artifact)
            with self.assertRaises(ValueError):
                SoftwareFactoryCompletionBoundary().complete(
                    artifact_result=artifact_result,
                    task=task,
                )

    def test_result_is_immutable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.xml").write_text("report", encoding="utf-8")
            task, artifact_result = self._artifact_result(root)
            result = SoftwareFactoryCompletionBoundary().complete(
                artifact_result=artifact_result,
                task=task,
            )
            with self.assertRaises(AttributeError):
                result.run = artifact_result.run


if __name__ == "__main__":
    unittest.main()
