"""Fail-closed host checks for managed Diffusers package installation."""

from __future__ import annotations

import platform
import sys

from agent.inference.system_profiler import SystemProfiler


class DiffusersInstallHostPolicyError(ValueError):
    """The current machine does not prove the signed Diffusers target."""


MACOS_METAL_TARGET = ("darwin", "arm64", "metal", "macos-arm64")
LINUX_CUDA_TARGET = ("linux", "x86_64", "cuda", "generic")


def validate_diffusers_install_host(target: tuple[str, str, str, str]) -> None:
    """Revalidate the Diffusers host tuple immediately before artifact download.

    Package installation eligibility is separate from model execution support.
    This gate proves only the package target (macOS Metal or Linux CUDA); it
    does not claim CogVideoX inference support on either target.
    """
    if target == MACOS_METAL_TARGET:
        machine = platform.machine().lower()
        try:
            macos_version = tuple(
                int(part) for part in platform.mac_ver()[0].split(".")[:2]
            )
        except (TypeError, ValueError) as exc:
            raise DiffusersInstallHostPolicyError(
                "diffusers_macos_version_unavailable"
            ) from exc
        if (
            sys.platform != "darwin"
            or machine not in {"arm64", "aarch64"}
            or len(macos_version) != 2
            or macos_version < (15, 0)
            or SystemProfiler._metal_support() is not True
        ):
            raise DiffusersInstallHostPolicyError(
                "diffusers_macos_metal_host_unverified"
            )
        return

    if target == LINUX_CUDA_TARGET:
        machine = platform.machine().lower()
        if sys.platform != "linux" or machine not in {"x86_64", "amd64"}:
            raise DiffusersInstallHostPolicyError(
                "diffusers_linux_cuda_host_unverified"
            )
        device, memory_bytes = SystemProfiler._linux_nvidia_accelerator_info()
        if (
            not isinstance(device, str)
            or not device.strip()
            or isinstance(memory_bytes, bool)
            or not isinstance(memory_bytes, int)
            or memory_bytes <= 0
        ):
            raise DiffusersInstallHostPolicyError(
                "diffusers_linux_nvidia_probe_unverified"
            )
        return

    raise DiffusersInstallHostPolicyError("diffusers_target_unsupported")
