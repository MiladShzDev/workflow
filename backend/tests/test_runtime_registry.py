from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
    RuntimeRecord,
)


class ManagedRuntimeRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.registry = ManagedRuntimeRegistry(self.root)
        self.target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        self.record = self._record()

    def tearDown(self):
        self.temporary.cleanup()

    def _record(self, *, version="1.2.3", active=False, **overrides):
        values = {
            "runtime_id": "llama.cpp-cli",
            "version": version,
            "target": self.target,
            "package_sha256": "a" * 64,
            "manifest_sequence": 7,
            "manifest_sha256": "b" * 64,
            "candidate_fingerprint": "c" * 64,
            "package_directory": "llama.cpp-cli/1.2.3",
            "entrypoint": "bin/llama-cli",
            "installed_at": "2026-11-20T10:30:00+00:00",
            "active": active,
        }
        values.update(overrides)
        return RuntimeRecord(**values)

    def test_construction_is_read_only_and_does_not_provision_registry(self):
        self.assertFalse((self.root / self.registry.FILE_NAME).exists())
        self.assertFalse((self.root / ".managed-runtime.lock").exists())
        self.assertEqual(self.registry.list(), [])
        self.assertFalse((self.root / self.registry.FILE_NAME).exists())
        self.assertFalse((self.root / ".managed-runtime.lock").exists())

    def test_register_persists_exact_identity_without_absolute_paths(self):
        self.assertEqual(self.registry.register(self.record), self.record)
        self.assertTrue((self.root / ".managed-runtime.lock").is_file())
        payload = json.loads((self.root / self.registry.FILE_NAME).read_text())
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["runtimes"], [self.record.to_dict()])
        self.assertFalse(Path(payload["runtimes"][0]["package_directory"]).is_absolute())
        self.assertEqual(self.registry.get("llama.cpp-cli", "1.2.3", self.target), self.record)

    def test_register_is_idempotent_for_same_record_and_rejects_identity_drift(self):
        self.registry.register(self.record)
        self.assertEqual(self.registry.register(self.record), self.record)
        changed = self._record(package_sha256="d" * 64)
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "runtime_record_conflict"):
            self.registry.register(changed)

    def test_register_many_publishes_inactive_dependency_closure_in_one_inventory_write(self):
        first = self._record(version="1.2.3")
        second = self._record(
            version="2.0.0",
            runtime_id="runtime.dependency",
            package_directory="runtime.dependency/2.0.0",
            package_sha256="d" * 64,
        )
        result = self.registry.register_many([first, second])
        self.assertEqual(result, [first, second])
        self.assertEqual(self.registry.list(), [first, second])
        self.assertIsNone(self.registry.active("llama.cpp-cli", self.target))
        self.assertIsNone(self.registry.active("runtime.dependency", self.target))

    def test_register_and_activate_atomically_switches_exact_runtime_version(self):
        first = self._record(version="1.2.3")
        second = self._record(
            version="2.0.0",
            package_directory="llama.cpp-cli/2.0.0",
            package_sha256="d" * 64,
            candidate_fingerprint="e" * 64,
        )
        first_active = self.registry.register_and_activate(first)
        self.assertTrue(first_active.active)

        second_active = self.registry.register_and_activate(second)

        self.assertTrue(second_active.active)
        self.assertEqual(
            self.registry.active("llama.cpp-cli", self.target),
            second_active,
        )
        inventory = self.registry.list()
        self.assertEqual(len(inventory), 2)
        self.assertFalse(inventory[0].active)
        self.assertTrue(inventory[1].active)
        self.assertEqual(self.registry.register_and_activate(second), second_active)

    def test_register_and_activate_rejects_pre_marked_or_conflicting_records(self):
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError,
            "invalid_runtime_activation_record",
        ):
            self.registry.register_and_activate(self._record(active=True))

        self.registry.register(self.record)
        conflict = self._record(package_sha256="d" * 64)
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError,
            "runtime_record_conflict",
        ):
            self.registry.register_and_activate(conflict)
        self.assertEqual(self.registry.list(), [self.record])

    def test_register_many_rejects_conflicts_without_partial_registry_write(self):
        existing = self._record()
        self.registry.register(existing)
        conflict = self._record(package_sha256="d" * 64)
        extra = self._record(
            runtime_id="runtime.dependency",
            version="2.0.0",
            package_directory="runtime.dependency/2.0.0",
        )
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "runtime_record_conflict"):
            self.registry.register_many([extra, conflict])
        self.assertEqual(self.registry.list(), [existing])

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_directory_fsync_failure_restores_previous_registry_publication(self):
        existing = self._record()
        addition = self._record(
            runtime_id="runtime.dependency",
            version="2.0.0",
            package_directory="runtime.dependency/2.0.0",
            package_sha256="d" * 64,
        )
        self.registry.register(existing)

        with (
            patch.object(
                ManagedRuntimeRegistry,
                "_fsync_root_directory",
                side_effect=[OSError("publish fsync failed"), None],
            ),
            self.assertRaisesRegex(
                ManagedRuntimeRegistryError,
                "runtime_registry_commit_failed",
            ),
        ):
            self.registry.register(addition)

        self.assertEqual(self.registry.list(), [existing])

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_initial_directory_fsync_failure_removes_uncommitted_registry_file(self):
        with (
            patch.object(
                ManagedRuntimeRegistry,
                "_fsync_root_directory",
                side_effect=[OSError("publish fsync failed"), None],
            ),
            self.assertRaisesRegex(
                ManagedRuntimeRegistryError,
                "runtime_registry_commit_failed",
            ),
        ):
            self.registry.register(self.record)

        self.assertFalse((self.root / self.registry.FILE_NAME).exists())
        self.assertEqual(self.registry.list(), [])

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_failed_registry_publication_recovery_reports_ambiguous_commit(self):
        existing = self._record()
        addition = self._record(
            runtime_id="runtime.dependency",
            version="2.0.0",
            package_directory="runtime.dependency/2.0.0",
            package_sha256="d" * 64,
        )
        self.registry.register(existing)

        with (
            patch.object(
                ManagedRuntimeRegistry,
                "_fsync_root_directory",
                side_effect=[
                    OSError("publish fsync failed"),
                    OSError("restore fsync failed"),
                ],
            ),
            self.assertRaisesRegex(
                ManagedRuntimeRegistryError,
                "runtime_registry_commit_recovery_failed",
            ),
        ):
            self.registry.register(addition)

        # The visible file is restored, but the failed directory fsync means
        # crash durability is uncertain and callers must preserve referenced data.
        self.assertEqual(self.registry.list(), [existing])

    def test_multiple_versions_can_coexist_but_only_one_can_be_active(self):
        first = self._record(version="1.2.3", active=True)
        second = self._record(version="1.3.0", package_sha256="d" * 64)
        self.registry.register(first)
        self.registry.register(second)
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "multiple_active_runtime_versions"
        ):
            self.registry.register(self._record(
                version="1.4.0", package_sha256="e" * 64, active=True
            ))

    def test_activation_switches_exact_runtime_target_atomically(self):
        first = self._record(active=True)
        second = self._record(version="1.3.0", package_sha256="d" * 64)
        self.registry.register(first)
        self.registry.register(second)
        activated = self.registry.set_active("llama.cpp-cli", "1.3.0", self.target, True)
        self.assertTrue(activated.active)
        self.assertFalse(self.registry.get("llama.cpp-cli", "1.2.3", self.target).active)
        self.assertEqual(self.registry.active("llama.cpp-cli", self.target), activated)

    def test_deactivation_does_not_remove_installed_record(self):
        self.registry.register(self._record(active=True))
        result = self.registry.set_active("llama.cpp-cli", "1.2.3", self.target, False)
        self.assertFalse(result.active)
        self.assertEqual(len(self.registry.list()), 1)

    def test_synchronize_active_publishes_dependency_closure_in_one_inventory_write(self):
        previous_root = self._record()
        selected_root = self._record(
            version="1.3.0",
            package_directory="llama.cpp-cli/1.3.0",
            package_sha256="d" * 64,
        )
        previous_dependency = self._record(
            runtime_id="runtime.dependency",
            version="1.0.0",
            package_directory="runtime.dependency/1.0.0",
            package_sha256="e" * 64,
        )
        selected_dependency = self._record(
            runtime_id="runtime.dependency",
            version="2.0.0",
            package_directory="runtime.dependency/2.0.0",
            package_sha256="f" * 64,
        )
        self.registry.register_many([
            previous_root,
            selected_root,
            previous_dependency,
            selected_dependency,
        ])
        self.registry.set_active("llama.cpp-cli", previous_root.version, self.target, True)
        self.registry.set_active(
            "runtime.dependency", previous_dependency.version, self.target, True
        )

        save = self.registry._save
        with patch.object(self.registry, "_save", wraps=save) as save_registry:
            result = self.registry.synchronize_active(
                [selected_dependency, selected_root]
            )

        save_registry.assert_called_once()
        self.assertEqual(len(result), 4)
        self.assertTrue(
            self.registry.get("llama.cpp-cli", "1.3.0", self.target).active
        )
        self.assertFalse(
            self.registry.get("llama.cpp-cli", "1.2.3", self.target).active
        )
        self.assertTrue(
            self.registry.get("runtime.dependency", "2.0.0", self.target).active
        )
        self.assertFalse(
            self.registry.get("runtime.dependency", "1.0.0", self.target).active
        )

    def test_synchronize_active_rejects_missing_or_drifted_records_without_write(self):
        self.registry.register(self.record)
        missing = self._record(version="9.9.9")
        drifted = self._record(package_sha256="d" * 64)

        with patch.object(self.registry, "_save") as save_registry:
            with self.assertRaisesRegex(KeyError, "runtime_not_registered"):
                self.registry.synchronize_active([missing])
            with self.assertRaisesRegex(
                ManagedRuntimeRegistryError,
                "runtime_record_conflict",
            ):
                self.registry.synchronize_active([drifted])

        save_registry.assert_not_called()
        self.assertEqual(self.registry.list(), [self.record])

    def test_synchronize_active_clear_all_deactivates_inventory_in_one_write(self):
        first = self._record(active=True)
        second = self._record(
            runtime_id="runtime.dependency",
            version="2.0.0",
            package_directory="runtime.dependency/2.0.0",
            package_sha256="d" * 64,
            active=True,
        )
        self.registry.register(first)
        self.registry.register(second)

        save = self.registry._save
        with patch.object(self.registry, "_save", wraps=save) as save_registry:
            result = self.registry.synchronize_active((), clear_all=True)

        save_registry.assert_called_once()
        self.assertTrue(all(not record.active for record in result))
        self.assertEqual(len(self.registry.list()), 2)

    def test_activation_requires_an_existing_record(self):
        with self.assertRaisesRegex(KeyError, "runtime_not_registered"):
            self.registry.set_active("llama.cpp-cli", "9.9.9", self.target, True)

    def test_rejects_invalid_digest_sequence_target_and_paths(self):
        invalid_records = (
            {"package_sha256": "A" * 64},
            {"manifest_sequence": True},
            {"manifest_sequence": 0},
            {"entrypoint": "../escape"},
            {"entrypoint": "/absolute/path"},
            {"entrypoint": "bin\\llama-cli"},
            {"package_directory": "runtime//version"},
            {"active": 1},
        )
        for override in invalid_records:
            with self.subTest(override=override), self.assertRaises(
                ManagedRuntimeRegistryError
            ):
                self._record(**override)

    def test_rejects_unknown_fields_and_malformed_target_data(self):
        payload = self.record.to_dict()
        payload["unexpected"] = "value"
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "invalid_runtime_record"):
            RuntimeRecord.from_dict(payload)

        payload = self.record.to_dict()
        payload["target"]["architecture"] = []
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "invalid_runtime_target"):
            RuntimeRecord.from_dict(payload)

    def test_rejects_nul_and_dot_segments_in_relative_paths(self):
        for path in ("bin/./llama-cli", "bin/../llama-cli", "bin/\\x00llama-cli"):
            with self.subTest(path=path), self.assertRaises(ManagedRuntimeRegistryError):
                self._record(entrypoint=path)

    def test_rejects_dangling_registry_symlink(self):
        registry_path = self.root / self.registry.FILE_NAME
        registry_path.symlink_to(self.root / "missing-target.json")
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "unsafe_runtime_registry"):
            self.registry.list()

    def test_rejects_registry_symlink_and_malformed_schema(self):
        target_file = self.root / "target.json"
        target_file.write_text("{}")
        registry_path = self.root / self.registry.FILE_NAME
        registry_path.symlink_to(target_file)
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "unsafe_runtime_registry"):
            self.registry.list()
        registry_path.unlink()
        registry_path.write_text(json.dumps({"schema_version": True, "runtimes": []}))
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "invalid_runtime_registry"):
            self.registry.list()

    def test_rejects_duplicate_json_keys_and_duplicate_runtime_identity(self):
        registry_path = self.root / self.registry.FILE_NAME
        registry_path.write_text(
            '{"schema_version":1,"schema_version":1,"runtimes":[]}'
        )
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "duplicate_runtime_registry_key"):
            self.registry.list()
        registry_path.write_text(json.dumps({
            "schema_version": 1,
            "runtimes": [self.record.to_dict(), self.record.to_dict()],
        }))
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "duplicate_runtime_identity"):
            self.registry.list()

    def test_rejects_symlinked_application_state_root(self):
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ManagedRuntimeRegistryError, "unsafe_application_state_root"):
            ManagedRuntimeRegistry(alias)


    def test_openvino_record_persists_all_distribution_versions_together(self):
        packages = (
            ("openvino", "2026.4.1"),
            ("openvino-genai", "2026.4.1.0"),
            ("openvino-tokenizers", "2026.4.1.0"),
        )
        record = self._record(
            version="2026.4.1",
            runtime_id="openvino",
            target=PlatformTarget("darwin", "arm64", "cpu", "macos-arm64"),
            package_directory="openvino/2026.4.1",
            entrypoint="venv/bin/python",
            installed_packages=packages,
        )
        self.registry.register(record)

        persisted = json.loads((self.root / self.registry.FILE_NAME).read_text())
        self.assertEqual(
            persisted["runtimes"][0]["installed_packages"],
            dict(packages),
        )
        self.assertEqual(self.registry.list(), [record])
        self.assertEqual(
            self.registry.set_active(
                "openvino", "2026.4.1", record.target, True
            ).installed_packages,
            packages,
        )

    def test_direct_upstream_openvino_record_persists_provenance_without_manifest_identity(self):
        packages = (
            ("openvino", "2026.4.1"),
            ("openvino-genai", "2026.4.1.0"),
            ("openvino-tokenizers", "2026.4.1.0"),
        )
        target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        record = self._record(
            runtime_id="openvino",
            version="2026.4.1",
            target=target,
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            package_directory="openvino/2026.4.1",
            entrypoint="venv/bin/python",
            installed_packages=packages,
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint="d" * 64,
            python_version="3.11",
        )

        self.registry.register(record)
        persisted = json.loads((self.root / self.registry.FILE_NAME).read_text())
        document = persisted["runtimes"][0]
        self.assertNotIn("package_sha256", document)
        self.assertNotIn("manifest_sequence", document)
        self.assertNotIn("manifest_sha256", document)
        self.assertEqual(document["source_kind"], "direct_upstream_pypi")
        self.assertEqual(document["upstream_source"], "https://pypi.org")
        self.assertEqual(document["wheelhouse_fingerprint"], "d" * 64)
        self.assertEqual(document["python_version"], "3.11")
        self.assertEqual(RuntimeRecord.from_dict(document), record)
        self.assertEqual(self.registry.list(), [record])

    def test_direct_upstream_record_rejects_synthetic_manifest_or_incomplete_package_map(self):
        packages = (
            ("openvino", "2026.4.1"),
            ("openvino-genai", "2026.4.1.0"),
            ("openvino-tokenizers", "2026.4.1.0"),
        )
        target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        base = {
            "runtime_id": "openvino",
            "version": "2026.4.1",
            "target": target,
            "package_sha256": None,
            "manifest_sequence": None,
            "manifest_sha256": None,
            "package_directory": "openvino/2026.4.1",
            "entrypoint": "venv/bin/python",
            "installed_packages": packages,
            "source_kind": "direct_upstream_pypi",
            "upstream_source": "https://pypi.org",
            "wheelhouse_fingerprint": "d" * 64,
            "python_version": "3.11",
        }
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_direct_upstream_provenance"
        ):
            self._record(**{**base, "manifest_sequence": 1})
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_installed_packages"
        ):
            self._record(**{**base, "installed_packages": packages[:2]})


    def test_direct_upstream_llama_cpp_record_persists_release_provenance(self):
        record = self._record(
            runtime_id="llama.cpp-cli",
            version="b5000",
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            package_directory="llama.cpp-cli/b5000",
            entrypoint="bin/llama-cli",
            source_kind="direct_upstream_release",
            upstream_source="https://github.com/ggml-org/llama.cpp",
            release_repository="ggml-org/llama.cpp",
            release_tag="b5000",
            asset_name="llama-b5000-bin-macos-arm64.tar.gz",
            asset_url="https://github.com/ggml-org/llama.cpp/releases/download/b5000/llama-b5000-bin-macos-arm64.tar.gz",
            asset_size_bytes=4096,
            asset_sha256="d" * 64,
            publisher_sha256=None,
            publisher_digest_status="not_provided",
        )
        self.registry.register(record)
        document = json.loads((self.root / self.registry.FILE_NAME).read_text())["runtimes"][0]
        self.assertNotIn("package_sha256", document)
        self.assertNotIn("manifest_sequence", document)
        self.assertEqual(document["source_kind"], "direct_upstream_release")
        self.assertEqual(document["release_repository"], "ggml-org/llama.cpp")
        self.assertEqual(document["asset_sha256"], "d" * 64)
        self.assertEqual(document["publisher_digest_status"], "not_provided")
        self.assertEqual(RuntimeRecord.from_dict(document), record)
        self.assertEqual(self.registry.list(), [record])

    def test_direct_upstream_stable_diffusion_cpp_record_persists_release_provenance(self):
        record = self._record(
            runtime_id="stable-diffusion.cpp",
            version="master-1203-da1c031",
            target=PlatformTarget("darwin", "arm64", "cpu", "macos-arm64"),
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            package_directory="stable-diffusion.cpp/master-1203-da1c031",
            entrypoint="sd-cli",
            source_kind="direct_upstream_release",
            upstream_source="https://github.com/leejet/stable-diffusion.cpp",
            release_repository="leejet/stable-diffusion.cpp",
            release_tag="master-1203-da1c031",
            asset_name="sd-master-da1c031-bin-Darwin-macOS-26.7.2-arm64.zip",
            asset_url="https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1203-da1c031/sd-master-da1c031-bin-Darwin-macOS-26.7.2-arm64.zip",
            asset_size_bytes=4096,
            asset_sha256="d" * 64,
            publisher_sha256=None,
            publisher_digest_status="not_provided",
        )
        self.registry.register(record)
        document = json.loads((self.root / self.registry.FILE_NAME).read_text())["runtimes"][0]
        self.assertNotIn("package_sha256", document)
        self.assertNotIn("manifest_sequence", document)
        self.assertEqual(document["source_kind"], "direct_upstream_release")
        self.assertEqual(document["release_repository"], "leejet/stable-diffusion.cpp")
        self.assertEqual(document["asset_sha256"], "d" * 64)
        self.assertEqual(document["publisher_digest_status"], "not_provided")
        self.assertEqual(RuntimeRecord.from_dict(document), record)
        self.assertEqual(self.registry.list(), [record])

    def test_direct_upstream_llama_cpp_record_rejects_digest_and_target_drift(self):
        base = {
            "runtime_id": "llama.cpp-cli",
            "version": "b5000",
            "target": self.target,
            "package_sha256": None,
            "manifest_sequence": None,
            "manifest_sha256": None,
            "package_directory": "llama.cpp-cli/b5000",
            "entrypoint": "bin/llama-cli",
            "source_kind": "direct_upstream_release",
            "upstream_source": "https://github.com/ggml-org/llama.cpp",
            "release_repository": "ggml-org/llama.cpp",
            "release_tag": "b5000",
            "asset_name": "llama-b5000-bin-macos-arm64.tar.gz",
            "asset_url": "https://github.com/ggml-org/llama.cpp/releases/download/b5000/llama-b5000-bin-macos-arm64.tar.gz",
            "asset_size_bytes": 4096,
            "asset_sha256": "d" * 64,
            "publisher_sha256": None,
            "publisher_digest_status": "not_provided",
        }
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_direct_upstream_release_provenance"
        ):
            self._record(**{**base, "publisher_digest_status": "verified"})
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_direct_upstream_release_provenance"
        ):
            self._record(**{**base, "asset_sha256": "D" * 64})
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_direct_upstream_release_provenance"
        ):
            self._record(**{**base, "target": PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")})

    def test_legacy_runtime_records_without_package_map_remain_readable(self):
        payload = self.record.to_dict()
        payload.pop("installed_packages")
        self.assertEqual(RuntimeRecord.from_dict(payload), self.record)

    def test_openvino_package_map_requires_all_root_distributions_and_one_runtime(self):
        valid = {
            "openvino": "2026.4.1",
            "openvino-genai": "2026.4.1.0",
            "openvino-tokenizers": "2026.4.1.0",
        }
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_installed_packages"
        ):
            self._record(
                runtime_id="openvino",
                installed_packages=tuple(sorted({"openvino": "2026.4.1"}.items())),
            )
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_installed_packages"
        ):
            self._record(installed_packages=tuple(sorted(valid.items())))
        with self.assertRaisesRegex(
            ManagedRuntimeRegistryError, "invalid_runtime_installed_packages"
        ):
            self._record(
                runtime_id="openvino",
                installed_packages=tuple(sorted({**valid, "bad name": "1.0"}.items())),
            )


    def test_offline_bundle_record_round_trips_distinct_archive_provenance(self):
        record = RuntimeRecord(
            runtime_id="diffusers",
            version="0.43.0",
            target=self.target,
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="d" * 64,
            package_directory="diffusers-0.43.0-0123456789abcdef",
            entrypoint="venv/bin/python",
            installed_at="2026-12-01T10:30:00+00:00",
            active=False,
            installed_packages=(
                ("accelerate", "1.16.0"),
                ("diffusers", "0.43.0"),
                ("torch", "2.15.0"),
                ("transformers", "5.24.1"),
            ),
            source_kind="offline_bundle",
            bundle_fingerprint="e" * 64,
            bundle_sha256="f" * 64,
            bundle_size_bytes=194_674_869,
            python_version="3.14",
        )
        payload = record.to_dict()
        self.assertEqual(payload["source_kind"], "offline_bundle")
        self.assertEqual(payload["bundle_fingerprint"], "e" * 64)
        self.assertEqual(payload["bundle_sha256"], "f" * 64)
        self.assertNotIn("upstream_source", payload)
        self.assertNotIn("wheelhouse_fingerprint", payload)
        self.assertEqual(RuntimeRecord.from_dict(payload), record)
        self.assertEqual(self.registry.register(record), record)
        self.assertEqual(self.registry.list(), [record])

    def test_offline_bundle_record_rejects_invalid_archive_provenance(self):
        values = {
            "runtime_id": "diffusers",
            "version": "0.43.0",
            "target": self.target,
            "package_sha256": None,
            "manifest_sequence": None,
            "manifest_sha256": None,
            "candidate_fingerprint": "d" * 64,
            "package_directory": "diffusers-0.43.0-0123456789abcdef",
            "entrypoint": "venv/bin/python",
            "installed_at": "2026-12-01T10:30:00+00:00",
            "active": False,
            "installed_packages": (
                ("accelerate", "1.16.0"),
                ("diffusers", "0.43.0"),
                ("torch", "2.15.0"),
                ("transformers", "5.24.1"),
            ),
            "source_kind": "offline_bundle",
            "bundle_fingerprint": "e" * 64,
            "bundle_sha256": "f" * 64,
            "bundle_size_bytes": 194_674_869,
            "python_version": "3.14",
        }
        for override in (
            {"bundle_sha256": "not-a-digest"},
            {"bundle_size_bytes": True},
            {"python_version": "3.13"},
            {"upstream_source": "https://pypi.org"},
        ):
            with self.subTest(override=override), self.assertRaises(
                ManagedRuntimeRegistryError
            ):
                RuntimeRecord(**{**values, **override})


    def test_comfyui_unsigned_offline_bundle_record_round_trips(self):
        record = RuntimeRecord(
            runtime_id="comfyui",
            version="0.46.4",
            target=self.target,
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="a" * 64,
            package_directory="comfyui-0.46.4-0123456789abcdef",
            entrypoint="venv/bin/python",
            installed_at="2026-12-18T10:30:00+00:00",
            active=False,
            installed_packages=(
                ("comfyui", "0.46.4"),
                ("torch", "2.15.0"),
                ("torchvision", "0.29.2"),
            ),
            source_kind="comfyui_offline_bundle",
            bundle_fingerprint="b" * 64,
            bundle_sha256="c" * 64,
            bundle_size_bytes=512 * 1024 * 1024,
            python_version="3.13",
        )
        payload = record.to_dict()
        self.assertEqual(payload["source_kind"], "comfyui_offline_bundle")
        self.assertNotIn("package_sha256", payload)
        self.assertNotIn("manifest_sequence", payload)
        self.assertNotIn("manifest_sha256", payload)
        self.assertNotIn("publisher_sha256", payload)
        self.assertEqual(payload["bundle_sha256"], "c" * 64)
        self.assertEqual(RuntimeRecord.from_dict(payload), record)
        self.assertEqual(self.registry.register(record), record)
        self.assertEqual(self.registry.list(), [record])

    def test_comfyui_unsigned_offline_bundle_rejects_invalid_identity(self):
        values = {
            "runtime_id": "comfyui",
            "version": "0.46.4",
            "target": self.target,
            "package_sha256": None,
            "manifest_sequence": None,
            "manifest_sha256": None,
            "candidate_fingerprint": "a" * 64,
            "package_directory": "comfyui-0.46.4-0123456789abcdef",
            "entrypoint": "venv/bin/python",
            "installed_at": "2026-12-18T10:30:00+00:00",
            "active": False,
            "installed_packages": (("comfyui", "0.46.4"), ("torch", "2.15.0")),
            "source_kind": "comfyui_offline_bundle",
            "bundle_fingerprint": "b" * 64,
            "bundle_sha256": "c" * 64,
            "bundle_size_bytes": 512 * 1024 * 1024,
            "python_version": "3.13",
        }
        invalid = (
            {"target": PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")},
            {"python_version": "3.14"},
            {"bundle_sha256": "not-a-digest"},
            {"installed_packages": (("comfyui", "0.46.4"),)},
            {"installed_packages": (("comfyui", "0.46.3"), ("torch", "2.15.0"))},
        )
        for override in invalid:
            with (
                self.subTest(override=override),
                self.assertRaises(ManagedRuntimeRegistryError),
            ):
                RuntimeRecord(**{**values, **override})


if __name__ == "__main__":
    unittest.main()
