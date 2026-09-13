import tempfile
import unittest
from pathlib import Path

from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class FileSystemTocTouSecurityTests(unittest.TestCase):

    def _filesystem(self, workspace: Path) -> FileSystemManager:
        manager = WorkspaceManager()
        manager.set_workspace(str(workspace))
        return FileSystemManager(manager)

    def test_parent_traversal_is_rejected_without_resolution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            with self.assertRaises(ValueError):
                filesystem.write_text("nested/../outside.txt", "blocked")

            self.assertFalse((Path(temp_dir) / "outside.txt").exists())

    def test_final_symlink_is_rejected_by_descriptor_relative_read(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside.txt"
            root.mkdir()
            outside.write_text("outside", encoding="utf-8")
            (root / "link.txt").symlink_to(outside)
            filesystem = self._filesystem(root)

            with self.assertRaises(ValueError):
                filesystem.read_file("link.txt")

    def test_nested_write_uses_workspace_directory_descriptors(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            filesystem.write_text("a/b/c.txt", "safe")

            self.assertEqual(
                (root / "a" / "b" / "c.txt").read_text(encoding="utf-8"),
                "safe",
            )

    def test_directory_creation_rejects_symlinked_final_component(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)
            filesystem = self._filesystem(root)

            with self.assertRaises(ValueError):
                filesystem.create_directory("link")

            self.assertFalse((outside / "new-dir").exists())


if __name__ == "__main__":
    unittest.main()
