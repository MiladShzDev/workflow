import hashlib
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataEnvelope, ComputerUseDataSensitivity
from agent.computer_use.payload_store import ComputerUsePayloadStore, PayloadAccessDenied, PayloadNotFound


class ComputerUseDataEnvelopeTests(unittest.TestCase):
    def test_immutable_typed_envelope(self):
        envelope = ComputerUseDataEnvelope(ComputerUseDataDirection.AGENT_TO_COMPUTER, "opaque-ref",
            "text/plain", 2, hashlib.sha256(b"hi").hexdigest(), "provider:model", "TextEdit", "req-1",
            ComputerUseDataSensitivity.CONFIDENTIAL)
        with self.assertRaises(Exception):
            envelope.byte_length = 3

    def test_envelope_rejects_non_text_mime(self):
        base = dict(direction=ComputerUseDataDirection.COMPUTER_TO_AGENT, byte_length=0,
            sha256=hashlib.sha256(b"").hexdigest(), source="TextEdit", destination="provider:model",
            request_id="r1", sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL)
        with self.assertRaises(ValueError):
            ComputerUseDataEnvelope(payload_ref="opaque", media_type="image/png", **base)

    def test_rejects_path_like_reference_and_bad_digest(self):
        base = dict(direction=ComputerUseDataDirection.COMPUTER_TO_AGENT, media_type="text/plain", byte_length=0,
            sha256=hashlib.sha256(b"").hexdigest(), source="TextEdit", destination="provider:model", request_id="r1",
            sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL)
        with self.assertRaises(ValueError):
            ComputerUseDataEnvelope(payload_ref="../outside", **base)
        with self.assertRaises(ValueError):
            ComputerUseDataEnvelope(payload_ref="opaque", **{**base, "sha256": "not-a-digest"})


class ComputerUsePayloadStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUsePayloadStore(self.temp.name, max_payload_bytes=32, ttl_seconds=30)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def stage(self, data=b"hello", **kwargs):
        values = dict(data=data, direction=ComputerUseDataDirection.COMPUTER_TO_AGENT, media_type="text/plain",
            source="TextEdit", destination="provider:model", request_id="request-1",
            sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL)
        values.update(kwargs)
        return self.store.stage(**values)

    def test_round_trip_and_digest(self):
        envelope = self.stage()
        self.assertEqual(self.store.read(envelope.payload_ref, request_id="request-1"), b"hello")
        self.assertEqual(envelope.byte_length, 5)
        self.assertEqual(envelope.sha256, hashlib.sha256(b"hello").hexdigest())
        self.assertEqual(self.store.describe(envelope.payload_ref, request_id="request-1"), envelope)

    def test_provider_read_is_bound_to_exact_request_provider_and_model(self):
        envelope = self.stage(
            data=b"approved textual metadata",
            destination=ComputerUsePayloadStore.provider_destination("local-ollama", "llava:latest"),
        )
        self.assertEqual(
            self.store.read_for_provider(
                envelope.payload_ref,
                request_id="request-1",
                provider_id="local-ollama",
                model_id="llava:latest",
            ),
            b"approved textual metadata",
        )
        for identity in (
            {"request_id": "request-2", "provider_id": "local-ollama", "model_id": "llava:latest"},
            {"request_id": "request-1", "provider_id": "other-provider", "model_id": "llava:latest"},
            {"request_id": "request-1", "provider_id": "local-ollama", "model_id": "other-model"},
        ):
            with self.subTest(identity=identity):
                with self.assertRaises(PayloadAccessDenied):
                    self.store.read_for_provider(envelope.payload_ref, **identity)

    def test_provider_destination_encoding_is_unambiguous(self):
        envelope = self.stage(
            data=b"identity",
            destination=ComputerUsePayloadStore.provider_destination("a:b", "c"),
        )
        with self.assertRaises(PayloadAccessDenied):
            self.store.read_for_provider(
                envelope.payload_ref,
                request_id="request-1",
                provider_id="a",
                model_id="b:c",
            )

    def test_provider_read_rejects_egress_payload(self):
        envelope = self.stage(
            data=b"outbound",
            direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            destination="local-ollama:llava:latest",
        )
        with self.assertRaises(PayloadAccessDenied):
            self.store.read_for_provider(
                envelope.payload_ref,
                request_id="request-1",
                provider_id="local-ollama",
                model_id="llava:latest",
            )

    def test_cross_request_access_is_denied(self):
        envelope = self.stage()
        with self.assertRaises(PayloadAccessDenied):
            self.store.read(envelope.payload_ref, request_id="request-2")

    def test_unknown_or_expired_reference_fails_closed(self):
        with self.assertRaises(PayloadNotFound):
            self.store.read("not-a-real-ref", request_id="request-1")
        now = [100.0]
        store = ComputerUsePayloadStore(Path(self.temp.name) / "ttl", ttl_seconds=1, clock=lambda: now[0])
        self.addCleanup(store.close)
        envelope = store.stage(data=b"x", direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain", source="provider:model", destination="TextEdit", request_id="r1")
        payload_path = store._records[envelope.payload_ref].path
        now[0] += 2
        with self.assertRaises(PayloadNotFound):
            store.read(envelope.payload_ref, request_id="r1")
        self.assertFalse(payload_path.exists())

    def test_size_and_mime_limits(self):
        with self.assertRaises(ValueError):
            self.stage(data=b"x" * 33)
        with self.assertRaises(ValueError):
            self.stage(media_type="text/plain; arbitrary=parameter")

    def test_payload_bytes_are_not_in_metadata_and_storage_is_private(self):
        envelope = self.stage(data=b"secret-content")
        self.assertNotIn(b"secret-content", repr(envelope).encode())
        path = next(Path(self.temp.name).iterdir())
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertNotEqual(path.name, envelope.payload_ref)

    def test_accepts_only_supported_utf8_text_mime_types(self):
        samples = (
            ("text/plain", b"hello"),
            ("text/markdown", b"# title\n"),
            ("application/json", b'{"ok":true}'),
            ("text/csv", b"name,value\na,1\n"),
        )
        for media_type, data in samples:
            with self.subTest(media_type=media_type):
                envelope = self.stage(data=data, media_type=media_type)
                self.assertEqual(envelope.media_type, media_type)
                self.assertEqual(self.store.read(envelope.payload_ref, request_id="request-1"), data)

    def test_rejects_media_binary_and_unlisted_mime_types(self):
        for media_type in (
            "image/png", "image/jpeg", "audio/mpeg", "video/mp4",
            "application/pdf", "application/octet-stream", "text/html",
        ):
            with self.subTest(media_type=media_type), self.assertRaises(ValueError):
                self.stage(data=b"payload", media_type=media_type)

    def test_rejects_invalid_utf8_nul_and_invalid_json(self):
        with self.assertRaises(ValueError):
            self.stage(data=b"\xff\xfe")
        with self.assertRaises(ValueError):
            self.stage(data=b"hello\x00world")
        with self.assertRaises(ValueError):
            self.stage(data=b'{"broken":}', media_type="application/json")

    def test_aggregate_quota_is_enforced(self):
        store = ComputerUsePayloadStore(Path(self.temp.name) / "quota", max_payload_bytes=8,
            max_total_bytes=5, max_items=2)
        self.addCleanup(store.close)
        store.stage(data=b"1234", direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain", source="p:m", destination="TextEdit", request_id="r1")
        with self.assertRaises(ValueError):
            store.stage(data=b"12", direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                media_type="text/plain", source="p:m", destination="TextEdit", request_id="r1")

    def test_cleanup_request_removes_only_owned_payloads(self):
        first = self.stage(data=b"first", request_id="request-1")
        second = self.stage(data=b"second", request_id="request-2")
        first_path = self.store._records[first.payload_ref].path
        self.assertEqual(self.store.cleanup_request("request-1"), 1)
        self.assertFalse(first_path.exists())
        with self.assertRaises(PayloadNotFound):
            self.store.read(first.payload_ref, request_id="request-1")
        self.assertEqual(self.store.read(second.payload_ref, request_id="request-2"), b"second")
        self.assertEqual(self.store.cleanup_request("request-2"), 1)
        self.assertEqual(self.store.cleanup_request(""), 0)

    def test_expired_payload_stays_inaccessible_when_file_removal_fails(self):
        now = [100.0]
        store = ComputerUsePayloadStore(
            Path(self.temp.name) / "expiry-retry",
            ttl_seconds=1,
            clock=lambda: now[0],
        )
        self.addCleanup(store.close)
        envelope = store.stage(
            data=b"expired",
            direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain",
            source="provider:model",
            destination="Preview",
            request_id="expired-request",
        )
        payload_path = store._records[envelope.payload_ref].path
        now[0] += 2

        with patch.object(Path, "unlink", side_effect=PermissionError("temporarily locked")):
            with self.assertRaises(PayloadNotFound):
                store.read(envelope.payload_ref, request_id="expired-request")
        self.assertIn(envelope.payload_ref, store._records)
        self.assertTrue(payload_path.exists())

        self.assertEqual(store.cleanup(), 1)
        self.assertFalse(payload_path.exists())

    def test_cleanup_request_retains_record_when_file_removal_fails(self):
        envelope = self.stage(data=b"retry-cleanup")
        payload_path = self.store._records[envelope.payload_ref].path

        with patch.object(Path, "unlink", side_effect=PermissionError("temporarily locked")):
            with self.assertRaises(PermissionError):
                self.store.cleanup_request("request-1")

        self.assertIn(envelope.payload_ref, self.store._records)
        self.assertTrue(payload_path.exists())
        self.assertEqual(self.store.cleanup_request("request-1"), 1)
        self.assertFalse(payload_path.exists())

    def test_default_store_recovers_expired_orphan_run_directory(self):
        with patch("agent.computer_use.payload_store.tempfile.gettempdir", return_value=self.temp.name):
            base = Path(self.temp.name) / "myagent-cu-payloads-v1"
            orphan = base / "run-orphan"
            orphan.mkdir(parents=True, mode=0o700)
            lock_file = orphan / ".owner.lock"
            lock_file.touch(mode=0o600)
            artifact = orphan / ("c" * 64 + ".payload")
            artifact.write_bytes(b"orphan")
            artifact.chmod(0o600)
            old = time.time() - 1000
            os.utime(lock_file, (old, old))
            os.utime(artifact, (old, old))
            os.utime(orphan, (old, old))

            store = ComputerUsePayloadStore()
            try:
                self.assertEqual(store._managed_root.recovered_files, 1)
                self.assertFalse(orphan.exists())
            finally:
                store.close()

    def test_close_removes_payload_files_and_owned_directory(self):
        store = ComputerUsePayloadStore()
        envelope = store.stage(
            data=b"shutdown", direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain", source="provider:model",
            destination="Preview", request_id="shutdown-request",
        )
        payload_path = store._records[envelope.payload_ref].path
        storage_root = payload_path.parent

        store.close()

        self.assertFalse(payload_path.exists())
        self.assertFalse(storage_root.exists())

    def test_close_retains_payload_record_when_unlink_fails(self):
        envelope = self.stage(data=b"close-retry")
        payload_path = self.store._records[envelope.payload_ref].path

        with patch.object(Path, "unlink", side_effect=PermissionError("temporarily locked")):
            self.assertFalse(self.store.close())

        self.assertIn(envelope.payload_ref, self.store._records)
        self.assertTrue(payload_path.exists())
        self.assertTrue(self.store.close())
        self.assertNotIn(envelope.payload_ref, self.store._records)
        self.assertFalse(payload_path.exists())

    def test_explicit_delete_removes_payload(self):
        envelope = self.stage()
        self.assertTrue(self.store.delete(envelope.payload_ref, request_id="request-1"))
        with self.assertRaises(PayloadNotFound):
            self.store.read(envelope.payload_ref, request_id="request-1")


if __name__ == "__main__":
    unittest.main()
