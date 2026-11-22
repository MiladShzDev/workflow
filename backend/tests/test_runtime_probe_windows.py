from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

from agent.inference.runtime_probe_runner import (
    RuntimeProbeExecutionError,
    RuntimeProbeRunner,
)


@unittest.skipUnless(os.name == "nt", "Windows Job Object integration tests")
class WindowsRuntimeProbeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runner = RuntimeProbeRunner()
        self.executable = Path(sys.executable).resolve()
        self.package_root = self.executable.parent.resolve()

    def _run(self, arguments: tuple[str, ...], *, timeout: float = 2.0):
        return self.runner.run(
            executable=self.executable,
            arguments=arguments,
            package_root=self.package_root,
            timeout_seconds=timeout,
            environment={},
        )

    def test_runs_suspended_process_after_job_assignment(self) -> None:
        result = self._run(("-c", "print('job-object-ok')"))
        self.assertEqual(result.return_code, 0)
        self.assertEqual(result.stdout, b"job-object-ok\r\n")

    def test_job_configures_per_process_and_aggregate_memory_limits(self) -> None:
        from agent.inference.runtime_probe_windows import (
            _JOB_OBJECT_LIMIT_JOB_MEMORY,
            _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
            _JOB_OBJECT_LIMIT_PROCESS_MEMORY,
            _JOB_OBJECT_LIMIT_PROCESS_TIME,
            WindowsJobProcessRunner,
            _ExtendedLimitInformation,
        )

        limits = _ExtendedLimitInformation()
        WindowsJobProcessRunner._configure_resource_limits(
            limits,
            cpu_limit_seconds=10,
            max_memory_bytes=512 * 1024 * 1024,
        )
        self.assertEqual(
            limits.BasicLimitInformation.LimitFlags,
            _JOB_OBJECT_LIMIT_JOB_MEMORY
            | _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            | _JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | _JOB_OBJECT_LIMIT_PROCESS_TIME,
        )
        self.assertEqual(
            limits.BasicLimitInformation.PerProcessUserTimeLimit,
            100_000_000,
        )
        self.assertEqual(limits.ProcessMemoryLimit, 512 * 1024 * 1024)
        self.assertEqual(limits.JobMemoryLimit, 512 * 1024 * 1024)

    def test_timeout_terminates_job(self) -> None:
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_timed_out",
        ):
            self._run(("-c", "import time; time.sleep(20)"), timeout=0.1)

    def test_output_limit_terminates_job(self) -> None:
        script = "import sys; sys.stdout.buffer.write(b'x' * 65537); sys.stdout.flush()"
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_probe_output_limit_exceeded",
        ):
            self._run(("-c", script))

    def test_primary_exit_terminates_descendants_holding_pipe_handles(self) -> None:
        child = "import time; time.sleep(20)"
        parent = (
            "import subprocess,sys; "
            "subprocess.Popen([sys.executable, '-c', "
            + repr(child)
            + "], stdout=sys.stdout, stderr=sys.stderr); "
            "print('parent-exit')"
        )
        result = self._run(("-c", parent))
        self.assertEqual(result.return_code, 0)
        self.assertEqual(result.stdout, b"parent-exit\r\n")


if __name__ == "__main__":
    unittest.main()
