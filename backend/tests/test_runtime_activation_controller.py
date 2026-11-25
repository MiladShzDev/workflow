from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

from agent.inference.runtime_activation import (
    RuntimeActivationError,
    RuntimeActivationManager,
)
from agent.inference.runtime_activation_controller import (
    InstalledRuntimeClosureResolver,
    RuntimeActivationController,
)
from agent.inference.runtime_catalog import RuntimeCatalogCandidate
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import RuntimeRecord


class RuntimeActivationControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)
        self.runtime_root = self.state / "runtimes"
        self.runtime_root.mkdir(mode=0o700)
        self.target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        self.manager = RuntimeActivationManager(
            app_state_root=self.state,
            runtime_root=self.runtime_root,
        )
        self.registry = self.manager.registry
        self.records = (
            self._record("llama.cpp-common", "1.0.0", "common", "a" * 64),
            self._record("llama.cpp-cli", "2.0.0", "cli", "b" * 64),
        )
        self.packages = (
            self._package("llama.cpp-common", "1.0.0", "a" * 64, ("common-runtime",)),
            self._package("llama.cpp-cli", "2.0.0", "b" * 64, ("gguf-inference",)),
        )
        self.candidate = RuntimeCatalogCandidate(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
            target=("darwin", "arm64", "cpu", "generic"),
            manifest_sequence=7,
            manifest_sha256="c" * 64,
            candidate_fingerprint="d" * 64,
            package=self.packages[-1],
            dependency_closure=self.packages,
            review_metadata_complete=True,
        )
        self.resolver = InstalledRuntimeClosureResolver(
            registry=self.registry,
            target=self.target,
            candidate_lookup=lambda runtime_id, version: (
                self.candidate
                if (runtime_id, version) == ("llama.cpp-cli", "2.0.0")
                else None
            ),
        )
        self.controller = RuntimeActivationController(
            manager=self.manager,
            target=self.target,
            primary_runtime_id="llama.cpp-cli",
            closure_resolver=self.resolver,
            health_check=lambda path: path.is_file(),
            capability_probe=lambda _path: {
                "common-runtime",
                "gguf-inference",
            },
        )

    def _record(self, runtime_id, version, folder, digest):
        package = self.runtime_root / folder
        executable = package / "bin" / ("llama-cli" if folder == "cli" else "common")
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b"runtime")
        executable.chmod(0o700)
        record = RuntimeRecord(
            runtime_id=runtime_id,
            version=version,
            target=self.target,
            package_sha256=digest,
            manifest_sequence=7,
            manifest_sha256="c" * 64,
            candidate_fingerprint="d" * 64,
            package_directory=folder,
            entrypoint=f"bin/{executable.name}",
            installed_at="2026-11-21T00:00:00+00:00",
            active=False,
        )
        self.registry.register(record)
        return record

    @staticmethod
    def _package(runtime_id, version, digest, capabilities):
        return SimpleNamespace(
            runtime_id=runtime_id,
            version=version,
            target=("darwin", "arm64", "cpu", "generic"),
            archive=SimpleNamespace(sha256=digest),
            entrypoint=SimpleNamespace(
                path="bin/llama-cli" if runtime_id == "llama.cpp-cli" else "bin/common"
            ),
            required_capabilities=capabilities,
        )

    def test_resolver_returns_exact_dependency_first_registry_closure(self):
        resolved = self.resolver.resolve("llama.cpp-cli", "2.0.0")
        self.assertEqual(resolved.records, self.records)
        self.assertEqual(
            resolved.required_capabilities,
            {
                "llama.cpp-common": ("common-runtime",),
                "llama.cpp-cli": ("gguf-inference",),
            },
        )

    def test_resolver_rejects_changed_installed_digest(self):
        self.registry.set_active(
            self.records[0].runtime_id,
            self.records[0].version,
            self.target,
            False,
        )
        altered = RuntimeRecord(
            runtime_id=self.records[0].runtime_id,
            version=self.records[0].version,
            target=self.target,
            package_sha256="e" * 64,
            manifest_sequence=7,
            manifest_sha256="c" * 64,
            candidate_fingerprint="d" * 64,
            package_directory=self.records[0].package_directory,
            entrypoint=self.records[0].entrypoint,
            installed_at=self.records[0].installed_at,
            active=False,
        )
        self.registry._save([altered, self.records[1]])
        with self.assertRaisesRegex(
            RuntimeActivationError,
            "runtime_installed_dependency_closure_mismatch",
        ):
            self.resolver.resolve("llama.cpp-cli", "2.0.0")

    def test_controller_activates_exact_root_and_reports_inventory(self):
        result = self.controller.activate(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
        )
        self.assertEqual(result, {
            "status": "active",
            "runtime_id": "llama.cpp-cli",
            "version": "2.0.0",
        })
        status = self.controller.status()
        self.assertEqual(status["active_runtime"], {
            "runtime_id": "llama.cpp-cli",
            "version": "2.0.0",
        })
        self.assertEqual(status["installed_runtimes"], [{
            "runtime_id": "llama.cpp-cli",
            "version": "2.0.0",
        }])
        self.assertFalse(status["rollback_available"])

    def test_active_runtime_resolves_only_the_current_trusted_root_entrypoint(self):
        self.assertIsNone(self.controller.active_runtime())

        self.controller.activate(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
        )
        record, entrypoint = self.controller.active_runtime()

        self.assertEqual(record.identity, self.records[-1].identity)
        self.assertTrue(record.active)
        self.assertEqual(
            entrypoint,
            (self.runtime_root / "cli" / "bin" / "llama-cli").resolve(strict=True),
        )
        self.assertTrue(entrypoint.is_file())

    def test_status_waits_for_activation_transaction_lock(self):
        finished = threading.Event()
        result = {}

        def read_status():
            result.update(self.controller.status())
            finished.set()

        with self.manager._LOCK:
            worker = threading.Thread(target=read_status)
            worker.start()
            self.assertFalse(finished.wait(0.05))

        self.assertTrue(finished.wait(1))
        worker.join(timeout=1)
        self.assertFalse(worker.is_alive())
        self.assertEqual(result["active_runtime"], None)
        self.assertEqual(result["recovery_status"], "not_run")

    def test_rollback_waits_until_all_inference_execution_leases_are_released(self):
        self.controller.activate(runtime_id="llama.cpp-cli", version="2.0.0")
        first = self.controller._begin_execution_lease()
        second = self.controller._begin_execution_lease()
        self.assertEqual(first[0].identity, second[0].identity)

        finished = threading.Event()
        outcome = {}

        def rollback():
            outcome.update(self.controller.rollback())
            finished.set()

        worker = threading.Thread(target=rollback)
        worker.start()
        self.assertFalse(finished.wait(0.05))
        self.controller._end_execution_lease()
        self.assertFalse(finished.wait(0.05))
        self.controller._end_execution_lease()
        self.assertTrue(finished.wait(1))
        worker.join(timeout=1)
        self.assertFalse(worker.is_alive())
        self.assertEqual(outcome["status"], "deactivated")

    def test_execution_lease_rejects_when_no_runtime_is_active(self):
        with self.assertRaisesRegex(
            RuntimeActivationError, "runtime_execution_lease_requires_active_runtime"
        ):
            self.controller._begin_execution_lease()

    def test_controller_rejects_unconfigured_runtime_id(self):
        with self.assertRaisesRegex(RuntimeActivationError, "runtime_activation_id_not_supported"):
            self.controller.activate(runtime_id="other-runtime", version="2.0.0")

    def test_rollback_availability_rejects_boolean_snapshot_schema(self):
        self.controller.activate(runtime_id="llama.cpp-cli", version="2.0.0")
        backup = json.loads(self.manager.backup_path.read_text())
        backup["previous"] = self.manager._pointer_document(self.records)
        backup["schema_version"] = True
        self.manager.backup_path.write_text(json.dumps(backup))

        self.assertFalse(self.controller.status()["rollback_available"])

    def test_controller_deactivates_when_no_last_known_good_exists(self):
        self.controller.activate(runtime_id="llama.cpp-cli", version="2.0.0")
        self.assertFalse(self.controller.status()["rollback_available"])
        result = self.controller.rollback()
        self.assertEqual(result["status"], "deactivated")
        self.assertIsNone(result["active_runtime"])

    def test_controller_recovery_status_is_explicit(self):
        self.assertEqual(self.controller.status()["recovery_status"], "not_run")
        self.assertEqual(self.controller.recover(), "deactivated")
        self.assertEqual(self.controller.status()["recovery_status"], "deactivated")


if __name__ == "__main__":
    unittest.main()
