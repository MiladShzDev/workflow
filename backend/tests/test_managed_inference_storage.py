import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)


class ManagedInferenceStorageTests(unittest.TestCase):
    def test_status_is_read_only_and_provision_creates_private_children(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            root.mkdir(mode=0o700)
            storage = ManagedInferenceStorage.from_environment(
                {"MYAGENT_APP_STATE_ROOT": str(root)}
            )

            before = storage.status()
            self.assertTrue(before["setup_required"])
            self.assertFalse(storage.runtime_root.exists())
            self.assertFalse(storage.model_root.exists())

            after = storage.provision()
            self.assertFalse(after["setup_required"])
            self.assertTrue(after["runtime_root_ready"])
            self.assertTrue(after["model_root_ready"])
            self.assertTrue(storage.runtime_root.is_dir())
            self.assertTrue(storage.model_root.is_dir())
            if os.name != "nt":
                self.assertEqual(storage.runtime_root.stat().st_mode & 0o777, 0o700)
                self.assertEqual(storage.model_root.stat().st_mode & 0o777, 0o700)

    def test_independent_model_and_runtime_roots_are_loaded_and_provisioned(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            state = base / "state"
            state.mkdir(mode=0o700)
            models = base / "models-volume"
            runtimes = base / "runtime-volume"
            models.mkdir(mode=0o700)
            runtimes.mkdir(mode=0o700)
            home = base / "home"
            home.mkdir()
            env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                   "MYAGENT_APP_STATE_ROOT": str(state)}
            with patch.dict(os.environ, env, clear=True):
                ManagedInferenceStorage.configure_storage_root("model_root", str(models))
                ManagedInferenceStorage.configure_storage_root("runtime_root", str(runtimes))
                storage = ManagedInferenceStorage.from_environment()
                self.assertEqual(storage.model_root, models.resolve())
                self.assertEqual(storage.runtime_root, runtimes.resolve())
                result = storage.provision()
            self.assertTrue(result["model_root_ready"])
            self.assertTrue(result["runtime_root_ready"])
            self.assertTrue((state / "runtime-security").parent.is_dir())

    def test_runtime_root_environment_override_blocks_persisted_change(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            home = base / "home"
            home.mkdir()
            runtime = base / "runtime"
            runtime.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                ManagedInferenceStorageError,
                "storage_path_environment_override",
            ):
                ManagedInferenceStorage.configure_storage_root(
                    "runtime_root",
                    str(runtime),
                    {"HOME": str(home), "MYAGENT_MANAGED_RUNTIME_ROOT": str(runtime)},
                )

    def test_legacy_app_state_root_configuration_remains_supported(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            home = base / "home"
            home.mkdir()
            target = base / "legacy-state"
            target.mkdir(mode=0o700)
            env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config")}
            with patch.dict(os.environ, env, clear=True):
                ManagedInferenceStorage.configure_app_state_root(str(target))
                storage = ManagedInferenceStorage.from_environment()
            self.assertEqual(storage.app_state_root, target.resolve())
            self.assertEqual(storage.model_root, target.resolve() / "models")
            self.assertEqual(storage.runtime_root, target.resolve() / "runtimes")

    def test_missing_application_root_fails_closed(self):
        with self.assertRaisesRegex(ManagedInferenceStorageError, "application_state_root_unavailable"):
            ManagedInferenceStorage.from_environment({})

    def test_symlink_application_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            real = base / "real"
            real.mkdir()
            link = base / "linked"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaisesRegex(ManagedInferenceStorageError, "unsafe_application_state_root"):
                ManagedInferenceStorage.from_environment(
                    {"MYAGENT_APP_STATE_ROOT": str(link)}
                )

    def test_existing_symlink_child_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "app-state"
            root.mkdir()
            elsewhere = Path(temporary) / "elsewhere"
            elsewhere.mkdir()
            (root / "runtimes").symlink_to(elsewhere, target_is_directory=True)
            storage = ManagedInferenceStorage.from_environment(
                {"MYAGENT_APP_STATE_ROOT": str(root)}
            )
            with self.assertRaisesRegex(ManagedInferenceStorageError, "unsafe_managed_storage_directory"):
                storage.provision()


if __name__ == "__main__":
    unittest.main()
