import hashlib
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO

from agent.inference.runtime_manifest_loader import TrustedRuntimePackageManifest
from agent.inference.runtime_manifest_signatures import VerifiedRuntimeManifest
from agent.inference.runtime_packages import PlatformTarget, RuntimePackageManifest
from agent.inference.runtime_consent import RuntimeCandidateConsent
from agent.inference.runtime_update import RuntimeUpdateCoordinator, RuntimeUpdateError


class RuntimeUpdateCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "runtimes"
        self.payload = self._zip({"bin/llama-cli": b"fake executable"})
        self.package_digest = hashlib.sha256(self.payload).hexdigest()
        package = {
            "runtime_id": "llama.cpp-cli", "version": "1.2.3",
            "os": "darwin", "architecture": "arm64", "backend": "cpu",
            "abi": "generic", "url": "https://downloads.example.test/runtime.zip",
            "sha256": self.package_digest, "size_bytes": len(self.payload),
            "license_id": "Apache-2.0",
            "source_url": "https://github.com/example/llama.cpp",
            "provenance_url": "https://github.com/example/llama.cpp/releases/tag/v1.2.3",
            "source_revision": "0123456789abcdef",
        }
        packages = RuntimePackageManifest.from_dict(
            {"schema_version": 1, "packages": [package]},
            allowed_hosts={"downloads.example.test"},
        )
        now = datetime(2026, 10, 23, tzinfo=timezone.utc)
        verified = VerifiedRuntimeManifest(
            payload=b"test-only-trusted-payload", manifest={}, manifest_sequence=1,
            payload_sha256="0" * 64, issued_at=now, expires_at=now,
        )
        self.trusted_manifest = TrustedRuntimePackageManifest(verified=verified, packages=packages)
        self.coordinator = RuntimeUpdateCoordinator(
            install_root=self.root, runtime_id="llama.cpp-cli",
            target=PlatformTarget("darwin", "arm64"),
            executable_relative_path="bin/llama-cli",
        )

    @staticmethod
    def _zip(entries):
        output = BytesIO()
        with ZipFile(output, "w") as archive:
            for name, value in entries.items():
                archive.writestr(name, value)
        return output.getvalue()

    def _update(self, **overrides):
        args = {
            "trusted_manifest": self.trusted_manifest,
            "consent": lambda request: RuntimeCandidateConsent.approve(request),
            "refresh_trusted_manifest": lambda: self.trusted_manifest,
            "download": lambda _package, _limit: self.payload,
            "health_check": lambda _executable: True,
        }
        args.update(overrides)
        return self.coordinator.update(**args)

    def test_catalog_and_consent_share_canonical_candidate_fingerprint(self):
        from agent.inference.runtime_candidate_identity import (
            runtime_candidate_fingerprint,
            runtime_candidate_identity,
        )
        from agent.inference.runtime_consent import RuntimeCandidateConsentRequest

        package = self.trusted_manifest.packages.packages[0]
        request = RuntimeCandidateConsentRequest.from_trusted_manifest(
            self.trusted_manifest, package
        )
        identity = runtime_candidate_identity(
            self.trusted_manifest.verified.manifest_sequence,
            self.trusted_manifest.verified.payload_sha256,
            package,
        )
        self.assertEqual(runtime_candidate_fingerprint(identity), request.candidate_fingerprint)
        self.assertEqual(identity["runtime_id"], package.runtime_id)
        self.assertEqual(identity["review_metadata_complete"], package.has_review_metadata)

    def test_canonical_candidate_identity_rejects_malformed_manifest_identity(self):
        from agent.inference.runtime_candidate_identity import (
            RuntimeCandidateIdentityError,
            runtime_candidate_identity,
        )

        package = self.trusted_manifest.packages.packages[0]
        for sequence, digest in (
            (True, "0" * 64),
            (0, "0" * 64),
            (1, "A" * 64),
            (1, "not-a-digest"),
        ):
            with self.subTest(sequence=sequence, digest=digest):
                with self.assertRaises(RuntimeCandidateIdentityError):
                    runtime_candidate_identity(sequence, digest, package)

    def test_declined_consent_does_not_download_or_install(self):
        result = self._update(consent=lambda request: RuntimeCandidateConsent.decline(request),
                              download=lambda *_: self.fail("must not download"))
        self.assertIsNone(result)
        self.assertFalse(self.root.exists())


    def test_candidate_mismatched_consent_is_rejected_before_download(self):
        def wrong_candidate(request):
            from agent.inference.runtime_consent import RuntimeCandidateConsent
            return RuntimeCandidateConsent(
                manifest_sequence=request.manifest_sequence,
                manifest_sha256=request.manifest_sha256,
                candidate_fingerprint="f" * 64,
                approved=True,
            )
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_consent_candidate_mismatch"):
            self._update(
                consent=wrong_candidate,
                download=lambda *_: self.fail("must not download"),
            )
        self.assertFalse(self.root.exists())

    def test_consent_rejects_malformed_identity_fields(self):
        from agent.inference.runtime_consent import RuntimeCandidateConsentRequest

        request = RuntimeCandidateConsentRequest.from_trusted_manifest(
            self.trusted_manifest, self.trusted_manifest.packages.packages[0]
        )
        malformed_decisions = (
            {"manifest_sequence": True},
            {"manifest_sequence": 0},
            {"manifest_sequence": 1.0},
            {"manifest_sha256": "not-a-digest"},
            {"manifest_sha256": "A" * 64},
            {"candidate_fingerprint": "not-a-digest"},
            {"candidate_fingerprint": "F" * 64},
            {"approved": 1},
        )
        for overrides in malformed_decisions:
            with self.subTest(overrides=overrides):
                fields = {
                    "manifest_sequence": request.manifest_sequence,
                    "manifest_sha256": request.manifest_sha256,
                    "candidate_fingerprint": request.candidate_fingerprint,
                    "approved": True,
                }
                fields.update(overrides)
                decision = RuntimeCandidateConsent(**fields)
                self.assertFalse(decision.matches(request))

    def test_legacy_candidate_without_review_metadata_cannot_be_approved(self):
        package = self.trusted_manifest.packages.packages[0]
        legacy = RuntimePackageManifest.from_dict({
            "schema_version": 1, "packages": [{
                "runtime_id": package.runtime_id, "version": package.version,
                "os": package.os_name, "architecture": package.architecture,
                "backend": package.backend, "abi": package.abi, "url": package.url,
                "sha256": package.sha256, "size_bytes": package.size_bytes,
            }]
        }, allowed_hosts={"downloads.example.test"})
        self.trusted_manifest = TrustedRuntimePackageManifest(
            verified=self.trusted_manifest.verified, packages=legacy
        )
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_candidate_review_metadata_incomplete"):
            self._update(download=lambda *_: self.fail("must not download"))
        self.assertFalse(self.root.exists())


    def test_changed_manifest_after_consent_is_rejected_before_download(self):
        def refresh():
            original = self.trusted_manifest
            changed = VerifiedRuntimeManifest(
                payload=b"new-test-trusted-payload", manifest={}, manifest_sequence=2,
                payload_sha256="1" * 64, issued_at=original.verified.issued_at,
                expires_at=original.verified.expires_at,
            )
            return TrustedRuntimePackageManifest(verified=changed, packages=original.packages)

        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_candidate_changed_after_consent"):
            self._update(
                refresh_trusted_manifest=refresh,
                download=lambda *_: self.fail("must not download changed candidate"),
            )
        self.assertFalse(self.root.exists())

    def test_manifest_revalidation_failure_is_closed_before_download(self):
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_manifest_revalidation_failed"):
            self._update(
                refresh_trusted_manifest=lambda: (_ for _ in ()).throw(RuntimeError("offline")),
                download=lambda *_: self.fail("must not download without revalidation"),
            )
        self.assertFalse(self.root.exists())

    def test_digest_mismatch_is_rejected_before_extraction(self):
        # Keep the signed size exact so this test reaches the digest check.
        corrupted = self.payload[:-1] + bytes([self.payload[-1] ^ 1])
        self.assertEqual(len(corrupted), len(self.payload))
        self.assertNotEqual(hashlib.sha256(corrupted).hexdigest(), self.package_digest)
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_package_digest_mismatch"):
            self._update(download=lambda _package, _limit: corrupted)

    def test_health_check_failure_does_not_activate_candidate(self):
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_health_check_failed"):
            self._update(health_check=lambda _path: False)
        self.assertFalse((self.root / "active-runtime.txt").exists())

    def test_valid_candidate_is_staged_and_activated(self):
        executable = self._update()
        self.assertTrue(executable.is_file())
        self.assertTrue(os_access_executable(executable))
        active = (self.root / "active-runtime.txt").read_text().strip()
        self.assertTrue((self.root / active / "bin" / "llama-cli").is_file())

    def test_zip_path_traversal_is_rejected(self):
        malicious = self._zip({"../escape": b"bad", "bin/llama-cli": b"executable"})
        with self.assertRaises(RuntimeUpdateError):
            self._update(download=lambda _package, _limit: malicious)
        self.assertFalse((Path(self.temp.name) / "escape").exists())

    def test_symlinked_install_root_is_rejected_at_construction(self):
        outside = Path(self.temp.name) / "outside-install-root"
        outside.mkdir()
        linked_root = Path(self.temp.name) / "linked-runtimes"
        linked_root.symlink_to(outside, target_is_directory=True)

        with self.assertRaisesRegex(ValueError, "unsafe_runtime_install_root"):
            RuntimeUpdateCoordinator(
                install_root=linked_root,
                runtime_id="llama.cpp-cli",
                target=PlatformTarget("darwin", "arm64"),
                executable_relative_path="bin/llama-cli",
            )

        self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipIf(__import__("os").name == "nt", "POSIX mode bits do not model Windows ACLs")
    def test_group_writable_install_root_is_rejected(self):
        self.root.mkdir(parents=True)
        self.root.chmod(0o770)
        with self.assertRaisesRegex(ValueError, "unsafe_runtime_install_root"):
            RuntimeUpdateCoordinator(
                install_root=self.root,
                runtime_id="llama.cpp-cli",
                target=PlatformTarget("darwin", "arm64"),
                executable_relative_path="bin/llama-cli",
            )

    @unittest.skipIf(__import__("os").name == "nt", "POSIX mode bits do not model Windows ACLs")
    def test_group_writable_staging_directory_is_rejected(self):
        self.root.mkdir(parents=True)
        staging = self.root / ".staging"
        staging.mkdir()
        staging.chmod(0o770)
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_staging_permissions_rejected"):
            self._update()
        self.assertEqual(list(staging.iterdir()), [])
        self.assertFalse((self.root / "active-runtime.txt").exists())

    def test_symlinked_staging_directory_is_rejected(self):
        self.root.mkdir(parents=True)
        outside = Path(self.temp.name) / "outside-staging"
        outside.mkdir()
        (self.root / ".staging").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeUpdateError, "runtime_staging_symlink_rejected"):
            self._update()
        self.assertEqual(list(outside.iterdir()), [])

    def test_symlinked_existing_version_is_rejected(self):
        self.root.mkdir(parents=True)
        outside = Path(self.temp.name) / "outside-version"
        executable = outside / "bin" / "llama-cli"
        executable.parent.mkdir(parents=True)
        executable.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
        executable.chmod(0o700)
        version_dir = self.root / self.coordinator._version_dir(
            self.trusted_manifest.packages.packages[0]
        )
        version_dir.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeUpdateError, "existing_runtime_version_symlink_rejected"):
            self._update()
        self.assertFalse((self.root / "active-runtime.txt").exists())

    def test_modified_existing_version_is_rejected_before_activation(self):
        executable = self._update()
        version_dir = executable.parents[1]
        active_pointer = self.root / "active-runtime.txt"
        self.assertTrue(active_pointer.is_file())
        active_pointer.unlink()
        executable.write_bytes(b"modified after initial verification")

        with self.assertRaisesRegex(RuntimeUpdateError, "existing_runtime_content_mismatch"):
            self._update()

        self.assertFalse(active_pointer.exists())

    def test_matching_existing_version_can_be_reused(self):
        first = self._update()
        second = self._update()
        self.assertEqual(first, second)
        self.assertTrue((self.root / "active-runtime.txt").is_file())

    def test_extra_empty_directory_in_existing_version_is_rejected(self):
        executable = self._update()
        version_dir = executable.parents[1]
        active_pointer = self.root / "active-runtime.txt"
        active_pointer.unlink()
        (version_dir / "unexpected-empty-directory").mkdir()

        with self.assertRaisesRegex(RuntimeUpdateError, "existing_runtime_content_mismatch"):
            self._update()

        self.assertFalse(active_pointer.exists())

    def test_missing_executable_is_rejected(self):
        payload = self._zip({"README.txt": b"not a runtime"})
        # Rebuild trusted metadata to bind this package to the test archive digest.
        package = self.trusted_manifest.packages.packages[0]
        manifest = RuntimePackageManifest.from_dict({
            "schema_version": 1, "packages": [{
                "runtime_id": package.runtime_id, "version": "1.2.4",
                "os": package.os_name, "architecture": package.architecture,
                "backend": package.backend, "abi": package.abi, "url": package.url,
                "sha256": hashlib.sha256(payload).hexdigest(), "size_bytes": len(payload),
                "license_id": "Apache-2.0",
                "source_url": "https://github.com/example/llama.cpp",
                "provenance_url": "https://github.com/example/llama.cpp/releases/tag/v1.2.4",
                "source_revision": "fedcba9876543210",
            }]
        }, allowed_hosts={"downloads.example.test"})
        self.trusted_manifest = TrustedRuntimePackageManifest(
            verified=self.trusted_manifest.verified, packages=manifest
        )
        with self.assertRaises(RuntimeUpdateError):
            self._update(download=lambda _package, _limit: payload)


def os_access_executable(path):
    import os
    return os.access(path, os.X_OK)


if __name__ == "__main__":
    unittest.main()
