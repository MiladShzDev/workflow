import os
import tempfile
import unittest
from pathlib import Path

from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)


class ManagedInferenceStorageTests(unittest.TestCase):
    def test_status_is_read_only_until_explicit_provision(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            storage = ManagedInferenceStorage.from_environment(
                {"MYAGENT_APP_STATE_ROOT": str(root)}
            )

            status = storage.status()

            self.assertFalse(root.exists())
            self.assertFalse(status["runtime_root_ready"])
            self.assertFalse(status["model_root_ready"])
            self.assertTrue(status["setup_required"])

    def test_explicit_provision_creates_only_app_owned_directories(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            storage = ManagedInferenceStorage.from_environment(
                {"MYAGENT_APP_STATE_ROOT": str(root)}
            )

            status = storage.provision()

            self.assertTrue(status["runtime_root_ready"])
            self.assertTrue(status["model_root_ready"])
            self.assertTrue(storage.runtime_root.is_dir())
            self.assertTrue(storage.model_root.is_dir())
            if os.name != "nt":
                self.assertEqual(root.stat().st_mode & 0o777, 0o700)
                self.assertEqual(storage.runtime_root.stat().st_mode & 0o777, 0o700)
                self.assertEqual(storage.model_root.stat().st_mode & 0o777, 0o700)

    def test_rejects_symlink_as_explicit_storage_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            outside = base / "outside"
            outside.mkdir()
            link = base / "app-state"
            try:
                link.symlink_to(outside, target_is_directory=True)
            except (NotImplementedError, OSError) as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")

            with self.assertRaises(ManagedInferenceStorageError):
                ManagedInferenceStorage.from_environment(
                    {"MYAGENT_APP_STATE_ROOT": str(link)}
                )

    def test_rejects_relative_explicit_storage_root(self):
        with self.assertRaises(ManagedInferenceStorageError):
            ManagedInferenceStorage.from_environment(
                {"MYAGENT_APP_STATE_ROOT": "relative/app-state"}
            )


if __name__ == "__main__":
    unittest.main()
