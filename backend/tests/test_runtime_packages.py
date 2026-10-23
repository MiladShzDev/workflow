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


if __name__ == "__main__":
    unittest.main()
