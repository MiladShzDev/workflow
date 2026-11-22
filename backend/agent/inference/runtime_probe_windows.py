"""Windows Job Object process-tree supervision for runtime probes.

Processes are created suspended, assigned to a kill-on-close Job Object, and
only then resumed. This prevents descendants from escaping supervision by
starting before job assignment. The implementation uses only the Windows API
and the Python standard library.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import threading
import time
from ctypes import wintypes
from pathlib import Path
from typing import Any

from agent.inference.runtime_probe_runner import (
    RuntimeProbeExecutionError,
    RuntimeProbeResult,
)

_CREATE_SUSPENDED = 0x00000004
_CREATE_UNICODE_ENVIRONMENT = 0x00000400
_CREATE_NO_WINDOW = 0x08000000
_EXTENDED_STARTUPINFO_PRESENT = 0x00080000
_STARTF_USESTDHANDLES = 0x00000100
_HANDLE_FLAG_INHERIT = 0x00000001
_PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x00020002
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_JOB_OBJECT_LIMIT_PROCESS_TIME = 0x00000002
_JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
_JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_GENERIC_READ = 0x80000000
_FILE_SHARE_READ = 0x00000001
_FILE_SHARE_WRITE = 0x00000002
_OPEN_EXISTING = 3
_FILE_ATTRIBUTE_NORMAL = 0x00000080
_WAIT_OBJECT_0 = 0
_WAIT_TIMEOUT = 0x00000102
_WAIT_FAILED = 0xFFFFFFFF


class _SecurityAttributes(ctypes.Structure):
    _fields_ = [
        ("nLength", wintypes.DWORD),
        ("lpSecurityDescriptor", wintypes.LPVOID),
        ("bInheritHandle", wintypes.BOOL),
    ]


class _StartupInfo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.POINTER(ctypes.c_ubyte)),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class _StartupInfoEx(ctypes.Structure):
    _fields_ = [
        ("StartupInfo", _StartupInfo),
        ("lpAttributeList", wintypes.LPVOID),
    ]


class _ProcessInformation(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


class _BasicLimitInformation(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


class _ExtendedLimitInformation(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _BasicLimitInformation),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class WindowsJobProcessRunner:
    """Execute a probe inside a kill-on-close Job Object."""

    def run(
        self,
        *,
        executable: Path,
        arguments: tuple[str, ...],
        working_directory: Path,
        environment: dict[str, str],
        timeout_seconds: float,
        cpu_limit_seconds: int,
        max_memory_bytes: int,
        max_output_bytes_per_stream: int,
    ) -> RuntimeProbeResult:
        if os.name != "nt":
            raise RuntimeProbeExecutionError("runtime_probe_platform_unsupported")

        import msvcrt

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._configure_api(kernel32)

        security = _SecurityAttributes(
            ctypes.sizeof(_SecurityAttributes),
            None,
            True,
        )
        handles: dict[str, Any] = {
            "stdin": None,
            "stdout_read": None,
            "stdout_write": None,
            "stderr_read": None,
            "stderr_write": None,
            "job": None,
            "process": None,
            "thread": None,
            "attribute_list": None,
            "stdout_fd": None,
            "stderr_fd": None,
        }
        process_info = _ProcessInformation()
        started = time.monotonic()
        stdout = bytearray()
        stderr = bytearray()
        overflow = threading.Event()
        read_failure = threading.Event()
        reader_threads: list[threading.Thread] = []
        process_started = False
        job_assigned = False
        attribute_list_initialized = False

        try:
            handles["stdout_read"], handles["stdout_write"] = self._create_pipe(
                kernel32, security
            )
            handles["stderr_read"], handles["stderr_write"] = self._create_pipe(
                kernel32, security
            )
            for name in ("stdout_read", "stderr_read"):
                if not kernel32.SetHandleInformation(
                    handles[name], _HANDLE_FLAG_INHERIT, 0
                ):
                    self._raise_last_error("runtime_probe_pipe_setup_failed")

            handles["stdin"] = kernel32.CreateFileW(
                "NUL",
                _GENERIC_READ,
                _FILE_SHARE_READ | _FILE_SHARE_WRITE,
                ctypes.byref(security),
                _OPEN_EXISTING,
                _FILE_ATTRIBUTE_NORMAL,
                None,
            )
            if self._invalid_handle(handles["stdin"]):
                self._raise_last_error("runtime_probe_pipe_setup_failed")

            handles["job"] = kernel32.CreateJobObjectW(None, None)
            if not handles["job"]:
                self._raise_last_error("runtime_probe_job_create_failed")
            limits = _ExtendedLimitInformation()
            self._configure_resource_limits(
                limits,
                cpu_limit_seconds=cpu_limit_seconds,
                max_memory_bytes=max_memory_bytes,
            )
            if not kernel32.SetInformationJobObject(
                handles["job"],
                _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(limits),
                ctypes.sizeof(limits),
            ):
                self._raise_last_error("runtime_probe_job_configure_failed")

            inherited_handles = (wintypes.HANDLE * 3)(
                handles["stdin"],
                handles["stdout_write"],
                handles["stderr_write"],
            )
            attribute_size = ctypes.c_size_t()
            kernel32.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(attribute_size))
            attribute_buffer = ctypes.create_string_buffer(attribute_size.value)
            handles["attribute_list"] = ctypes.cast(attribute_buffer, wintypes.LPVOID)
            if not kernel32.InitializeProcThreadAttributeList(
                handles["attribute_list"], 1, 0, ctypes.byref(attribute_size)
            ):
                self._raise_last_error("runtime_probe_handle_allowlist_failed")
            attribute_list_initialized = True
            if not kernel32.UpdateProcThreadAttribute(
                handles["attribute_list"],
                0,
                _PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                ctypes.cast(inherited_handles, wintypes.LPVOID),
                ctypes.sizeof(inherited_handles),
                None,
                None,
            ):
                self._raise_last_error("runtime_probe_handle_allowlist_failed")

            startup = _StartupInfoEx()
            startup.StartupInfo.cb = ctypes.sizeof(_StartupInfoEx)
            startup.StartupInfo.dwFlags = _STARTF_USESTDHANDLES
            startup.StartupInfo.hStdInput = handles["stdin"]
            startup.StartupInfo.hStdOutput = handles["stdout_write"]
            startup.StartupInfo.hStdError = handles["stderr_write"]
            startup.lpAttributeList = handles["attribute_list"]

            command_line = ctypes.create_unicode_buffer(
                subprocess.list2cmdline([str(executable), *arguments])
            )
            environment_block = self._environment_block(environment)
            creation_flags = (
                _CREATE_SUSPENDED
                | _CREATE_UNICODE_ENVIRONMENT
                | _CREATE_NO_WINDOW
                | _EXTENDED_STARTUPINFO_PRESENT
            )
            if not kernel32.CreateProcessW(
                str(executable),
                command_line,
                None,
                None,
                True,
                creation_flags,
                environment_block,
                str(working_directory),
                ctypes.byref(startup),
                ctypes.byref(process_info),
            ):
                self._raise_last_error("runtime_probe_process_start_failed")

            handles["process"] = process_info.hProcess
            handles["thread"] = process_info.hThread
            process_started = True
            for name in ("stdin", "stdout_write", "stderr_write"):
                self._close_handle(kernel32, handles[name])
                handles[name] = None

            if not kernel32.AssignProcessToJobObject(
                handles["job"], handles["process"]
            ):
                self._raise_last_error("runtime_probe_job_assignment_failed")
            job_assigned = True

            resume_result = kernel32.ResumeThread(handles["thread"])
            if resume_result == 0xFFFFFFFF:
                self._raise_last_error("runtime_probe_process_resume_failed")
            self._close_handle(kernel32, handles["thread"])
            handles["thread"] = None

            handles["stdout_fd"] = msvcrt.open_osfhandle(
                handles["stdout_read"].value, os.O_RDONLY | os.O_BINARY
            )
            handles["stdout_read"] = None
            handles["stderr_fd"] = msvcrt.open_osfhandle(
                handles["stderr_read"].value, os.O_RDONLY | os.O_BINARY
            )
            handles["stderr_read"] = None

            for fd, target in (
                (handles["stdout_fd"], stdout),
                (handles["stderr_fd"], stderr),
            ):
                reader = threading.Thread(
                    target=self._read_stream,
                    args=(fd, target, max_output_bytes_per_stream, overflow, read_failure),
                    daemon=True,
                )
                reader.start()
                reader_threads.append(reader)

            deadline = started + timeout_seconds
            while True:
                if overflow.is_set():
                    self._terminate_job(kernel32, handles["job"])
                    self._wait_process(kernel32, handles["process"], 2.0)
                    raise RuntimeProbeExecutionError(
                        "runtime_probe_output_limit_exceeded"
                    )
                if read_failure.is_set():
                    self._terminate_job(kernel32, handles["job"])
                    self._wait_process(kernel32, handles["process"], 2.0)
                    raise RuntimeProbeExecutionError("runtime_probe_output_read_failed")

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    self._terminate_job(kernel32, handles["job"])
                    self._wait_process(kernel32, handles["process"], 2.0)
                    raise RuntimeProbeExecutionError("runtime_probe_timed_out")

                wait_ms = max(1, min(50, int(remaining * 1000)))
                wait_result = kernel32.WaitForSingleObject(
                    handles["process"], wait_ms
                )
                if wait_result == _WAIT_OBJECT_0:
                    break
                if wait_result == _WAIT_FAILED:
                    self._raise_last_error("runtime_probe_process_wait_failed")
                if wait_result != _WAIT_TIMEOUT:
                    raise RuntimeProbeExecutionError("runtime_probe_process_wait_failed")

            # Kill any descendants that outlive the primary probe process. This
            # also closes inherited pipe writers so the bounded readers can end.
            self._terminate_job(kernel32, handles["job"])
            for reader in reader_threads:
                reader.join(timeout=2.0)
                if reader.is_alive():
                    raise RuntimeProbeExecutionError(
                        "runtime_probe_process_cleanup_failed"
                    )
            if overflow.is_set():
                raise RuntimeProbeExecutionError("runtime_probe_output_limit_exceeded")
            if read_failure.is_set():
                raise RuntimeProbeExecutionError("runtime_probe_output_read_failed")

            exit_code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(
                handles["process"], ctypes.byref(exit_code)
            ):
                self._raise_last_error("runtime_probe_process_exit_code_failed")
            return RuntimeProbeResult(
                return_code=int(exit_code.value),
                stdout=bytes(stdout),
                stderr=bytes(stderr),
                duration_seconds=max(0.0, time.monotonic() - started),
            )
        except RuntimeProbeExecutionError:
            raise
        except (OSError, ValueError, TypeError) as exc:
            raise RuntimeProbeExecutionError("runtime_probe_windows_execution_failed") from exc
        finally:
            if handles["job"]:
                if process_started and not job_assigned and handles["process"]:
                    kernel32.TerminateProcess(handles["process"], 1)
                    kernel32.WaitForSingleObject(handles["process"], 2000)
                self._close_handle(kernel32, handles["job"])
                if (
                    process_started
                    and job_assigned
                    and handles["process"]
                    and kernel32.WaitForSingleObject(handles["process"], 2000)
                    != _WAIT_OBJECT_0
                ):
                    kernel32.TerminateProcess(handles["process"], 1)
                    kernel32.WaitForSingleObject(handles["process"], 2000)
            elif process_started and handles["process"]:
                kernel32.TerminateProcess(handles["process"], 1)
                kernel32.WaitForSingleObject(handles["process"], 2000)

            for reader in reader_threads:
                if reader.is_alive():
                    reader.join(timeout=2.0)
            for name in ("stdout_fd", "stderr_fd"):
                if handles[name] is not None:
                    try:
                        os.close(handles[name])
                    except OSError:
                        pass
            for name in (
                "stdin",
                "stdout_read",
                "stdout_write",
                "stderr_read",
                "stderr_write",
                "thread",
                "process",
            ):
                self._close_handle(kernel32, handles[name])
            if attribute_list_initialized and handles["attribute_list"]:
                kernel32.DeleteProcThreadAttributeList(handles["attribute_list"])

    @staticmethod
    def _configure_resource_limits(
        limits: _ExtendedLimitInformation,
        *,
        cpu_limit_seconds: int,
        max_memory_bytes: int,
    ) -> None:
        if (
            isinstance(cpu_limit_seconds, bool)
            or not isinstance(cpu_limit_seconds, int)
            or cpu_limit_seconds <= 0
            or isinstance(max_memory_bytes, bool)
            or not isinstance(max_memory_bytes, int)
            or max_memory_bytes <= 0
        ):
            raise RuntimeProbeExecutionError("runtime_probe_resource_limits_invalid")
        limits.BasicLimitInformation.PerProcessUserTimeLimit = (
            cpu_limit_seconds * 10_000_000
        )
        limits.BasicLimitInformation.LimitFlags = (
            _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            | _JOB_OBJECT_LIMIT_PROCESS_TIME
            | _JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | _JOB_OBJECT_LIMIT_JOB_MEMORY
        )
        limits.ProcessMemoryLimit = max_memory_bytes
        limits.JobMemoryLimit = max_memory_bytes

    @staticmethod
    def _configure_api(kernel32: Any) -> None:
        kernel32.CreatePipe.restype = wintypes.BOOL
        kernel32.CreateFileW.restype = wintypes.HANDLE
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        kernel32.CreateProcessW.restype = wintypes.BOOL
        kernel32.CreateProcessW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.LPWSTR,
            wintypes.LPVOID,
            wintypes.LPVOID,
            wintypes.BOOL,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.LPCWSTR,
            wintypes.LPVOID,
            ctypes.POINTER(_ProcessInformation),
        ]
        kernel32.InitializeProcThreadAttributeList.restype = wintypes.BOOL
        kernel32.UpdateProcThreadAttribute.restype = wintypes.BOOL
        kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
        kernel32.ResumeThread.restype = wintypes.DWORD
        kernel32.WaitForSingleObject.restype = wintypes.DWORD
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.TerminateJobObject.restype = wintypes.BOOL
        kernel32.TerminateProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.SetHandleInformation.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD
        ]
        kernel32.SetInformationJobObject.argtypes = [
            wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD
        ]
        kernel32.InitializeProcThreadAttributeList.argtypes = [
            wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            ctypes.POINTER(ctypes.c_size_t)
        ]
        kernel32.UpdateProcThreadAttribute.argtypes = [
            wintypes.LPVOID, wintypes.DWORD, ctypes.c_size_t, wintypes.LPVOID,
            ctypes.c_size_t, wintypes.LPVOID, ctypes.POINTER(ctypes.c_size_t)
        ]
        kernel32.DeleteProcThreadAttributeList.argtypes = [wintypes.LPVOID]
        kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
        kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
        kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CreatePipe.argtypes = [
            ctypes.POINTER(wintypes.HANDLE), ctypes.POINTER(wintypes.HANDLE),
            ctypes.POINTER(_SecurityAttributes), wintypes.DWORD
        ]
        kernel32.CreateFileW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
            ctypes.POINTER(_SecurityAttributes), wintypes.DWORD,
            wintypes.DWORD, wintypes.HANDLE
        ]
        kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]

    @staticmethod
    def _create_pipe(kernel32: Any, security: _SecurityAttributes) -> tuple[Any, Any]:
        read_handle = wintypes.HANDLE()
        write_handle = wintypes.HANDLE()
        if not kernel32.CreatePipe(
            ctypes.byref(read_handle),
            ctypes.byref(write_handle),
            ctypes.byref(security),
            0,
        ):
            WindowsJobProcessRunner._raise_last_error(
                "runtime_probe_pipe_setup_failed"
            )
        return read_handle, write_handle

    @staticmethod
    def _environment_block(environment: dict[str, str]) -> ctypes.Array[Any]:
        values = sorted(environment.items(), key=lambda item: item[0].casefold())
        block = "\x00".join(f"{key}={value}" for key, value in values) + "\x00\x00"
        return ctypes.create_unicode_buffer(block)

    @staticmethod
    def _read_stream(
        fd: int,
        target: bytearray,
        limit: int,
        overflow: threading.Event,
        read_failure: threading.Event,
    ) -> None:
        try:
            while True:
                remaining = limit - len(target)
                chunk = os.read(fd, min(8192, remaining + 1))
                if not chunk:
                    return
                if len(chunk) > remaining:
                    overflow.set()
                    return
                target.extend(chunk)
        except OSError:
            read_failure.set()

    @staticmethod
    def _terminate_job(kernel32: Any, job: Any) -> None:
        if job and not kernel32.TerminateJobObject(job, 1):
            error = ctypes.get_last_error()
            if error not in (87, 1168):
                raise RuntimeProbeExecutionError(
                    "runtime_probe_process_cleanup_failed"
                )

    @staticmethod
    def _wait_process(kernel32: Any, process: Any, timeout_seconds: float) -> None:
        result = kernel32.WaitForSingleObject(
            process, max(1, int(timeout_seconds * 1000))
        )
        if result != _WAIT_OBJECT_0:
            raise RuntimeProbeExecutionError("runtime_probe_process_cleanup_failed")

    @staticmethod
    def _invalid_handle(handle: Any) -> bool:
        value = handle.value if isinstance(handle, ctypes.c_void_p) else handle
        return not value or value == wintypes.HANDLE(-1).value

    @staticmethod
    def _close_handle(kernel32: Any, handle: Any) -> None:
        if handle and not WindowsJobProcessRunner._invalid_handle(handle):
            kernel32.CloseHandle(handle)

    @staticmethod
    def _raise_last_error(code: str) -> None:
        raise RuntimeProbeExecutionError(code) from ctypes.WinError(ctypes.get_last_error())
