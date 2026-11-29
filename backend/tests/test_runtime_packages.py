import unittest
from unittest.mock import patch

from agent.inference.runtime_packages import (
    PlatformCapabilityDetector,
    PlatformTarget,
    RuntimeManifestError,
    RuntimePackageManifest,
)


class RuntimePackageManifestTests(unittest.TestCase):
    def _manifest(self, **overrides):
        package = {
            "runtime_id": "llama.cpp-cli",
            "version": "1.0.0",
            "os": "darwin",
            "architecture": "arm64",
            "url": "https://downloads.example.test/llama.zip",
            "sha256": "a" * 64,
            "size_bytes": 1024,
        }
        package.update(overrides)
        return {"schema_version": 1, "packages": [package]}

    def test_validates_and_selects_exact_platform_package(self):
        manifest = RuntimePackageManifest.from_dict(
            self._manifest(), allowed_hosts={"downloads.example.test"}
        )
        selected = manifest.select("llama.cpp-cli", PlatformTarget("darwin", "arm64"))
        self.assertIsNotNone(selected)
        self.assertEqual(selected.version, "1.0.0")
        self.assertIsNone(manifest.select("llama.cpp-cli", PlatformTarget("windows", "x86_64")))

    def test_normalizes_os_and_architecture_without_guessing_accelerator(self):
        target = PlatformCapabilityDetector.detect(system="Darwin", machine="arm64")
        self.assertEqual(target, PlatformTarget("darwin", "arm64"))
        self.assertEqual(
            PlatformCapabilityDetector.detect(system="Windows", machine="AMD64"),
            PlatformTarget("windows", "x86_64"),
        )

    def test_rejects_untrusted_or_insecure_download_url(self):
        for url in (
            "http://downloads.example.test/llama.zip",
            "https://attacker.example/llama.zip",
            "https://user@downloads.example.test/llama.zip",
            "https://downloads.example.test:8443/llama.zip",
        ):
            with self.subTest(url=url), self.assertRaises(RuntimeManifestError):
                    RuntimePackageManifest.from_dict(
                        self._manifest(url=url), allowed_hosts={"downloads.example.test"}
                    )

    def test_rejects_bad_digest_and_unbounded_size(self):
        with self.assertRaises(RuntimeManifestError):
            RuntimePackageManifest.from_dict(
                self._manifest(sha256="not-a-digest"),
                allowed_hosts={"downloads.example.test"},
            )
        with self.assertRaises(RuntimeManifestError):
            RuntimePackageManifest.from_dict(
                self._manifest(size_bytes=2048),
                allowed_hosts={"downloads.example.test"},
                max_package_bytes=1024,
            )

    def test_rejects_ambiguous_versions_for_same_target(self):
        payload = self._manifest()
        second = dict(payload["packages"][0], version="2.0.0")
        payload["packages"].append(second)
        manifest = RuntimePackageManifest.from_dict(
            payload, allowed_hosts={"downloads.example.test"}
        )
        with self.assertRaises(RuntimeManifestError):
            manifest.select("llama.cpp-cli", PlatformTarget("darwin", "arm64"))

    def test_rejects_unsupported_platform_and_empty_host_allowlist(self):
        self.assertEqual(
            PlatformCapabilityDetector.detect(system="Linux", machine="x86_64"),
            PlatformTarget("linux", "x86_64"),
        )
        with self.assertRaises(ValueError):
            PlatformCapabilityDetector.detect(system="FreeBSD", machine="x86_64")
        with self.assertRaises(ValueError):
            RuntimePackageManifest.from_dict(self._manifest(), allowed_hosts=set())


if __name__ == "__main__":
    unittest.main()


