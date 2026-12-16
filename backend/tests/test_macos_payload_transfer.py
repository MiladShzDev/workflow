import hashlib
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataSensitivity,
)
from agent.computer_use.macos_payload_transfer import MacOSPayloadTransfer
from agent.computer_use.payload_store import ComputerUsePayloadStore, PayloadAccessDenied


class MacOSPayloadTransferTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUsePayloadStore(Path(self.temp.name) / "store")
        self.process_manager = Mock()
        self.process_manager.run.return_value = Mock(
            success=True, cancelled=False, timed_out=False, message="ok"
        )
        self.transfer = MacOSPayloadTransfer(
            self.store, self.process_manager,
            staging_dir=Path(self.temp.name) / "staging",
        )
        self.data = b"plain text fixture\n"
        self.digest = hashlib.sha256(self.data).hexdigest()
        self.envelope = self.store.stage(
            data=self.data,
            direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain",
            source="selected-provider:model",
            destination="TextEdit",
            request_id="request-1",
            sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
        )

    def tearDown(self):
        self.transfer.close()
        self.store.close()
        self.temp.cleanup()

    def call_transfer(self, **overrides):
        args = dict(
            payload_ref=self.envelope.payload_ref,
            request_id="request-1",
            expected_sha256=self.digest,
            expected_media_type="text/plain",
            target_application="TextEdit",
            timeout_seconds=10,
        )
        args.update(overrides)
        with patch("agent.computer_use.macos_payload_transfer.platform.system", return_value="Darwin"):
            return self.transfer.open_approved_payload(**args)

    def test_dispatches_exact_staged_payload_without_shell(self):
        result = self.call_transfer()
        self.assertTrue(result.success)
        self.assertEqual(result.status, "dispatched_unverified")
        self.assertIsNotNone(result.transfer_ref)
        call = self.process_manager.run.call_args.args
        self.assertEqual(call[0], "open")
        self.assertEqual(call[1][:2], ["-a", "TextEdit"])
        staged_path = Path(call[1][2])
        self.assertEqual(staged_path.read_bytes(), self.data)
        self.assertEqual(staged_path.stat().st_mode & 0o777, 0o600)

    def test_rejects_wrong_destination_before_dispatch(self):
        result = self.call_transfer(target_application="OtherApp")
        self.assertFalse(result.success)
        self.assertEqual(self.process_manager.run.call_count, 0)

    def test_rejects_wrong_digest_before_dispatch(self):
        result = self.call_transfer(expected_sha256="0" * 64)
        self.assertFalse(result.success)
        self.assertEqual(self.process_manager.run.call_count, 0)

    def test_rejects_wrong_direction_before_dispatch(self):
        self.store.delete(self.envelope.payload_ref, request_id="request-1")
        self.envelope = self.store.stage(
            data=self.data, direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type="text/plain", source="TextEdit", destination="TextEdit",
            request_id="request-1",
        )
        result = self.call_transfer()
        self.assertFalse(result.success)
        self.assertEqual(self.process_manager.run.call_count, 0)

    def test_unknown_dispatch_outcome_retains_staged_file(self):
        self.process_manager.run.return_value = Mock(
            success=False, cancelled=False, timed_out=True, message="timeout"
        )
        result = self.call_transfer()
        self.assertFalse(result.success)
        self.assertEqual(result.status, "unknown")
        self.assertTrue(Path(self.process_manager.run.call_args.args[1][2]).exists())

    def test_cleanup_is_request_scoped(self):
        result = self.call_transfer()
        path = Path(self.process_manager.run.call_args.args[1][2])
        with self.assertRaises(PayloadAccessDenied):
            self.transfer.cleanup(result.transfer_ref, request_id="other-request")
        self.assertTrue(path.exists())
        self.assertTrue(self.transfer.cleanup(result.transfer_ref, request_id="request-1"))
        self.assertFalse(path.exists())

    def test_cleanup_request_removes_only_owned_staged_files(self):
        self.call_transfer()
        first_path = Path(self.process_manager.run.call_args.args[1][2])

        other = self.store.stage(
            data=self.data, direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain", source="provider:model",
            destination="TextEdit", request_id="request-2",
        )
        self.call_transfer(
            payload_ref=other.payload_ref, request_id="request-2",
        )
        other_path = Path(self.process_manager.run.call_args.args[1][2])

        self.assertEqual(self.transfer.cleanup_request("request-1"), 1)
        self.assertFalse(first_path.exists())
        self.assertTrue(other_path.exists())
        self.assertEqual(self.transfer.cleanup_request("request-2"), 1)
        self.assertFalse(other_path.exists())

    def test_expired_transfer_is_retained_for_cleanup_retry(self):
        now = [100.0]
        transfer = MacOSPayloadTransfer(
            self.store,
            self.process_manager,
            staging_dir=Path(self.temp.name) / "expiry-retry",
            ttl_seconds=1,
            clock=lambda: now[0],
        )
        result = self.call_transfer_with(transfer)
        record = transfer._records[result.transfer_ref]
        now[0] += 2

        with patch.object(Path, "unlink", side_effect=PermissionError("temporarily locked")):
            self.assertEqual(transfer.cleanup_expired(), 0)
        self.assertIn(result.transfer_ref, transfer._records)
        self.assertTrue(record.path.exists())

        self.assertEqual(transfer.cleanup_expired(), 1)
        self.assertFalse(record.path.exists())
        transfer.close()

    def test_cleanup_request_retains_record_when_file_removal_fails(self):
        result = self.call_transfer()
        record = self.transfer._records[result.transfer_ref]

        with patch.object(Path, "unlink", side_effect=PermissionError("temporarily locked")):
            with self.assertRaises(PermissionError):
                self.transfer.cleanup_request("request-1")

        self.assertIn(result.transfer_ref, self.transfer._records)
        self.assertTrue(record.path.exists())
        self.assertEqual(self.transfer.cleanup_request("request-1"), 1)
        self.assertFalse(record.path.exists())

    def test_default_transfer_recovers_expired_orphan_run_directory(self):
        with patch("agent.computer_use.macos_payload_transfer.tempfile.gettempdir", return_value=self.temp.name):
            base = Path(self.temp.name) / "myagent-cu-transfers-v1"
            orphan = base / "run-orphan"
            orphan.mkdir(parents=True, mode=0o700)
            lock_file = orphan / ".owner.lock"
            lock_file.touch(mode=0o600)
            artifact = orphan / ("d" * 64 + ".txt")
            artifact.write_bytes(b"plain orphan text")
            artifact.chmod(0o600)
            old = time.time() - 1000
            os.utime(lock_file, (old, old))
            os.utime(artifact, (old, old))
            os.utime(orphan, (old, old))

            transfer = MacOSPayloadTransfer(self.store, self.process_manager)
            try:
                self.assertEqual(transfer._managed_root.recovered_files, 1)
                self.assertFalse(orphan.exists())
            finally:
                transfer.close()

    def test_close_removes_all_staged_files(self):
        self.call_transfer()
        path = Path(self.process_manager.run.call_args.args[1][2])
        staging_root = path.parent
        self.transfer.close()
        self.assertFalse(path.exists())
        # This test uses an injected staging directory, so ownership stays with
        # the fixture; the transfer itself must still remove all staged files.
        self.assertTrue(staging_root.exists())
        self.assertEqual(list(staging_root.iterdir()), [])

    def test_close_removes_owned_staging_directory(self):
        transfer = MacOSPayloadTransfer(self.store, self.process_manager)
        result = self.call_transfer_with(transfer)
        staged_path = transfer._records[result.transfer_ref].path
        staging_root = staged_path.parent
        self.assertTrue(staged_path.exists())

        transfer.close()

        self.assertFalse(staged_path.exists())
        self.assertFalse(staging_root.exists())

    def test_close_retains_staged_record_when_unlink_fails(self):
        result = self.call_transfer()
        record = self.transfer._records[result.transfer_ref]

        with patch.object(Path, "unlink", side_effect=PermissionError("temporarily locked")):
            self.assertFalse(self.transfer.close())

        self.assertIn(result.transfer_ref, self.transfer._records)
        self.assertTrue(record.path.exists())
        self.assertTrue(self.transfer.close())
        self.assertNotIn(result.transfer_ref, self.transfer._records)
        self.assertFalse(record.path.exists())

    def test_ttl_expiry_removes_staged_file(self):
        now = [100.0]
        transfer = MacOSPayloadTransfer(
            self.store, self.process_manager,
            staging_dir=Path(self.temp.name) / "ttl-staging",
            ttl_seconds=1, clock=lambda: now[0],
        )
        result = self.call_transfer_with(transfer)
        staged_path = transfer._records[result.transfer_ref].path
        self.assertTrue(staged_path.exists())
        now[0] += 2
        self.assertEqual(transfer.cleanup_expired(), 1)
        self.assertFalse(staged_path.exists())
        transfer.close()

    def call_transfer_with(self, transfer):
        with patch("agent.computer_use.macos_payload_transfer.platform.system", return_value="Darwin"):
            return transfer.open_approved_payload(
                payload_ref=self.envelope.payload_ref,
                request_id="request-1",
                expected_sha256=self.digest,
                expected_media_type="text/plain",
                target_application="TextEdit",
                timeout_seconds=10,
            )

    def test_rejects_unsupported_mime_before_staging_or_dispatch(self):
        for media_type in ("application/octet-stream", "application/pdf", "image/png"):
            with self.subTest(media_type=media_type), self.assertRaises(ValueError):
                self.store.stage(
                    data=b"plain bytes", direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                    media_type=media_type, source="selected-provider:model",
                    destination="TextEdit", request_id="request-1",
                )
        self.assertEqual(self.process_manager.run.call_count, 0)

    def test_rejects_non_macos_host(self):
        with patch("agent.computer_use.macos_payload_transfer.platform.system", return_value="Linux"):
            result = self.transfer.open_approved_payload(
                payload_ref=self.envelope.payload_ref, request_id="request-1",
                expected_sha256=self.digest, expected_media_type="text/plain",
                target_application="TextEdit", timeout_seconds=10,
            )
        self.assertFalse(result.success)
        self.assertEqual(self.process_manager.run.call_count, 0)


    def test_rejects_wrong_approved_source_before_dispatch(self):
        result = self.call_transfer(expected_source="other-provider:other-model")
        self.assertFalse(result.success)
        self.assertEqual(self.process_manager.run.call_count, 0)


if __name__ == "__main__":
    unittest.main()
