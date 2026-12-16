import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from agent.inference.diffusers_offline_bundle_candidate import (
    DiffusersOfflineRuntimeCandidate,
)
from agent.inference.diffusers_offline_sandbox import (
    DiffusersOfflineIsolationError,
    DiffusersOfflineSandboxRunner,
)
from agent.inference.runtime_manifest_v2_installer import (
    RuntimeManifestV2Installer,
    RuntimeV2InstallError,
)
from agent.inference.runtime_registry import ManagedRuntimeRegistry


class DiffusersManagedPythonResolverTests(unittest.TestCase):
    def _runtime(self, root: Path) -> tuple[Path, Path, Path]:
        resources = root / "Contents" / "Resources"
        extraction = resources / "backend" / "_internal"
        extraction.mkdir(parents=True)
        runtime = resources / "managed-cpython"
        interpreter = runtime / "python" / "bin" / "python3.14"
        interpreter.parent.mkdir(parents=True)
        interpreter.write_bytes(b"test interpreter")
        interpreter.chmod(0o700)
        provenance = runtime / "PROVENANCE.json"
        provenance.write_text(
            json.dumps({
                "schema_version": 1,
                "upstream": "astral-sh/python-build-standalone",
                "release": "20261124",
                "asset": (
                    "cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz"
                ),
                "asset_id": "788331023",
                "asset_size_bytes": 27090882,
                "asset_sha256": "4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420",
                "python_version": "3.14.10",
                "target": "macos-arm64",
                "gil_enabled": True,
                "verification": "sha256_verified_before_extraction",
            }),
            encoding="utf-8",
        )
        return extraction, runtime, interpreter

    def test_source_checkout_uses_current_python(self):
        with patch("sys.frozen", False, create=True):
            self.assertEqual(
                RuntimeManifestV2Installer._diffusers_base_python(),
                Path(sys.executable),
            )

    def test_frozen_app_uses_pinned_bundled_interpreter(self):
        with tempfile.TemporaryDirectory() as temporary:
            extraction, _runtime, interpreter = self._runtime(Path(temporary))
            with (
                patch("sys.frozen", True, create=True),
                patch("sys._MEIPASS", str(extraction), create=True),
            ):
                self.assertEqual(
                    RuntimeManifestV2Installer._diffusers_base_python(),
                    interpreter.resolve(),
                )

    def test_frozen_app_rejects_provenance_drift(self):
        with tempfile.TemporaryDirectory() as temporary:
            extraction, runtime, _interpreter = self._runtime(Path(temporary))
            payload = json.loads(
                (runtime / "PROVENANCE.json").read_text(encoding="utf-8")
            )
            payload["asset_sha256"] = "0" * 64
            (runtime / "PROVENANCE.json").write_text(
                __import__("json").dumps(payload),
                encoding="utf-8",
            )
            with (
                patch("sys.frozen", True, create=True),
                patch("sys._MEIPASS", str(extraction), create=True),
                self.assertRaisesRegex(
                    RuntimeV2InstallError,
                    "diffusers_offline_managed_cpython_provenance_invalid",
                ),
            ):
                RuntimeManifestV2Installer._diffusers_base_python()

    def test_frozen_app_rejects_symlinked_interpreter(self):
        with tempfile.TemporaryDirectory() as temporary:
            extraction, runtime, interpreter = self._runtime(Path(temporary))
            target = runtime / "python" / "bin" / "real-python"
            interpreter.rename(target)
            interpreter.symlink_to(target)
            with (
                patch("sys.frozen", True, create=True),
                patch("sys._MEIPASS", str(extraction), create=True),
                self.assertRaisesRegex(
                    RuntimeV2InstallError,
                    "diffusers_offline_managed_cpython_unavailable",
                ),
            ):
                RuntimeManifestV2Installer._diffusers_base_python()


