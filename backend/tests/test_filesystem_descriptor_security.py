import tempfile
import unittest
from pathlib import Path

from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class FileSystemDescriptorSecurityTests(unittest.TestCase):

    def _filesystem(self, workspace: Path) -> FileSystemManager:
        manager = WorkspaceManager()
        manager.set_workspace(str(workspace))
        return FileSystemManager(manager)

    def test_read_write_move_delete_and_directory_creation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            filesystem.write_text("nested/source.txt", "hello")
            self.assertEqual(
                filesystem.read_file("nested/source.txt")["content"],
                "hello",
            )

            filesystem.create_directory("created")
            self.assertTrue((root / "created").is_dir())

            filesystem.move_file("nested/source.txt", "created/moved.txt")
            self.assertFalse((root / "nested" / "source.txt").exists())
            self.assertEqual(
                (root / "created" / "moved.txt").read_text(encoding="utf-8"),
                "hello",
            )

            filesystem.delete_file("created/moved.txt")
            self.assertFalse((root / "created" / "moved.txt").exists())

    def test_parent_symlink_cannot_be_used_by_descriptor_traversal(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)
            filesystem = self._filesystem(root)

            with self.assertRaises(ValueError):
                filesystem.write_text("link/blocked.txt", "blocked")

            self.assertFalse((outside / "blocked.txt").exists())


if __name__ == "__main__":
    unittest.main()
