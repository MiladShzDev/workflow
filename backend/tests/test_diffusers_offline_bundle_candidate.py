import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.diffusers_offline_bundle_candidate import (
    DiffusersOfflineRuntimeCandidate,
    DiffusersOfflineRuntimeCandidateError,
)
from agent.inference.diffusers_offline_bundle_contract import (
    DiffusersOfflineReleaseManifest,
    DiffusersOfflineWheel,
)
from agent.inference.diffusers_offline_bundle_verifier import (
    VerifiedDiffusersOfflineBundle,
)


class DiffusersOfflineRuntimeCandidateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.archive = Path(self.temporary.name) / "bundle.zip"
        self.archive.write_bytes(b"verified archive fixture")
        self.wheel = DiffusersOfflineWheel(
            project="torch",
            version="2.15.0",
            filename="torch-2.15.0-cp314-cp314-macosx_15_0_arm64.whl",
            size_bytes=10,
            sha256="a" * 64,
            tags=("cp314-cp314-macosx_15_0_arm64",),
            requires_python=">=3.14",
            requires_dist=(),
        )
        self.manifest = DiffusersOfflineReleaseManifest(
            wheels=(self.wheel,),
            lock_filename="requirements.lock.txt",
            lock_size_bytes=12,
            lock_sha256="b" * 64,
            bundle_fingerprint="c" * 64,
        )
        self.verified = VerifiedDiffusersOfflineBundle(
            archive_path=self.archive,
            archive_size_bytes=self.archive.stat().st_size,
            archive_sha256="d" * 64,
            manifest=self.manifest,
            verified_member_count=3,
        )

    def test_derives_offline_identity_and_never_marks_it_installable(self):
        with patch(
            "agent.inference.diffusers_offline_bundle_candidate.verify_diffusers_offline_bundle",
            return_value=self.verified,
        ) as verify:
            candidate = DiffusersOfflineRuntimeCandidate.from_verified_bundle(
                self.verified
            )
        verify.assert_called_once_with(
            self.archive, expected_archive_sha256="d" * 64
        )
        self.assertEqual(candidate.packages, (("torch", "2.15.0", 10, "a" * 64),))
        self.assertEqual(candidate.bundle_fingerprint, "c" * 64)
        self.assertEqual(candidate.archive_sha256, "d" * 64)
        self.assertFalse(candidate.installable)
        payload = candidate.to_dict()
        self.assertEqual(payload["source_kind"], "offline_bundle")
        self.assertEqual(payload["trust_status"], "bundle_integrity_verified_only")
        self.assertFalse(payload["publisher_identity_verified"])
        self.assertFalse(payload["signed_candidate_bound"])
        self.assertFalse(payload["installable"])
        self.assertEqual(payload["installation_status"], "not_installed")

    def test_rejects_non_verified_input(self):
        with self.assertRaisesRegex(
            DiffusersOfflineRuntimeCandidateError,
            "diffusers_offline_candidate_bundle_invalid",
        ):
            DiffusersOfflineRuntimeCandidate.from_verified_bundle(object())

    def test_rejects_archive_changed_after_initial_verification(self):
        changed = VerifiedDiffusersOfflineBundle(
            archive_path=self.archive,
            archive_size_bytes=self.verified.archive_size_bytes + 1,
            archive_sha256="d" * 64,
            manifest=self.manifest,
            verified_member_count=3,
        )
        with (
            patch(
                "agent.inference.diffusers_offline_bundle_candidate.verify_diffusers_offline_bundle",
                return_value=self.verified,
            ),
            self.assertRaisesRegex(
                DiffusersOfflineRuntimeCandidateError,
                "diffusers_offline_candidate_bundle_changed",
            ),
        ):
            DiffusersOfflineRuntimeCandidate.from_verified_bundle(changed)


if __name__ == "__main__":
    unittest.main()
