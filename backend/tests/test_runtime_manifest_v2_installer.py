import hashlib
import io
import json
import os
import platform
import shutil
import stat
import sys
import tempfile
import threading
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from agent.inference.openvino_pypi_acquisition import (
    OpenVinoPyPiReleaseSet,
    OpenVinoPyPiWheel,
)
from agent.inference.openvino_runtime_candidate import OpenVinoDirectUpstreamCandidate
from agent.inference.runtime_catalog import TrustedRuntimeCatalogResolver
from agent.inference.runtime_file_lock import (
    managed_runtime_file_lock,
    managed_runtime_install_lock,
)
from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeDependency,
    RuntimeEntrypoint,
    RuntimeManifestContract,
    RuntimeResourceRequirements,
)
from agent.inference.runtime_manifest_signatures import VerifiedRuntimeManifest
from agent.inference.runtime_manifest_v2_installer import (
    RuntimeManifestV2Installer,
    RuntimeV2InstallError,
)
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2
from agent.inference.runtime_manifest_v2_update import (
    RuntimeManifestV2UpdateCoordinator,
    RuntimeManifestV2UpdateError,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord

TARGET = ("darwin", "arm64", "cpu", "macos-arm64")


def _archive():
    stream = io.BytesIO()
    with ZipFile(stream, "w") as package:
        package.writestr("bin/runtime", "#!/bin/sh\necho ready\n")
    return stream.getvalue()


class _Downloader:
    def __init__(self, payload):
        self.payload = payload

    def download(self, package, destination, **kwargs):
        destination.write_bytes(self.payload)
        return destination


class RuntimeManifestV2InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state_root = Path(self.temp.name) / "state"
        self.state_root.mkdir(mode=0o700)
        self.runtime_root = Path(self.temp.name) / "independent-runtime-volume"
        self.payload = _archive()
        package = RuntimeContractPackage(
            runtime_id="llama.cpp-cli",
            version="1.2.3",
            release_id="release-1",
            os_name=TARGET[0],
            architecture=TARGET[1],
            backend=TARGET[2],
            abi=TARGET[3],
            minimum_app_version="1.0.0",
            artifact_url="https://downloads.example.test/runtime.zip",
            archive=RuntimeArchiveContract(
                "zip",
                len(self.payload),
                4096,
                hashlib.sha256(self.payload).hexdigest(),
                20,
                False,
            ),
            entrypoint=RuntimeEntrypoint("bin/runtime", "native_executable"),
            resources=RuntimeResourceRequirements(1, len(self.payload), 4096, 4096),
            dependencies=(),
            required_capabilities=("gguf-inference",),
            license_id="MIT",
            source_url="https://github.com/example/runtime",
            source_revision="a" * 40,
            provenance_url="https://downloads.example.test/provenance.json",
        )
        now = datetime(2026, 11, 21, 12, 0, tzinfo=UTC)
        verified = VerifiedRuntimeManifest(
            payload=b"verified-manifest",
            manifest={},
            manifest_sequence=4,
            payload_sha256="b" * 64,
            issued_at=now,
            expires_at=datetime(2026, 11, 22, 12, 0, tzinfo=UTC),
        )
        self.manifest = TrustedRuntimeManifestV2(
            verified=verified,
            contract=RuntimeManifestContract(schema_version=2, packages=(package,)),
        )
        resolution = TrustedRuntimeCatalogResolver().resolve(
            self.manifest,
            target=TARGET,
            app_version="1.0.0",
            capabilities=("gguf-inference",),
        )
        self.candidate = resolution.candidates[0]
        self.installer = RuntimeManifestV2Installer(
            app_state_root=self.state_root,
            runtime_root=self.runtime_root,
            app_version="1.0.0",
            capabilities=("gguf-inference",),
        )

    def test_installs_candidate_and_dependency_closure_as_inactive_records(self):
        records = self.installer.install(
            candidate=self.candidate,
            trusted_manifest=self.manifest,
            downloader=_Downloader(self.payload),
        )
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertFalse(record.active)
        self.assertEqual(record.package_sha256, self.candidate.package.archive.sha256)
        installed = self.runtime_root / record.package_directory
        self.assertTrue((installed / record.entrypoint).is_file())
        self.assertFalse((self.runtime_root / "active-runtime.json").exists())
        self.assertEqual(
            ManagedRuntimeRegistry(self.state_root).active(
                "llama.cpp-cli", PlatformTarget(*TARGET)
            ),
            None,
        )

    def test_required_dependencies_are_installed_before_root_and_registered_together(self):
        from dataclasses import replace

        root_package = replace(
            self.candidate.package,
            dependencies=(RuntimeDependency("runtime.dep", "2.0.0", True),),
        )
        dependency = replace(
            self.candidate.package,
            runtime_id="runtime.dep",
            version="2.0.0",
            release_id="release-dependency",
            dependencies=(),
        )
        manifest = TrustedRuntimeManifestV2(
            verified=self.manifest.verified,
            contract=RuntimeManifestContract(
                schema_version=2,
                packages=(root_package, dependency),
            ),
        )
        candidate = TrustedRuntimeCatalogResolver().resolve(
            manifest,
            target=TARGET,
            app_version="1.0.0",
            capabilities=("gguf-inference",),
        ).candidates[0]
        installer = RuntimeManifestV2Installer(
            app_state_root=self.state_root,
            runtime_root=self.runtime_root,
            app_version="1.0.0",
            capabilities=("gguf-inference",),
        )
        records = installer.install(
            candidate=candidate,
            trusted_manifest=manifest,
            downloader=_Downloader(self.payload),
        )
        self.assertEqual(
            [record.runtime_id for record in records],
            ["runtime.dep", "llama.cpp-cli"],
        )
        self.assertTrue(all(not record.active for record in records))
        self.assertEqual(
            {record.runtime_id for record in ManagedRuntimeRegistry(self.state_root).list()},
            {"runtime.dep", "llama.cpp-cli"},
        )

    def test_staging_claim_created_before_directory_is_recovered_after_crash(self):
        class SimulatedProcessCrash(BaseException):
            pass

        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)

        with (
            patch.object(Path, "mkdir", side_effect=SimulatedProcessCrash),
            self.assertRaises(SimulatedProcessCrash),
        ):
            RuntimeManifestV2Installer._create_owned_staging(staging_root)

        markers = list(staging_root.glob("runtime-v2-*.owner"))
        self.assertEqual(len(markers), 1)
        stage = markers[0].with_name(markers[0].name.removesuffix(".owner"))
        self.assertFalse(stage.exists())
        self.assertEqual(markers[0].read_bytes(), b"myagent-runtime-staging-v1\n")

        RuntimeManifestV2Installer._recover_abandoned_staging(staging_root)

        self.assertFalse(markers[0].exists())

    def test_staging_claim_is_removed_when_directory_creation_fails_normally(self):
        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)

        with (
            patch.object(Path, "mkdir", side_effect=OSError("mkdir failed")),
            self.assertRaises(OSError),
        ):
            RuntimeManifestV2Installer._create_owned_staging(staging_root)

        self.assertEqual(list(staging_root.iterdir()), [])

    def test_abandoned_owned_staging_directories_are_recovered(self):
        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)
        abandoned = staging_root / "runtime-v2-abandoned"
        abandoned.mkdir(mode=0o700)
        (abandoned / "partial.bin").write_bytes(b"partial")
        marker = staging_root / "runtime-v2-abandoned.owner"
        marker.write_bytes(b"myagent-runtime-staging-v1\n")
        marker.chmod(0o600)

        self.installer.install(
            candidate=self.candidate,
            trusted_manifest=self.manifest,
            downloader=_Downloader(self.payload),
        )

        self.assertFalse(abandoned.exists())
        self.assertFalse(marker.exists())

    def test_staging_recovery_rejects_excessive_entry_count(self):
        entries = (Path(f"runtime-v2-{index}") for index in range(8193))
        with (
            patch.object(Path, "iterdir", return_value=entries),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_staging_recovery_capacity_exceeded",
            ),
        ):
            RuntimeManifestV2Installer._recover_abandoned_staging(Path("staging"))

    def test_staging_recovery_preserves_oversized_ownership_marker(self):
        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)
        stage = staging_root / "runtime-v2-oversized"
        stage.mkdir(mode=0o700)
        (stage / "keep.txt").write_text("keep")
        marker = staging_root / "runtime-v2-oversized.owner"
        marker.write_bytes(b"myagent-runtime-staging-v1\n" + b"x")

        RuntimeManifestV2Installer._recover_abandoned_staging(staging_root)

        self.assertTrue(stage.is_dir())
        self.assertEqual((stage / "keep.txt").read_text(), "keep")
        self.assertTrue(marker.is_file())

    def test_staging_recovery_preserves_unmarked_and_unknown_entries(self):
        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)
        unmarked = staging_root / "runtime-v2-unmarked"
        unmarked.mkdir(mode=0o700)
        (unmarked / "keep.txt").write_text("keep")
        marked_unknown = staging_root / "runtime-v2-unknown"
        marked_unknown.mkdir(mode=0o700)
        (marked_unknown / "keep.txt").write_text("keep")
        marker = staging_root / "runtime-v2-unknown.owner"
        marker.write_bytes(b"not-myagent-marker")

        self.installer.install(
            candidate=self.candidate,
            trusted_manifest=self.manifest,
            downloader=_Downloader(self.payload),
        )

        self.assertEqual((unmarked / "keep.txt").read_text(), "keep")
        self.assertEqual((marked_unknown / "keep.txt").read_text(), "keep")
        self.assertEqual(marker.read_bytes(), b"not-myagent-marker")

    def test_existing_unowned_staging_entries_are_preserved(self):
        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)
        unrelated = staging_root / "external-owner.txt"
        unrelated.write_text("preserve")
        self.installer.install(
            candidate=self.candidate,
            trusted_manifest=self.manifest,
            downloader=_Downloader(self.payload),
        )
        self.assertEqual(unrelated.read_text(), "preserve")

    def test_crash_after_directory_rename_is_reconciled_before_registry_publication(self):
        class SimulatedProcessCrash(BaseException):
            pass

        with (
            patch.object(
                ManagedRuntimeRegistry,
                "register_many",
                side_effect=SimulatedProcessCrash,
            ),
            self.assertRaises(SimulatedProcessCrash),
        ):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        owned = [
            path for path in self.runtime_root.iterdir()
            if (path / ".myagent-runtime-install-owner").is_file()
        ]
        self.assertEqual(len(owned), 1)
        orphan = owned[0]
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

        with managed_runtime_file_lock(self.state_root):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root, ManagedRuntimeRegistry(self.state_root)
            )

        self.assertFalse(orphan.exists())

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_package_tree_flushes_files_then_directories_bottom_up(self):
        package_root = Path(self.temp.name) / "package"
        nested = package_root / "bin"
        nested.mkdir(parents=True)
        executable = nested / "runtime"
        executable.write_bytes(b"runtime")

        events = []
        with (
            patch.object(
                RuntimeManifestV2Installer,
                "_fsync_regular_file",
                side_effect=lambda path: events.append(("file", path)),
            ),
            patch.object(
                RuntimeManifestV2Installer,
                "_fsync_directory",
                side_effect=lambda path: events.append(("directory", path)),
            ),
        ):
            RuntimeManifestV2Installer._fsync_package_tree(package_root)

        self.assertEqual(
            events,
            [
                ("file", executable),
                ("directory", nested),
                ("directory", package_root),
            ],
        )

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_package_tree_rejects_symlinked_file_before_publication(self):
        package_root = Path(self.temp.name) / "package"
        package_root.mkdir()
        target = package_root / "target"
        target.write_bytes(b"target")
        (package_root / "link").symlink_to(target)

        with self.assertRaises(OSError):
            RuntimeManifestV2Installer._fsync_package_tree(package_root)

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_runtime_directory_fsync_failure_preserves_owned_package_for_recovery(self):
        real_fsync_directory = RuntimeManifestV2Installer._fsync_directory

        def fail_runtime_root(path):
            if Path(path).resolve(strict=True) == self.runtime_root.resolve(strict=True):
                raise OSError("runtime directory fsync failed")
            real_fsync_directory(path)

        with (
            patch.object(
                RuntimeManifestV2Installer,
                "_fsync_directory",
                side_effect=fail_runtime_root,
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_package_publication_sync_failed",
            ),
        ):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        owned = [
            path for path in self.runtime_root.iterdir()
            if path.is_dir()
            and (path / ".myagent-runtime-install-owner").is_file()
        ]
        self.assertEqual(len(owned), 1)
        package_dir = owned[0]
        self.assertTrue((package_dir / "bin" / "runtime").is_file())
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

        with managed_runtime_file_lock(self.state_root):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root,
                ManagedRuntimeRegistry(self.state_root),
            )
        self.assertFalse(package_dir.exists())

    @unittest.skipIf(os.name == "nt", "directory fsync is POSIX-specific")
    def test_ambiguous_registry_commit_preserves_owned_package_for_recovery(self):
        with (
            patch.object(
                ManagedRuntimeRegistry,
                "_fsync_root_directory",
                side_effect=[
                    OSError("registry publish fsync failed"),
                    OSError("registry restore fsync failed"),
                ],
            ),
            self.assertRaisesRegex(RuntimeV2InstallError, "runtime_install_failed"),
        ):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        owned = [
            path for path in self.runtime_root.iterdir()
            if path.is_dir()
            and (path / ".myagent-runtime-install-owner").is_file()
        ]
        self.assertEqual(len(owned), 1)
        package_dir = owned[0]
        self.assertTrue((package_dir / "bin" / "runtime").is_file())
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

        # The next explicit install reconciles the marker against whichever
        # registry state survived the crash; with the visible old state it is
        # safe to remove this now-unreferenced package directory.
        with managed_runtime_file_lock(self.state_root):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root,
                ManagedRuntimeRegistry(self.state_root),
            )
        self.assertFalse(package_dir.exists())

    def test_crash_after_registry_commit_preserves_package_and_clears_marker(self):
        class SimulatedProcessCrash(BaseException):
            pass

        with (
            patch.object(
                RuntimeManifestV2Installer,
                "_remove_publication_marker",
                side_effect=SimulatedProcessCrash,
            ),
            self.assertRaises(SimulatedProcessCrash),
        ):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        registry = ManagedRuntimeRegistry(self.state_root)
        record = registry.list()[0]
        package_dir = self.runtime_root / record.package_directory
        marker = package_dir / ".myagent-runtime-install-owner"
        self.assertTrue(marker.is_file())

        # A later activation must not make a committed directory look orphaned.
        registry.set_active(record.runtime_id, record.version, record.target, True)
        with managed_runtime_file_lock(self.state_root):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root, registry
            )

        self.assertTrue(package_dir.is_dir())
        self.assertFalse(marker.exists())
        self.assertTrue(registry.active(record.runtime_id, record.target).active)

    def test_recovery_accepts_existing_registry_record_with_older_install_timestamp(self):
        class SimulatedProcessCrash(BaseException):
            pass

        records = self.installer.install(
            candidate=self.candidate,
            trusted_manifest=self.manifest,
            downloader=_Downloader(self.payload),
        )
        existing = records[0]
        package_dir = self.runtime_root / existing.package_directory
        shutil.rmtree(package_dir)

        with patch.object(
            RuntimeManifestV2Installer,
            "_remove_publication_marker",
            side_effect=SimulatedProcessCrash,
        ), self.assertRaises(SimulatedProcessCrash):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        marker = package_dir / ".myagent-runtime-install-owner"
        self.assertTrue(marker.is_file())
        with managed_runtime_file_lock(self.state_root):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root, ManagedRuntimeRegistry(self.state_root)
            )

        self.assertTrue(package_dir.is_dir())
        self.assertFalse(marker.exists())

    def test_publication_recovery_preserves_directory_on_registry_path_conflict(self):
        class SimulatedProcessCrash(BaseException):
            pass

        with patch.object(
            ManagedRuntimeRegistry,
            "register_many",
            side_effect=SimulatedProcessCrash,
        ), self.assertRaises(SimulatedProcessCrash):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        package_dir = next(
            path for path in self.runtime_root.iterdir()
            if (path / ".myagent-runtime-install-owner").is_file()
        )
        payload = json.loads(
            (package_dir / ".myagent-runtime-install-owner").read_text().split("\n", 1)[1]
        )
        owned_record = RuntimeRecord.from_dict(payload)
        conflict = RuntimeRecord(
            runtime_id="runtime.other",
            version="9.9.9",
            target=owned_record.target,
            package_sha256=owned_record.package_sha256,
            manifest_sequence=owned_record.manifest_sequence,
            manifest_sha256=owned_record.manifest_sha256,
            candidate_fingerprint=owned_record.candidate_fingerprint,
            package_directory=owned_record.package_directory,
            entrypoint=owned_record.entrypoint,
            installed_at=owned_record.installed_at,
            active=False,
        )
        registry = ManagedRuntimeRegistry(self.state_root)
        registry.register(conflict)

        with (
            managed_runtime_file_lock(self.state_root),
            self.assertRaisesRegex(
                RuntimeV2InstallError, "runtime_publication_recovery_conflict"
            ),
        ):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root, registry
            )

        self.assertTrue(package_dir.is_dir())
        self.assertTrue((package_dir / ".myagent-runtime-install-owner").is_file())

    def test_publication_recovery_preserves_unknown_marker_and_directory(self):
        self.runtime_root.mkdir(mode=0o700)
        external = self.runtime_root / "external-runtime"
        external.mkdir(mode=0o700)
        (external / ".myagent-runtime-install-owner").write_bytes(b"unknown-owner\n")
        (external / "keep.txt").write_text("keep")

        with managed_runtime_file_lock(self.state_root):
            RuntimeManifestV2Installer._recover_abandoned_publications(
                self.runtime_root, ManagedRuntimeRegistry(self.state_root)
            )

        self.assertEqual((external / "keep.txt").read_text(), "keep")
        self.assertEqual(
            (external / ".myagent-runtime-install-owner").read_bytes(),
            b"unknown-owner\n",
        )

    def test_install_lock_covers_download_without_holding_activation_lock(self):
        installer_threads = []

        class LockBoundaryDownloader:
            def download(inner_self, package, destination, **kwargs):
                transaction_acquired = threading.Event()

                def acquire_transaction_lock():
                    with managed_runtime_file_lock(self.state_root):
                        transaction_acquired.set()

                transaction_thread = threading.Thread(target=acquire_transaction_lock)
                transaction_thread.start()
                transaction_thread.join(timeout=5)
                self.assertTrue(transaction_acquired.is_set())
                self.assertFalse(transaction_thread.is_alive())

                install_acquired = threading.Event()

                def acquire_install_lock():
                    with managed_runtime_install_lock(self.state_root):
                        install_acquired.set()

                install_thread = threading.Thread(target=acquire_install_lock)
                install_thread.start()
                install_thread.join(timeout=0.1)
                self.assertFalse(install_acquired.is_set())
                installer_threads.append((install_thread, install_acquired))
                destination.write_bytes(self.payload)
                return destination

        records = self.installer.install(
            candidate=self.candidate,
            trusted_manifest=self.manifest,
            downloader=LockBoundaryDownloader(),
        )
        self.assertEqual(len(records), 1)
        for thread, acquired in installer_threads:
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertTrue(acquired.is_set())

    def test_install_commit_holds_activation_transaction_lock(self):
        original_register_many = ManagedRuntimeRegistry.register_many
        lock_attempts = []

        def verify_transaction_lock(registry, records):
            acquired = threading.Event()

            def acquire_transaction_lock():
                with managed_runtime_file_lock(self.state_root):
                    acquired.set()

            thread = threading.Thread(target=acquire_transaction_lock)
            thread.start()
            thread.join(timeout=0.1)
            self.assertFalse(acquired.is_set())
            lock_attempts.append((thread, acquired))
            return original_register_many(registry, records)

        with patch.object(
            ManagedRuntimeRegistry,
            "register_many",
            verify_transaction_lock,
        ):
            records = self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )

        self.assertEqual(len(records), 1)
        for thread, acquired in lock_attempts:
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertTrue(acquired.is_set())

    def test_artifact_digest_is_rechecked_by_installer(self):
        with self.assertRaisesRegex(RuntimeV2InstallError, "runtime_artifact_digest_mismatch"):
            self.installer.install(
                candidate=self.candidate,
                trusted_manifest=self.manifest,
                downloader=_Downloader(b"x" * len(self.payload)),
            )
        self.assertFalse(self.runtime_root.exists())

    def test_extraction_enforces_cumulative_unpacked_size_before_overrun(self):
        stream = io.BytesIO()
        with ZipFile(stream, "w") as archive:
            archive.writestr("first.bin", b"a" * 3000)
            archive.writestr("second.bin", b"b" * 3000)
        archive_path = self.state_root / "oversized.zip"
        archive_path.write_bytes(stream.getvalue())
        staging = self.state_root / "staging"
        staging.mkdir(mode=0o700)
        helper = RuntimeManifestV2UpdateCoordinator(
            install_root=self.runtime_root,
            runtime_id=self.candidate.runtime_id,
            target=self.candidate.target,
        )
        with self.assertRaisesRegex(
            RuntimeManifestV2UpdateError,
            "runtime_archive_size_limit",
        ):
            helper._extract(self.candidate.package, archive_path, staging)
        self.assertLessEqual(
            sum(path.stat().st_size for path in staging.rglob("*") if path.is_file()),
            3000,
        )

    def test_startup_recovery_removes_only_owned_abandoned_installations(self):
        self.runtime_root.mkdir(mode=0o700)
        staging_root = self.runtime_root / ".staging"
        staging_root.mkdir(mode=0o700)
        abandoned_stage = staging_root / "runtime-v2-abandoned"
        abandoned_stage.mkdir(mode=0o700)
        (abandoned_stage / "partial.bin").write_bytes(b"partial")
        (staging_root / "runtime-v2-abandoned.owner").write_bytes(
            b"myagent-runtime-staging-v1\n"
        )

        unknown_stage = staging_root / "external-stage"
        unknown_stage.mkdir(mode=0o700)
        (unknown_stage / "keep.txt").write_text("keep")

        abandoned_publication = self.runtime_root / "runtime-v2-orphan"
        abandoned_publication.mkdir(mode=0o700)
        record = RuntimeRecord(
            runtime_id="llama.cpp-cli",
            version="9.9.9",
            target=PlatformTarget(*TARGET),
            package_sha256="a" * 64,
            manifest_sequence=9,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            package_directory=abandoned_publication.name,
            entrypoint="bin/runtime",
            installed_at=datetime.now(UTC).isoformat(),
            active=False,
        )
        (abandoned_publication / ".myagent-runtime-install-owner").write_bytes(
            RuntimeManifestV2Installer._publication_marker_payload(record)
        )

        RuntimeManifestV2Installer.recover_abandoned_installations(
            app_state_root=self.state_root,
            runtime_root=self.runtime_root,
        )

        self.assertFalse(abandoned_stage.exists())
        self.assertFalse((staging_root / "runtime-v2-abandoned.owner").exists())
        self.assertTrue((unknown_stage / "keep.txt").is_file())
        self.assertFalse(abandoned_publication.exists())

    def test_startup_recovery_is_noop_when_runtime_root_is_missing(self):
        RuntimeManifestV2Installer.recover_abandoned_installations(
            app_state_root=self.state_root,
            runtime_root=self.runtime_root,
        )
        self.assertFalse(self.runtime_root.exists())

    def test_candidate_drift_is_rejected_before_storage_creation(self):
        from dataclasses import replace
        changed = replace(
            self.candidate,
            candidate_fingerprint="c" * 64,
        )
        with self.assertRaisesRegex(RuntimeV2InstallError, "runtime_candidate_changed_before_install"):
            self.installer.install(
                candidate=changed,
                trusted_manifest=self.manifest,
                downloader=_Downloader(self.payload),
            )
        self.assertFalse(self.runtime_root.exists())


    def _llama_cpp_release_fixture(self, *, publisher_digest=True):
        import struct
        import tarfile

        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        archive_path = Path(self.temp.name) / "llama-release.tar.gz"
        payload = b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x0100000C) + b"\x00" * 24
        with tarfile.open(archive_path, "w:gz") as output:
            item = tarfile.TarInfo("llama-b5000/bin/llama-cli")
            item.size = len(payload)
            item.mode = 0o755
            output.addfile(item, io.BytesIO(payload))
        digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        asset = OfficialReleaseAsset(
            repository="ggml-org/llama.cpp",
            tag_name="b5000",
            release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            name="llama-b5000-bin-macos-arm64.tar.gz",
            download_url=(
                "https://github.com/ggml-org/llama.cpp/releases/download/"
                "b5000/llama-b5000-bin-macos-arm64.tar.gz"
            ),
            size_bytes=archive_path.stat().st_size,
            publisher_sha256=digest if publisher_digest else None,
            target_os="darwin",
            target_architecture="arm64",
        )
        result = {
            "repository": asset.repository,
            "version": asset.tag_name,
            "asset_name": asset.name,
            "path": str(archive_path),
            "size_bytes": asset.size_bytes,
            "sha256": digest,
            "publisher_digest_status": "verified" if publisher_digest else "not_provided",
            "source_url": asset.release_url,
            "download_url": asset.download_url,
            "target": {"os": "darwin", "architecture": "arm64"},
        }
        return OfficialRuntimeReleaseReview(asset), asset, result

    def test_llama_cpp_release_archive_installs_inactive_and_registers_provenance(self):
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._llama_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
        ):
            records = self.installer.install_llama_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.runtime_id, "llama.cpp-cli")
        self.assertEqual(record.source_kind, "direct_upstream_release")
        self.assertEqual(record.release_repository, "ggml-org/llama.cpp")
        self.assertEqual(record.release_tag, "b5000")
        self.assertEqual(record.asset_sha256, download_result["sha256"])
        self.assertEqual(record.publisher_digest_status, "verified")
        self.assertEqual(record.entrypoint, "llama-b5000/bin/llama-cli")
        self.assertFalse(record.active)
        self.assertTrue(
            (self.runtime_root / record.package_directory / record.entrypoint).is_file()
        )
        registry = ManagedRuntimeRegistry(self.state_root)
        self.assertEqual(registry.list(), [record])
        self.assertIsNone(registry.active("llama.cpp-cli", record.target))

    def test_llama_cpp_release_installer_preserves_safe_archive_rejection_code(self):
        from agent.inference.llama_cpp_archive import LlamaCppArchiveError
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._llama_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.llama_cpp_archive.extract_llama_cpp_archive",
                side_effect=LlamaCppArchiveError(
                    "llama_cpp_archive_link_or_special_file_rejected"
                ),
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "llama_cpp_archive_link_or_special_file_rejected",
            ),
        ):
            self.installer.install_llama_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )

        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        published = (
            list(self.runtime_root.glob("llama.cpp-cli-*"))
            if self.runtime_root.exists()
            else []
        )
        self.assertEqual(published, [])

    def test_llama_cpp_release_installer_rejects_archive_digest_drift(self):
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._llama_cpp_release_fixture()
        download_result["sha256"] = "0" * 64
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            self.assertRaisesRegex(RuntimeV2InstallError, "release_provenance_invalid"),
        ):
            self.installer.install_llama_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        self.assertFalse(self.runtime_root.exists())

    def _stable_diffusion_cpp_release_fixture(self, *, publisher_digest=True):
        import struct

        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        archive_path = Path(self.temp.name) / "stable-diffusion-cpp-release.zip"
        payload = b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x0100000C) + b"\x00" * 24
        with ZipFile(archive_path, "w") as output:
            item = ZipInfo("sd-cli")
            item.external_attr = (stat.S_IFREG | 0o755) << 16
            output.writestr(item, payload)
        digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        asset = OfficialReleaseAsset(
            repository="leejet/stable-diffusion.cpp",
            tag_name="master-1202-825c96f",
            release_url=(
                "https://github.com/leejet/stable-diffusion.cpp/releases/tag/"
                "master-1202-825c96f"
            ),
            name="sd-master-825c96f-bin-Darwin-macOS-27.0-arm64.zip",
            download_url=(
                "https://github.com/leejet/stable-diffusion.cpp/releases/download/"
                "master-1202-825c96f/"
                "sd-master-825c96f-bin-Darwin-macOS-27.0-arm64.zip"
            ),
            size_bytes=archive_path.stat().st_size,
            publisher_sha256=digest if publisher_digest else None,
            target_os="darwin",
            target_architecture="arm64",
        )
        result = {
            "repository": asset.repository,
            "version": asset.tag_name,
            "asset_name": asset.name,
            "path": str(archive_path),
            "size_bytes": asset.size_bytes,
            "sha256": digest,
            "publisher_digest_status": "verified" if publisher_digest else "not_provided",
            "source_url": asset.release_url,
            "download_url": asset.download_url,
            "target": {"os": "darwin", "architecture": "arm64"},
        }
        return OfficialRuntimeReleaseReview(asset), asset, result

    def test_stable_diffusion_cpp_release_probe_auto_activates_and_registers_provenance(self):
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner

        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=0,
                    stdout=(
                        b"--diffusion-model --vae --t5xxl "
                        b"--video-frames --cfg-scale --threads "
                        b"--backend --params-backend"
                    ),
                    stderr=b"",
                ),
            ) as probe,
        ):
            records = self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.runtime_id, "stable-diffusion.cpp")
        self.assertEqual(record.source_kind, "direct_upstream_release")
        self.assertEqual(record.release_repository, "leejet/stable-diffusion.cpp")
        self.assertEqual(record.release_tag, "master-1202-825c96f")
        self.assertEqual(record.asset_sha256, download_result["sha256"])
        self.assertEqual(record.publisher_digest_status, "verified")
        self.assertEqual(record.entrypoint, "sd-cli")
        self.assertTrue(record.active)
        self.assertTrue(
            (self.runtime_root / record.package_directory / record.entrypoint).is_file()
        )
        registry = ManagedRuntimeRegistry(self.state_root)
        self.assertEqual(registry.list(), [record])
        self.assertEqual(registry.active("stable-diffusion.cpp", record.target), record)
        probe.assert_called_once()
        probe_arguments = probe.call_args.kwargs
        self.assertEqual(probe_arguments["arguments"], ["--help"])
        self.assertEqual(probe_arguments["timeout_seconds"], 10.0)
        self.assertEqual(
            set(probe_arguments["environment"]),
            {"HOME", "LANG", "PATH", "TMPDIR"},
        )

    def test_startup_reconciliation_activates_existing_release_without_download(self):
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        successful_probe = SimpleNamespace(
            return_code=0,
            stdout=(
                b"--diffusion-model --vae --t5xxl --video-frames "
                b"--cfg-scale --threads --backend --params-backend"
            ),
            stderr=b"",
        )
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(RuntimeProbeRunner, "run", return_value=successful_probe) as probe,
        ):
            installed = self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )[0]
            registry = ManagedRuntimeRegistry(self.state_root)
            registry.set_active(
                installed.runtime_id, installed.version, installed.target, False
            )
            probe.reset_mock()

            result = RuntimeManifestV2Installer.reconcile_stable_diffusion_cpp_at_startup(
                app_state_root=self.state_root,
                runtime_root=self.runtime_root,
            )

        self.assertEqual(result, "active")
        active = registry.active("stable-diffusion.cpp", installed.target)
        self.assertIsNotNone(active)
        self.assertEqual(active.identity, installed.identity)
        probe.assert_called_once()
        self.assertEqual(
            probe.call_args.kwargs["executable"],
            (self.runtime_root / installed.package_directory / "sd-cli").resolve(
                strict=True
            ),
        )
        self.assertEqual(probe.call_args.kwargs["arguments"], ["--help"])


    def test_startup_reconciliation_does_not_guess_between_installed_versions(self):
        from dataclasses import replace
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=0,
                    stdout=(
                        b"--diffusion-model --vae --t5xxl --video-frames "
                        b"--cfg-scale --threads --backend --params-backend"
                    ),
                    stderr=b"",
                ),
            ),
        ):
            installed = self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )[0]
            registry = ManagedRuntimeRegistry(self.state_root)
            alternate_tag = "previous-release"
            alternate = replace(
                installed,
                version=alternate_tag,
                release_tag=alternate_tag,
                candidate_fingerprint="e" * 64,
                package_directory=f"stable-diffusion.cpp-{alternate_tag}-{'e' * 16}",
                asset_url=(
                    "https://github.com/leejet/stable-diffusion.cpp/releases/download/"
                    f"{alternate_tag}/{installed.asset_name}"
                ),
                active=False,
            )
            registry.register(alternate)

            result = RuntimeManifestV2Installer.reconcile_stable_diffusion_cpp_at_startup(
                app_state_root=self.state_root,
                runtime_root=self.runtime_root,
            )

        self.assertEqual(result, "ambiguous_installations")
        self.assertEqual(
            registry.active("stable-diffusion.cpp", installed.target),
            installed,
        )
        self.assertEqual(len(registry.list()), 2)

    def test_startup_reconciliation_deactivates_existing_release_when_probe_fails(self):
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=0,
                    stdout=(
                        b"--diffusion-model --vae --t5xxl --video-frames "
                        b"--cfg-scale --threads --backend --params-backend"
                    ),
                    stderr=b"",
                ),
            ) as probe,
        ):
            installed = self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )[0]
            registry = ManagedRuntimeRegistry(self.state_root)
            self.assertTrue(installed.active)
            probe.return_value = SimpleNamespace(
                return_code=1,
                stdout=b"",
                stderr=b"unsupported option",
            )

            result = RuntimeManifestV2Installer.reconcile_stable_diffusion_cpp_at_startup(
                app_state_root=self.state_root,
                runtime_root=self.runtime_root,
            )

        self.assertEqual(result, "probe_failed")
        self.assertIsNone(registry.active("stable-diffusion.cpp", installed.target))
        self.assertEqual(len(registry.list()), 1)

    def test_stable_diffusion_cpp_runtime_is_not_published_without_thread_budget_option(self):
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=0,
                    stdout=b"--diffusion-model --vae --t5xxl --video-frames --cfg-scale",
                    stderr=b"",
                ),
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "stable_diffusion_cpp_video_capability_probe_failed",
            ),
        ):
            self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

    def test_stable_diffusion_cpp_runtime_is_not_published_without_module_backend_options(
        self,
    ):
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=0,
                    stdout=(
                        b"--diffusion-model --vae --t5xxl --video-frames "
                        b"--cfg-scale --threads --backend"
                    ),
                    stderr=b"",
                ),
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "stable_diffusion_cpp_video_capability_probe_failed",
            ),
        ):
            self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

    def test_stable_diffusion_cpp_runtime_is_not_published_when_video_probe_fails(self):
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=0,
                    stdout=b"--diffusion-model --vae --t5xxl",
                    stderr=b"",
                ),
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "stable_diffusion_cpp_video_capability_probe_failed",
            ),
        ):
            self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )

        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        published = (
            list(self.runtime_root.glob("stable-diffusion.cpp-*"))
            if self.runtime_root.exists()
            else []
        )
        self.assertEqual(published, [])

    def test_failed_new_stable_diffusion_cpp_probe_preserves_previous_active_runtime(self):
        from types import SimpleNamespace

        from agent.inference.runtime_probe_runner import RuntimeProbeRunner
        from agent.inference.system_profiler import SystemProfiler

        target = PlatformTarget(*TARGET)
        previous = RuntimeRecord(
            runtime_id="stable-diffusion.cpp",
            version="previous-release",
            target=target,
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="e" * 64,
            package_directory="stable-diffusion.cpp-previous",
            entrypoint="sd-cli",
            installed_at="2026-12-01T10:00:00+00:00",
            active=False,
            source_kind="direct_upstream_release",
            upstream_source="https://github.com/leejet/stable-diffusion.cpp",
            release_repository="leejet/stable-diffusion.cpp",
            release_tag="previous-release",
            asset_name="sd-previous-bin-Darwin-macOS-27.0-arm64.zip",
            asset_url=(
                "https://github.com/leejet/stable-diffusion.cpp/releases/download/"
                "previous-release/sd-previous-bin-Darwin-macOS-27.0-arm64.zip"
            ),
            asset_size_bytes=128,
            asset_sha256="f" * 64,
            publisher_sha256=None,
            publisher_digest_status="not_provided",
        )
        registry = ManagedRuntimeRegistry(self.state_root)
        previous_active = registry.register_and_activate(previous)
        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()

        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch.object(
                RuntimeProbeRunner,
                "run",
                return_value=SimpleNamespace(
                    return_code=1,
                    stdout=b"",
                    stderr=b"unsupported option",
                ),
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "stable_diffusion_cpp_video_capability_probe_failed",
            ),
        ):
            self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )

        self.assertEqual(
            registry.active("stable-diffusion.cpp", target),
            previous_active,
        )
        self.assertEqual(len(registry.list()), 1)

    def test_stable_diffusion_cpp_installer_preserves_safe_archive_rejection_code(self):
        from agent.inference.stable_diffusion_cpp_archive import (
            StableDiffusionCppArchiveError,
        )
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.stable_diffusion_cpp_archive.extract_stable_diffusion_cpp_archive",
                side_effect=StableDiffusionCppArchiveError(
                    "stable_diffusion_cpp_archive_link_or_special_file_rejected"
                ),
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "stable_diffusion_cpp_archive_link_or_special_file_rejected",
            ),
        ):
            self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )

        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        published = (
            list(self.runtime_root.glob("stable-diffusion.cpp-*"))
            if self.runtime_root.exists()
            else []
        )
        self.assertEqual(published, [])

    def test_stable_diffusion_cpp_release_installer_rejects_archive_digest_drift(self):
        from agent.inference.system_profiler import SystemProfiler

        review, asset, download_result = self._stable_diffusion_cpp_release_fixture()
        download_result["sha256"] = "0" * 64
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            self.assertRaisesRegex(
                RuntimeV2InstallError, "stable_diffusion_cpp_release_provenance_invalid"
            ),
        ):
            self.installer.install_stable_diffusion_cpp_release(
                review=review,
                asset=asset,
                download_result=download_result,
            )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        self.assertFalse(self.runtime_root.exists())

    @unittest.skipUnless(
        sys.platform == "darwin" and platform.machine().lower() in {"arm64", "aarch64"},
        "OpenVINO managed wheel installation is macOS arm64 only",
    )
    def test_openvino_wheelhouse_installs_offline_and_publishes_one_provenance_record(self):
        root = Path(self.temp.name)
        wheelhouse_root = root / "wheelhouses"
        wheelhouse_root.mkdir(mode=0o700)
        fingerprint = "c" * 64
        wheelhouse = wheelhouse_root / fingerprint
        wheelhouse.mkdir(mode=0o700)
        versions = {
            "openvino": "2026.4.1",
            "openvino-genai": "2026.4.1.0",
            "openvino-tokenizers": "2026.4.1.0",
        }
        wheels = []
        package_identity = []
        for project, version in sorted(versions.items()):
            filename = f"{project.replace('-', '_')}-{version}-py3-none-any.whl"
            payload = f"wheel:{project}:{version}".encode()
            (wheelhouse / filename).write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            wheels.append(OpenVinoPyPiWheel(
                project=project,
                version=version,
                filename=filename,
                url=f"https://files.pythonhosted.org/packages/test/{filename}",
                size_bytes=len(payload),
                sha256=digest,
                requires_python=">=3.11",
                requires_dist=(),
            ))
            package_identity.append((project, version, len(payload), digest))
        release_set = OpenVinoPyPiReleaseSet(
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
            wheels=tuple(wheels),
            wheelhouse_fingerprint=fingerprint,
        )
        candidate = OpenVinoDirectUpstreamCandidate(
            python_version=release_set.python_version,
            wheelhouse_id=fingerprint,
            packages=tuple(package_identity),
            candidate_fingerprint="b" * 64,
        )
        commands = []

        def fake_command(command, **kwargs):
            commands.append(command)
            if "-m" in command and "venv" in command:
                venv_root = Path(command[-1])
                binary_dir = venv_root / "bin"
                binary_dir.mkdir(parents=True)
                python = binary_dir / "python"
                python.write_bytes(b"managed-python-test-double")
                python.chmod(0o700)

        with (
            patch.object(
                OpenVinoDirectUpstreamCandidate,
                "from_acquired_wheelhouse",
                return_value=candidate,
            ),
            patch.object(
                RuntimeManifestV2Installer,
                "_run_openvino_command",
                side_effect=fake_command,
            ),
        ):
            records = self.installer.install_openvino_wheelhouse(
                candidate=candidate,
                release_set=release_set,
                wheelhouse_root=wheelhouse_root,
            )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.runtime_id, "openvino")
        self.assertEqual(record.source_kind, "direct_upstream_pypi")
        self.assertEqual(record.wheelhouse_fingerprint, fingerprint)
        self.assertEqual(dict(record.installed_packages), versions)
        self.assertEqual(record.entrypoint, "venv/bin/python")
        self.assertFalse(record.active)
        self.assertEqual(len(commands), 4)
        self.assertIn("check", commands[2])
        pip_command = next(command for command in commands if "pip" in command)
        self.assertIn("--no-index", pip_command)
        self.assertIn("--no-deps", pip_command)
        self.assertEqual(
            len(ManagedRuntimeRegistry(self.state_root).list()),
            1,
        )


if __name__ == "__main__":
    unittest.main()
