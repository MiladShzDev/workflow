from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
from agent.inference.runtime_upstream_candidate import (
    UpstreamRuntimeProvenance,
    UpstreamRuntimeProvenanceError,
    OfficialRuntimeReleaseReview,
)


class UpstreamRuntimeProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.artifact_path = Path(self.temp_dir.name) / "runtime.zip"
        self.artifact_path.write_bytes(b"archive")
        self.digest = hashlib.sha256(b"archive").hexdigest()
        self.asset = OfficialReleaseAsset(
            repository="ollama/ollama",
            tag_name="v0.40.18",
            release_url="https://github.com/ollama/ollama/releases/tag/v0.40.18",
            name="ollama-windows-amd64.zip",
            download_url=(
                "https://github.com/ollama/ollama/releases/download/"
                "v0.40.18/ollama-windows-amd64.zip"
            ),
            size_bytes=7,
            publisher_sha256=self.digest,
            target_os="windows",
            target_architecture="x86_64",
        )
        self.result = {
            "repository": "ollama/ollama",
            "version": "v0.40.18",
            "asset_name": "ollama-windows-amd64.zip",
            "path": str(self.artifact_path),
            "size_bytes": 7,
            "sha256": self.digest,
            "publisher_digest_status": "verified",
            "source_url": self.asset.release_url,
            "download_url": self.asset.download_url,
            "target": {"os": "windows", "architecture": "x86_64"},
        }

    def test_binds_exact_download_and_marks_as_non_installable(self):
        provenance = UpstreamRuntimeProvenance.from_download(self.asset, self.result)
        self.assertEqual(provenance.artifact_sha256, self.digest)
        self.assertEqual(provenance.trust_status, "upstream_release_metadata_only")
        self.assertFalse(provenance.installable)
        self.assertEqual(provenance.to_dict()["source_kind"], "direct_upstream_release")
        self.assertRegex(provenance.provenance_fingerprint, r"^[0-9a-f]{64}$")

    def test_fingerprint_is_deterministic(self):
        first = UpstreamRuntimeProvenance.from_download(self.asset, self.result)
        second = UpstreamRuntimeProvenance.from_download(self.asset, dict(self.result))
        self.assertEqual(first.provenance_fingerprint, second.provenance_fingerprint)

    def test_rejects_download_identity_drift(self):
        forged = dict(self.result, asset_name="ollama-windows-amd64-rocm.zip")
        with self.assertRaisesRegex(
            UpstreamRuntimeProvenanceError, "download_identity_mismatch"
        ):
            UpstreamRuntimeProvenance.from_download(self.asset, forged)

    def test_rejects_publisher_digest_mismatch(self):
        forged_asset = OfficialReleaseAsset(
            repository=self.asset.repository,
            tag_name=self.asset.tag_name,
            release_url=self.asset.release_url,
            name=self.asset.name,
            download_url=self.asset.download_url,
            size_bytes=self.asset.size_bytes,
            publisher_sha256="0" * 64,
            target_os=self.asset.target_os,
            target_architecture=self.asset.target_architecture,
        )
        with self.assertRaisesRegex(
            UpstreamRuntimeProvenanceError, "publisher_digest_mismatch"
        ):
            UpstreamRuntimeProvenance.from_download(forged_asset, self.result)

    def test_rejects_changed_bytes_even_when_result_claims_original_digest(self):
        self.artifact_path.write_bytes(b"tamper!")
        with self.assertRaisesRegex(
            UpstreamRuntimeProvenanceError, "artifact_digest_mismatch"
        ):
            UpstreamRuntimeProvenance.from_download(self.asset, self.result)

    def test_rejects_unregistered_repository_and_target_asset_pair(self):
        with self.assertRaisesRegex(
            UpstreamRuntimeProvenanceError, "repository_not_allowlisted"
        ):
            UpstreamRuntimeProvenance(
                repository="openvinotoolkit/openvino",
                release_tag="2026.1",
                release_url=(
                    "https://github.com/openvinotoolkit/openvino/releases/tag/2026.1"
                ),
                asset_name="openvino-windows-x64.zip",
                asset_url=(
                    "https://github.com/openvinotoolkit/openvino/releases/download/"
                    "2026.1/openvino-windows-x64.zip"
                ),
                target_os="windows",
                target_architecture="x86_64",
                size_bytes=7,
                publisher_sha256=None,
                artifact_sha256=self.digest,
                publisher_digest_status="not_provided",
            )

    def test_rejects_ollama_asset_for_wrong_target(self):
        with self.assertRaisesRegex(
            UpstreamRuntimeProvenanceError, "target_asset_mismatch"
        ):
            UpstreamRuntimeProvenance(
                repository="ollama/ollama",
                release_tag="v0.40.18",
                release_url=self.asset.release_url,
                asset_name=self.asset.name,
                asset_url=self.asset.download_url,
                target_os="darwin",
                target_architecture="arm64",
                size_bytes=7,
                publisher_sha256=None,
                artifact_sha256=self.digest,
                publisher_digest_status="not_provided",
            )

    def test_records_local_digest_without_claiming_publisher_verification(self):
        asset = OfficialReleaseAsset(
            repository="ollama/ollama",
            tag_name="v0.40.18",
            release_url=self.asset.release_url,
            name=self.asset.name,
            download_url=self.asset.download_url,
            size_bytes=7,
            publisher_sha256=None,
            target_os="windows",
            target_architecture="x86_64",
        )
        result = dict(self.result, publisher_digest_status="not_provided")
        provenance = UpstreamRuntimeProvenance.from_download(asset, result)
        self.assertEqual(provenance.publisher_digest_status, "not_provided")
        self.assertEqual(provenance.artifact_sha256, self.digest)


    def test_release_review_binds_exact_asset_and_is_non_installable(self):
        first = OfficialRuntimeReleaseReview(self.asset)
        second = OfficialRuntimeReleaseReview(self.asset)
        self.assertEqual(first.review_fingerprint, second.review_fingerprint)
        document = first.to_dict()
        self.assertEqual(document["repository"], self.asset.repository)
        self.assertEqual(document["asset_name"], self.asset.name)
        self.assertEqual(document["publisher_digest_status"], "publisher_declared_unverified")
        self.assertEqual(document["trust_status"], "upstream_release_metadata_only")
        self.assertFalse(document["installable"])
        self.assertEqual(document["installation_status"], "not_installed")

    def test_release_review_fingerprint_changes_when_asset_identity_changes(self):
        first = OfficialRuntimeReleaseReview(self.asset)
        changed = OfficialReleaseAsset(
            repository=self.asset.repository, tag_name=self.asset.tag_name,
            release_url=self.asset.release_url, name=self.asset.name,
            download_url=self.asset.download_url, size_bytes=self.asset.size_bytes + 1,
            publisher_sha256=self.asset.publisher_sha256, target_os=self.asset.target_os,
            target_architecture=self.asset.target_architecture,
        )
        self.assertNotEqual(first.review_fingerprint, OfficialRuntimeReleaseReview(changed).review_fingerprint)


if __name__ == "__main__":
    unittest.main()
