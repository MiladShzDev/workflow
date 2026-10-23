import unittest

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
            with self.subTest(url=url):
                with self.assertRaises(RuntimeManifestError):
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
        with self.assertRaises(ValueError):
            PlatformCapabilityDetector.detect(system="Linux", machine="x86_64")
        with self.assertRaises(ValueError):
            RuntimePackageManifest.from_dict(self._manifest(), allowed_hosts=set())


    def test_host_profile_keeps_unknown_backend_distinct_from_unavailable(self):
        from agent.inference.runtime_packages import CapabilityEvidence, HostCapabilityProfile

        target = PlatformTarget("darwin", "arm64")
        profile = HostCapabilityProfile(
            target=target,
            capabilities=(
                CapabilityEvidence("backend:metal", "available", "native-probe"),
                CapabilityEvidence("cpu:avx2", "unavailable", "cpu-feature-probe"),
            ),
        )
        self.assertEqual(profile.capability_status("backend:metal"), "available")
        self.assertEqual(profile.capability_status("cpu:avx2"), "unavailable")
        self.assertEqual(profile.capability_status("backend:cuda"), "unknown")

    def test_host_profile_rejects_duplicate_or_invalid_capability_evidence(self):
        from agent.inference.runtime_packages import CapabilityEvidence, HostCapabilityProfile

        target = PlatformTarget("windows", "x86_64")
        repeated = CapabilityEvidence("backend:cuda", "available", "native-probe")
        with self.assertRaises(ValueError):
            HostCapabilityProfile(target=target, capabilities=(repeated, repeated))
        with self.assertRaises(ValueError):
            CapabilityEvidence("backend:cuda", "maybe", "native-probe")

    def test_host_profile_validates_resource_observations(self):
        from agent.inference.runtime_packages import HostCapabilityProfile

        target = PlatformTarget("darwin", "arm64")
        with self.assertRaises(ValueError):
            HostCapabilityProfile(target=target, total_ram_bytes=10, available_ram_bytes=11)
        with self.assertRaises(ValueError):
            HostCapabilityProfile(target=target, total_ram_bytes=True)


if __name__ == "__main__":
    unittest.main()
