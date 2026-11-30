from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.runtime_manifest_contract import (
    RuntimePythonEnvironmentContract,
    RuntimePythonWheelContract,
)
from agent.inference.runtime_manifest_v2_installer import (
    RuntimeManifestV2Installer,
    RuntimeV2InstallError,
)


@unittest.skipIf(os.name == "nt", "Windows process-tree cancellation is not implemented yet")
class SignedPythonWheelhouseInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        state_root = root / "state"
        state_root.mkdir(mode=0o700)
        self.installer = RuntimeManifestV2Installer(
            app_state_root=state_root,
            runtime_root=root / "runtimes",
            app_version="1.0.0",
            capabilities=("python-runtime",),
        )
        self.stage = root / "stage"
        self.stage.mkdir()
        self.wheelhouse = self.stage / "wheelhouse"
        self.wheelhouse.mkdir()
        self.wheel_bytes = b"reviewed-wheel-fixture"
        (self.wheelhouse / "sample_pkg-1.2.3-py3-none-any.whl").write_bytes(
            self.wheel_bytes
        )
        self.environment = RuntimePythonEnvironmentContract(
            implementation="cpython",
            version=f"{sys.version_info.major}.{sys.version_info.minor}",
            wheelhouse_path="wheelhouse",
            venv_path="venv",
            max_installed_bytes=1024 * 1024,
            wheels=(
                RuntimePythonWheelContract(
                    project="sample-pkg",
                    version="1.2.3",
                    filename="sample_pkg-1.2.3-py3-none-any.whl",
                    sha256=hashlib.sha256(self.wheel_bytes).hexdigest(),
                    size_bytes=len(self.wheel_bytes),
                ),
            ),
        )
        self.package = SimpleNamespace(
            python_environment=self.environment,
            runtime_id="sample",
            os_name={"darwin": "darwin", "linux": "linux", "win32": "windows"}.get(
                sys.platform, "linux"
            ),
        )

    def _fake_command(self, command, *, env, timeout_seconds, cancelled):
        if "-m" in command and "venv" in command:
            venv_root = Path(command[-1])
            python_dir = (
                venv_root / "Scripts"
                if self.package.os_name == "windows"
                else venv_root / "bin"
            )
            python_dir.mkdir(parents=True)
            python_path = python_dir / (
                "python.exe" if self.package.os_name == "windows" else "python"
            )
            python_path.write_bytes(b"managed-python-fixture")
            python_path.chmod(0o700)

    def test_installs_only_exact_verified_wheels_offline_and_checks_closure(self):
        calls = []
        def capture(command, *, env, timeout_seconds, cancelled):
            calls.append((command, env, timeout_seconds))
            self._fake_command(
                command,
                env=env,
                timeout_seconds=timeout_seconds,
                cancelled=cancelled,
            )

        with patch.object(
            self.installer, "_run_openvino_command", side_effect=capture
        ):
            result = self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )

        self.assertTrue(result.is_file())
        install_call = next(
            command for command, _env, _timeout in calls
            if "install" in command
        )
        self.assertIn("--force-reinstall", install_call)
        self.assertIn("--no-index", install_call)
        self.assertIn("--no-deps", install_call)
        self.assertIn("--only-binary=:all:", install_call)
        self.assertEqual(
            install_call[-1],
            str(self.wheelhouse / "sample_pkg-1.2.3-py3-none-any.whl"),
        )
        self.assertTrue(any("check" in command for command, _env, _timeout in calls))
        self.assertTrue(any("-c" in command for command, _env, _timeout in calls))
        self.assertEqual(calls[1][1]["PIP_NO_INDEX"], "1")

    def test_diffusers_install_smoke_checks_pipeline_accelerator_and_video_export(self):
        self.package.runtime_id = "diffusers"
        output = self.stage / "diffusers-install-video-export-smoke.mp4"
        calls = []
        checkpoints = []

        def capture(command, *, env, timeout_seconds, cancelled):
            calls.append((command, env, timeout_seconds))
            if "export_to_video" in command[3]:
                output.write_bytes(bytes([0, 0, 0, 24]) + b"ftypmp42" + bytes(4))

        with patch.object(self.installer, "_run_openvino_command", side_effect=capture):
            self.installer._run_diffusers_install_smoke(
                self.stage / "venv" / "bin" / "python",
                self.stage,
                "darwin",
                cancelled=None,
                checkpoint=checkpoints.append,
            )

        self.assertEqual(len(calls), 2)
        self.assertEqual(
            [event["completed"] for event in checkpoints],
            [4, 5],
        )
        self.assertIn("CogVideoXPipeline", calls[0][0][3])
        self.assertIn("torch.backends.mps.is_available()", calls[0][0][3])
        self.assertIn("export_to_video", calls[1][0][3])
        self.assertEqual(calls[1][1]["PIP_NO_INDEX"], "1")
        self.assertFalse(output.exists())

    def test_diffusers_install_smoke_rejects_missing_video_export_artifact(self):
        self.package.runtime_id = "diffusers"

        with (
            patch.object(self.installer, "_run_openvino_command"),
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_install_smoke_video_invalid",
            ),
        ):
            self.installer._run_diffusers_install_smoke(
                self.stage / "venv" / "bin" / "python",
                self.stage,
                "darwin",
                cancelled=None,
                checkpoint=None,
            )

    def test_diffusers_install_smoke_rejects_unsupported_host(self):
        self.package.runtime_id = "diffusers"
        with self.assertRaisesRegex(
            RuntimeV2InstallError,
            "diffusers_install_smoke_host_unsupported",
        ):
            self.installer._run_diffusers_install_smoke(
                self.stage / "venv" / "bin" / "python",
                self.stage,
                "windows",
                cancelled=None,
                checkpoint=None,
            )

    def test_diffusers_python_install_invokes_smoke_before_returning(self):
        self.package.runtime_id = "diffusers"
        with (
            patch.object(
                self.installer,
                "_run_openvino_command",
                side_effect=self._fake_command,
            ),
            patch.object(self.installer, "_run_diffusers_install_smoke") as smoke,
        ):
            result = self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )

        self.assertTrue(result.is_file())
        smoke.assert_called_once()
        self.assertEqual(smoke.call_args.args[0], result)
        self.assertEqual(smoke.call_args.args[1], self.stage)
        self.assertEqual(smoke.call_args.args[2], self.package.os_name)

    def test_diffusers_smoke_failure_aborts_python_install(self):
        self.package.runtime_id = "diffusers"
        with (
            patch.object(
                self.installer,
                "_run_openvino_command",
                side_effect=self._fake_command,
            ),
            patch.object(
                self.installer,
                "_run_diffusers_install_smoke",
                side_effect=RuntimeV2InstallError("diffusers_install_smoke_failed"),
            ) as smoke,
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "diffusers_install_smoke_failed",
            ),
        ):
            self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )
        smoke.assert_called_once()

    def test_rejects_wheel_digest_mismatch_before_starting_subprocess(self):
        wheel = self.wheelhouse / "sample_pkg-1.2.3-py3-none-any.whl"
        wheel.write_bytes(b"x" * len(self.wheel_bytes))
        with (
            patch.object(self.installer, "_run_openvino_command") as run_command,
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_python_wheel_artifact_digest_mismatch",
            ),
        ):
            self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )
        run_command.assert_not_called()

    def test_rejects_wheel_filename_identity_mismatch_before_subprocess(self):
        wheel = self.environment.wheels[0]
        self.package.python_environment = RuntimePythonEnvironmentContract(
            implementation=self.environment.implementation,
            version=self.environment.version,
            wheelhouse_path=self.environment.wheelhouse_path,
            venv_path=self.environment.venv_path,
            max_installed_bytes=self.environment.max_installed_bytes,
            wheels=(
                RuntimePythonWheelContract(
                    project=wheel.project,
                    version=wheel.version,
                    filename="different_pkg-1.2.3-py3-none-any.whl",
                    sha256=wheel.sha256,
                    size_bytes=wheel.size_bytes,
                ),
            ),
        )
        with (
            patch.object(self.installer, "_run_openvino_command") as run_command,
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_python_wheel_identity_mismatch",
            ),
        ):
            self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )
        run_command.assert_not_called()

    def test_rejects_incompatible_wheel_tags_before_subprocess(self):
        wheel = self.environment.wheels[0]
        self.package.python_environment = RuntimePythonEnvironmentContract(
            implementation=self.environment.implementation,
            version=self.environment.version,
            wheelhouse_path=self.environment.wheelhouse_path,
            venv_path=self.environment.venv_path,
            max_installed_bytes=self.environment.max_installed_bytes,
            wheels=(
                RuntimePythonWheelContract(
                    project=wheel.project,
                    version=wheel.version,
                    filename="sample_pkg-1.2.3-py2-none-any.whl",
                    sha256=wheel.sha256,
                    size_bytes=wheel.size_bytes,
                ),
            ),
        )
        with (
            patch.object(self.installer, "_run_openvino_command") as run_command,
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_python_wheel_target_incompatible",
            ),
        ):
            self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )
        run_command.assert_not_called()

    def test_rejects_python_minor_mismatch_before_creating_environment(self):
        self.package.python_environment = RuntimePythonEnvironmentContract(
            implementation="cpython",
            version="3.99",
            wheelhouse_path="wheelhouse",
            venv_path="venv",
            max_installed_bytes=1024 * 1024,
            wheels=self.environment.wheels,
        )
        with (
            patch.object(self.installer, "_run_openvino_command") as run_command,
            self.assertRaisesRegex(
                RuntimeV2InstallError,
                "runtime_python_interpreter_incompatible",
            ),
        ):
            self.installer._install_signed_python_environment(
                self.stage,
                self.package,
                cancelled=None,
                checkpoint=None,
            )
        run_command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
