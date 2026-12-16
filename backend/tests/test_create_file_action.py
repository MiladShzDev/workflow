import tempfile
import unittest
from pathlib import Path

from agent.actions.create_file import CreateFileAction
from agent.actions.models import ActionRequest
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class CreateFileActionTests(unittest.TestCase):
    def _build_action(self, workspace: Path) -> CreateFileAction:
        workspace_manager = WorkspaceManager()
        workspace_manager.set_workspace(str(workspace))
        filesystem = FileSystemManager(workspace_manager)
        return CreateFileAction(filesystem)

    def test_create_file_requires_explicit_content(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            action = self._build_action(workspace)

            result = action.execute(
                ActionRequest(
                    name="create_file",
                    parameters={"path": "missing-content.txt"},
                )
            )

            self.assertFalse(result.success)
            self.assertEqual(result.message, "File content is required")
            self.assertFalse((workspace / "missing-content.txt").exists())

    def test_create_file_preserves_requested_content(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            action = self._build_action(workspace)
            requested = "MYAGENT E2E PASS"

            result = action.execute(
                ActionRequest(
                    name="create_file",
                    parameters={
                        "path": "myagent_e2e_test.txt",
                        "content": requested,
                    },
                )
            )

            self.assertTrue(result.success)
            self.assertEqual(
                (workspace / "myagent_e2e_test.txt").read_text(encoding="utf-8"),
                requested,
            )

    def test_create_file_allows_explicit_empty_content(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            action = self._build_action(workspace)

            result = action.execute(
                ActionRequest(
                    name="create_file",
                    parameters={
                        "path": "empty.txt",
                        "content": "",
                    },
                )
            )

            self.assertTrue(result.success)
            self.assertEqual(
                (workspace / "empty.txt").read_text(encoding="utf-8"),
                "",
            )


    def test_create_file_does_not_overwrite_existing_content(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            action = self._build_action(workspace)
            existing = workspace / "existing.txt"
            existing.write_text("keep existing data", encoding="utf-8")

            result = action.execute(
                ActionRequest(
                    name="create_file",
                    parameters={
                        "path": "existing.txt",
                        "content": "replacement data",
                    },
                )
            )

            self.assertFalse(result.success)
            self.assertEqual(result.data["error_code"], "TARGET_EXISTS")
            self.assertEqual(
                existing.read_text(encoding="utf-8"),
                "keep existing data",
            )

if __name__ == "__main__":
    unittest.main()
