"""Bounded, shell-free process execution for release-owned runtime probes.

This runner is a primitive, not a default llama.cpp policy. Callers must supply
reviewed argument vectors and a minimal explicit environment. POSIX uses process
groups; Windows uses a suspended process assigned to a kill-on-close Job Object.
"""
from __future__ import annotations

import math
import os
import re
import selectors
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path


class RuntimeProbeExecutionError(RuntimeError):
    """A runtime probe could not be executed within its safety contract."""


@dataclass(frozen=True, slots=True)
class RuntimeProbeResult:
    return_code: int
    stdout: bytes
    stderr: bytes
    duration_seconds: float


class RuntimeProbeRunner:
    """Run trusted entrypoints with bounded time, output and concurrency."""

    MAX_TIMEOUT_SECONDS = 30.0
    MIN_TIMEOUT_SECONDS = 0.1
    MAX_OUTPUT_BYTES_PER_STREAM = 64 * 1024
    MAX_ARGUMENTS = 64
    MAX_ARGUMENT_BYTES = 4096
    MAX_TOTAL_ARGUMENT_BYTES = 64 * 1024
    MAX_ENVIRONMENT_ITEMS = 64
    MAX_ENVIRONMENT_VALUE_BYTES = 4096
    MAX_TOTAL_ENVIRONMENT_BYTES = 16 * 1024
    MAX_CONCURRENT_PROBES = 2
    MAX_CPU_SECONDS_PER_PROCESS = 30
    MAX_ADDRESS_SPACE_BYTES_PER_PROCESS = 512 * 1024 * 1024
    _POSIX_LIMIT_BOOTSTRAP = (
        "import os, resource, sys\n"
        "cpu_limit = int(sys.argv[1])\n"
        "memory_limit = int(sys.argv[2])\n"
        "limits = [(resource.RLIMIT_CPU, cpu_limit)]\n"
        "if sys.platform != 'darwin':\n"
        "    limits.append((resource.RLIMIT_AS, memory_limit))\n"
        "for resource_id, requested in limits:\n"
        "    soft, hard = resource.getrlimit(resource_id)\n"
        "    effective_hard = requested if hard == resource.RLIM_INFINITY else min(requested, hard)\n"
        "    effective_soft = effective_hard if soft == resource.RLIM_INFINITY else min(soft, effective_hard)\n"
        "    resource.setrlimit(resource_id, (effective_soft, effective_hard))\n"
        "executable = sys.argv[3]\n"
        "os.execve(executable, [executable, *sys.argv[4:]], os.environ)\n"
    )
    _ENVIRONMENT_KEY = re.compile(r"^[A-Z_][A-Z0-9_]{0,63}$")
    _ALLOWED_ENVIRONMENT_KEYS = frozenset({"HOME", "LANG", "LC_ALL", "PATH", "TMPDIR"})
    _capacity = threading.BoundedSemaphore(MAX_CONCURRENT_PROBES)

    def run(
        self,
        *,
        executable: str | Path,
        arguments: Sequence[str],
        package_root: str | Path,
        timeout_seconds: float,
        environment: Mapping[str, str],
    ) -> RuntimeProbeResult:
        """Execute one explicitly configured probe; never inherit the parent env."""
        if os.name not in {"posix", "nt"}:
            raise RuntimeProbeExecutionError("runtime_probe_platform_unsupported")
        executable_path, working_directory = self._validate_paths(executable, package_root)
        normalized_arguments = self._validate_arguments(arguments)
        normalized_environment = self._validate_environment(environment)
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
        ):
            raise RuntimeProbeExecutionError("runtime_probe_timeout_invalid")
        try:
            normalized_timeout = float(timeout_seconds)
        except (OverflowError, ValueError) as exc:
            raise RuntimeProbeExecutionError("runtime_probe_timeout_invalid") from exc
        if (
            not math.isfinite(normalized_timeout)
            or not self.MIN_TIMEOUT_SECONDS
            <= normalized_timeout
            <= self.MAX_TIMEOUT_SECONDS
        ):
            raise RuntimeProbeExecutionError("runtime_probe_timeout_invalid")
        if not self._capacity.acquire(blocking=False):
            raise RuntimeProbeExecutionError("runtime_probe_capacity_exhausted")

        if os.name == "nt":
            try:
                from agent.inference.runtime_probe_windows import (
                    WindowsJobProcessRunner,
                )

                return WindowsJobProcessRunner().run(
                    executable=executable_path,
                    arguments=normalized_arguments,
                    working_directory=working_directory,
                    environment=normalized_environment,
                    timeout_seconds=normalized_timeout,
                    cpu_limit_seconds=min(
                        self.MAX_CPU_SECONDS_PER_PROCESS,
                        max(1, math.ceil(normalized_timeout)),
                    ),
                    max_memory_bytes=self.MAX_ADDRESS_SPACE_BYTES_PER_PROCESS,
                    max_output_bytes_per_stream=self.MAX_OUTPUT_BYTES_PER_STREAM,
                )
            except RuntimeProbeExecutionError:
                raise
            except Exception as exc:
                raise RuntimeProbeExecutionError(
                    "runtime_probe_windows_execution_failed"
                ) from exc
            finally:
                self._capacity.release()

        process: subprocess.Popen[bytes] | None = None
        terminate_group = False
        selector = selectors.DefaultSelector()
        stdout = bytearray()
        stderr = bytearray()
        started = time.monotonic()
        try:
            try:
                cpu_limit_seconds = min(
                    self.MAX_CPU_SECONDS_PER_PROCESS,
                    max(1, math.ceil(normalized_timeout)),
                )
                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-I",
                        "-c",
                        self._POSIX_LIMIT_BOOTSTRAP,
                        str(cpu_limit_seconds),
                        str(self.MAX_ADDRESS_SPACE_BYTES_PER_PROCESS),
                        str(executable_path),
                        *normalized_arguments,
                    ],
                    cwd=str(working_directory),
                    env=normalized_environment,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    shell=False,
                    close_fds=True,
                    start_new_session=True,
                    bufsize=0,
                )
            except OSError as exc:
                raise RuntimeProbeExecutionError("runtime_probe_process_start_failed") from exc

            assert process.stdout is not None and process.stderr is not None
            for stream, target in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, target)

            deadline = started + float(timeout_seconds)
            process_group_terminated = False
            while True:
                return_code = process.poll()
                if return_code is not None and not process_group_terminated:
                    # The probe's primary process may exit while descendants keep
                    # inherited stdout/stderr handles open. Reap the complete
                    # process group at that boundary instead of waiting until the
                    # probe deadline and misreporting a successful exit as timeout.
                    self._terminate_process_group(process)
                    process_group_terminated = True
                if return_code is not None and not selector.get_map():
                    break

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    terminate_group = True
                    raise RuntimeProbeExecutionError("runtime_probe_timed_out")
                for key, _ in selector.select(min(remaining, 0.1)):
                    stream = key.fileobj
                    target = key.data
                    remaining_capacity = self.MAX_OUTPUT_BYTES_PER_STREAM - len(target)
                    try:
                        chunk = os.read(stream.fileno(), min(8192, remaining_capacity + 1))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(stream)
                        stream.close()
                        continue
                    if len(chunk) > remaining_capacity:
                        terminate_group = True
                        raise RuntimeProbeExecutionError("runtime_probe_output_limit_exceeded")
                    target.extend(chunk)

            return_code = process.wait(timeout=max(0.0, deadline - time.monotonic()))
            return RuntimeProbeResult(
                return_code=return_code,
                stdout=bytes(stdout),
                stderr=bytes(stderr),
                duration_seconds=max(0.0, time.monotonic() - started),
            )
        except subprocess.TimeoutExpired as exc:
            terminate_group = True
            raise RuntimeProbeExecutionError("runtime_probe_timed_out") from exc
        finally:
            if process is not None and (terminate_group or process.poll() is None):
                self._terminate_process_group(process)
            for key in tuple(selector.get_map().values()):
                try:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                except OSError:
                    pass
            selector.close()
            if process is not None:
                for stream in (process.stdout, process.stderr):
                    if stream is not None and not stream.closed:
                        stream.close()
            self._capacity.release()

    @staticmethod
    def _validate_paths(
        executable: str | Path,
        package_root: str | Path,
    ) -> tuple[Path, Path]:
        try:
            raw_executable = Path(executable)
            raw_root = Path(package_root)
            if (
                not raw_executable.is_absolute()
                or not raw_root.is_absolute()
                or raw_executable.is_symlink()
                or raw_root.is_symlink()
            ):
                raise RuntimeProbeExecutionError("runtime_probe_path_invalid")
            root = raw_root.resolve(strict=True)
            resolved_executable = raw_executable.resolve(strict=True)
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            raise RuntimeProbeExecutionError("runtime_probe_path_invalid") from exc
        if (
            not root.is_dir()
            or not resolved_executable.is_file()
            or not resolved_executable.is_relative_to(root)
            or not os.access(resolved_executable, os.X_OK)
        ):
            raise RuntimeProbeExecutionError("runtime_probe_executable_invalid")
        return resolved_executable, root

    @classmethod
    def _validate_arguments(cls, arguments: Sequence[str]) -> tuple[str, ...]:
        if (
            not isinstance(arguments, Sequence)
            or isinstance(arguments, (str, bytes))
            or len(arguments) > cls.MAX_ARGUMENTS
            or any(
                not isinstance(item, str)
                or not item
                or "\x00" in item
                for item in arguments
            )
        ):
            raise RuntimeProbeExecutionError("runtime_probe_arguments_invalid")
        try:
            sizes = tuple(len(item.encode("utf-8")) for item in arguments)
        except UnicodeEncodeError as exc:
            raise RuntimeProbeExecutionError("runtime_probe_arguments_invalid") from exc
        if (
            any(size > cls.MAX_ARGUMENT_BYTES for size in sizes)
            or sum(sizes) > cls.MAX_TOTAL_ARGUMENT_BYTES
        ):
            raise RuntimeProbeExecutionError("runtime_probe_arguments_invalid")
        return tuple(arguments)

    @classmethod
    def _validate_environment(cls, environment: Mapping[str, str]) -> dict[str, str]:
        if (
            not isinstance(environment, Mapping)
            or len(environment) > cls.MAX_ENVIRONMENT_ITEMS
            or any(
                not isinstance(key, str)
                or not cls._ENVIRONMENT_KEY.fullmatch(key)
                or key not in cls._ALLOWED_ENVIRONMENT_KEYS
                or not isinstance(value, str)
                or "\x00" in value
                for key, value in environment.items()
            )
        ):
            raise RuntimeProbeExecutionError("runtime_probe_environment_invalid")
        try:
            sizes = tuple(
                len(key.encode("utf-8")) + len(value.encode("utf-8"))
                for key, value in environment.items()
            )
            value_sizes = tuple(len(value.encode("utf-8")) for value in environment.values())
        except UnicodeEncodeError as exc:
            raise RuntimeProbeExecutionError("runtime_probe_environment_invalid") from exc
        if (
            any(size > cls.MAX_ENVIRONMENT_VALUE_BYTES for size in value_sizes)
            or sum(sizes) > cls.MAX_TOTAL_ENVIRONMENT_BYTES
        ):
            raise RuntimeProbeExecutionError("runtime_probe_environment_invalid")
        return dict(environment)

    @staticmethod
    def _terminate_process_group(process: subprocess.Popen[bytes]) -> None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except OSError:
            pass
        try:
            process.wait(timeout=0.25)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            process.wait(timeout=2.0)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeProbeExecutionError("runtime_probe_process_cleanup_failed") from exc
