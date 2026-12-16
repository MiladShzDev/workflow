from __future__ import annotations

import contextvars
import math
import os
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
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
    process_started: bool = False
    deadline_expired: bool = False
    output_truncated: bool = False


@dataclass(frozen=True, slots=True)
class ManagedProcessSnapshot:
    """Metadata-only view of a child currently owned by ProcessManager."""

    process_id: int
    executable: str
    state: str
    started_at: str


@dataclass(frozen=True, slots=True)
class TerminalResultSnapshot:
    """Short-lived, bounded output from one request-owned managed process."""

    process_id: int
    executable: str
    return_code: int | None
    stdout: str
    stderr: str
    timed_out: bool
    cancelled: bool
    output_truncated: bool
    completed_at: str


class ProcessManager:
    """Run trusted, non-shell processes with bounded resources and cleanup."""

    MAX_CONCURRENT_PROCESSES = 2
    MAX_TIMEOUT_SECONDS = 600
    MAX_OUTPUT_BYTES = 1_048_576
    MAX_INPUT_BYTES = 65_536
    MAX_TERMINAL_STREAM_BYTES = 512
    MAX_TERMINAL_RESULTS_PER_REQUEST = 4
    MAX_TERMINAL_RESULTS_TOTAL = 128
    TERMINAL_RESULTS_TTL_SECONDS = 120.0
    CANCELLATION_TOMBSTONE_TTL_SECONDS = 900.0
    _request_id = contextvars.ContextVar("myagent_process_request_id", default=None)
    _mutation_context = contextvars.ContextVar("myagent_request_mutation_context", default=None)
    _capture_terminal_evidence = contextvars.ContextVar(
        "myagent_capture_terminal_evidence", default=False
    )

    def __init__(self, max_concurrent: int = MAX_CONCURRENT_PROCESSES):
        if not isinstance(max_concurrent, int) or isinstance(max_concurrent, bool) or max_concurrent <= 0 or max_concurrent > self.MAX_CONCURRENT_PROCESSES:
            raise ValueError("Invalid max_concurrent")
        self._semaphore = threading.BoundedSemaphore(max_concurrent)
        self._lock = threading.Lock()
        self._processes: dict[str | None, set[subprocess.Popen]] = {}
        self._process_metadata: dict[
            str | None, dict[subprocess.Popen, tuple[str, str]]
        ] = {}
        self._terminal_results: dict[
            str, list[tuple[float, TerminalResultSnapshot]]
        ] = {}
        self._cancelled_requests: dict[str, float] = {}

    @classmethod
    def set_request_id(cls, request_id: str | None):
        return cls._request_id.set(request_id)

    @classmethod
    def reset_request_id(cls, token):
        cls._request_id.reset(token)

    @classmethod
    def current_request_id(cls) -> str | None:
        return cls._request_id.get()

    def run_with_request_mutation_guard(
        self,
        request_id: str,
        deadline_epoch: float,
        mutation: Callable[[], object],
    ) -> object:
        """Run an Action with each filesystem syscall admitted under cancellation lock.

        The callback itself runs without the ProcessManager lock. Every
        side-effecting filesystem syscall must be passed to
        run_current_mutation_step(), which checks cancellation/deadline and
        invokes exactly that syscall while holding the same lock used to latch
        cancellation. Thus cancellation can be recorded between syscalls but
        cannot race the admission of an individual syscall.
        """
        if (
            type(request_id) is not str
            or not request_id
            or request_id != request_id.strip()
            or len(request_id) > 256
        ):
            raise ValueError("A normalized request identity is required")
        if (
            isinstance(deadline_epoch, bool)
            or not isinstance(deadline_epoch, (int, float))
            or not math.isfinite(float(deadline_epoch))
            or deadline_epoch <= 0
        ):
            raise ValueError("A finite positive Request deadline is required")
        if not callable(mutation):
            raise TypeError("A mutation callback is required")

        normalized_deadline = float(deadline_epoch)
        with self._lock:
            self._assert_request_mutation_allowed_locked(
                self, request_id, normalized_deadline,
            )
            token = self._mutation_context.set((self, request_id, normalized_deadline))
        try:
            return mutation()
        finally:
            self._mutation_context.reset(token)

    @staticmethod
    def _assert_request_mutation_allowed_locked(
        manager: ProcessManager,
        request_id: str,
        deadline_epoch: float,
    ) -> None:
        manager._purge_cancelled_requests_locked()
        if request_id in manager._cancelled_requests:
            raise RuntimeError("Request mutation cancelled before filesystem side effect")
        if time.time() >= deadline_epoch:
            raise TimeoutError("Request mutation deadline elapsed before filesystem side effect")

    @classmethod
    def run_current_mutation_step(cls, mutation: Callable[[], object]) -> object:
        """Atomically admit and execute one bounded filesystem syscall.

        Outside a trusted mutation context this preserves the ordinary
        FileSystemManager behavior. Inside one, cancellation/deadline checks
        and the syscall share the cancellation lock.
        """
        if not callable(mutation):
            raise TypeError("A filesystem mutation step is required")
        context = cls._mutation_context.get()
        if context is None:
            return mutation()
        if type(context) is not tuple or len(context) != 3:
            raise RuntimeError("Request mutation context is invalid")
        manager, request_id, deadline_epoch = context
        if not isinstance(manager, ProcessManager):
            raise TypeError("Request mutation manager is invalid")
        with manager._lock:
            cls._assert_request_mutation_allowed_locked(
                manager, request_id, deadline_epoch,
            )
            return mutation()

    @classmethod
    def assert_current_mutation_allowed(cls) -> None:
        """Compatibility checkpoint; syscall callers must use run_current_mutation_step."""
        context = cls._mutation_context.get()
        if context is None:
            return
        if type(context) is not tuple or len(context) != 3:
            raise RuntimeError("Request mutation context is invalid")
        manager, request_id, deadline_epoch = context
        if not isinstance(manager, ProcessManager):
            raise TypeError("Request mutation manager is invalid")
        with manager._lock:
            cls._assert_request_mutation_allowed_locked(
                manager, request_id, deadline_epoch,
            )

    def run_with_terminal_evidence(
        self,
        executable: str,
        arguments: list[str],
        cwd: Path,
        timeout: int,
    ) -> ProcessResult:
        """Run through the legacy-compatible method while opting into bounded evidence capture."""
        token = self._capture_terminal_evidence.set(True)
        try:
            # Deliberately use the original four-argument call contract. Existing
            # ProcessManager subclasses may override run() without keyword support.
            return self.run(executable, arguments, cwd, timeout)
        finally:
            self._capture_terminal_evidence.reset(token)

    def run_with_deadline(
        self,
        executable: str,
        arguments: list[str],
        cwd: Path,
        timeout: int,
        *,
        deadline_epoch: float,
        input_data: bytes | None = None,
    ) -> ProcessResult:
        """Run only when this manager can enforce the exact deadline contract."""
        if type(self).run is not ProcessManager.run:
            return ProcessResult(
                False,
                "Deadline-bound execution is unavailable for this ProcessManager override",
                "", "", None, deadline_expired=True,
            )
        return self.run(
            executable,
            arguments,
            cwd,
            timeout,
            input_data=input_data,
            deadline_epoch=deadline_epoch,
        )

    def run(
        self,
        executable: str,
        arguments: list[str],
        cwd: Path,
        timeout: int,
        *,
        input_data: bytes | None = None,
        capture_terminal_evidence: bool = False,
        deadline_epoch: float | None = None,
    ) -> ProcessResult:
        if not isinstance(executable, str) or not executable:
            return self._failure("Executable is required")
        if not isinstance(arguments, list) or not all(isinstance(arg, str) for arg in arguments):
            return self._failure("Process arguments must be a list of strings")
        if input_data is not None and (
            not isinstance(input_data, bytes) or len(input_data) > self.MAX_INPUT_BYTES
        ):
            return self._failure("Process input must be bytes within the configured size limit")
        if type(capture_terminal_evidence) is not bool:
            return self._failure("capture_terminal_evidence must be a boolean")
        capture_terminal_evidence = (
            capture_terminal_evidence or self._capture_terminal_evidence.get()
        )
        if not isinstance(cwd, Path) or not cwd.is_absolute() or not cwd.exists() or not cwd.is_dir():
            return self._failure("Process working directory is invalid")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0 or timeout > self.MAX_TIMEOUT_SECONDS:
            return self._failure("Invalid process timeout")
        if deadline_epoch is not None and (
            isinstance(deadline_epoch, bool)
            or not isinstance(deadline_epoch, (int, float))
            or not math.isfinite(float(deadline_epoch))
            or deadline_epoch <= 0
        ):
            return self._failure("Invalid process deadline")

        request_id = self._request_id.get()
        if not self._semaphore.acquire(timeout=0):
            return self._failure("Process capacity is exhausted")

        process = None
        try:
            # Cancellation, deadline admission, spawn and child publication share
            # one lock. A prior cancellation prevents Popen; a later cancellation
            # always observes the registered child and can terminate it.
            with self._lock:
                self._purge_cancelled_requests_locked()
                if request_id is not None and request_id in self._cancelled_requests:
                    return ProcessResult(
                        False, "Process execution cancelled", "", "", None,
                        cancelled=True,
                    )
                if deadline_epoch is not None and time.time() >= deadline_epoch:
                    return ProcessResult(
                        False, "Process deadline expired before start", "", "", None,
                        deadline_expired=True,
                    )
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
                executable_name = Path(executable).name or "unknown"
                if (
                    len(executable_name) > 128
                    or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in executable_name)
                ):
                    executable_name = "unknown"
                self._process_metadata.setdefault(request_id, {})[process] = (
                    executable_name,
                    datetime.now(UTC).isoformat(),
                )

            effective_timeout = float(timeout)
            if deadline_epoch is not None:
                remaining = deadline_epoch - time.time()
                if remaining <= 0:
                    self._terminate_process_group(process)
                    stdout, stderr = process.communicate()
                    return self._record_terminal_result(
                        request_id,
                        executable,
                        process,
                        ProcessResult(
                            False,
                            "Process deadline expired after start",
                            self._decode_output(stdout),
                            self._decode_output(stderr),
                            process.returncode,
                            timed_out=True,
                            process_started=True,
                            output_truncated=(
                                len(stdout) > self.MAX_OUTPUT_BYTES
                                or len(stderr) > self.MAX_OUTPUT_BYTES
                            ),
                        ),
                        enabled=capture_terminal_evidence,
                    )
                effective_timeout = min(effective_timeout, remaining)

            try:
                if input_data is None:
                    stdout, stderr = process.communicate(timeout=effective_timeout)
                else:
                    stdout, stderr = process.communicate(input=input_data, timeout=effective_timeout)
                cancelled = self._is_cancelled(request_id)
                if cancelled:
                    return self._record_terminal_result(
                        request_id,
                        executable,
                        process,
                        ProcessResult(
                            False,
                            "Process execution cancelled",
                            self._decode_output(stdout),
                            self._decode_output(stderr),
                            process.returncode,
                            cancelled=True,
                            process_started=True,
                            output_truncated=(
                                len(stdout) > self.MAX_OUTPUT_BYTES
                                or len(stderr) > self.MAX_OUTPUT_BYTES
                            ),
                        ),
                        enabled=capture_terminal_evidence,
                    )
                return self._record_terminal_result(
                    request_id,
                    executable,
                    process,
                    ProcessResult(
                        process.returncode == 0,
                        "Process completed successfully" if process.returncode == 0 else "Process exited with a non-zero status",
                        self._decode_output(stdout),
                        self._decode_output(stderr),
                        process.returncode,
                        process_started=True,
                        output_truncated=(
                            len(stdout) > self.MAX_OUTPUT_BYTES
                            or len(stderr) > self.MAX_OUTPUT_BYTES
                        ),
                    ),
                    enabled=capture_terminal_evidence,
                )
            except subprocess.TimeoutExpired:
                self._terminate_process_group(process)
                stdout, stderr = process.communicate()
                return self._record_terminal_result(
                    request_id,
                    executable,
                    process,
                    ProcessResult(
                        False,
                        "Process execution timed out",
                        self._decode_output(stdout),
                        self._decode_output(stderr),
                        process.returncode,
                        timed_out=True,
                        process_started=True,
                        output_truncated=(
                            len(stdout) > self.MAX_OUTPUT_BYTES
                            or len(stderr) > self.MAX_OUTPUT_BYTES
                        ),
                    ),
                    enabled=capture_terminal_evidence,
                )
        except OSError as exc:
            result = self._failure(str(exc))
            return (
                self._record_terminal_result(
                    request_id, executable, process,
                    ProcessResult(
                        result.success, result.message, result.stdout, result.stderr,
                        result.return_code, timed_out=result.timed_out,
                        cancelled=result.cancelled, process_started=process is not None,
                    ),
                    enabled=capture_terminal_evidence,
                )
                if process is not None else result
            )
        finally:
            if process is not None:
                with self._lock:
                    processes = self._processes.get(request_id)
                    if processes is not None:
                        processes.discard(process)
                        if not processes:
                            self._processes.pop(request_id, None)
                    metadata = self._process_metadata.get(request_id)
                    if metadata is not None:
                        metadata.pop(process, None)
                        if not metadata:
                            self._process_metadata.pop(request_id, None)
            self._semaphore.release()

    @staticmethod
    def _valid_evidence_request_id(request_id: str) -> bool:
        return (
            isinstance(request_id, str)
            and 1 <= len(request_id) <= 256
            and request_id == request_id.strip()
            and all(ord(char) >= 32 and not 127 <= ord(char) <= 159 for char in request_id)
        )

    def snapshot_active_processes(
        self, request_id: str
    ) -> tuple[ManagedProcessSnapshot, ...]:
        """Return metadata for this request's currently managed child processes only."""
        if not self._valid_evidence_request_id(request_id):
            raise ValueError("A normalized request identity is required")
        with self._lock:
            metadata = self._process_metadata.get(request_id, {})
            snapshots = tuple(
                ManagedProcessSnapshot(
                    process_id=process.pid,
                    executable=details[0],
                    state="running" if process.poll() is None else "exited",
                    started_at=details[1],
                )
                for process, details in metadata.items()
                if isinstance(process.pid, int) and process.pid > 0
            )
        return tuple(sorted(snapshots, key=lambda item: item.process_id))

    @classmethod
    def _bounded_terminal_text(cls, value: str) -> tuple[str, bool]:
        raw = value.encode("utf-8", errors="replace")
        truncated = len(raw) > cls.MAX_TERMINAL_STREAM_BYTES
        return (
            raw[: cls.MAX_TERMINAL_STREAM_BYTES].decode("utf-8", errors="ignore"),
            truncated,
        )

    def _record_terminal_result(
        self,
        request_id: str | None,
        executable: str,
        process: subprocess.Popen,
        result: ProcessResult,
        *,
        enabled: bool,
    ) -> ProcessResult:
        """Retain an explicitly opted-in request-owned terminal excerpt only."""
        if (
            not enabled
            or request_id is None
            or not self._valid_evidence_request_id(request_id)
        ):
            return result
        stdout, stdout_truncated = self._bounded_terminal_text(result.stdout)
        stderr, stderr_truncated = self._bounded_terminal_text(result.stderr)
        executable_name = Path(executable).name or "unknown"
        if (
            len(executable_name) > 128
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in executable_name)
        ):
            executable_name = "unknown"
        snapshot = TerminalResultSnapshot(
            process_id=process.pid,
            executable=executable_name,
            return_code=result.return_code,
            stdout=stdout,
            stderr=stderr,
            timed_out=result.timed_out,
            cancelled=result.cancelled,
            output_truncated=stdout_truncated or stderr_truncated,
            completed_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            self._purge_terminal_results_locked()
            records = self._terminal_results.setdefault(request_id, [])
            records.append((time.monotonic() + self.TERMINAL_RESULTS_TTL_SECONDS, snapshot))
            if len(records) > self.MAX_TERMINAL_RESULTS_PER_REQUEST:
                del records[:-self.MAX_TERMINAL_RESULTS_PER_REQUEST]
            while sum(len(items) for items in self._terminal_results.values()) > self.MAX_TERMINAL_RESULTS_TOTAL:
                oldest_request = min(
                    self._terminal_results,
                    key=lambda key: self._terminal_results[key][0][0],
                )
                self._terminal_results[oldest_request].pop(0)
                if not self._terminal_results[oldest_request]:
                    del self._terminal_results[oldest_request]
        return result

    def _purge_terminal_results_locked(self) -> None:
        now = time.monotonic()
        for request_id, records in tuple(self._terminal_results.items()):
            fresh = [record for record in records if record[0] > now]
            if fresh:
                self._terminal_results[request_id] = fresh
            else:
                del self._terminal_results[request_id]

    def read_terminal_results(
        self, request_id: str
    ) -> tuple[TerminalResultSnapshot, ...]:
        """Read recent bounded terminal results owned by exactly one request."""
        if not self._valid_evidence_request_id(request_id):
            raise ValueError("A normalized request identity is required")
        with self._lock:
            self._purge_terminal_results_locked()
            return tuple(item for _, item in self._terminal_results.get(request_id, ()))

    def clear_terminal_results(self, request_id: str) -> int:
        """Erase retained terminal excerpts when their owning request becomes terminal."""
        if not isinstance(request_id, str) or not request_id:
            return 0
        with self._lock:
            return len(self._terminal_results.pop(request_id, ()))

    def cleanup_expired_terminal_results(self) -> int:
        """Physically purge expired excerpts during the existing periodic cleanup."""
        with self._lock:
            before = sum(len(records) for records in self._terminal_results.values())
            self._purge_terminal_results_locked()
            after = sum(len(records) for records in self._terminal_results.values())
            return before - after

    MAX_CANCELLATION_TOMBSTONES = 4096

    def _latch_cancel_request_locked(self, request_id: str) -> bool:
        """Install a tombstone without evicting live cancellation state.

        Capacity reserved for currently registered request-owned children ensures
        an active child can always be latched even when inactive tombstones fill
        the general admission budget.
        """
        self._purge_cancelled_requests_locked()
        expires_at = time.monotonic() + self.CANCELLATION_TOMBSTONE_TTL_SECONDS
        if request_id in self._cancelled_requests:
            self._cancelled_requests[request_id] = expires_at
            return True

        active_request_ids = {
            active_id
            for active_id, processes in self._processes.items()
            if active_id is not None and processes
        }
        reserved_for_active = len(
            active_request_ids - self._cancelled_requests.keys() - {request_id}
        )
        if (
            len(self._cancelled_requests) + 1 + reserved_for_active
            > self.MAX_CANCELLATION_TOMBSTONES
        ):
            return False

        self._cancelled_requests[request_id] = expires_at
        return True

    def latch_cancel_request(self, request_id: str) -> bool:
        """Atomically prevent future helper starts for a cancelled request."""
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            return False
        with self._lock:
            return self._latch_cancel_request_locked(request_id)

    def cancel_request(self, request_id: str) -> bool:
        """Latch cancellation and terminate every currently registered request child."""
        if not self.latch_cancel_request(request_id):
            return False
        with self._lock:
            processes = list(self._processes.get(request_id, set()))
        for process in processes:
            self._terminate_process_group(process)
        return True

    def cancel(self, request_id: str) -> int:
        if not isinstance(request_id, str) or not request_id.strip():
            return 0
        with self._lock:
            processes = list(self._processes.get(request_id, set()))
            if not processes:
                return 0
            if not self._latch_cancel_request_locked(request_id):
                return 0
        terminated = sum(
            1 for process in processes if self._terminate_process_group(process)
        )
        return terminated

    def cancel_all(self) -> int:
        with self._lock:
            processes = [p for group in self._processes.values() for p in group]
            request_ids = [
                request_id
                for request_id, group in self._processes.items()
                if request_id is not None and group
            ]
            # Active request IDs have reserved capacity, so every active child
            # receives its cancellation tombstone before any termination begins.
            if not all(
                self._latch_cancel_request_locked(request_id)
                for request_id in request_ids
            ):
                return 0
        terminated = sum(
            1 for process in processes if self._terminate_process_group(process)
        )
        return terminated

    def active_count(self) -> int:
        with self._lock:
            return sum(len(group) for group in self._processes.values())

    def _purge_cancelled_requests_locked(self) -> None:
        now = time.monotonic()
        for request_id, expires_at in tuple(self._cancelled_requests.items()):
            if expires_at <= now:
                del self._cancelled_requests[request_id]

    def _is_cancelled(self, request_id: str | None) -> bool:
        if request_id is None:
            return False
        with self._lock:
            self._purge_cancelled_requests_locked()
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
