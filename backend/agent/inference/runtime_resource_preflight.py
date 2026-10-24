"""Read-only resource preflight for explicit runtime/model setup."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
from typing import Callable


class ResourcePreflightError(ValueError):
    """Invalid requirements or unsafe managed storage root."""


@dataclass(frozen=True, slots=True)
class ResourcePreflightResult:
    ready: bool
    required_disk_bytes: int
    available_disk_bytes: int
    minimum_ram_bytes: int
    available_ram_bytes: int
    reason_codes: tuple[str, ...]


class RuntimeResourcePreflight:
    """Check disk/RAM headroom without creating files or accessing the network."""

    def __init__(
        self,
        *,
        disk_usage: Callable[[str | os.PathLike[str]], object] = shutil.disk_usage,
        reserve_disk_bytes: int = 512 * 1024 * 1024,
    ) -> None:
        if isinstance(reserve_disk_bytes, bool) or not isinstance(reserve_disk_bytes, int) or reserve_disk_bytes < 0:
            raise ResourcePreflightError("invalid_disk_reserve")
        self._disk_usage = disk_usage
        self._reserve_disk_bytes = reserve_disk_bytes

    def evaluate(
        self,
        *,
        managed_root: str | os.PathLike[str],
        download_bytes: int,
        unpacked_bytes: int,
        available_ram_bytes: int,
        minimum_ram_bytes: int,
    ) -> ResourcePreflightResult:
        """Evaluate requirements supplied by a reviewed candidate/dependency closure."""
        for name, value in (
            ("download_bytes", download_bytes),
            ("unpacked_bytes", unpacked_bytes),
            ("available_ram_bytes", available_ram_bytes),
            ("minimum_ram_bytes", minimum_ram_bytes),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ResourcePreflightError(f"invalid_{name}")
        if download_bytes == 0 and unpacked_bytes == 0:
            raise ResourcePreflightError("empty_resource_requirements")
        if minimum_ram_bytes == 0:
            raise ResourcePreflightError("minimum_ram_required")

        root = Path(managed_root).expanduser()
        if not root.is_absolute() or root.is_symlink():
            raise ResourcePreflightError("unsafe_managed_root")
        try:
            resolved = root.resolve(strict=True)
            if not resolved.is_dir() or resolved != root:
                raise ResourcePreflightError("unsafe_managed_root")
            available_disk = self._disk_usage(resolved).free
        except ResourcePreflightError:
            raise
        except (OSError, AttributeError, TypeError) as exc:
            raise ResourcePreflightError("managed_root_or_disk_usage_unavailable") from exc

        required_disk = download_bytes + unpacked_bytes + self._reserve_disk_bytes
        reasons = []
        if available_disk < required_disk:
            reasons.append("insufficient_disk_space")
        if available_ram_bytes < minimum_ram_bytes:
            reasons.append("insufficient_memory")
        return ResourcePreflightResult(
            ready=not reasons,
            required_disk_bytes=required_disk,
            available_disk_bytes=available_disk,
            minimum_ram_bytes=minimum_ram_bytes,
            available_ram_bytes=available_ram_bytes,
            reason_codes=tuple(reasons),
        )
