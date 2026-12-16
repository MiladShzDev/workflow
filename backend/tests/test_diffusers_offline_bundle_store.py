import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.diffusers_offline_bundle_store import (
    DiffusersOfflineBundleStore,
    DiffusersOfflineBundleStoreError,
)
from agent.inference.diffusers_offline_bundle_verifier import (
    VerifiedDiffusersOfflineBundle,
)


class DiffusersOfflineBundleStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.app_state = self.root / "app-state"
        self.app_state.mkdir(mode=0o700)
        self.source = self.root / "bundle.zip"
        self.payload = b"offline-bundle-test-payload"
        self.source.write_bytes(self.payload)
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.store = DiffusersOfflineBundleStore(self.app_state)

    def test_import_copies_to_digest_addressed_private_storage(self):
        def verified(path, *, expected_archive_sha256):
            return VerifiedDiffusersOfflineBundle(
                archive_path=path,
                archive_size_bytes=len(self.payload),
                archive_sha256=expected_archive_sha256,
                manifest=object(),
                verified_member_count=3,
            )

        with patch(
            "agent.inference.diffusers_offline_bundle_store.verify_diffusers_offline_bundle",
            side_effect=verified,
        ):
            result = self.store.import_bundle(
                self.source,
                expected_archive_sha256=self.digest,
            )

        expected = self.app_state / "diffusers-offline-bundles" / f"{self.digest}.zip"
        self.assertEqual(result.archive_path, expected)
        self.assertEqual(expected.read_bytes(), self.payload)
        self.assertEqual(expected.stat().st_nlink, 1)
        self.assertEqual(expected.stat().st_mode & 0o777, 0o600)

    def test_import_enforces_private_store_bundle_count_limit(self):
        bundle_root = self.app_state / "diffusers-offline-bundles"
        bundle_root.mkdir(mode=0o700)
        for index in range(4):
            payload = f"existing-{index}".encode()
            digest = hashlib.sha256(payload).hexdigest()
            stored = bundle_root / f"{digest}.zip"
            stored.write_bytes(payload)
            stored.chmod(0o600)

        with self.assertRaisesRegex(
            DiffusersOfflineBundleStoreError,
            "diffusers_offline_bundle_store_capacity_exceeded",
        ):
            self.store.import_bundle(
                self.source,
                expected_archive_sha256=self.digest,
            )
        self.assertEqual(len(list(bundle_root.glob("*.zip"))), 4)

    def test_import_rejects_detached_digest_mismatch_without_persisting(self):
        with self.assertRaisesRegex(
            DiffusersOfflineBundleStoreError,
            "diffusers_offline_archive_digest_mismatch",
        ):
            self.store.import_bundle(
                self.source,
                expected_archive_sha256="a" * 64,
            )
        bundle_root = self.app_state / "diffusers-offline-bundles"
        self.assertTrue(bundle_root.is_dir())
        self.assertEqual(list(bundle_root.iterdir()), [])

    def test_existing_digest_entry_does_not_skip_selected_source_verification(self):
        def verified(path, *, expected_archive_sha256):
            return VerifiedDiffusersOfflineBundle(
                archive_path=path,
                archive_size_bytes=len(self.payload),
                archive_sha256=expected_archive_sha256,
                manifest=object(),
                verified_member_count=3,
            )

        with patch(
            "agent.inference.diffusers_offline_bundle_store.verify_diffusers_offline_bundle",
            side_effect=verified,
        ):
            self.store.import_bundle(
                self.source,
                expected_archive_sha256=self.digest,
            )
        self.source.write_bytes(b"replaced selected archive")
        with self.assertRaisesRegex(
            DiffusersOfflineBundleStoreError,
            "diffusers_offline_archive_digest_mismatch",
        ):
            self.store.import_bundle(
                self.source,
                expected_archive_sha256=self.digest,
            )

    def test_digest_lookup_rejects_symlinked_store_directory(self):
        target = self.root / "external"
        target.mkdir()
        (target / f"{self.digest}.zip").write_bytes(self.payload)
        store_root = self.app_state / "diffusers-offline-bundles"
        store_root.symlink_to(target, target_is_directory=True)
        with self.assertRaisesRegex(
            DiffusersOfflineBundleStoreError,
            "diffusers_offline_bundle_store_permissions_rejected",
        ):
            self.store.path_for_digest(self.digest)

    def test_import_rejects_symlink_source(self):
        link = self.root / "bundle-link.zip"
        link.symlink_to(self.source)
        with self.assertRaisesRegex(
            DiffusersOfflineBundleStoreError,
            "diffusers_offline_archive_path_unsafe",
        ):
            self.store.import_bundle(
                link,
                expected_archive_sha256=self.digest,
            )

    def test_digest_lookup_rejects_symlinked_stored_archive(self):
        bundle_root = self.app_state / "diffusers-offline-bundles"
        bundle_root.mkdir(mode=0o700)
        (bundle_root / f"{self.digest}.zip").symlink_to(self.source)
        with self.assertRaisesRegex(
            DiffusersOfflineBundleStoreError,
            "diffusers_offline_stored_bundle_invalid",
        ):
            self.store.path_for_digest(self.digest)


if __name__ == "__main__":
    unittest.main()