class DiffusersInstallCancellationCheckpointTests(unittest.TestCase):
    def test_no_cancellation_callback_is_a_noop(self):
        RuntimeManifestV2Installer._check_diffusers_install_cancelled(None)

    def test_cancellation_callback_true_is_rejected(self):
        with self.assertRaisesRegex(
            RuntimeV2InstallError, "runtime_install_cancelled"
        ):
            RuntimeManifestV2Installer._check_diffusers_install_cancelled(
                lambda: True
            )

    def test_cancellation_callback_failure_is_fail_closed(self):
        def broken_callback():
            raise OSError("cancellation source unavailable")

        with self.assertRaisesRegex(
            RuntimeV2InstallError, "runtime_cancellation_check_failed"
        ) as raised:
            RuntimeManifestV2Installer._check_diffusers_install_cancelled(
                broken_callback
            )
        self.assertIsInstance(raised.exception.__cause__, OSError)


@unittest.skipUnless(
    sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 14),
    "offline Diffusers bundle contract currently targets CPython 3.14",
)
class DiffusersOfflineRuntimeInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.state_root = root / "state"
        self.state_root.mkdir(mode=0o700)
        self.runtime_root = root / "runtimes"
        self.installer = RuntimeManifestV2Installer(
            app_state_root=self.state_root,
            runtime_root=self.runtime_root,
            app_version="0.1.0",
            capabilities=("python", "metal"),
        )
        self.candidate = DiffusersOfflineRuntimeCandidate(
            python_version="3.14",
            bundle_fingerprint="a" * 64,
            archive_sha256="b" * 64,
            archive_size_bytes=1024,
            packages=(
                ("accelerate", "1.16.0", 10, "c" * 64),
                ("diffusers", "0.43.0", 10, "d" * 64),
                ("torch", "2.15.0", 10, "e" * 64),
                ("transformers", "5.24.1", 10, "f" * 64),
            ),
            candidate_fingerprint="1" * 64,
        )
        wheels = (
            SimpleNamespace(
                project="accelerate", version="1.16.0", filename="accelerate.whl",
                size_bytes=10, sha256="c" * 64,
            ),
            SimpleNamespace(
                project="diffusers", version="0.43.0", filename="diffusers.whl",
                size_bytes=10, sha256="d" * 64,
            ),
            SimpleNamespace(
                project="torch", version="2.15.0", filename="torch.whl",
                size_bytes=10, sha256="e" * 64,
            ),
            SimpleNamespace(
                project="transformers", version="5.24.1", filename="transformers.whl",
                size_bytes=10, sha256="f" * 64,
            ),
        )
        self.verified = SimpleNamespace(
            archive_size_bytes=1024,
            bundle_fingerprint="a" * 64,
            manifest=SimpleNamespace(wheels=wheels),
        )

    def test_sandbox_preflight_failure_blocks_before_archive_extraction_or_registry(self):
        from agent.inference.system_profiler import SystemProfiler

        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch("platform.mac_ver", return_value=("15.0", ("", "", ""), "arm64")),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.verify_diffusers_offline_bundle",
                return_value=self.verified,
            ),
            patch.object(
                DiffusersOfflineRuntimeCandidate,
                "from_verified_bundle",
                return_value=self.candidate,
            ),
            patch(
                "agent.inference.diffusers_offline_sandbox.DiffusersOfflineSandboxRunner.preflight",
                side_effect=DiffusersOfflineIsolationError(
                    "diffusers_offline_isolation_preflight_failed",
                    returncode=-6,
                ),
            ),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen"
            ) as payload_process,
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_offline_isolation_preflight_failed",
            ) as raised,
        ):
            self.installer.install_diffusers_offline_bundle(
                candidate=self.candidate,
                archive_path=Path(self.temporary.name) / "bundle.zip",
            )

        payload_process.assert_not_called()
        self.assertEqual(raised.exception.isolation_returncode, -6)
        self.assertEqual(raised.exception.isolation_signal, "SIGABRT")
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        self.assertFalse(
            any(
                path.name.startswith("diffusers-")
                for path in self.runtime_root.iterdir()
                if path.is_dir()
            )
        )

    def test_candidate_drift_is_rejected_before_runtime_storage_creation(self):
        from agent.inference.system_profiler import SystemProfiler

        changed = DiffusersOfflineRuntimeCandidate(
            python_version="3.14",
            bundle_fingerprint="9" * 64,
            archive_sha256="b" * 64,
            archive_size_bytes=1024,
            packages=self.candidate.packages,
            candidate_fingerprint="8" * 64,
        )
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch("platform.mac_ver", return_value=("15.0", ("", "", ""), "arm64")),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.verify_diffusers_offline_bundle",
                return_value=self.verified,
            ),
            patch.object(
                DiffusersOfflineRuntimeCandidate,
                "from_verified_bundle",
                return_value=changed,
            ),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_offline_candidate_changed_before_install",
            ),
        ):
            self.installer.install_diffusers_offline_bundle(
                candidate=self.candidate,
                archive_path=Path(self.temporary.name) / "bundle.zip",
            )

        self.assertFalse(self.runtime_root.exists())
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])


    def _worker_output_result(self, *, entries_override=None, file_bytes=b"worker-python"):
        from agent.inference.diffusers_offline_xpc_stage import (
            OfflineRuntimeXPCOutputResult,
        )

        root = Path(self.temporary.name) / "offline-runtime-output"
        root.mkdir(mode=0o700)
        stage = root / ("b" * 32)
        stage.mkdir(mode=0o700)
        venv = stage / "venv"
        venv.mkdir(mode=0o700)
        (venv / "bin").mkdir(mode=0o700)
        python = venv / "bin" / "python"
        python.write_bytes(file_bytes)
        python.chmod(0o700)
        entries = entries_override or (
            ("bin", "directory", 0o700, 0, ""),
            (
                "bin/python",
                "file",
                0o700,
                len(file_bytes),
                hashlib.sha256(file_bytes).hexdigest(),
            ),
        )
        return OfflineRuntimeXPCOutputResult(
            request_id="a" * 32,
            stage_id="b" * 32,
            bundle_fingerprint=self.candidate.bundle_fingerprint,
            manifest_sha256="9" * 64,
            entry_count=len(entries),
            total_bytes=sum(item[3] for item in entries if item[1] == "file"),
            manifest_entries=tuple(entries),
            runtime_path=venv,
        )

    def _worker_output_install_patches(self):
        from agent.inference.system_profiler import SystemProfiler

        return (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch("platform.mac_ver", return_value=("15.0", ("", "", ""), "arm64")),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.verify_diffusers_offline_bundle",
                return_value=self.verified,
            ),
            patch.object(
                DiffusersOfflineRuntimeCandidate,
                "from_verified_bundle",
                return_value=self.candidate,
            ),
        )

    def test_verified_worker_runtime_output_is_copied_and_published_inactive(self):
        from contextlib import ExitStack

        output = self._worker_output_result()
        with ExitStack() as stack:
            for item in self._worker_output_install_patches():
                stack.enter_context(item)
            records = self.installer.install_diffusers_offline_runtime_output(
                candidate=self.candidate,
                archive_path=Path(self.temporary.name) / "bundle.zip",
                runtime_output=output,
            )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertFalse(record.active)
        self.assertEqual(record.source_kind, "offline_bundle")
        self.assertEqual(
            (
                self.runtime_root
                / record.package_directory
                / "venv"
                / "bin"
                / "python"
            ).read_bytes(),
            b"worker-python",
        )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [record])
        self.assertEqual(list((self.runtime_root / ".staging").iterdir()), [])

    def test_verified_pypi_worker_output_publishes_direct_upstream_record(self):
        from contextlib import ExitStack
        from dataclasses import replace

        from agent.inference.diffusers_pypi_acquisition import (
            DiffusersPyPiReleaseSet,
            DiffusersPyPiWheel,
        )
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
        )
        from agent.inference.system_profiler import SystemProfiler

        wheelhouse_fingerprint = "9" * 64
        package_rows = (
            ("accelerate", "1.16.0", "a" * 64),
            ("diffusers", "0.43.0", "b" * 64),
            ("torch", "2.15.0", "c" * 64),
            ("transformers", "5.24.1", "d" * 64),
        )
        wheels = tuple(
            DiffusersPyPiWheel(
                project=project,
                version=version,
                filename=f"{project}-{version}-py3-none-any.whl",
                url=f"https://files.pythonhosted.org/packages/{project}.whl",
                size_bytes=10,
                sha256=digest,
                requires_python=None,
                requires_dist=(),
            )
            for project, version, digest in package_rows
        )
        release_set = DiffusersPyPiReleaseSet(
            python_version="3.14",
            wheels=wheels,
            wheelhouse_fingerprint=wheelhouse_fingerprint,
        )
        candidate = DiffusersDirectUpstreamCandidate(
            python_version="3.14",
            wheelhouse_id=wheelhouse_fingerprint,
            packages=tuple(
                (project, version, 10, digest)
                for project, version, digest in package_rows
            ),
            candidate_fingerprint="8" * 64,
        )
        wheelhouse_root = Path(self.temporary.name) / "wheelhouses"
        wheelhouse = wheelhouse_root / wheelhouse_fingerprint
        wheelhouse.mkdir(parents=True, mode=0o700)
        for wheel in wheels:
            (wheelhouse / wheel.filename).write_bytes(b"wheel-data")

        output = replace(
            self._worker_output_result(),
            bundle_fingerprint=wheelhouse_fingerprint,
        )
        with ExitStack() as stack:
            stack.enter_context(patch("sys.platform", "darwin"))
            stack.enter_context(patch("platform.machine", return_value="arm64"))
            stack.enter_context(patch(
                "platform.mac_ver",
                return_value=("15.0", ("", "", ""), "arm64"),
            ))
            stack.enter_context(patch.object(
                SystemProfiler, "_metal_support", return_value=True
            ))
            stack.enter_context(patch.object(
                DiffusersDirectUpstreamCandidate,
                "from_acquired_wheelhouse",
                return_value=candidate,
            ))
            records = self.installer.install_diffusers_wheelhouse_runtime_output(
                candidate=candidate,
                release_set=release_set,
                wheelhouse_root=wheelhouse_root,
                runtime_output=output,
            )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertFalse(record.active)
        self.assertEqual(record.source_kind, "direct_upstream_pypi")
        self.assertEqual(record.upstream_source, "https://pypi.org")
        self.assertEqual(record.wheelhouse_fingerprint, wheelhouse_fingerprint)
        self.assertEqual(record.python_version, "3.14")
        self.assertIsNone(record.bundle_fingerprint)
        self.assertEqual(
            (self.runtime_root / record.package_directory / "venv" / "bin" / "python").read_bytes(),
            b"worker-python",
        )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [record])
        self.assertEqual(list((self.runtime_root / ".staging").iterdir()), [])

    def test_pypi_worker_output_fingerprint_mismatch_is_not_published(self):
        from dataclasses import replace

        from agent.inference.diffusers_pypi_acquisition import DiffusersPyPiReleaseSet
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
        )

        candidate = DiffusersDirectUpstreamCandidate(
            python_version="3.14",
            wheelhouse_id="9" * 64,
            packages=(),
            candidate_fingerprint="8" * 64,
        )
        release_set = DiffusersPyPiReleaseSet(
            python_version="3.14",
            wheels=(),
            wheelhouse_fingerprint="9" * 64,
        )
        output = replace(
            self._worker_output_result(),
            bundle_fingerprint="7" * 64,
        )
        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch("platform.mac_ver", return_value=("15.0", ("", "", ""), "arm64")),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_wheelhouse_runtime_output_identity_invalid",
            ),
        ):
            self.installer.install_diffusers_wheelhouse_runtime_output(
                candidate=candidate,
                release_set=release_set,
                wheelhouse_root=Path(self.temporary.name) / "missing-wheelhouse",
                runtime_output=output,
            )
        self.assertFalse(self.runtime_root.exists())
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

    def test_worker_runtime_output_bundle_identity_mismatch_fails_before_storage(self):
        from dataclasses import replace

        output = replace(
            self._worker_output_result(),
            bundle_fingerprint="8" * 64,
        )
        with self.assertRaisesRegex(
            RuntimeV2InstallError,
            "diffusers_offline_runtime_output_identity_invalid",
        ):
            self.installer.install_diffusers_offline_runtime_output(
                candidate=self.candidate,
                archive_path=Path(self.temporary.name) / "bundle.zip",
                runtime_output=output,
            )
        self.assertFalse(self.runtime_root.exists())
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])

    def test_worker_runtime_output_digest_mismatch_is_not_published(self):
        from contextlib import ExitStack

        output = self._worker_output_result(
            entries_override=(
                ("bin", "directory", 0o700, 0, ""),
                ("bin/python", "file", 0o700, 13, "0" * 64),
            )
        )
        with ExitStack() as stack:
            for item in self._worker_output_install_patches():
                stack.enter_context(item)
            with self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_offline_runtime_output_file_digest_mismatch",
            ):
                self.installer.install_diffusers_offline_runtime_output(
                    candidate=self.candidate,
                    archive_path=Path(self.temporary.name) / "bundle.zip",
                    runtime_output=output,
                )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        self.assertEqual(list((self.runtime_root / ".staging").iterdir()), [])

    def test_worker_runtime_output_rejects_unexpected_files(self):
        from contextlib import ExitStack

        output = self._worker_output_result()
        (output.runtime_path / "bin" / "unexpected").write_bytes(b"extra")
        with ExitStack() as stack:
            for item in self._worker_output_install_patches():
                stack.enter_context(item)
            with self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_offline_runtime_output_inventory_mismatch",
            ):
                self.installer.install_diffusers_offline_runtime_output(
                    candidate=self.candidate,
                    archive_path=Path(self.temporary.name) / "bundle.zip",
                    runtime_output=output,
                )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        self.assertEqual(list((self.runtime_root / ".staging").iterdir()), [])

    def test_worker_runtime_output_copy_honors_cancellation_and_cleans_owned_stage(self):
        from contextlib import ExitStack

        output = self._worker_output_result()
        with ExitStack() as stack:
            for item in self._worker_output_install_patches():
                stack.enter_context(item)
            with self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_install_cancelled",
            ):
                self.installer.install_diffusers_offline_runtime_output(
                    candidate=self.candidate,
                    archive_path=Path(self.temporary.name) / "bundle.zip",
                    runtime_output=output,
                    cancelled=lambda: True,
                )
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [])
        self.assertEqual(list((self.runtime_root / ".staging").iterdir()), [])

    def test_verified_bundle_uses_sandboxed_offline_commands_and_publishes_inactive(self):
        from agent.inference.system_profiler import SystemProfiler

        archive_path = Path(self.temporary.name) / "bundle.zip"
        wheel_digest = hashlib.sha256(b"wheelbytes").hexdigest()
        for wheel in self.verified.manifest.wheels:
            wheel.sha256 = wheel_digest
        with ZipFile(archive_path, "w") as archive:
            archive.writestr("manifest.json", b"verified-manifest")
            archive.writestr("requirements.lock.txt", b"verified-lock")
            for wheel in self.verified.manifest.wheels:
                archive.writestr(f"wheels/{wheel.filename}", b"wheelbytes")
        archive_digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        candidate = DiffusersOfflineRuntimeCandidate(
            python_version="3.14",
            bundle_fingerprint=self.candidate.bundle_fingerprint,
            archive_sha256=archive_digest,
            archive_size_bytes=archive_path.stat().st_size,
            packages=tuple(
                (wheel.project, wheel.version, wheel.size_bytes, wheel.sha256)
                for wheel in sorted(self.verified.manifest.wheels, key=lambda item: item.filename)
            ),
            candidate_fingerprint=self.candidate.candidate_fingerprint,
        )
        verified = SimpleNamespace(
            archive_size_bytes=archive_path.stat().st_size,
            manifest=self.verified.manifest,
        )
        commands = []

        def fake_sandboxed_command(command, **_kwargs):
            commands.append(command)
            if "-m" in command and "venv" in command:
                venv_root = Path(command[-1])
                python_path = venv_root / "bin" / "python"
                python_path.parent.mkdir(parents=True)
                python_path.write_bytes(b"managed-python-test-double")
                python_path.chmod(0o700)

        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch("platform.mac_ver", return_value=("15.0", ("", "", ""), "arm64")),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.verify_diffusers_offline_bundle",
                return_value=verified,
            ),
            patch.object(
                DiffusersOfflineRuntimeCandidate,
                "from_verified_bundle",
                return_value=candidate,
            ),
            patch.object(DiffusersOfflineSandboxRunner, "preflight"),
            patch.object(
                DiffusersOfflineSandboxRunner,
                "run",
                side_effect=fake_sandboxed_command,
            ),
        ):
            records = self.installer.install_diffusers_offline_bundle(
                candidate=candidate,
                archive_path=archive_path,
            )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.source_kind, "offline_bundle")
        self.assertEqual(record.bundle_sha256, archive_digest)
        self.assertEqual(record.bundle_fingerprint, candidate.bundle_fingerprint)
        self.assertFalse(record.active)
        self.assertEqual(ManagedRuntimeRegistry(self.state_root).list(), [record])
        install_command = next(
            command for command in commands if "pip" in command and "install" in command
        )
        self.assertIn("--no-index", install_command)
        self.assertIn("--no-deps", install_command)
        self.assertFalse(any("https://" in item for item in install_command))
        self.assertEqual(len(commands), 4)


    def test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime(self):
        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.runtime_registry import RuntimeRecord
        from agent.inference.system_profiler import SystemProfiler

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        active_record = RuntimeRecord(
            runtime_id="diffusers",
            version="0.42.0",
            target=target,
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="9" * 64,
            package_directory="diffusers-0.42.0-existing",
            entrypoint="venv/bin/python",
            installed_at="2026-12-01T00:00:00+00:00",
            active=True,
            installed_packages=(
                ("accelerate", "1.15.0"),
                ("diffusers", "0.42.0"),
                ("torch", "2.14.0"),
                ("transformers", "5.23.0"),
            ),
            source_kind="offline_bundle",
            bundle_fingerprint="8" * 64,
            bundle_sha256="7" * 64,
            bundle_size_bytes=1024,
            python_version="3.14",
        )
        registry = ManagedRuntimeRegistry(self.state_root)
        registry.register(active_record)

        with (
            patch("sys.platform", "darwin"),
            patch("platform.machine", return_value="arm64"),
            patch("platform.mac_ver", return_value=("15.0", ("", "", ""), "arm64")),
            patch.object(SystemProfiler, "_metal_support", return_value=True),
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.verify_diffusers_offline_bundle",
                return_value=self.verified,
            ),
            patch.object(
                DiffusersOfflineRuntimeCandidate,
                "from_verified_bundle",
                return_value=self.candidate,
            ),
            patch.object(DiffusersOfflineSandboxRunner, "preflight") as preflight,
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen"
            ) as payload_process,
            self.assertRaisesRegex(RuntimeV2InstallError, "runtime_install_cancelled"),
        ):
            self.installer.install_diffusers_offline_bundle(
                candidate=self.candidate,
                archive_path=Path(self.temporary.name) / "bundle.zip",
                cancelled=lambda: True,
            )

        preflight.assert_not_called()
        payload_process.assert_not_called()
        self.assertEqual(registry.list(), [active_record])
        staging_root = self.runtime_root / ".staging"
        self.assertTrue(staging_root.is_dir())
        self.assertEqual(list(staging_root.iterdir()), [])



if __name__ == "__main__":
    unittest.main()
