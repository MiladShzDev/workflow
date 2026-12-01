import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from agent.inference.diffusers_offline_bundle_verifier import (
    DiffusersOfflineBundleVerificationError,
    verify_diffusers_offline_bundle,
)


class DiffusersOfflineBundleVerifierTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.lock = b"torch==2.15.0\n"
        self.wheel = b"not-executed-wheel-payload"
        self.manifest_bytes = b'{"schema":"fixture"}'
        self.manifest = SimpleNamespace(
            lock_filename="requirements.lock.txt",
            lock_size_bytes=len(self.lock),
            lock_sha256=hashlib.sha256(self.lock).hexdigest(),
            wheels=(
                SimpleNamespace(
                    filename="torch-2.15.0-cp314-cp314-macosx_15_0_arm64.whl",
                    size_bytes=len(self.wheel),
                    sha256=hashlib.sha256(self.wheel).hexdigest(),
                ),
            ),
            bundle_fingerprint="a" * 64,
        )
        self.archive_path = self.root / "bundle.zip"
        with ZipFile(self.archive_path, "w") as archive:
            archive.writestr("manifest.json", self.manifest_bytes)
            archive.writestr("requirements.lock.txt", self.lock)
            archive.writestr(
                "wheels/torch-2.15.0-cp314-cp314-macosx_15_0_arm64.whl",
                self.wheel,
            )
        self.archive_digest = hashlib.sha256(self.archive_path.read_bytes()).hexdigest()

    def verify(self, **kwargs):
        return verify_diffusers_offline_bundle(
            self.archive_path,
            expected_archive_sha256=self.archive_digest,
            **kwargs,
        )

    def test_verifies_archive_and_all_declared_bytes_without_extracting(self):
        with patch(
            "agent.inference.diffusers_offline_bundle_verifier.DiffusersOfflineReleaseManifest.from_json",
            return_value=self.manifest,
        ):
            result = self.verify()
        self.assertEqual(result.archive_sha256, self.archive_digest)
        self.assertEqual(result.bundle_fingerprint, "a" * 64)
        self.assertEqual(result.verified_member_count, 3)
        self.assertFalse(result.installable)
        self.assertEqual({item.name for item in self.root.iterdir()}, {"bundle.zip"})

    def test_rejects_archive_digest_mismatch_before_opening_zip(self):
        with self.assertRaisesRegex(
            DiffusersOfflineBundleVerificationError,
            "diffusers_offline_archive_digest_mismatch",
        ):
            verify_diffusers_offline_bundle(
                self.archive_path, expected_archive_sha256="0" * 64
            )

    def test_rejects_duplicate_zip_members(self):
        with ZipFile(self.archive_path, "a") as archive:
            archive.writestr("requirements.lock.txt", self.lock)
        self.archive_digest = hashlib.sha256(self.archive_path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleVerificationError,
            "diffusers_offline_archive_duplicate_member",
        ):
            self.verify()

    def test_rejects_unexpected_archive_member(self):
        with ZipFile(self.archive_path, "a") as archive:
            archive.writestr("unexpected.txt", b"extra")
        self.archive_digest = hashlib.sha256(self.archive_path.read_bytes()).hexdigest()
        with (
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.DiffusersOfflineReleaseManifest.from_json",
                return_value=self.manifest,
            ),
            self.assertRaisesRegex(
                DiffusersOfflineBundleVerificationError,
                "diffusers_offline_archive_member_unexpected",
            ),
        ):
            self.verify()

    def test_rejects_wheel_digest_mismatch(self):
        with ZipFile(self.archive_path, "w") as archive:
            archive.writestr("manifest.json", self.manifest_bytes)
            archive.writestr("requirements.lock.txt", self.lock)
            archive.writestr(
                "wheels/torch-2.15.0-cp314-cp314-macosx_15_0_arm64.whl",
                b"tampered",
            )
        self.archive_digest = hashlib.sha256(self.archive_path.read_bytes()).hexdigest()
        with (
            patch(
                "agent.inference.diffusers_offline_bundle_verifier.DiffusersOfflineReleaseManifest.from_json",
                return_value=self.manifest,
            ),
            self.assertRaises(DiffusersOfflineBundleVerificationError),
        ):
            self.verify()

    def test_rejects_invalid_expected_digest(self):
        with self.assertRaisesRegex(
            DiffusersOfflineBundleVerificationError,
            "diffusers_offline_archive_digest_invalid",
        ):
            verify_diffusers_offline_bundle(self.archive_path, expected_archive_sha256="bad")


if __name__ == "__main__":
    unittest.main()
