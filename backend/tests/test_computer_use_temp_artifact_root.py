import os
import tempfile
import time
import unittest
from pathlib import Path

from agent.computer_use.temp_artifact_root import ManagedTempArtifactRoot, fcntl


@unittest.skipIf(fcntl is None, "cross-process advisory locks require POSIX")
class ManagedTempArtifactRootTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name) / "stable-root"

    def tearDown(self):
        self.temp.cleanup()

    def make_expired_run(self, name="run-orphan"):
        run = self.base / name
        run.mkdir(parents=True, mode=0o700)
        lock_file = run / ".owner.lock"
        lock_file.touch(mode=0o600)
        artifact = run / ("a" * 64 + ".payload")
        artifact.write_bytes(b"expired")
        artifact.chmod(0o600)
        old = 1_000_000_000
        os.utime(lock_file, (old, old))
        os.utime(artifact, (old, old))
        os.utime(run, (old, old))
        return run, artifact

    def test_startup_removes_only_expired_orphan_artifacts(self):
        run, artifact = self.make_expired_run()

        manager = ManagedTempArtifactRoot(
            self.base, ttl_seconds=30, allowed_suffixes={".payload"}
        )
        try:
            self.assertEqual(manager.recovered_files, 1)
            self.assertFalse(artifact.exists())
            self.assertFalse(run.exists())
        finally:
            manager.close()

    def test_startup_waits_for_fresh_owner_lock_before_recovery(self):
        run, artifact = self.make_expired_run()
        now = time.time()
        os.utime(run / ".owner.lock", (now, now))

        manager = ManagedTempArtifactRoot(
            self.base, ttl_seconds=30, allowed_suffixes={".payload"}
        )
        try:
            self.assertTrue(artifact.exists())
            self.assertEqual(manager.recovered_files, 0)
        finally:
            manager.close()

    def test_startup_does_not_remove_artifacts_owned_by_live_process(self):
        first = ManagedTempArtifactRoot(
            self.base, ttl_seconds=30, allowed_suffixes={".payload"}
        )
        artifact = first.path / ("b" * 64 + ".payload")
        artifact.write_bytes(b"still-owned")
        artifact.chmod(0o600)
        old = 1_000_000_000
        os.utime(artifact, (old, old))
        os.utime(first.path / ".owner.lock", (old, old))

        second = ManagedTempArtifactRoot(
            self.base, ttl_seconds=30, allowed_suffixes={".payload"}
        )
        try:
            self.assertTrue(artifact.exists())
            self.assertEqual(second.recovered_files, 0)
        finally:
            second.close()
            artifact.unlink()
            first.close()

    def test_unknown_files_and_symlinked_run_directories_are_left_untouched(self):
        run, _ = self.make_expired_run()
        unknown = run / "unexpected.data"
        unknown.write_bytes(b"do not delete")
        unknown.chmod(0o600)
        old = 1_000_000_000
        os.utime(unknown, (old, old))
        os.utime(run, (old, old))

        external = Path(self.temp.name) / "external"
        external.mkdir()
        (external / ".owner.lock").touch()
        linked = self.base / "run-linked"
        linked.symlink_to(external, target_is_directory=True)

        manager = ManagedTempArtifactRoot(
            self.base, ttl_seconds=30, allowed_suffixes={".payload"}
        )
        try:
            self.assertTrue(unknown.exists())
            self.assertTrue(run.exists())
            self.assertTrue(linked.is_symlink())
            self.assertEqual(manager.recovered_files, 0)
        finally:
            manager.close()

    def test_close_keeps_lock_and_directory_when_unknown_files_remain(self):
        manager = ManagedTempArtifactRoot(
            self.base, ttl_seconds=30, allowed_suffixes={".payload"}
        )
        unknown = manager.path / "unexpected.data"
        unknown.write_bytes(b"retain")
        self.assertFalse(manager.close())
        self.assertTrue(manager.path.exists())
        self.assertTrue((manager.path / ".owner.lock").exists())
        unknown.unlink()
        self.assertTrue(manager.close())
        self.assertFalse(manager.path.exists())


if __name__ == "__main__":
    unittest.main()
