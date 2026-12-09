"""Best-effort local system profiling using standard-library APIs only."""

from __future__ import annotations

import csv
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

from agent.inference.models import SystemProfile


class SystemProfiler:
    """Collect host RAM, optional storage, and explicitly reported accelerator facts.

    Unsupported measurements raise a clear RuntimeError; this class never
    guesses GPU/Metal/CUDA memory from the operating-system name.
    """

    def profile_system(self, storage_path: str | Path | None = None) -> SystemProfile:
        total_ram, available_ram = self._memory_bytes()
        storage_bytes: int | None = None
        if storage_path is not None:
            try:
                storage_bytes = shutil.disk_usage(Path(storage_path).expanduser()).free
            except (OSError, ValueError):
                storage_bytes = None
        accelerator, device_memory = self._accelerator_info()
        return SystemProfile(
            os_name=platform.system().lower() or sys.platform,
            architecture=platform.machine().lower() or "unknown",
            total_ram_bytes=total_ram,
            available_ram_bytes=min(available_ram, total_ram),
            available_storage_bytes=storage_bytes,
            accelerator=accelerator,
            available_device_memory_bytes=None,
            accelerator_memory_bytes=device_memory,
        )

    @staticmethod
    def _accelerator_info() -> tuple[str | None, int | None]:
        """Report GPU identity and explicitly reported total dedicated VRAM, never free VRAM."""
        if sys.platform == "linux":
            return SystemProfiler._linux_nvidia_accelerator_info()
        if sys.platform != "darwin":
            return None, None
        try:
            result = subprocess.run(
                ["/usr/sbin/system_profiler", "-json", "SPDisplaysDataType"],
                check=True, capture_output=True, text=True, timeout=1.5,
            )
            payload = json.loads(result.stdout)
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError, json.JSONDecodeError):
            return None, None
        displays = payload.get("SPDisplaysDataType") if isinstance(payload, dict) else None
        if not isinstance(displays, list):
            return None, None
        names, memory_values = [], []
        for display in displays:
            if not isinstance(display, dict):
                continue
            raw_name = display.get("sppci_model") or display.get("_name") or display.get("spdisplays_device_name")
            if isinstance(raw_name, str):
                name = " ".join(raw_name.split())[:160]
                if name and name not in names:
                    names.append(name)
            raw_memory = display.get("spdisplays_vram")
            if isinstance(raw_memory, str):
                match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(B|KB|MB|GB|TB)\s*", raw_memory, re.IGNORECASE)
                if match:
                    multiplier = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}[match.group(2).upper()]
                    memory_values.append(int(float(match.group(1)) * multiplier))
            elif isinstance(raw_memory, int) and not isinstance(raw_memory, bool) and raw_memory >= 0:
                memory_values.append(raw_memory)
        if not names:
            return None, None
        return ", ".join(names), max(memory_values) if memory_values else None

    @staticmethod
    def _linux_nvidia_smi_path() -> Path | None:
        """Resolve only a root-owned nvidia-smi from fixed system locations."""
        candidates = (
            Path("/usr/bin/nvidia-smi"),
            Path("/bin/nvidia-smi"),
            Path("/usr/local/bin/nvidia-smi"),
            Path("/usr/local/cuda/bin/nvidia-smi"),
            Path("/usr/lib/wsl/lib/nvidia-smi"),
        )
        allowed_roots = (
            Path("/usr/bin"),
            Path("/usr/local/bin"),
            Path("/usr/local/cuda/bin"),
            Path("/usr/lib"),
            Path("/usr/lib64"),
        )
        for candidate in candidates:
            try:
                resolved = candidate.resolve(strict=True)
                metadata = resolved.stat()
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_uid != 0
                    or not os.access(resolved, os.X_OK)
                    or not any(resolved.is_relative_to(root) for root in allowed_roots)
                ):
                    continue
                return resolved
            except (OSError, RuntimeError):
                continue
        return None

    @staticmethod
    def _linux_nvidia_accelerator_info() -> tuple[str | None, int | None]:
        """Require a system-owned NVIDIA driver probe; never infer CUDA from Linux alone."""
        executable = SystemProfiler._linux_nvidia_smi_path()
        if executable is None:
            return None, None
        try:
            result = subprocess.run(
                [
                    str(executable),
                    "--query-gpu=name,memory.total,driver_version",
                    "--format=csv,noheader,nounits",
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=2.0,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
            )
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
            return None, None
        if not isinstance(result.stdout, str) or len(result.stdout) > 64 * 1024:
            return None, None
        try:
            rows = list(csv.reader(result.stdout.splitlines()))
        except csv.Error:
            return None, None
        if not 1 <= len(rows) <= 16:
            return None, None
        names: list[str] = []
        memory_values: list[int] = []
        driver_versions: set[str] = set()
        for row in rows:
            if len(row) != 3:
                return None, None
            name, memory_text, driver_version = (value.strip() for value in row)
            if (
                not name
                or not re.fullmatch(r"\d+", memory_text)
                or not re.fullmatch(r"\d+(?:\.\d+){1,3}", driver_version)
            ):
                return None, None
            memory_mib = int(memory_text)
            if not 1 <= memory_mib <= 1_048_576:
                return None, None
            names.append(name[:120])
            memory_values.append(memory_mib * 1024**2)
            driver_versions.add(driver_version)
        if len(driver_versions) != 1:
            return None, None
        device_names = ", ".join(
            name if name.casefold().startswith("nvidia ") else f"NVIDIA {name}"
            for name in dict.fromkeys(names)
        )
        return (
            f"{device_names} (driver {next(iter(driver_versions))})",
            max(memory_values),
        )

    @staticmethod
    def _metal_support() -> bool | None:
        """Return Metal support only when macOS explicitly reports it.

        None means unknown and must never select a Metal-targeted runtime.
        """
        if sys.platform != "darwin":
            return None
        try:
            result = subprocess.run(
                ["/usr/sbin/system_profiler", "SPDisplaysDataType"],
                check=True,
                capture_output=True,
                text=True,
                timeout=3.0,
            )
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
            return None
        if not isinstance(result.stdout, str):
            return None
        reports = re.findall(
            r"^\s*Metal Support:\s*(.+?)\s*$",
            result.stdout,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        normalized = [value.strip().lower() for value in reports]
        if any(re.fullmatch(r"metal(?:\s+\d+(?:\.\d+)?)?", value) for value in normalized):
            return True
        if normalized and all(value in {"not supported", "unsupported", "none"} for value in normalized):
            return False
        return None

    @staticmethod
    def _physical_cpu_count() -> int:
        """Return the physical CPU-core count reported by macOS, never a guess."""
        if sys.platform != "darwin":
            raise RuntimeError("physical_cpu_topology_unsupported")
        try:
            result = subprocess.run(
                ["/usr/sbin/sysctl", "-n", "hw.physicalcpu"],
                check=True,
                capture_output=True,
                text=True,
                timeout=1.0,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
            )
        except (OSError, subprocess.SubprocessError, TimeoutError, UnicodeDecodeError) as exc:
            raise RuntimeError("physical_cpu_topology_unavailable") from exc
        if not isinstance(result.stdout, str) or len(result.stdout) > 16:
            raise RuntimeError("physical_cpu_topology_invalid")
        match = re.fullmatch(r"\s*(\d{1,3})\s*", result.stdout)
        if match is None:
            raise RuntimeError("physical_cpu_topology_invalid")
        count = int(match.group(1))
        if not 1 <= count <= 512:
            raise RuntimeError("physical_cpu_topology_invalid")
        return count

    @staticmethod
    def _thermal_pressure() -> str:
        """Return constrained only when macOS reports an active scheduler/CPU limit.

        pmset thermal output is optional and version-dependent. Missing or
        malformed telemetry remains unknown; it is never interpreted as normal.
        """
        if sys.platform != "darwin":
            return "unknown"
        try:
            result = subprocess.run(
                ["/usr/bin/pmset", "-g", "therm"],
                check=True,
                capture_output=True,
                text=True,
                timeout=1.5,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
            )
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
            return "unknown"
        if not isinstance(result.stdout, str) or len(result.stdout) > 16 * 1024:
            return "unknown"
        values: dict[str, int] = {}
        for key in ("CPU_Speed_Limit", "Scheduler_Limit"):
            match = re.search(
                rf"^\s*{key}:\s*(\d+)\s*$",
                result.stdout,
                flags=re.IGNORECASE | re.MULTILINE,
            )
            if match:
                raw_value = match.group(1)
                if len(raw_value) > 3:
                    return "unknown"
                values[key] = int(raw_value)
        if not values or any(value < 0 or value > 100 for value in values.values()):
            return "unknown"
        if any(value < 100 for value in values.values()):
            return "constrained"
        return "normal" if len(values) == 2 else "unknown"

    @staticmethod
    def _memory_bytes() -> tuple[int, int]:
        if os.name == "nt":
            return SystemProfiler._windows_memory_bytes()
        if sys.platform == "darwin":
            return SystemProfiler._macos_memory_bytes()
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
    def _macos_memory_bytes() -> tuple[int, int]:
        """Use macOS sysctl/vm_stat instead of unsupported sysconf page counters."""
        try:
            total_result = subprocess.run(
                ["/usr/sbin/sysctl", "-n", "hw.memsize"],
                check=True,
                capture_output=True,
                text=True,
                timeout=2,
            )
            vm_result = subprocess.run(
                ["/usr/bin/vm_stat"],
                check=True,
                capture_output=True,
                text=True,
                timeout=2,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError("macOS could not report physical-memory counters") from exc

        try:
            total = int(total_result.stdout.strip())
            page_match = re.search(r"page size of (\d+) bytes", vm_result.stdout)
            if page_match is None:
                raise ValueError("missing page size")
            page_size = int(page_match.group(1))
            counters: dict[str, int] = {}
            for line in vm_result.stdout.splitlines():
                match = re.match(r"Pages (free|inactive|speculative):\s*([\d.]+)", line)
                if match:
                    counters[match.group(1)] = int(match.group(2).replace(".", ""))
            if not all(key in counters for key in ("free", "inactive", "speculative")):
                raise ValueError("missing available-page counters")
            available = page_size * sum(counters.values())
        except (TypeError, ValueError) as exc:
            raise RuntimeError("macOS returned invalid physical-memory counters") from exc
        if total <= 0 or page_size <= 0 or available < 0:
            raise RuntimeError("macOS returned invalid physical-memory counters")
        return total, min(available, total)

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
