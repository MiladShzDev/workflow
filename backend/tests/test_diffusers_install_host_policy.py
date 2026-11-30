from __future__ import annotations

import unittest
from unittest.mock import patch

from agent.inference.diffusers_install_host_policy import (
    DiffusersInstallHostPolicyError,
    LINUX_CUDA_TARGET,
    MACOS_METAL_TARGET,
    validate_diffusers_install_host,
)


class DiffusersInstallHostPolicyTests(unittest.TestCase):
    def test_accepts_verified_apple_silicon_metal_host(self) -> None:
        with (
            patch("agent.inference.diffusers_install_host_policy.sys.platform", "darwin"),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.mac_ver",
                return_value=("15.0.1", ("", "", ""), ""),
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.SystemProfiler._metal_support",
                return_value=True,
            ),
        ):
            validate_diffusers_install_host(MACOS_METAL_TARGET)

    def test_rejects_unknown_or_unsupported_metal_probe(self) -> None:
        for result in (None, False):
            with self.subTest(metal_probe=result):
                with (
                    patch("agent.inference.diffusers_install_host_policy.sys.platform", "darwin"),
                    patch(
                        "agent.inference.diffusers_install_host_policy.platform.machine",
                        return_value="arm64",
                    ),
                    patch(
                        "agent.inference.diffusers_install_host_policy.platform.mac_ver",
                        return_value=("15.0", ("", "", ""), ""),
                    ),
                    patch(
                        "agent.inference.diffusers_install_host_policy.SystemProfiler._metal_support",
                        return_value=result,
                    ),
                    self.assertRaisesRegex(
                        DiffusersInstallHostPolicyError,
                        "diffusers_macos_metal_host_unverified",
                    ),
                ):
                    validate_diffusers_install_host(MACOS_METAL_TARGET)

    def test_rejects_macos_before_mps_minimum_version(self) -> None:
        with (
            patch("agent.inference.diffusers_install_host_policy.sys.platform", "darwin"),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.mac_ver",
                return_value=("14.7.2", ("", "", ""), ""),
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.SystemProfiler._metal_support",
                return_value=True,
            ),
            self.assertRaisesRegex(
                DiffusersInstallHostPolicyError,
                "diffusers_macos_metal_host_unverified",
            ),
        ):
            validate_diffusers_install_host(MACOS_METAL_TARGET)

    def test_rejects_non_arm64_macos_even_when_metal_is_reported(self) -> None:
        with (
            patch("agent.inference.diffusers_install_host_policy.sys.platform", "darwin"),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.mac_ver",
                return_value=("15.0", ("", "", ""), ""),
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.SystemProfiler._metal_support",
                return_value=True,
            ),
            self.assertRaisesRegex(
                DiffusersInstallHostPolicyError,
                "diffusers_macos_metal_host_unverified",
            ),
        ):
            validate_diffusers_install_host(MACOS_METAL_TARGET)

    def test_accepts_linux_cuda_only_with_verified_nvidia_probe(self) -> None:
        with (
            patch("agent.inference.diffusers_install_host_policy.sys.platform", "linux"),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.SystemProfiler._linux_nvidia_accelerator_info",
                return_value=("NVIDIA GPU (driver 600.1)", 24 * 1024**3),
            ),
        ):
            validate_diffusers_install_host(LINUX_CUDA_TARGET)

    def test_rejects_linux_cuda_when_nvidia_probe_is_missing(self) -> None:
        with (
            patch("agent.inference.diffusers_install_host_policy.sys.platform", "linux"),
            patch(
                "agent.inference.diffusers_install_host_policy.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.diffusers_install_host_policy.SystemProfiler._linux_nvidia_accelerator_info",
                return_value=(None, None),
            ),
            self.assertRaisesRegex(
                DiffusersInstallHostPolicyError,
                "diffusers_linux_nvidia_probe_unverified",
            ),
        ):
            validate_diffusers_install_host(LINUX_CUDA_TARGET)

    def test_rejects_unsupported_or_malformed_target(self) -> None:
        for target in (
            ("darwin", "arm64", "cpu", "macos-arm64"),
            ("darwin", "x86_64", "metal", "macos-arm64"),
            ("linux", "x86_64", "cpu", "generic"),
            ("windows", "x86_64", "cuda", "generic"),
            ("darwin", "arm64", "metal", "generic"),
        ):
            with self.subTest(target=target):
                with self.assertRaisesRegex(
                    DiffusersInstallHostPolicyError,
                    "diffusers_target_unsupported",
                ):
                    validate_diffusers_install_host(target)


if __name__ == "__main__":
    unittest.main()
