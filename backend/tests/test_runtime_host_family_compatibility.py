import unittest

from agent.inference.runtime_packages import (
    PlatformCapabilityDetector,
    PlatformPackageManifest,
    PlatformTarget,
)


class HardwareFamilyAgnosticRuntimeTargetTests(unittest.TestCase):
    """Apple Silicon generation is not a Runtime target dimension."""

    def _profile(self, accelerator: str):
        return type(
            "SystemProfile",
            (),
            {
                "os_name": "darwin",
                "architecture": "arm64",
                "accelerator": accelerator,
            },
        )()

    def test_supported_apple_silicon_generations_share_the_same_host_family_target(self):
        targets = {
            PlatformCapabilityDetector.detect_profile(
                self._profile(f"Apple {generation}"),
                metal_supported=True,
            )
            for generation in ("M1", "M2", "M3", "M4")
        }

        self.assertEqual(
            targets,
            {PlatformTarget("darwin", "arm64", "metal", "macos-arm64")},
        )

    def test_runtime_package_selection_is_based_on_host_family_not_chip_generation(self):
        manifest = PlatformPackageManifest.from_dict(
            {
                "schema_version": 1,
                "packages": [
                    {
                        "runtime_id": "video-engine",
                        "version": "1.0.0",
                        "os": "darwin",
                        "architecture": "arm64",
                        "backend": "metal",
                        "abi": "macos-arm64",
                        "url": "https://downloads.example.test/video-engine.zip",
                        "sha256": "a" * 64,
                        "size_bytes": 1024,
                    }
                ],
            },
            allowed_hosts={"downloads.example.test"},
        )

        for generation in ("M1", "M2", "M3", "M4"):
            with self.subTest(generation=generation):
                target = PlatformCapabilityDetector.detect_profile(
                    self._profile(f"Apple {generation}"),
                    metal_supported=True,
                )
                selected = manifest.select("video-engine", target)
                self.assertIsNotNone(selected)
                self.assertEqual(selected.version, "1.0.0")

    def test_intel_mac_is_a_separate_architecture_target_and_is_not_promoted_to_metal(self):
        profile = self._profile("Intel UHD Graphics")
        profile.architecture = "x86_64"

        target = PlatformCapabilityDetector.detect_profile(
            profile,
            metal_supported=True,
        )

        self.assertEqual(target, PlatformTarget("darwin", "x86_64", "cpu", "generic"))


if __name__ == "__main__":
    unittest.main()
