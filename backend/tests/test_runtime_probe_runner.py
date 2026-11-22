from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.runtime_probe_runner import (
    RuntimeProbeExecutionError,
    RuntimeProbeResult,
    RuntimeProbeRunner,
)
from agent.inference.runtime_probe_windows import (
    _JOB_OBJECT_LIMIT_JOB_MEMORY,
    _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    _JOB_OBJECT_LIMIT_PROCESS_MEMORY,
    _JOB_OBJECT_LIMIT_PROCESS_TIME,
    WindowsJobProcessRunner,
    _ExtendedLimitInformation,
)


@unittest.skipUnless(os.name == "posix", "POSIX process runner tests")
class RuntimeProbeRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.package_root = Path(self.temporary.name)
        self.runner = RuntimeProbeRunner()

    def _executable(self, name: str, body: str) -> Path:
        path = self.package_root / name
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(0o700)
        return path

    def _run(self, executable: Path, *, timeout: float = 2.0):
        return self.runner.run(
            executable=executable,
            arguments=(),
            package_root=self.package_root,
            timeout_seconds=timeout,
            environment={},
        )

    def test_runs_explicit_executable_without_inheriting_environment(self) -> None:
        executable = self._executable("probe", 'printf "%s" "${UNTRUSTED_VALUE-unset}"\n')
        result = self._run(executable)
        self.assertEqual(result.return_code, 0)
        self.assertEqual(result.stdout, b"unset")
        self.assertEqual(result.stderr, b"")

    def test_posix_child_inherits_cpu_and_supported_memory_limits(self) -> None:
        executable = self.package_root / "limits-probe"
        executable.write_text(
            f"#!{sys.executable}\n"
            "import json, resource\n"
            "print(json.dumps({\"cpu\": resource.getrlimit(resource.RLIMIT_CPU), "
            "\"memory\": resource.getrlimit(resource.RLIMIT_AS)}))\n",
            encoding="utf-8",
        )
        executable.chmod(0o700)
        result = self._run(executable)
        self.assertEqual(result.return_code, 0, result.stderr.decode(errors="replace"))
        limits = __import__("json").loads(result.stdout)
        self.assertGreater(limits["cpu"][0], 0)
        self.assertLessEqual(limits["cpu"][0], limits["cpu"][1])
        self.assertLessEqual(
            limits["cpu"][1],
            RuntimeProbeRunner.MAX_CPU_SECONDS_PER_PROCESS,
        )
        if sys.platform != "darwin":
            self.assertGreater(limits["memory"][0], 0)
            self.assertLessEqual(limits["memory"][0], limits["memory"][1])
            self.assertLessEqual(
                limits["memory"][1],
                RuntimeProbeRunner.MAX_ADDRESS_SPACE_BYTES_PER_PROCESS,
            )

    def test_nonzero_exit_is_returned_as_probe_evidence(self) -> None:
        executable = self._executable("probe", "exit 7\n")
        result = self._run(executable)
        self.assertEqual(result.return_code, 7)

    def test_primary_exit_terminates_descendants_holding_pipe_handles(self) -> None:
        executable = self.package_root / "probe"
        child = (
            "import signal, time; "
            "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
            "time.sleep(20)"
        )
        executable.write_text(
            f"#!{sys.executable}\n"
            "import subprocess, sys\n"
            "subprocess.Popen([sys.executable, '-c', "
            + repr(child)
            + "], stdout=sys.stdout, stderr=sys.stderr)\n"
            "print('parent-exit', flush=True)\n",
            encoding="utf-8",
        )
        executable.chmod(0o700)

        result = self._run(executable, timeout=2.0)

        self.assertEqual(result.return_code, 0)
        self.assertEqual(result.stdout, b"parent-exit\n")
        self.assertLess(result.duration_seconds, 1.5)

    def test_timeout_terminates_probe_process_group(self) -> None:
        executable = self._executable("probe", "/bin/sleep 5\n")
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_timed_out",
        ):
            self._run(executable, timeout=0.1)

    def test_stdout_limit_is_enforced_while_streaming(self) -> None:
        executable = self._executable(
            "probe",
            "/usr/bin/head -c 65537 /dev/zero\n",
        )
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_output_limit_exceeded",
        ):
            self._run(executable)

    def test_rejects_executable_outside_package_root(self) -> None:
        with tempfile.TemporaryDirectory() as outside:
            executable = Path(outside) / "probe"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            with self.assertRaisesRegex(
                RuntimeProbeExecutionError,
                "runtime_probe_executable_invalid",
            ):
                self._run(executable)

    def test_rejects_symlinked_executable(self) -> None:
        executable = self._executable("real-probe", "exit 0\n")
        link = self.package_root / "probe-link"
        link.symlink_to(executable)
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_path_invalid",
        ):
            self._run(link)

    def test_rejects_invalid_arguments_and_environment(self) -> None:
        executable = self._executable("probe", "exit 0\n")
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_arguments_invalid",
        ):
            self.runner.run(
                executable=executable,
                arguments=("--unsafe\x00argument",),
                package_root=self.package_root,
                timeout_seconds=1,
                environment={},
            )
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_environment_invalid",
        ):
            self.runner.run(
                executable=executable,
                arguments=(),
                package_root=self.package_root,
                timeout_seconds=1,
                environment={"PATH": "ok", "LD_PRELOAD": "unreviewed"},
            )
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_arguments_invalid",
        ):
            self.runner.run(
                executable=executable,
                arguments=(chr(0xD800),),
                package_root=self.package_root,
                timeout_seconds=1,
                environment={},
            )
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_environment_invalid",
        ):
            self.runner.run(
                executable=executable,
                arguments=(),
                package_root=self.package_root,
                timeout_seconds=1,
                environment={"LANG": chr(0xD800)},
            )

    def test_rejects_timeout_outside_policy(self) -> None:
        executable = self._executable("probe", "exit 0\n")
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_timeout_invalid",
        ):
            self._run(executable, timeout=60)

    def test_rejects_non_finite_and_unrepresentable_timeouts(self) -> None:
        executable = self._executable("probe", "exit 0\n")
        for timeout in (float("nan"), float("inf"), float("-inf"), 10**10000):
            with self.subTest(timeout_type=type(timeout).__name__), self.assertRaisesRegex(
                RuntimeProbeExecutionError,
                "runtime_probe_timeout_invalid",
            ):
                self._run(executable, timeout=timeout)

    def test_rejects_probe_capacity_exhaustion(self) -> None:
        executable = self._executable("probe", "exit 0\n")
        acquired = [self.runner._capacity.acquire(blocking=False) for _ in range(
            self.runner.MAX_CONCURRENT_PROBES
        )]
        self.assertTrue(all(acquired))
        try:
            with self.assertRaisesRegex(
                RuntimeProbeExecutionError,
                "runtime_probe_capacity_exhausted",
            ):
                self._run(executable)
        finally:
            for _ in acquired:
                self.runner._capacity.release()


class RuntimeProbeDispatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runner = RuntimeProbeRunner()

    def test_windows_job_runner_declares_per_process_and_aggregate_memory_limits(self) -> None:
        limits = _ExtendedLimitInformation()
        WindowsJobProcessRunner._configure_resource_limits(
            limits,
            cpu_limit_seconds=3,
            max_memory_bytes=512 * 1024 * 1024,
        )
        self.assertEqual(
            limits.BasicLimitInformation.LimitFlags,
            _JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | _JOB_OBJECT_LIMIT_PROCESS_TIME
            | _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            | _JOB_OBJECT_LIMIT_JOB_MEMORY,
        )
        self.assertEqual(
            limits.BasicLimitInformation.PerProcessUserTimeLimit,
            30_000_000,
        )
        self.assertEqual(limits.ProcessMemoryLimit, 512 * 1024 * 1024)
        self.assertEqual(limits.JobMemoryLimit, 512 * 1024 * 1024)

    def test_routes_windows_execution_to_job_object_supervisor(self) -> None:
        executable = Path("/package/probe.exe")
        package_root = Path("/package")
        with (
            patch("agent.inference.runtime_probe_runner.os.name", "nt"),
            patch.object(
                RuntimeProbeRunner,
                "_validate_paths",
                return_value=(executable, package_root),
            ),
            patch.object(
                WindowsJobProcessRunner,
                "run",
                return_value=RuntimeProbeResult(0, b"ok", b"", 0.01),
            ) as windows_run,
        ):
            result = self.runner.run(
                executable=executable,
                arguments=("--health",),
                package_root=package_root,
                timeout_seconds=1,
                environment={"LANG": "C"},
            )

        self.assertEqual(result.stdout, b"ok")
        self.assertEqual(windows_run.call_args.kwargs["arguments"], ("--health",))
        self.assertEqual(
            windows_run.call_args.kwargs["cpu_limit_seconds"],
            1,
        )
        self.assertEqual(
            windows_run.call_args.kwargs["max_memory_bytes"],
            RuntimeProbeRunner.MAX_ADDRESS_SPACE_BYTES_PER_PROCESS,
        )
        self.assertEqual(
            windows_run.call_args.kwargs["max_output_bytes_per_stream"],
            RuntimeProbeRunner.MAX_OUTPUT_BYTES_PER_STREAM,
        )


if __name__ == "__main__":
    unittest.main()
