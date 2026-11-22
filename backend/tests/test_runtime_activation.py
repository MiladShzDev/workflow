from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.runtime_activation import (
    RuntimeActivationError,
    RuntimeActivationManager,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord


class RuntimeActivationManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)
        self.runtime_root = self.state / "runtimes"
        self.runtime_root.mkdir(mode=0o700)
        self.target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        self.registry = ManagedRuntimeRegistry(self.state)
        self.manager = RuntimeActivationManager(
            app_state_root=self.state,
            runtime_root=self.runtime_root,
        )
        self.v1 = self._install_record("1.0.0", "a" * 64, "1")
        self.v2 = self._install_record("2.0.0", "b" * 64, "2")

    def _install_record(self, version: str, digest: str, folder: str) -> RuntimeRecord:
        package = self.runtime_root / f"llama-{folder}"
        executable = package / "bin" / "llama-cli"
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b"trusted-test-executable")
        executable.chmod(0o700)
        record = RuntimeRecord(
            runtime_id="llama.cpp-cli",
            version=version,
            target=self.target,
            package_sha256=digest,
            manifest_sequence=1 if folder == "1" else 2,
            manifest_sha256=("c" if folder == "1" else "d") * 64,
            candidate_fingerprint=("e" if folder == "1" else "f") * 64,
            package_directory=package.name,
            entrypoint="bin/llama-cli",
            installed_at="2026-11-21T00:00:00+00:00",
            active=False,
        )
        self.registry.register(record)
        return record

    @staticmethod
    def _health(executable: Path) -> bool:
        return executable.is_file() and executable.stat().st_size > 0

    @staticmethod
    def _capabilities(_executable: Path) -> set[str]:
        return {"gguf", "cpu"}

    def _activate(self, record: RuntimeRecord) -> Path:
        return self.manager.activate(
            records=(record,),
            required_capabilities={"llama.cpp-cli": ("gguf", "cpu")},
            health_check=self._health,
            capability_probe=self._capabilities,
        )

    def test_process_crash_after_pointer_commit_is_recovered_after_restart(self) -> None:
        self._activate(self.v1)
        child_script = """
import os
import sys
from pathlib import Path

from agent.inference.runtime_activation import RuntimeActivationManager

state_root = Path(sys.argv[1])
runtime_root = state_root / "runtimes"
manager = RuntimeActivationManager(
    app_state_root=state_root,
    runtime_root=runtime_root,
)
record = next(
    item for item in manager.registry.list()
    if item.runtime_id == "llama.cpp-cli" and item.version == "2.0.0"
)
manager._sync_registry = lambda *_args, **_kwargs: os._exit(73)
manager.activate(
    records=(record,),
    required_capabilities={"llama.cpp-cli": ("gguf", "cpu")},
    health_check=lambda executable: executable.is_file(),
    capability_probe=lambda _executable: {"gguf", "cpu"},
)
"""
        child = subprocess.run(
            [sys.executable, "-c", child_script, str(self.state)],
            capture_output=True,
            check=False,
            timeout=15,
        )

        self.assertEqual(child.returncode, 73, child.stderr.decode(errors="replace"))
        committed_pointer = json.loads(self.manager.pointer_path.read_text())
        self.assertEqual(committed_pointer["version"], "2.0.0")
        self.assertTrue(
            self.registry.get("llama.cpp-cli", "1.0.0", self.target).active
        )
        self.assertFalse(
            self.registry.get("llama.cpp-cli", "2.0.0", self.target).active
        )

        restarted_manager = RuntimeActivationManager(
            app_state_root=self.state,
            runtime_root=self.runtime_root,
        )
        recovery_status = restarted_manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )

        self.assertEqual(recovery_status, "active")
        self.assertTrue(
            restarted_manager.registry.get(
                "llama.cpp-cli", "2.0.0", self.target
            ).active
        )
        self.assertFalse(
            restarted_manager.registry.get(
                "llama.cpp-cli", "1.0.0", self.target
            ).active
        )

    def test_process_crash_after_backup_commit_keeps_previous_activation(self) -> None:
        self._activate(self.v1)
        child_script = """
import os
import sys
from pathlib import Path

from agent.inference.runtime_activation import RuntimeActivationManager

state_root = Path(sys.argv[1])
runtime_root = state_root / "runtimes"
manager = RuntimeActivationManager(
    app_state_root=state_root,
    runtime_root=runtime_root,
)
record = next(
    item for item in manager.registry.list()
    if item.runtime_id == "llama.cpp-cli" and item.version == "2.0.0"
)
write_json_atomic = manager._write_json_atomic

def stop_before_pointer_commit(path, payload):
    if Path(path) == manager.pointer_path:
        os._exit(74)
    write_json_atomic(path, payload)

manager._write_json_atomic = stop_before_pointer_commit
manager.activate(
    records=(record,),
    required_capabilities={"llama.cpp-cli": ("gguf", "cpu")},
    health_check=lambda executable: executable.is_file(),
    capability_probe=lambda _executable: {"gguf", "cpu"},
)
"""
        child = subprocess.run(
            [sys.executable, "-c", child_script, str(self.state)],
            capture_output=True,
            check=False,
            timeout=15,
        )

        self.assertEqual(child.returncode, 74, child.stderr.decode(errors="replace"))
        pointer = json.loads(self.manager.pointer_path.read_text())
        self.assertEqual(pointer["version"], "1.0.0")
        backup = json.loads(self.manager.backup_path.read_text())
        self.assertEqual(backup["previous"]["version"], "1.0.0")

        restarted_manager = RuntimeActivationManager(
            app_state_root=self.state,
            runtime_root=self.runtime_root,
        )
        recovery_status = restarted_manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )

        self.assertEqual(recovery_status, "active")
        self.assertTrue(
            restarted_manager.registry.get(
                "llama.cpp-cli", "1.0.0", self.target
            ).active
        )
        self.assertFalse(
            restarted_manager.registry.get(
                "llama.cpp-cli", "2.0.0", self.target
            ).active
        )

    def test_activation_switch_publishes_registry_closure_with_one_write(self) -> None:
        self._activate(self.v1)
        save = self.manager.registry._save

        with patch.object(self.manager.registry, "_save", wraps=save) as save_registry:
            self._activate(self.v2)

        save_registry.assert_called_once()
        self.assertTrue(
            self.registry.get("llama.cpp-cli", "2.0.0", self.target).active
        )
        self.assertFalse(
            self.registry.get("llama.cpp-cli", "1.0.0", self.target).active
        )

    def test_activation_publishes_pointer_and_registry_atomically(self) -> None:
        executable = self._activate(self.v1)
        self.assertEqual(executable, (self.runtime_root / "llama-1" / "bin" / "llama-cli").resolve())
        pointer = json.loads((self.runtime_root / "active-runtime.json").read_text())
        self.assertEqual(pointer["version"], "1.0.0")
        self.assertTrue(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)

    def test_capability_mismatch_does_not_change_active_pointer(self) -> None:
        with self.assertRaisesRegex(RuntimeActivationError, "runtime_capability_mismatch"):
            self.manager.activate(
                records=(self.v1,),
                required_capabilities={"llama.cpp-cli": ("metal",)},
                health_check=self._health,
                capability_probe=self._capabilities,
            )
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)

    def test_failed_health_check_does_not_change_active_pointer(self) -> None:
        with self.assertRaisesRegex(RuntimeActivationError, "runtime_health_check_failed"):
            self.manager.activate(
                records=(self.v1,),
                required_capabilities={},
                health_check=lambda _path: False,
                capability_probe=self._capabilities,
            )
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())

    def test_oversized_capability_probe_result_fails_before_pointer_commit(self) -> None:
        with self.assertRaisesRegex(
            RuntimeActivationError, "runtime_capability_probe_invalid"
        ):
            self.manager.activate(
                records=(self.v1,),
                required_capabilities={},
                health_check=self._health,
                capability_probe=lambda _path: {
                    f"capability-{index}" for index in range(65)
                },
            )
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())
        self.assertFalse(
            self.registry.get("llama.cpp-cli", "1.0.0", self.target).active
        )

    def test_malformed_capability_probe_identifier_fails_closed(self) -> None:
        with self.assertRaisesRegex(
            RuntimeActivationError, "runtime_capability_probe_invalid"
        ):
            self.manager.activate(
                records=(self.v1,),
                required_capabilities={},
                health_check=self._health,
                capability_probe=lambda _path: {"valid-capability", "../escape"},
            )
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())

    def test_malformed_required_capability_identifier_fails_closed(self) -> None:
        with self.assertRaisesRegex(
            RuntimeActivationError, "runtime_capability_requirements_invalid"
        ):
            self.manager.activate(
                records=(self.v1,),
                required_capabilities={"llama.cpp-cli": ("../escape",)},
                health_check=self._health,
                capability_probe=self._capabilities,
            )
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())

    def test_non_string_required_capability_fails_with_activation_error(self) -> None:
        with self.assertRaisesRegex(
            RuntimeActivationError, "runtime_capability_requirements_invalid"
        ):
            self.manager.activate(
                records=(self.v1,),
                required_capabilities={"llama.cpp-cli": (["not", "hashable"],)},
                health_check=self._health,
                capability_probe=self._capabilities,
            )
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())

    def test_rollback_restores_previous_known_good_version(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        restored = self.manager.rollback(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(restored, (self.runtime_root / "llama-1" / "bin" / "llama-cli").resolve())
        pointer = json.loads((self.runtime_root / "active-runtime.json").read_text())
        self.assertEqual(pointer["version"], "1.0.0")
        self.assertTrue(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)

    def test_rollback_rejects_boolean_snapshot_schema_version(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        previous = json.loads(self.manager.backup_path.read_text())["previous"]
        self.manager.backup_path.write_text(json.dumps({
            "schema_version": True,
            "previous": previous,
        }))

        with self.assertRaisesRegex(
            RuntimeActivationError,
            "runtime_rollback_snapshot_invalid",
        ):
            self.manager.rollback(
                health_check=self._health,
                capability_probe=self._capabilities,
            )

        pointer = json.loads(self.manager.pointer_path.read_text())
        self.assertEqual(pointer["version"], "2.0.0")
        self.assertTrue(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)

    def test_recovery_rolls_back_unhealthy_current_pointer(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        (self.runtime_root / "llama-2" / "bin" / "llama-cli").unlink()
        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(status, "rolled_back")
        pointer = json.loads((self.runtime_root / "active-runtime.json").read_text())
        self.assertEqual(pointer["version"], "1.0.0")
        self.assertTrue(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)

    def test_recovery_restores_backup_when_pointer_is_corrupt(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        (self.runtime_root / "active-runtime.json").write_text("{broken")
        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(status, "rolled_back")
        pointer = json.loads((self.runtime_root / "active-runtime.json").read_text())
        self.assertEqual(pointer["version"], "1.0.0")

    def test_recovery_without_backup_deactivates_all_registry_records(self) -> None:
        self._activate(self.v1)
        self.manager.backup_path.unlink()
        (self.runtime_root / "active-runtime.json").write_text("{broken")
        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(status, "deactivated")
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_pointer_directory_fsync_failure_restores_previous_activation(self) -> None:
        self._activate(self.v1)
        real_fsync = os.fsync
        directory_fsyncs = 0

        def fail_pointer_directory_fsync(descriptor: int) -> None:
            nonlocal directory_fsyncs
            if stat.S_ISDIR(os.fstat(descriptor).st_mode):
                directory_fsyncs += 1
                if directory_fsyncs == 2:
                    raise OSError("simulated pointer directory fsync failure")
            real_fsync(descriptor)

        with (
            patch(
                "agent.inference.runtime_activation.os.fsync",
                side_effect=fail_pointer_directory_fsync,
            ),
            self.assertRaisesRegex(
                RuntimeActivationError,
                "runtime_activation_state_write_failed",
            ),
        ):
            self._activate(self.v2)

        # Backup publication, the failed new-pointer publication, and the
        # rollback pointer publication each attempt a directory fsync. Registry
        # reconciliation is idempotent here (v1 is already active), so it does
        # not rewrite the registry or require another directory fsync.
        self.assertEqual(directory_fsyncs, 3)
        pointer = json.loads(self.manager.pointer_path.read_text())
        self.assertEqual(pointer["version"], "1.0.0")
        self.assertTrue(
            self.registry.get("llama.cpp-cli", "1.0.0", self.target).active
        )
        self.assertFalse(
            self.registry.get("llama.cpp-cli", "2.0.0", self.target).active
        )

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_deactivation_fsyncs_directory_after_removing_active_pointer(self) -> None:
        self._activate(self.v1)

        with patch("agent.inference.runtime_activation.os.fsync") as fsync:
            self.manager._restore_pointer(None)

        fsync.assert_called_once()
        self.assertFalse(self.manager.pointer_path.exists())

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_deactivation_reports_directory_fsync_failure(self) -> None:
        self._activate(self.v1)

        with (
            patch(
                "agent.inference.runtime_activation.os.fsync",
                side_effect=OSError("simulated directory fsync failure"),
            ),
            self.assertRaisesRegex(
                RuntimeActivationError,
                "runtime_activation_state_write_failed",
            ),
        ):
            self.manager._restore_pointer(None)

        self.assertFalse(self.manager.pointer_path.exists())

    def test_recovery_deactivates_when_backup_json_is_corrupt(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        self.manager.backup_path.write_text("{broken")
        (self.runtime_root / "active-runtime.json").write_text("{broken")
        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(status, "deactivated")
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)

    def test_recovery_deactivates_when_backup_schema_is_invalid(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        self.manager.backup_path.write_text(json.dumps({
            "schema_version": 2,
            "previous": json.loads(self.manager.pointer_path.read_text()),
        }))
        (self.runtime_root / "active-runtime.json").write_text("{broken")
        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(status, "deactivated")
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)

    def test_recovery_deactivates_when_backup_schema_is_boolean(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        previous = json.loads(self.manager.backup_path.read_text())["previous"]
        self.manager.backup_path.write_text(json.dumps({
            "schema_version": True,
            "previous": previous,
        }))
        (self.runtime_root / "active-runtime.json").write_text("{broken")

        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )

        self.assertEqual(status, "deactivated")
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)


    def test_recovery_deactivates_when_previous_runtime_is_unhealthy(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        (self.runtime_root / "llama-1" / "bin" / "llama-cli").unlink()
        (self.runtime_root / "active-runtime.json").write_text("{broken")
        status = self.manager.recover(
            health_check=self._health,
            capability_probe=self._capabilities,
        )
        self.assertEqual(status, "deactivated")
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)

    def test_activation_rejects_symlinked_intermediate_package_directory(self) -> None:
        package = self.runtime_root / self.v1.package_directory
        original_bin = package / "bin"
        real_bin = package / "bin-real"
        original_bin.rename(real_bin)
        original_bin.symlink_to(real_bin.name, target_is_directory=True)

        with self.assertRaisesRegex(
            RuntimeActivationError,
            "runtime_managed_path_escape",
        ):
            self._activate(self.v1)

        self.assertFalse(self.manager.pointer_path.exists())
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)

    def test_recovery_deactivates_registry_when_pointer_is_symlinked(self) -> None:
        self._activate(self.v1)
        self._activate(self.v2)
        self.manager.pointer_path.unlink()
        self.manager.pointer_path.symlink_to(self.manager.backup_path)
        with self.assertRaisesRegex(
            RuntimeActivationError,
            "runtime_activation_state_symlink_rejected",
        ):
            self.manager.recover(
                health_check=self._health,
                capability_probe=self._capabilities,
            )
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.0.0", self.target).active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "2.0.0", self.target).active)


if __name__ == "__main__":
    unittest.main()
