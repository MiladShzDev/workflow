import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.filesystem import FileSystemManager, WorkspacePublicationConflictError
from agent.workspace import WorkspaceManager


class WorkspacePublicationTests(unittest.TestCase):
    def _filesystem(self, root: Path) -> FileSystemManager:
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        return FileSystemManager(workspace)

    def test_publish_text_creates_missing_target_and_returns_fingerprint(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            filesystem = self._filesystem(root)

            result = filesystem.publish_text("nested/result.txt", "سلام")

            expected = "سلام".encode("utf-8")
            self.assertEqual((root / "nested" / "result.txt").read_bytes(), expected)
            self.assertEqual(result["size"], len(expected))
            self.assertEqual(result["sha256"], hashlib.sha256(expected).hexdigest())

    def test_existing_target_without_expected_prior_state_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "result.txt"
            target.write_text("user content", encoding="utf-8")
            filesystem = self._filesystem(root)

            with self.assertRaisesRegex(WorkspacePublicationConflictError, "target already exists") as context:
                filesystem.publish_text("result.txt", "agent content")
            self.assertEqual(context.exception.code, "TARGET_EXISTS")

            self.assertEqual(target.read_text(encoding="utf-8"), "user content")

    def test_stale_expected_prior_fingerprint_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "result.txt"
            target.write_text("newer user content", encoding="utf-8")
            filesystem = self._filesystem(root)

            stale_sha = hashlib.sha256(b"older content").hexdigest()
            with self.assertRaisesRegex(WorkspacePublicationConflictError, "fingerprint changed") as context:
                filesystem.publish_text(
                    "result.txt",
                    "agent content",
                    expected_prior_sha256=stale_sha,
                )
            self.assertEqual(context.exception.code, "PRECONDITION_FAILED")

            self.assertEqual(target.read_text(encoding="utf-8"), "newer user content")

    def test_matching_prior_fingerprint_still_fails_closed_without_atomic_cas(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "result.txt"
            target.write_text("expected content", encoding="utf-8")
            filesystem = self._filesystem(root)
            expected_sha = hashlib.sha256(b"expected content").hexdigest()

            with self.assertRaisesRegex(WorkspacePublicationConflictError, "atomic compare-and-swap") as context:
                filesystem.publish_text(
                    "result.txt",
                    "agent content",
                    expected_prior_sha256=expected_sha,
                )
            self.assertEqual(context.exception.code, "UNSUPPORTED_ATOMIC_CAS")

            self.assertEqual(target.read_text(encoding="utf-8"), "expected content")

    def test_expected_prior_fingerprint_for_missing_target_is_a_conflict(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            filesystem = self._filesystem(root)

            with self.assertRaisesRegex(WorkspacePublicationConflictError, "expected prior file is missing") as context:
                filesystem.publish_text(
                    "missing.txt",
                    "agent content",
                    expected_prior_sha256=hashlib.sha256(b"prior").hexdigest(),
                )
            self.assertEqual(context.exception.code, "TARGET_MISSING")

            self.assertFalse((root / "missing.txt").exists())


if __name__ == "__main__":
    unittest.main()