class RuntimeTargetDimensionsTests(unittest.TestCase):
    def _manifest(self, **overrides):
        package = {
            "runtime_id": "llama.cpp-cli",
            "version": "1.0.0",
            "os": "darwin",
            "architecture": "arm64",
            "url": "https://downloads.example.test/llama.zip",
            "sha256": "a" * 64,
            "size_bytes": 1024,
        }
        package.update(overrides)
        return {"schema_version": 1, "packages": [package]}

    def test_backend_and_abi_are_exact_selection_dimensions(self):
        manifest = RuntimePackageManifest.from_dict(
            {
                "schema_version": 1,
                "packages": [{
                    "runtime_id": "llama.cpp-cli",
                    "version": "1.0.0",
                    "os": "darwin",
                    "architecture": "arm64",
                    "backend": "metal",
                    "abi": "macos-arm64",
                    "url": "https://downloads.example.test/llama.zip",
                    "sha256": "a" * 64,
                    "size_bytes": 1024,
                }],
            },
            allowed_hosts={"downloads.example.test"},
        )
        self.assertIsNotNone(manifest.select(
            "llama.cpp-cli", PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        ))
        self.assertIsNone(manifest.select(
            "llama.cpp-cli", PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        ))
        self.assertIsNone(manifest.select(
            "llama.cpp-cli", PlatformTarget("darwin", "arm64", "metal", "generic")
        ))

    def test_linux_cpu_and_cuda_targets_are_supported(self):
        for backend in ("cpu", "cuda"):
            with self.subTest(backend=backend):
                target = PlatformTarget("linux", "x86_64", backend, "linux-x86_64")
                self.assertEqual(target.os_name, "linux")
                self.assertEqual(target.backend, backend)

    def test_detect_host_supports_linux_cpu_without_guessing_cuda(self):
        with patch("agent.inference.runtime_packages.host_platform.system", return_value="Linux"), patch(
            "agent.inference.runtime_packages.host_platform.machine", return_value="x86_64"
        ):
            self.assertEqual(
                PlatformCapabilityDetector.detect_host(),
                PlatformTarget("linux", "x86_64", "cpu", "generic"),
            )

    def test_legacy_manifest_defaults_to_cpu_generic(self):
        payload = {
            "schema_version": 1,
            "packages": [{
                "runtime_id": "llama.cpp-cli",
                "version": "1.0.0",
                "os": "darwin",
                "architecture": "arm64",
                "url": "https://downloads.example.test/llama.zip",
                "sha256": "a" * 64,
                "size_bytes": 1024,
            }],
        }
        manifest = RuntimePackageManifest.from_dict(
            payload, allowed_hosts={"downloads.example.test"}
        )
        self.assertIsNotNone(manifest.select(
            "llama.cpp-cli", PlatformTarget("darwin", "arm64")
        ))
        self.assertIsNone(manifest.select(
            "llama.cpp-cli", PlatformTarget("darwin", "arm64", "metal", "generic")
        ))

    def test_signed_review_metadata_is_parsed_and_required_for_review_readiness(self):
        manifest = RuntimePackageManifest.from_dict(
            self._manifest(
                license_id="MIT",
                source_url="https://github.com/example/runtime",
                provenance_url="https://github.com/example/runtime/attestations/123",
                source_revision="0123456789abcdef",
            ),
            allowed_hosts={"downloads.example.test"},
        )
        package = manifest.packages[0]
        self.assertTrue(package.has_review_metadata)
        self.assertEqual(package.license_id, "MIT")
        self.assertEqual(package.source_revision, "0123456789abcdef")

    def test_legacy_signed_package_is_not_review_ready(self):
        manifest = RuntimePackageManifest.from_dict(
            self._manifest(), allowed_hosts={"downloads.example.test"}
        )
        self.assertFalse(manifest.packages[0].has_review_metadata)

    def test_rejects_unsafe_review_metadata_urls(self):
        for field, value in (
            ("source_url", "http://github.com/example/runtime"),
            ("source_url", "https://user@github.com/example/runtime"),
            ("provenance_url", "https://github.com/example/runtime#fragment"),
            ("provenance_url", "https://github.com:8443/example/runtime"),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(RuntimeManifestError):
                    RuntimePackageManifest.from_dict(
                        self._manifest(**{field: value}),
                        allowed_hosts={"downloads.example.test"},
                    )

    def test_rejects_platform_backend_mismatch(self):
        for os_name, backend in (("windows", "metal"), ("darwin", "cuda")):
            with self.subTest(os_name=os_name, backend=backend), self.assertRaises(RuntimeManifestError):
                    RuntimePackageManifest.from_dict(
                        {
                            "schema_version": 1,
                            "packages": [{
                                "runtime_id": "llama.cpp-cli", "version": "1.0.0",
                                "os": os_name, "architecture": "x86_64", "backend": backend,
                                "url": "https://downloads.example.test/llama.zip",
                                "sha256": "a" * 64, "size_bytes": 1024,
                            }],
                        },
                        allowed_hosts={"downloads.example.test"},
                    )


class HostTargetDetectionTests(unittest.TestCase):
    def test_detect_host_normalizes_supported_host_and_defaults_to_cpu(self):
        with patch("agent.inference.runtime_packages.host_platform.system", return_value="Darwin"), patch(
            "agent.inference.runtime_packages.host_platform.machine", return_value="arm64"
        ):
            self.assertEqual(
                PlatformCapabilityDetector.detect_host(),
                PlatformTarget("darwin", "arm64", "cpu", "generic"),
            )

    def test_detect_host_fails_closed_for_unsupported_host(self):
        with (
            patch("agent.inference.runtime_packages.host_platform.system", return_value="FreeBSD"),
            patch("agent.inference.runtime_packages.host_platform.machine", return_value="x86_64"),
            self.assertRaises(ValueError),
        ):
            PlatformCapabilityDetector.detect_host()



class UnifiedRuntimeTargetProfileTests(unittest.TestCase):
    def test_macos_apple_silicon_profile_selects_arm64_cpu_target(self):
        profile = type("Profile", (), {
            "os_name": "darwin",
            "architecture": "arm64",
            "total_ram_bytes": 16 * 1024**3,
            "accelerator": "Apple M-series",
        })()
        target = PlatformCapabilityDetector.detect_profile(profile)
        self.assertEqual(target, PlatformTarget("darwin", "arm64", "cpu", "generic"))

    def test_macos_intel_profile_selects_x86_64_cpu_target(self):
        profile = type("Profile", (), {
            "os_name": "Darwin",
            "architecture": "x86_64",
            "total_ram_bytes": 16 * 1024**3,
            "accelerator": None,
        })()
        target = PlatformCapabilityDetector.detect_profile(profile)
        self.assertEqual(target, PlatformTarget("darwin", "x86_64", "cpu", "generic"))

    def test_windows_amd64_profile_selects_windows_x86_64_cpu_target(self):
        profile = type("Profile", (), {
            "os_name": "windows",
            "architecture": "AMD64",
            "total_ram_bytes": 16 * 1024**3,
            "accelerator": None,
        })()
        target = PlatformCapabilityDetector.detect_profile(profile)
        self.assertEqual(target, PlatformTarget("windows", "x86_64", "cpu", "generic"))

    def test_linux_cuda_requires_explicit_nvidia_driver_and_vram_measurement(self):
        profile = type("Profile", (), {
            "os_name": "linux",
            "architecture": "x86_64",
            "accelerator": "NVIDIA GeForce RTX 4090 (driver 550.90.07)",
            "accelerator_memory_bytes": 24 * 1024**3,
        })()
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(profile),
            PlatformTarget("linux", "x86_64", "cuda", "generic"),
        )

        profile.accelerator = "NVIDIA GeForce RTX 4090"
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(profile),
            PlatformTarget("linux", "x86_64", "cpu", "generic"),
        )

        profile.accelerator = "NVIDIA GeForce RTX 4090 (driver 550.90.07)"
        profile.accelerator_memory_bytes = None
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(profile),
            PlatformTarget("linux", "x86_64", "cpu", "generic"),
        )

    def test_gpu_is_not_inferred_from_accelerator_name(self):
        profile = type("Profile", (), {
            "os_name": "darwin",
            "architecture": "arm64",
            "accelerator": "Apple M-series",
        })()
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(profile).backend,
            "cpu",
        )

    def test_explicit_metal_probe_selects_metal_abi_only_for_apple_silicon(self):
        profile = type("Profile", (), {
            "os_name": "darwin",
            "architecture": "arm64",
            "accelerator": "Apple M-series",
        })()
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(profile, metal_supported=True),
            PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
        )

    def test_unknown_or_negative_metal_probe_fails_back_to_cpu_generic(self):
        profile = type("Profile", (), {
            "os_name": "darwin",
            "architecture": "arm64",
            "accelerator": "Apple M-series",
        })()
        for evidence in (None, False):
            with self.subTest(evidence=evidence):
                self.assertEqual(
                    PlatformCapabilityDetector.detect_profile(profile, metal_supported=evidence),
                    PlatformTarget("darwin", "arm64", "cpu", "generic"),
                )

    def test_metal_probe_does_not_select_metal_for_intel_mac(self):
        profile = type("Profile", (), {
            "os_name": "darwin",
            "architecture": "x86_64",
            "accelerator": "Discrete GPU",
        })()
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(profile, metal_supported=True),
            PlatformTarget("darwin", "x86_64", "cpu", "generic"),
        )

    def test_explicit_backend_and_abi_override_auto_detection(self):
        profile = type("Profile", (), {"os_name": "darwin", "architecture": "arm64"})()
        self.assertEqual(
            PlatformCapabilityDetector.detect_profile(
                profile, backend="cpu", abi="generic", metal_supported=True
            ),
            PlatformTarget("darwin", "arm64", "cpu", "generic"),
        )

    def test_rejects_incomplete_system_profile(self):
        with self.assertRaisesRegex(TypeError, "invalid system profile"):
            PlatformCapabilityDetector.detect_profile(type("Profile", (), {"os_name": "darwin"})())
