import io
import subprocess
import sys
import sysconfig
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock, patch

from agent.inference.diffusers_offline_sandbox import (
    DiffusersOfflineIsolationError,
    DiffusersOfflineSandboxRunner,
    _profile,
    _symlink_components,
    _validate_command_executable,
    _verified_homebrew_opt_bin_executable,
)


class DiffusersOfflineSandboxRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.stage = Path(self.temporary.name) / "stage"
        self.stage.mkdir(mode=0o700)
        self.stage.chmod(0o700)

    def test_profile_denies_network_and_limits_writes_to_stage(self):
        profile = _profile(self.stage)
        self.assertIn("(deny default)", profile)
        self.assertIn("(deny network*)", profile)
        self.assertIn(f'(subpath "{self.stage}")', profile)
        self.assertIn('(literal "/dev/null")', profile)
        self.assertNotIn("(allow file-read*)", profile)
        self.assertNotIn("(allow network", profile)

    def test_profile_allows_minimal_macos_loader_reads_and_executable_mapping(self):
        profile = _profile(self.stage, include_host_python=True)

        self.assertIn('(literal "/")', profile)
        self.assertIn('(subpath "/etc")', profile)
        self.assertIn('(subpath "/private/etc")', profile)
        self.assertIn('(subpath "/private/var/db")', profile)
        self.assertIn("(allow file-map-executable", profile)
        self.assertIn("(allow process-exec", profile)
        self.assertIn(
            f'(subpath "{self.stage}")',
            profile.split("(allow process-exec", 1)[1],
        )
        self.assertIn(
            f'(literal "{Path(sys.executable).resolve()}")',
            profile.split("(allow process-exec", 1)[1],
        )
        self.assertIn(
            f'(literal "{Path(sys.executable).resolve()}")',
            profile,
        )
        self.assertIn(
            f'(subpath "{Path(sys.executable).parent}")',
            profile,
        )
        self.assertIn("(allow file-read-metadata (vnode-type DIRECTORY)", profile)
        base_executable = getattr(sys, "_base_executable", None)
        if base_executable:
            base_path = Path(base_executable)
            self.assertIn(f'(literal "{base_path}")', profile)
            self.assertIn(f'(literal "{base_path.resolve()}")', profile)
            metadata_rules = profile.split("(allow file-read-metadata", 1)[1].split(
                '(allow file-read* file-test-existence', 1
            )[0]
            self.assertIn(f'(literal "{base_path}")', metadata_rules)
            self.assertIn(f'(literal "{base_path.resolve()}")', metadata_rules)
            for parent in base_path.parents:
                self.assertIn(f'(literal "{parent}")', profile)
            bindir_value = sysconfig.get_config_var("BINDIR")
            if isinstance(bindir_value, str) and bindir_value:
                configured_base = Path(bindir_value) / base_path.name
                if (
                    configured_base.is_absolute()
                    and configured_base.resolve(strict=True) == base_path.resolve()
                ):
                    self.assertIn(f'(literal "{configured_base}")', profile)
                    self.assertIn(
                        f'(literal "{configured_base}")',
                        metadata_rules,
                    )
                    for symlink_component in _symlink_components(configured_base):
                        self.assertIn(
                            f'(literal "{symlink_component}")',
                            metadata_rules,
                        )
            homebrew_opt_bin = _verified_homebrew_opt_bin_executable(
                Path(sys.base_prefix),
                base_path,
                base_path.resolve(),
            )
            if homebrew_opt_bin is not None:
                self.assertIn(f'(literal "{homebrew_opt_bin}")', profile)
                self.assertIn(f'(literal "{homebrew_opt_bin}")', metadata_rules)
                self.assertIn(
                    f'(literal "{homebrew_opt_bin}")',
                    profile.split("(allow file-map-executable", 1)[1],
                )
                for symlink_component in _symlink_components(homebrew_opt_bin):
                    self.assertIn(
                        f'(literal "{symlink_component}")',
                        metadata_rules,
                    )
                formula_executable = (
                    homebrew_opt_bin.parent.parent.resolve(strict=True)
                    / "bin"
                    / base_path.name
                )
                if (
                    formula_executable.resolve(strict=True)
                    == base_path.resolve()
                ):
                    self.assertIn(
                        f'(literal "{formula_executable}")',
                        profile,
                    )
                    self.assertIn(
                        f'(literal "{formula_executable}")',
                        metadata_rules,
                    )
                    self.assertIn(
                        f'(literal "{formula_executable}")',
                        profile.split("(allow file-map-executable", 1)[0],
                    )
                    for parent in formula_executable.parents:
                        self.assertIn(
                            f'(literal "{parent}")',
                            profile,
                        )
                    for symlink_component in _symlink_components(formula_executable):
                        self.assertIn(
                            f'(literal "{symlink_component}")',
                            metadata_rules,
                        )
            self.assertNotIn('(subpath "/opt/homebrew")', profile)
        for parent in self.stage.parents:
            self.assertIn(f'(literal "{parent}")', profile)
        for parent in Path(sys.executable).resolve().parents:
            self.assertIn(f'(literal "{parent}")', profile)
        self.assertIn(
            f'(subpath "{self.stage}")',
            profile,
        )
        self.assertIn(
            f'(literal "{Path(sys.executable).resolve()}")',
            profile.split("(allow file-map-executable", 1)[1],
        )
        for root in (
            "/Library/Apple/System/Library/Frameworks",
            "/Library/Apple/System/Library/PrivateFrameworks",
            "/System/Library/Frameworks",
            "/System/Library/PrivateFrameworks",
            "/System/Library/SubFrameworks",
            "/usr/lib",
        ):
            self.assertIn(f'(subpath "{root}")', profile)

        # The diagnostic profile's broad root-read exception is not allowed
        # in production; only the root vnode itself may be inspected.
        self.assertNotIn('(subpath "/")', profile)
        self.assertIn("(deny network*)", profile)
        self.assertIn(f'(allow file-write* (subpath "{self.stage}")', profile)

    def test_homebrew_opt_bin_alias_is_resolved_from_cellar_layout(self):
        homebrew = self.stage / "homebrew"
        cellar_root = homebrew / "Cellar"
        formula_root = cellar_root / "python@3.14" / "3.14.6"
        base_prefix = (
            formula_root
            / "Frameworks"
            / "Python.framework"
            / "Versions"
            / "3.14"
        )
        base_executable = base_prefix / "bin" / "python3.14"
        base_executable.parent.mkdir(parents=True)
        base_executable.write_bytes(b"python executable")
        # Homebrew exposes the framework interpreter through the formula's
        # bin directory; opt/<formula>/bin/python is the public alias.
        formula_bin = formula_root / "bin"
        formula_bin.mkdir(parents=True)
        (formula_bin / "python3.14").symlink_to(base_executable)
        opt_directory = homebrew / "opt"
        opt_directory.mkdir(parents=True)
        formula_alias = opt_directory / "python@3.14"
        formula_alias.symlink_to(formula_root, target_is_directory=True)
        expected = formula_alias / "bin" / "python3.14"

        actual = _verified_homebrew_opt_bin_executable(
            base_prefix,
            base_executable,
            base_executable.resolve(),
        )

        self.assertEqual(actual, expected)

        formula_alias.unlink()
        formula_alias.symlink_to(self.stage / "outside", target_is_directory=True)
        self.assertIsNone(
            _verified_homebrew_opt_bin_executable(
                base_prefix,
                base_executable,
                base_executable.resolve(),
            )
        )

    def test_symlink_components_returns_only_exact_symlink_vnodes(self):
        target = self.stage / "python-target"
        target.write_text("python")
        alias = self.stage / "python-alias"
        alias.symlink_to(target)
        nested = alias / "bin" / "python"
        expected = tuple(
            candidate
            for candidate in (Path("/var"), alias)
            if candidate.is_symlink()
        )
        self.assertEqual(_symlink_components(nested), expected)

    def test_preflight_rejects_non_private_stage(self):
        self.stage.chmod(0o755)
        with self.assertRaisesRegex(
            DiffusersOfflineIsolationError,
            "diffusers_offline_isolation_stage_permissions",
        ):
            DiffusersOfflineSandboxRunner.preflight(self.stage)

    def test_preflight_fails_closed_and_exposes_signal_diagnostic(self):
        with (
            patch("sys.platform", "darwin"),
            patch("agent.inference.diffusers_offline_sandbox._SANDBOX_EXEC") as sandbox,
            patch("agent.inference.diffusers_offline_sandbox._TRUE") as true,
            patch("agent.inference.diffusers_offline_sandbox.os.access", return_value=True),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.run",
                return_value=CompletedProcess(
                    [], -6, stderr=b"sandbox-exec: profile startup aborted"
                ),
            ),
        ):
            sandbox.is_file.return_value = True
            true.is_file.return_value = True
            with self.assertRaisesRegex(
                DiffusersOfflineIsolationError,
                "diffusers_offline_isolation_preflight_failed",
            ) as raised:
                DiffusersOfflineSandboxRunner.preflight(self.stage)

        self.assertEqual(raised.exception.returncode, -6)
        self.assertEqual(raised.exception.signal_name, "SIGABRT")
        self.assertEqual(
            raised.exception.stderr_excerpt,
            "sandbox-exec: profile startup aborted",
        )

    def test_preflight_stderr_excerpt_is_bounded(self):
        with (
            patch("sys.platform", "darwin"),
            patch("agent.inference.diffusers_offline_sandbox._SANDBOX_EXEC") as sandbox,
            patch("agent.inference.diffusers_offline_sandbox._TRUE") as true,
            patch("agent.inference.diffusers_offline_sandbox.os.access", return_value=True),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.run",
                return_value=CompletedProcess([], -1, stderr=b"x" * 9000),
            ),
        ):
            sandbox.is_file.return_value = True
            true.is_file.return_value = True
            with self.assertRaises(DiffusersOfflineIsolationError) as raised:
                DiffusersOfflineSandboxRunner.preflight(self.stage)

        self.assertEqual(len(raised.exception.stderr_excerpt or ""), 8192)

    def test_preflight_uses_the_same_python_read_policy_as_payload_commands(self):
        with (
            patch("sys.platform", "darwin"),
            patch("agent.inference.diffusers_offline_sandbox._SANDBOX_EXEC") as sandbox,
            patch("agent.inference.diffusers_offline_sandbox._TRUE") as true,
            patch("agent.inference.diffusers_offline_sandbox.os.access", return_value=True),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.run",
                return_value=CompletedProcess([], 0),
            ) as run,
        ):
            sandbox.is_file.return_value = True
            true.is_file.return_value = True
            DiffusersOfflineSandboxRunner.preflight(self.stage)

        command = run.call_args.args[0]
        self.assertIn("(subpath", command[2])
        self.assertIn(str(Path(sys.prefix).resolve()), command[2])

    def test_run_rejects_non_python_executable_before_preflight(self):
        with (
            patch.object(DiffusersOfflineSandboxRunner, "preflight") as preflight,
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen"
            ) as popen,
            self.assertRaisesRegex(
                DiffusersOfflineIsolationError,
                "diffusers_offline_isolation_command_invalid",
            ),
        ):
            DiffusersOfflineSandboxRunner.run(
                ["/bin/sh", "-c", "true"],
                stage_root=self.stage,
                env={"PATH": "/usr/bin"},
                timeout_seconds=5,
            )
        preflight.assert_not_called()
        popen.assert_not_called()

    def test_run_rejects_staging_interpreter_symlink_escape(self):
        external = Path(self.temporary.name) / "external-python"
        external.write_bytes(b"not-an-interpreter")
        external.chmod(0o700)
        venv_bin = self.stage / "venv" / "bin"
        venv_bin.mkdir(parents=True)
        interpreter = venv_bin / "python"
        interpreter.symlink_to(external)
        with (
            patch.object(DiffusersOfflineSandboxRunner, "preflight") as preflight,
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen"
            ) as popen,
            self.assertRaisesRegex(
                DiffusersOfflineIsolationError,
                "diffusers_offline_isolation_command_invalid",
            ),
        ):
            DiffusersOfflineSandboxRunner.run(
                [str(interpreter), "-m", "pip", "check"],
                stage_root=self.stage,
                env={"PATH": "/usr/bin"},
                timeout_seconds=5,
            )
        preflight.assert_not_called()
        popen.assert_not_called()

    def test_run_can_capture_bounded_stderr_and_exit_diagnostics(self):
        process = Mock()
        process.poll.side_effect = [None, 1]
        process.returncode = 1
        process.stderr = io.BytesIO(b"wheel bootstrap failed")
        with (
            patch.object(DiffusersOfflineSandboxRunner, "preflight"),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen",
                return_value=process,
            ) as popen,
            self.assertRaisesRegex(
                DiffusersOfflineIsolationError,
                "diffusers_offline_isolation_command_failed",
            ) as raised,
        ):
            DiffusersOfflineSandboxRunner.run(
                [sys.executable, "-c", "raise SystemExit(1)"],
                stage_root=self.stage,
                env={"PATH": "/usr/bin"},
                timeout_seconds=5,
                capture_stderr=True,
            )

        self.assertEqual(raised.exception.returncode, 1)
        self.assertIsNone(raised.exception.signal_name)
        self.assertEqual(raised.exception.stderr_excerpt, "wheel bootstrap failed")
        self.assertTrue(process.stderr.closed)
        self.assertIs(popen.call_args.kwargs["stderr"], subprocess.PIPE)
        launched = popen.call_args.args[0]
        self.assertEqual(launched[-3], str(Path(sys.executable).resolve()))

    def test_run_normalizes_only_paths_resolved_inside_staging(self):
        process = Mock()
        process.poll.return_value = 0
        process.returncode = 0
        stage_alias = str(self.stage / "nested" / ".." / "target")
        with (
            patch.object(DiffusersOfflineSandboxRunner, "preflight"),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen",
                return_value=process,
            ) as popen,
        ):
            DiffusersOfflineSandboxRunner.run(
                [sys.executable, "-c", "pass", stage_alias, "/outside/path"],
                stage_root=self.stage,
                env={
                    "PATH": "/usr/bin",
                    "HOME": str(self.stage),
                    "TMPDIR": str(self.stage),
                },
                timeout_seconds=5,
            )

        launched = popen.call_args.args[0]
        self.assertEqual(launched[-2], str((self.stage / "target").resolve()))
        self.assertEqual(launched[-1], "/outside/path")
        launched_env = popen.call_args.kwargs["env"]
        self.assertEqual(launched_env["HOME"], str(self.stage.resolve()))
        self.assertEqual(launched_env["TMPDIR"], str(self.stage.resolve()))

    def test_command_executable_accepts_parent_alias_resolving_inside_stage(self):
        venv = self.stage / "venv"
        venv.mkdir()
        executable = venv / "python"
        executable.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
        executable.chmod(0o700)

        stage_alias = self.stage.parent / "stage-alias"
        stage_alias.symlink_to(self.stage, target_is_directory=True)
        aliased_executable = stage_alias / "venv" / "python"

        _validate_command_executable(
            [str(aliased_executable)],
            self.stage.resolve(strict=True),
        )

    def test_command_executable_rejects_symlinked_executable_inside_stage(self):
        target = self.stage / "python-real"
        target.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
        target.chmod(0o700)
        executable = self.stage / "python"
        executable.symlink_to(target)

        with self.assertRaisesRegex(
            DiffusersOfflineIsolationError,
            "diffusers_offline_isolation_command_invalid",
        ):
            _validate_command_executable([str(executable)], self.stage.resolve())

    def test_run_stderr_capture_is_bounded(self):
        process = Mock()
        process.poll.side_effect = [None, 1]
        process.returncode = 1
        process.stderr = io.BytesIO(b"x" * 12000)
        with (
            patch.object(DiffusersOfflineSandboxRunner, "preflight"),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen",
                return_value=process,
            ),
            self.assertRaises(DiffusersOfflineIsolationError) as raised,
        ):
            DiffusersOfflineSandboxRunner.run(
                [sys.executable, "-c", "raise SystemExit(1)"],
                stage_root=self.stage,
                env={"PATH": "/usr/bin"},
                timeout_seconds=5,
                capture_stderr=True,
            )

        self.assertEqual(len(raised.exception.stderr_excerpt), 8192)

    @unittest.skipUnless(sys.platform == "darwin", "macOS Seatbelt integration only")
    def test_macos_sandbox_executes_host_and_staging_python(self):
        venv = self.stage / "venv"
        base_env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(self.stage),
            "TMPDIR": str(self.stage),
        }

        def run_with_diagnostics(command):
            try:
                DiffusersOfflineSandboxRunner.run(
                    command,
                    stage_root=self.stage,
                    env=base_env,
                    timeout_seconds=180,
                    capture_stderr=True,
                )
            except DiffusersOfflineIsolationError as exc:
                self.fail(
                    f"{exc.reason}; returncode={exc.returncode}; "
                    f"signal={exc.signal_name}; stderr={exc.stderr_excerpt!r}"
                )

        run_with_diagnostics(
            [
                sys.executable,
                "-I",
                "-S",
                "-m",
                "venv",
                "--copies",
                "--without-pip",
                str(venv),
            ]
        )
        staged_python = venv / "bin" / "python"
        run_with_diagnostics(
            [
                str(staged_python),
                "-I",
                "-S",
                "-c",
                "assert sum((1, 2, 3)) == 6",
            ]
        )

    def test_run_does_not_start_payload_when_preflight_fails(self):
        with (
            patch.object(
                DiffusersOfflineSandboxRunner,
                "preflight",
                side_effect=DiffusersOfflineIsolationError(
                    "diffusers_offline_isolation_preflight_failed"
                ),
            ),
            patch(
                "agent.inference.diffusers_offline_sandbox.subprocess.Popen"
            ) as popen,
            self.assertRaisesRegex(
                DiffusersOfflineIsolationError,
                "diffusers_offline_isolation_preflight_failed",
            ),
        ):
            DiffusersOfflineSandboxRunner.run(
                [sys.executable, "-c", "pass"],
                stage_root=self.stage,
                env={"PATH": "/usr/bin"},
                timeout_seconds=5,
            )
        popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
