import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.chat_asset_manager import ChatAssetError, ChatAssetManager

# A complete 1x1 PNG fixture for the bounded Pillow decoder.
_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/6XcAAAAASUVORK5CYII="
)


class ChatAssetManagerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "app-state"
        self.root.mkdir(mode=0o700)
        self.manager = ChatAssetManager(self.root)

    def tearDown(self):
        self.manager.close()
        self.temporary.cleanup()

    def _create(self, image=_PNG, media_type="image/png", **kwargs):
        return self.manager.create_transient(
            image,
            media_type,
            request_id="request-1",
            conversation_id="conversation-1",
            **kwargs,
        )

    def _get_bytes(self, asset_id):
        return self.manager.get_bytes(
            asset_id, request_id="request-1", conversation_id="conversation-1"
        )

    def _get_metadata(self, asset_id):
        return self.manager.get_metadata(
            asset_id, request_id="request-1", conversation_id="conversation-1"
        )

    def _save_generated(self, asset_id):
        return self.manager.save_generated(
            asset_id, request_id="request-1", conversation_id="conversation-1"
        )

    def _delete(self, asset_id):
        return self.manager.delete(
            asset_id, request_id="request-1", conversation_id="conversation-1"
        )

    def test_input_is_opaque_transient_and_not_written_to_disk(self):
        metadata = self._create(_PNG, "image/png")

        self.assertTrue(metadata["asset_id"].startswith("ast_"))
        self.assertEqual(metadata["purpose"], "input")
        self.assertFalse(metadata["saved"])
        self.assertTrue(metadata["expires_at"])
        self.assertNotIn("path", metadata)
        self.assertEqual(metadata["size_bytes"], len(_PNG))
        self.assertEqual(self._get_bytes(metadata["asset_id"]), (_PNG, "image/png"))
        self.assertFalse((self.root / "assets").exists())

    def test_generated_output_requires_explicit_save_and_survives_restart(self):
        source = self._create(_PNG, "image/png")
        output = self._create(
            _PNG, "image/png", purpose="generated", source_asset_id=source["asset_id"]
        )

        self.assertFalse(output["saved"])
        self.assertFalse((self.root / "assets").exists())
        saved = self._save_generated(output["asset_id"])

        self.assertTrue(saved["saved"])
        self.assertEqual(saved["source_asset_id"], source["asset_id"])
        self.assertEqual(self._get_bytes(output["asset_id"]), (_PNG, "image/png"))
        if os.name != "nt":
            image_path = self.root / "assets" / output["asset_id"] / "image.bin"
            self.assertEqual(image_path.stat().st_mode & 0o777, 0o600)

        restarted = ChatAssetManager(self.root)
        try:
            self.assertEqual(
                restarted.get_metadata(output["asset_id"])["sha256"], output["sha256"]
            )
            self.assertEqual(
                restarted.get_bytes(output["asset_id"]), (_PNG, "image/png")
            )
            self.assertEqual(len(restarted.list_saved()), 1)
        finally:
            restarted.close()

    def test_user_input_cannot_be_persisted_as_generated_output(self):
        source = self._create(_PNG, "image/png")
        with self.assertRaisesRegex(
            ChatAssetError, "only_generated_assets_can_be_saved"
        ):
            self._save_generated(source["asset_id"])
        self.assertFalse((self.root / "assets").exists())

    def test_clear_request_releases_only_owned_transient_assets(self):
        first = self._create(_PNG, "image/png")
        second = self._create(_PNG, "image/png", purpose="generated")
        other = self.manager.create_transient(
            _PNG,
            "image/png",
            request_id="other-request",
            conversation_id="conversation-1",
        )

        self.assertEqual(self.manager.clear_request("request-1", "conversation-1"), 2)
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self._get_metadata(first["asset_id"])
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self._get_metadata(second["asset_id"])
        self.assertEqual(
            self.manager.get_bytes(
                other["asset_id"],
                request_id="other-request",
                conversation_id="conversation-1",
            ),
            (_PNG, "image/png"),
        )

    def test_completed_request_can_clear_inputs_while_preserving_generated_output(self):
        source = self._create(_PNG, "image/png")
        generated = self._create(
            _PNG, "image/png", purpose="generated", source_asset_id=source["asset_id"]
        )
        self.assertEqual(
            self.manager.clear_request("request-1", purpose="input"),
            1,
        )
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self._get_metadata(source["asset_id"])
        self.assertEqual(self._get_bytes(generated["asset_id"]), (_PNG, "image/png"))

    def test_delete_transient_releases_only_one_exactly_owned_asset(self):
        first = self._create(_PNG, "image/png")
        second = self._create(_PNG, "image/png", purpose="generated")

        self.assertTrue(
            self.manager.delete_transient(
                first["asset_id"],
                request_id="request-1",
                conversation_id="conversation-1",
            )
        )
        self.assertEqual(self._get_bytes(second["asset_id"]), (_PNG, "image/png"))
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self.manager.delete_transient(
                second["asset_id"],
                request_id="request-1",
                conversation_id="other-conversation",
            )
        self.assertEqual(self._get_bytes(second["asset_id"]), (_PNG, "image/png"))
        self.assertTrue(
            self.manager.delete_transient(
                second["asset_id"],
                request_id="request-1",
                conversation_id="conversation-1",
            )
        )
        self.assertFalse(
            self.manager.delete_transient(
                second["asset_id"],
                request_id="request-1",
                conversation_id="conversation-1",
            )
        )

    def test_transient_assets_are_bound_to_exact_request_and_conversation(self):
        asset = self._create(_PNG, "image/png")
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self.manager.get_bytes(
                asset["asset_id"],
                request_id="other-request",
                conversation_id="conversation-1",
            )
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self.manager.delete(
                asset["asset_id"],
                request_id="request-1",
                conversation_id="other-conversation",
            )
        self.assertEqual(self._get_bytes(asset["asset_id"]), (_PNG, "image/png"))

    def test_raster_decode_rejects_truncated_or_corrupt_image_data(self):
        malformed = _PNG[:24] + b"\\x00" * 16
        with self.assertRaisesRegex(ChatAssetError, "invalid_image_data"):
            self._create(malformed, "image/png")

    def test_lineage_cannot_cross_transient_request_ownership(self):
        source = self.manager.create_transient(
            _PNG,
            "image/png",
            request_id="other-request",
            conversation_id="conversation-1",
        )
        with self.assertRaisesRegex(ChatAssetError, "source_asset_ownership_mismatch"):
            self._create(
                _PNG,
                "image/png",
                purpose="generated",
                source_asset_id=source["asset_id"],
            )

    def test_lineage_requires_existing_source_and_generated_purpose(self):
        with self.assertRaisesRegex(ChatAssetError, "source_asset_not_found"):
            self._create(
                _PNG,
                "image/png",
                purpose="generated",
                source_asset_id="ast_" + "a" * 32,
            )
        source = self._create(_PNG, "image/png")
        with self.assertRaisesRegex(
            ChatAssetError, "asset_lineage_requires_generated_output"
        ):
            self._create(
                _PNG, "image/png", purpose="input", source_asset_id=source["asset_id"]
            )

    def test_transient_entry_and_byte_quotas_are_enforced(self):
        with patch.object(ChatAssetManager, "MAX_TRANSIENT_ENTRIES", 1):
            self._create(_PNG, "image/png")
            with self.assertRaisesRegex(
                ChatAssetError, "transient_asset_entry_quota_exceeded"
            ):
                self._create(_PNG, "image/png")

        self.manager.close()
        with patch.object(ChatAssetManager, "MAX_TRANSIENT_BYTES", len(_PNG)):
            self._create(_PNG, "image/png")
            with self.assertRaisesRegex(
                ChatAssetError, "transient_asset_byte_quota_exceeded"
            ):
                self._create(_PNG, "image/png")

    def test_expired_transient_assets_are_purged(self):
        metadata = self._create(_PNG, "image/png")
        with patch(
            "agent.inference.chat_asset_manager.time.monotonic", return_value=10_000_000
        ):
            self.assertEqual(self.manager.cleanup_expired(), 1)
            with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
                self._get_metadata(metadata["asset_id"])

    def test_saved_asset_byte_quota_is_enforced_without_publication(self):
        output = self._create(_PNG, "image/png", purpose="generated")
        with (
            patch.object(ChatAssetManager, "MAX_SAVED_BYTES", len(_PNG) - 1),
            self.assertRaisesRegex(ChatAssetError, "saved_asset_byte_quota_exceeded"),
        ):
            self._save_generated(output["asset_id"])
        self.assertEqual(list((self.root / "assets").iterdir()), [])

    def test_saved_asset_quota_is_enforced_without_partial_directory(self):
        output = self._create(_PNG, "image/png", purpose="generated")
        with (
            patch.object(ChatAssetManager, "MAX_SAVED_ENTRIES", 0),
            self.assertRaisesRegex(ChatAssetError, "saved_asset_entry_quota_exceeded"),
        ):
            self._save_generated(output["asset_id"])
        self.assertEqual(list((self.root / "assets").iterdir()), [])

    def test_partial_write_failure_removes_staging_and_keeps_transient_asset(self):
        output = self._create(_PNG, "image/png", purpose="generated")
        original = self.manager._write_private_file
        calls = 0

        def fail_second_write(path, payload):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("simulated disk failure")
            original(path, payload)

        with (
            patch.object(
                self.manager, "_write_private_file", side_effect=fail_second_write
            ),
            self.assertRaisesRegex(ChatAssetError, "asset_persistence_failed"),
        ):
            self._save_generated(output["asset_id"])

        root = self.root / "assets"
        self.assertEqual(list(root.iterdir()), [])
        self.assertEqual(self._get_bytes(output["asset_id"]), (_PNG, "image/png"))

    def test_empty_saved_inventory_does_not_create_asset_directory(self):
        asset_root = self.root / "assets"
        self.assertFalse(asset_root.exists())

        self.assertEqual(self.manager.list_saved(), [])

        self.assertFalse(asset_root.exists())

    def test_abandoned_staging_directory_is_removed_during_inventory(self):
        root = self.root / "assets"
        root.mkdir(mode=0o700)
        abandoned = root / ".tmp-interrupted-save"
        abandoned.mkdir(mode=0o700)
        (abandoned / "partial.bin").write_bytes(b"partial")

        self.assertEqual(self.manager.list_saved(), [])
        self.assertFalse(abandoned.exists())

    def test_transient_asset_ownership_mismatch_does_not_delete_asset(self):
        asset = self._create(_PNG, "image/png")
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self.manager.delete(
                asset["asset_id"],
                request_id="another-request",
                conversation_id="conversation-1",
            )
        self.assertEqual(self._get_bytes(asset["asset_id"]), (_PNG, "image/png"))

    def test_app_state_root_accepts_symlinked_ancestor(self):
        actual_parent = Path(self.temporary.name) / "actual-parent"
        actual_parent.mkdir()
        alias_parent = Path(self.temporary.name) / "parent-alias"
        alias_parent.symlink_to(actual_parent, target_is_directory=True)
        aliased_root = alias_parent / "app-state"
        aliased_root.mkdir(mode=0o700)

        manager = ChatAssetManager(aliased_root)
        try:
            self.assertEqual(manager.list_saved(), [])
            generated = manager.create_transient(
                _PNG,
                "image/png",
                purpose="generated",
                request_id="request-1",
                conversation_id="conversation-1",
            )
            saved = manager.save_generated(
                generated["asset_id"],
                request_id="request-1",
                conversation_id="conversation-1",
            )
            self.assertTrue(saved["saved"])
        finally:
            manager.close()

    def test_symlink_asset_root_is_rejected(self):
        elsewhere = Path(self.temporary.name) / "outside"
        elsewhere.mkdir()
        (self.root / "assets").symlink_to(elsewhere, target_is_directory=True)
        output = self._create(_PNG, "image/png", purpose="generated")
        with self.assertRaisesRegex(ChatAssetError, "unsafe_asset_storage_directory"):
            self._save_generated(output["asset_id"])
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_symlink_asset_entry_is_rejected(self):
        root = self.root / "assets"
        root.mkdir(mode=0o700)
        elsewhere = Path(self.temporary.name) / "outside"
        elsewhere.mkdir()
        (root / ("ast_" + "a" * 32)).symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaisesRegex(ChatAssetError, "unsafe_asset_storage_entry"):
            self.manager.list_saved()

    def test_asset_identifier_traversal_is_rejected(self):
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self._get_metadata("../outside")
        with self.assertRaisesRegex(ChatAssetError, "invalid_asset_id"):
            self._delete("../outside")

    def test_saved_bytes_are_verified_against_manifest_digest(self):
        output = self._create(_PNG, "image/png", purpose="generated")
        self._save_generated(output["asset_id"])
        image_path = self.root / "assets" / output["asset_id"] / "image.bin"
        image_path.write_bytes(b"x" * len(_PNG))
        with self.assertRaisesRegex(ChatAssetError, "saved_asset_integrity_failed"):
            self._get_bytes(output["asset_id"])

    def test_delete_releases_transient_and_persistent_assets(self):
        transient = self._create(_PNG, "image/png")
        self._delete(transient["asset_id"])
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self._get_metadata(transient["asset_id"])

        generated = self._create(_PNG, "image/png", purpose="generated")
        self._save_generated(generated["asset_id"])
        self._delete(generated["asset_id"])
        with self.assertRaisesRegex(ChatAssetError, "asset_not_found"):
            self._get_metadata(generated["asset_id"])


if __name__ == "__main__":
    unittest.main()
