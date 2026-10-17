import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.actions.write_file import WriteFileAction
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class WriteFileActionPublicationErrorTests(unittest.TestCase):
    def _build_action(self, workspace: Path) -> WriteFileAction:
        workspace_manager = WorkspaceManager()
        workspace_manager.set_workspace(str(workspace))
        return WriteFileAction(FileSystemManager(workspace_manager))

    def test_matching_digest_reports_unsupported_atomic_cas_and_preserves_file(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            existing = workspace / "existing.txt"
            existing.write_text("prior content", encoding="utf-8")
            action = self._build_action(workspace)

            result = action.execute(ActionRequest(
                name="write_file",
                parameters={
                    "path": "existing.txt",
                    "content": "replacement",
                    "expected_prior_sha256": hashlib.sha256(b"prior content").hexdigest(),
                },
            ))

            self.assertFalse(result.success)
            self.assertEqual(result.data["error_code"], "UNSUPPORTED_ATOMIC_CAS")
            self.assertEqual(existing.read_text(encoding="utf-8"), "prior content")

    def test_digest_mismatch_has_stable_precondition_error_code(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            existing = workspace / "existing.txt"
            existing.write_text("current content", encoding="utf-8")
            action = self._build_action(workspace)

            result = action.execute(ActionRequest(
                name="write_file",
                parameters={
                    "path": "existing.txt",
                    "content": "replacement",
                    "expected_prior_sha256": hashlib.sha256(b"different content").hexdigest(),
                },
            ))

            self.assertFalse(result.success)
            self.assertEqual(result.data["error_code"], "PRECONDITION_FAILED")
            self.assertEqual(existing.read_text(encoding="utf-8"), "current content")

    def test_missing_expected_target_has_stable_error_code(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            action = self._build_action(workspace)

            result = action.execute(ActionRequest(
                name="write_file",
                parameters={
                    "path": "missing.txt",
                    "content": "replacement",
                    "expected_prior_sha256": hashlib.sha256(b"prior content").hexdigest(),
                },
            ))

            self.assertFalse(result.success)
            self.assertEqual(result.data["error_code"], "TARGET_MISSING")
            self.assertFalse((workspace / "missing.txt").exists())


if __name__ == "__main__":
    unittest.main()
