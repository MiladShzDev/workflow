import tempfile
import unittest
from pathlib import Path

from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class FileSystemSymlinkSecurityTests(unittest.TestCase):

    def _filesystem(self, workspace: Path) -> FileSystemManager:
        manager = WorkspaceManager()
        manager.set_workspace(str(workspace))
        return FileSystemManager(manager)

    def test_existing_symlink_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside.txt"
            root.mkdir()
            outside.write_text("outside", encoding="utf-8")
            (root / "link.txt").symlink_to(outside)

            filesystem = self._filesystem(root)

            with self.assertRaises(ValueError):
                filesystem.read_file("link.txt")

    def test_symlink_parent_is_rejected_for_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)

            filesystem = self._filesystem(root)

            with self.assertRaises(ValueError):
                filesystem.write_text("link/file.txt", "blocked")

            self.assertFalse((outside / "file.txt").exists())

    def test_regular_workspace_file_can_still_be_written(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            filesystem.write_text("nested/file.txt", "ok")

            self.assertEqual(
                (root / "nested" / "file.txt").read_text(encoding="utf-8"),
                "ok",
            )


if __name__ == "__main__":
    unittest.main()
