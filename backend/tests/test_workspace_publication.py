import ctypes
import errno
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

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

            expected = "سلام".encode()
            self.assertEqual((root / "nested" / "result.txt").read_bytes(), expected)
            self.assertEqual(result["size"], len(expected))
            self.assertEqual(result["sha256"], hashlib.sha256(expected).hexdigest())

    def test_publish_text_rejects_payload_over_one_mib_before_workspace_mutation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            filesystem = self._filesystem(root)

            with self.assertRaisesRegex(ValueError, "1 MiB"):
                filesystem.publish_text(
                    "nested/result.txt",
                    "x" * (filesystem.MAX_PUBLISH_BYTES + 1),
                )

            self.assertFalse((root / "nested").exists())

    def test_publish_text_uses_bounded_write_syscalls(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            filesystem = self._filesystem(root)
            real_write = os.write
            observed_sizes = []

            def recording_write(descriptor, payload):
                observed_sizes.append(len(payload))
                return real_write(descriptor, payload)

            content = "x" * (filesystem.WRITE_CHUNK_BYTES * 2 + 17)
            with patch("agent.filesystem.os.write", side_effect=recording_write):
                filesystem.publish_text("result.txt", content)

            self.assertEqual((root / "result.txt").read_text(encoding="utf-8"), content)
            self.assertTrue(observed_sizes)
            self.assertLessEqual(max(observed_sizes), filesystem.WRITE_CHUNK_BYTES)

    def test_deadline_expiry_between_write_chunks_cleans_temporary_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            filesystem = self._filesystem(root)
            content = "x" * (filesystem.WRITE_CHUNK_BYTES * 2)

            step_count = 0

            def mutation_step(mutation):
                nonlocal step_count
                step_count += 1
                if step_count == 3:
                    raise TimeoutError("deadline elapsed")
                return mutation()

            with (
                patch(
                    "agent.filesystem.ProcessManager.run_current_mutation_step",
                    side_effect=mutation_step,
                ),
                self.assertRaisesRegex(TimeoutError, "deadline elapsed"),
            ):
                filesystem.publish_text("result.txt", content)

            self.assertFalse((root / "result.txt").exists())
            self.assertEqual(list(root.glob(".myagent-publish-*.tmp")), [])

    def test_delete_directory_rejects_expired_mutation_before_rmdir(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "nested"
            target.mkdir()
            filesystem = self._filesystem(root)

            with (
                patch(
                    "agent.filesystem.ProcessManager.run_current_mutation_step",
                    side_effect=TimeoutError("deadline elapsed"),
                ) as checkpoint,
                self.assertRaisesRegex(TimeoutError, "deadline elapsed"),
            ):
                filesystem.delete_directory("nested")

            checkpoint.assert_called_once()
            self.assertTrue(target.is_dir())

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


class WorkspaceAtomicRenamePlatformTests(unittest.TestCase):
    @staticmethod
    def _filesystem(root: Path) -> FileSystemManager:
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        return FileSystemManager(workspace)

    @staticmethod
    def _native_function(result=0, error=0):
        class NativeFunction:
            argtypes = None
            restype = None

            def __call__(self, *args):
                ctypes.set_errno(error)
                self.args = args
                return result

        return NativeFunction()

    def test_macos_uses_renameatx_np_exclusive_flag(self):
        native = self._native_function()
        library = SimpleNamespace(renameatx_np=native)
        with (
            patch("agent.filesystem.sys.platform", "darwin"),
            patch("agent.filesystem.ctypes.CDLL", return_value=library),
            patch("agent.filesystem.ProcessManager.run_current_mutation_step", side_effect=lambda mutation: mutation()),
        ):
            FileSystemManager._rename_no_replace("source", "target", 10, 11, "target")

        self.assertEqual(native.args[-1], 4)

    def test_linux_uses_renameat2_no_replace_flag(self):
        native = self._native_function()
        library = SimpleNamespace(renameat2=native)
        with (
            patch("agent.filesystem.sys.platform", "linux"),
            patch("agent.filesystem.ctypes.CDLL", return_value=library),
            patch("agent.filesystem.ProcessManager.run_current_mutation_step", side_effect=lambda mutation: mutation()),
        ):
            FileSystemManager._rename_no_replace("source", "target", 10, 11, "target")

        self.assertEqual(native.args[-1], 1)

    def test_unsupported_platform_fails_closed_without_portable_rename_fallback(self):
        with (
            patch("agent.filesystem.sys.platform", "win32"),
            patch("agent.filesystem.os.rename") as rename,
            self.assertRaises(OSError) as context,
        ):
            FileSystemManager._rename_no_replace("source", "target", 10, 11, "target")

        self.assertEqual(context.exception.errno, errno.ENOTSUP)
        rename.assert_not_called()

    def test_missing_native_primitive_fails_closed_without_rename_fallback(self):
        with (
            patch("agent.filesystem.sys.platform", "darwin"),
            patch("agent.filesystem.ctypes.CDLL", return_value=SimpleNamespace()),
            patch("agent.filesystem.os.rename") as rename,
            self.assertRaises(OSError) as context,
        ):
            FileSystemManager._rename_no_replace("source", "target", 10, 11, "target")

        self.assertEqual(context.exception.errno, errno.ENOTSUP)
        rename.assert_not_called()

    def test_filesystem_rejecting_exclusive_flag_fails_closed_without_fallback(self):
        native = self._native_function(result=-1, error=errno.EOPNOTSUPP)
        library = SimpleNamespace(renameatx_np=native)
        with (
            patch("agent.filesystem.sys.platform", "darwin"),
            patch("agent.filesystem.ctypes.CDLL", return_value=library),
            patch("agent.filesystem.ProcessManager.run_current_mutation_step", side_effect=lambda mutation: mutation()),
            patch("agent.filesystem.os.rename") as rename,
            self.assertRaises(OSError) as context,
        ):
            FileSystemManager._rename_no_replace("source", "target", 10, 11, "target")

        self.assertEqual(context.exception.errno, errno.EOPNOTSUPP)
        rename.assert_not_called()

    def test_native_destination_conflict_is_reported_without_replacement(self):
        native = self._native_function(result=-1, error=errno.EEXIST)
        library = SimpleNamespace(renameatx_np=native)
        with (
            patch("agent.filesystem.sys.platform", "darwin"),
            patch("agent.filesystem.ctypes.CDLL", return_value=library),
            patch("agent.filesystem.ProcessManager.run_current_mutation_step", side_effect=lambda mutation: mutation()),
            self.assertRaises(FileExistsError),
        ):
            FileSystemManager._rename_no_replace("source", "target", 10, 11, "target")

    def test_move_file_uses_native_atomic_rename_on_supported_platforms(self):
        if sys.platform not in {"linux", "darwin"}:
            self.skipTest("native atomic no-replace rename is supported only on Linux/macOS")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.txt"
            destination = root / "destination.txt"
            source.write_text("source", encoding="utf-8")
            filesystem = self._filesystem(root)

            filesystem.move_file("source.txt", "destination.txt")

            self.assertFalse(source.exists())
            self.assertEqual(destination.read_text(encoding="utf-8"), "source")

    def test_move_file_preserves_existing_destination_on_supported_platforms(self):
        if sys.platform not in {"linux", "darwin"}:
            self.skipTest("native atomic no-replace rename is supported only on Linux/macOS")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.txt"
            destination = root / "destination.txt"
            source.write_text("source", encoding="utf-8")
            destination.write_text("user", encoding="utf-8")
            filesystem = WorkspacePublicationTests()._filesystem(root)

            with self.assertRaises(FileExistsError):
                filesystem.move_file("source.txt", "destination.txt")

            self.assertEqual(source.read_text(encoding="utf-8"), "source")
            self.assertEqual(destination.read_text(encoding="utf-8"), "user")


if __name__ == "__main__":
    unittest.main()
