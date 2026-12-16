import errno
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.filesystem import FileSystemManager, WorkspacePublicationConflictError
from agent.workspace import WorkspaceManager


class FileSystemManagementTests(unittest.TestCase):
    def _filesystem(self, workspace: Path) -> FileSystemManager:
        manager = WorkspaceManager()
        manager.set_workspace(str(workspace))
        return FileSystemManager(manager)

    def test_create_file_preserves_content(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)
            filesystem.create_file("hello.txt", "MYAGENT E2E PASS")
            self.assertEqual((root / "hello.txt").read_text(encoding="utf-8"), "MYAGENT E2E PASS")

    def test_create_file_write_failure_does_not_publish_partial_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            with (
                patch("agent.filesystem.os.fsync", side_effect=OSError("disk error")),
                self.assertRaises(OSError),
            ):
                filesystem.create_file("partial.txt", "content that must not appear")

            self.assertFalse((root / "partial.txt").exists())
            self.assertEqual(list(root.iterdir()), [])

    def test_write_text_failure_does_not_publish_partial_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            with (
                patch("agent.filesystem.os.fsync", side_effect=OSError("disk error")),
                self.assertRaises(OSError),
            ):
                filesystem.write_text("partial.txt", "content that must not appear")

            self.assertFalse((root / "partial.txt").exists())
            self.assertEqual(list(root.iterdir()), [])

    def test_write_text_rejects_existing_file_without_modifying_it(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            target = root / "existing.txt"
            target.write_text("original content", encoding="utf-8")
            target.chmod(0o640)
            filesystem = self._filesystem(root)

            with self.assertRaises(WorkspacePublicationConflictError):
                filesystem.write_text("existing.txt", "replacement content")

            self.assertEqual(target.read_text(encoding="utf-8"), "original content")
            self.assertEqual(target.stat().st_mode & 0o777, 0o640)

    def test_create_file_link_failure_cleans_up_temporary_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)

            with (
                patch("agent.filesystem.os.link", side_effect=OSError("publish failed")),
                self.assertRaises(OSError),
            ):
                filesystem.create_file("unpublished.txt", "complete content")

            self.assertFalse((root / "unpublished.txt").exists())
            self.assertEqual(list(root.iterdir()), [])

    def test_create_file_rejects_existing_path_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            (root / "hello.txt").write_text("original", encoding="utf-8")
            filesystem = self._filesystem(root)
            with self.assertRaises(FileExistsError):
                filesystem.create_file("hello.txt", "replacement")
            self.assertEqual((root / "hello.txt").read_text(encoding="utf-8"), "original")

    def test_create_directory_is_idempotent_for_existing_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)
            filesystem.create_directory("src/lib")
            filesystem.create_directory("src/lib")
            self.assertTrue((root / "src" / "lib").is_dir())

    def test_create_directory_rejects_existing_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            (root / "entry.txt").write_text("x", encoding="utf-8")
            filesystem = self._filesystem(root)
            with self.assertRaises(OSError):
                filesystem.create_directory("entry.txt")

    def test_delete_directory_requires_empty_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            (root / "dir").mkdir()
            (root / "dir" / "file.txt").write_text("x", encoding="utf-8")
            filesystem = self._filesystem(root)
            with self.assertRaises(OSError):
                filesystem.delete_directory("dir")
            self.assertTrue((root / "dir").exists())

    def test_delete_directory_cannot_delete_workspace_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            filesystem = self._filesystem(root)
            with self.assertRaises(ValueError):
                filesystem.delete_directory(".")
            self.assertTrue(root.exists())

    def test_move_supports_directories_inside_workspace(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            (root / "old").mkdir()
            (root / "old" / "file.txt").write_text("x", encoding="utf-8")
            filesystem = self._filesystem(root)
            filesystem.move_file("old", "new")
            self.assertFalse((root / "old").exists())
            self.assertEqual((root / "new" / "file.txt").read_text(encoding="utf-8"), "x")

    def test_move_rejects_existing_destination_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            source = root / "source.txt"
            destination = root / "destination.txt"
            source.write_text("source content", encoding="utf-8")
            destination.write_text("destination content", encoding="utf-8")
            filesystem = self._filesystem(root)

            with self.assertRaises(FileExistsError):
                filesystem.move_file("source.txt", "destination.txt")

            self.assertEqual(source.read_text(encoding="utf-8"), "source content")
            self.assertEqual(destination.read_text(encoding="utf-8"), "destination content")

    def test_move_fails_closed_when_native_primitive_is_unavailable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            source = root / "source.txt"
            destination = root / "destination.txt"
            source.write_text("source content", encoding="utf-8")
            destination.write_text("destination content", encoding="utf-8")
            filesystem = self._filesystem(root)

            with (
                patch("agent.filesystem.sys.platform", "darwin"),
                patch("agent.filesystem.ctypes.CDLL", return_value=object()),
                self.assertRaises(OSError) as context,
            ):
                filesystem.move_file("source.txt", "destination.txt")

            self.assertEqual(context.exception.errno, errno.ENOTSUP)

            self.assertEqual(source.read_text(encoding="utf-8"), "source content")
            self.assertEqual(destination.read_text(encoding="utf-8"), "destination content")

    def test_move_rejects_existing_destination_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            root.mkdir()
            (root / "source.txt").write_text("source content", encoding="utf-8")
            (root / "destination").mkdir()
            filesystem = self._filesystem(root)

            with self.assertRaises(FileExistsError):
                filesystem.move_file("source.txt", "destination")

            self.assertTrue((root / "source.txt").exists())
            self.assertTrue((root / "destination").is_dir())

    def test_move_rejects_destination_through_symlink(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "source.txt").write_text("x", encoding="utf-8")
            (root / "link").symlink_to(outside, target_is_directory=True)
            filesystem = self._filesystem(root)
            with self.assertRaises(ValueError):
                filesystem.move_file("source.txt", "link/new.txt")
            self.assertTrue((root / "source.txt").exists())
            self.assertFalse((outside / "new.txt").exists())


if __name__ == "__main__":
    unittest.main()
