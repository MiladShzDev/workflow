"""Best-effort local system profiling using standard-library APIs only."""

from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path

from agent.inference.models import SystemProfile


class SystemProfiler:
    """Collect host RAM and optional storage facts without probing accelerators.

    Unsupported measurements remain ``None`` or raise a clear RuntimeError; this
    class never guesses GPU/Metal/CUDA memory from the operating-system name.
    """

    def profile_system(self, storage_path: str | Path | None = None) -> SystemProfile:
        total_ram, available_ram = self._memory_bytes()
        storage_bytes: int | None = None
        if storage_path is not None:
            try:
                storage_bytes = shutil.disk_usage(Path(storage_path).expanduser()).free
            except (OSError, ValueError):
                storage_bytes = None
        return SystemProfile(
            os_name=platform.system().lower() or sys.platform,
            architecture=platform.machine().lower() or "unknown",
            total_ram_bytes=total_ram,
            available_ram_bytes=min(available_ram, total_ram),
            available_storage_bytes=storage_bytes,
            accelerator=None,
            available_device_memory_bytes=None,
        )

    @staticmethod
    def _memory_bytes() -> tuple[int, int]:
        if os.name == "nt":
            return SystemProfiler._windows_memory_bytes()
        try:
            page_size = int(os.sysconf("SC_PAGE_SIZE"))
            total_pages = int(os.sysconf("SC_PHYS_PAGES"))
            available_pages = int(os.sysconf("SC_AVPHYS_PAGES"))
        except (AttributeError, OSError, TypeError, ValueError) as exc:
            raise RuntimeError("This platform does not expose physical RAM through sysconf") from exc
        if page_size <= 0 or total_pages <= 0 or available_pages < 0:
            raise RuntimeError("The operating system returned invalid physical-memory counters")
        return page_size * total_pages, page_size * available_pages

    @staticmethod
    def _windows_memory_bytes() -> tuple[int, int]:
        import ctypes
        from ctypes import wintypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", wintypes.DWORD),
                ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise RuntimeError("Windows GlobalMemoryStatusEx failed to report physical RAM")
        total = int(status.ullTotalPhys)
        available = int(status.ullAvailPhys)
        if total <= 0 or available < 0:
            raise RuntimeError("Windows returned invalid physical-memory counters")
        return total, min(available, total)
