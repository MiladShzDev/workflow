from __future__ import annotations

import contextvars
import os
import signal
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProcessResult:
    success: bool
    message: str
    stdout: str
    stderr: str
    return_code: int | None
    timed_out: bool = False
    cancelled: bool = False


class ProcessManager:
    """Run trusted, non-shell processes with bounded resources and cleanup."""

    MAX_CONCURRENT_PROCESSES = 2
    MAX_TIMEOUT_SECONDS = 600
    MAX_OUTPUT_BYTES = 1_048_576
    MAX_INPUT_BYTES = 65_536
    _request_id = contextvars.ContextVar("myagent_process_request_id", default=None)

    def __init__(self, max_concurrent: int = MAX_CONCURRENT_PROCESSES):
        if not isinstance(max_concurrent, int) or isinstance(max_concurrent, bool) or max_concurrent <= 0 or max_concurrent > self.MAX_CONCURRENT_PROCESSES:
            raise ValueError("Invalid max_concurrent")
        self._semaphore = threading.BoundedSemaphore(max_concurrent)
        self._lock = threading.Lock()
        self._processes: dict[str | None, set[subprocess.Popen]] = {}
        self._cancelled_requests: set[str] = set()

    @classmethod
    def set_request_id(cls, request_id: str | None):
        return cls._request_id.set(request_id)

    @classmethod
    def reset_request_id(cls, token):
        cls._request_id.reset(token)

    @classmethod
    def current_request_id(cls) -> str | None:
        return cls._request_id.get()

    def run(
        self,
        executable: str,
        arguments: list[str],
        cwd: Path,
        timeout: int,
        *,
        input_data: bytes | None = None,
    ) -> ProcessResult:
        if not isinstance(executable, str) or not executable:
            return self._failure("Executable is required")
        if not isinstance(arguments, list) or not all(isinstance(arg, str) for arg in arguments):
            return self._failure("Process arguments must be a list of strings")
        if input_data is not None and (
            not isinstance(input_data, bytes) or len(input_data) > self.MAX_INPUT_BYTES
        ):
            return self._failure("Process input must be bytes within the configured size limit")
        if not isinstance(cwd, Path) or not cwd.is_absolute() or not cwd.exists() or not cwd.is_dir():
            return self._failure("Process working directory is invalid")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0 or timeout > self.MAX_TIMEOUT_SECONDS:
            return self._failure("Invalid process timeout")

        request_id = self._request_id.get()
        if not self._semaphore.acquire(timeout=0):
            return self._failure("Process capacity is exhausted")

        process = None
        try:
            if request_id is not None and self._is_cancelled(request_id):
                return ProcessResult(False, "Process execution cancelled", "", "", None, cancelled=True)

            # Spawn and publish the child under the same lock used by cancel().
            # This closes the gap where cancellation observed no process after
            # Popen had started but before the child was registered.
            with self._lock:
                process = subprocess.Popen(
                    [executable, *arguments],
                    cwd=str(cwd),
                    shell=False,
                    stdin=subprocess.PIPE if input_data is not None else subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    start_new_session=True,
                )
                self._processes.setdefault(request_id, set()).add(process)

            if request_id is not None and self._is_cancelled(request_id):
                self._terminate_process_group(process)

            try:
                if input_data is None:
                    stdout, stderr = process.communicate(timeout=timeout)
                else:
                    stdout, stderr = process.communicate(input=input_data, timeout=timeout)
                cancelled = self._is_cancelled(request_id)
                if cancelled:
                    return ProcessResult(
                        False,
                        "Process execution cancelled",
                        self._decode_output(stdout),
                        self._decode_output(stderr),
                        process.returncode,
                        cancelled=True,
                    )
                return ProcessResult(
                    process.returncode == 0,
                    "Process completed successfully" if process.returncode == 0 else "Process exited with a non-zero status",
                    self._decode_output(stdout),
                    self._decode_output(stderr),
                    process.returncode,
                )
            except subprocess.TimeoutExpired:
                self._terminate_process_group(process)
                stdout, stderr = process.communicate()
                return ProcessResult(
                    False,
                    "Process execution timed out",
                    self._decode_output(stdout),
                    self._decode_output(stderr),
                    process.returncode,
                    timed_out=True,
                )
        except OSError as exc:
            return self._failure(str(exc))
        finally:
            if process is not None:
                with self._lock:
                    processes = self._processes.get(request_id)
                    if processes is not None:
                        processes.discard(process)
                        if not processes:
                            self._processes.pop(request_id, None)
            if request_id is not None:
                with self._lock:
                    self._cancelled_requests.discard(request_id)
            self._semaphore.release()

    def cancel(self, request_id: str) -> int:
        if not isinstance(request_id, str) or not request_id.strip():
            return 0
        with self._lock:
            processes = list(self._processes.get(request_id, set()))
            # Do not leave a cancellation tombstone for an Action that has no
            # tracked child process. This API reports confirmed live-process
            # termination only; callers may retry while the helper is active.
            if not processes:
                return 0
            self._cancelled_requests.add(request_id)
        terminated = sum(
            1 for process in processes if self._terminate_process_group(process)
        )
        return terminated

    def cancel_all(self) -> int:
        with self._lock:
            processes = [p for group in self._processes.values() for p in group]
            request_ids = [request_id for request_id in self._processes if request_id is not None]
            self._cancelled_requests.update(request_ids)
        terminated = sum(
            1 for process in processes if self._terminate_process_group(process)
        )
        return terminated

    def active_count(self) -> int:
        with self._lock:
            return sum(len(group) for group in self._processes.values())

    def _is_cancelled(self, request_id: str | None) -> bool:
        if request_id is None:
            return False
        with self._lock:
            return request_id in self._cancelled_requests

    @classmethod
    def _decode_output(cls, value: bytes | str) -> str:
        if isinstance(value, str):
            return value[: cls.MAX_OUTPUT_BYTES]
        return value[: cls.MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")

    @staticmethod
    def _terminate_process_group(process: subprocess.Popen) -> bool:
        # A process that exited before the cancellation signal is not a
        # confirmed cancellation, even though it is no longer running.
        if process.poll() is not None:
            return False
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            if process.poll() is not None:
                return True
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                return False
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                return False
        except OSError:
            return False
        return process.poll() is not None

    @staticmethod
    def _failure(message: str) -> ProcessResult:
        return ProcessResult(False, message, "", "", None)
