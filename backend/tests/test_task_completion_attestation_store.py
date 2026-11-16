import hashlib
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.computer_use.task_completion_attestation_store import (
    TaskCompletionAttestationConflict,
    TaskCompletionAttestationStore,
)


def candidate():
    body = {
        "schema_version": 1,
        "request_id": "request-attestation-store",
        "session_id": "a" * 32,
        "session_revision": 2,
        "conversation_id": "conversation-attestation-store",
        "task_sha256": "b" * 64,
        "manifest_sha256": "c" * 64,
        "verifier_id": "macos.operation_state.v1",
        "evidence_source": "macos.accessibility",
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "postconditions": [
            {
                "condition": "application_running",
                "application_id": "com.example.editor",
                "evidence_id": "d" * 32,
                "content_sha256": "e" * 64,
                "observed_at": datetime.now(timezone.utc).isoformat(),
            }
        ],
    }
    body["attestation_sha256"] = hashlib.sha256(
        json.dumps(
            body,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    return body


class TaskCompletionAttestationStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = TaskCompletionAttestationStore(Path(self.temp.name))

    def tearDown(self):
        self.temp.cleanup()

    def read(self):
        return self.store.read_for_session(
            session_id="a" * 32,
            request_id="request-attestation-store",
            conversation_id="conversation-attestation-store",
            task_sha256="b" * 64,
            manifest_sha256="c" * 64,
        )

    def test_persist_is_immutable_and_read_is_identity_bound(self):
        value = candidate()
        record = self.store.persist(value)
        self.assertEqual(record["attestation_id"], value["attestation_sha256"])
        self.assertEqual(self.read(), record)
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.store.read_for_session(
                session_id="a" * 32,
                request_id="different-request",
                conversation_id="conversation-attestation-store",
                task_sha256="b" * 64,
                manifest_sha256="c" * 64,
            )

    def test_one_session_cannot_replace_its_attestation(self):
        first = candidate()
        self.store.persist(first)
        second = dict(first)
        second["verified_at"] = datetime.now(timezone.utc).isoformat()
        body = {key: value for key, value in second.items() if key != "attestation_sha256"}
        second["attestation_sha256"] = hashlib.sha256(
            json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        ).hexdigest()
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.store.persist(second)

    def test_attestation_record_count_is_bounded(self):
        self.store.MAX_RECORDS = 0
        with self.assertRaisesRegex(ValueError, "capacity"):
            self.store.persist(candidate())

    def test_corrupt_durable_attestation_fails_closed(self):
        record = self.store.persist(candidate())
        path = self.store.records_path / ("a" * 32 + ".json")
        value = json.loads(path.read_text(encoding="utf-8"))
        value["attestation"]["session_revision"] = 99
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()


    def test_boolean_record_schema_version_is_rejected(self):
        self.store.persist(candidate())
        path = self.store.records_path / ("a" * 32 + ".json")
        value = json.loads(path.read_text(encoding="utf-8"))
        value["schema_version"] = True
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()

    def test_duplicate_json_keys_in_durable_attestation_fail_closed(self):
        self.store.persist(candidate())
        path = self.store.records_path / ("a" * 32 + ".json")
        raw = path.read_text(encoding="utf-8")
        self.assertIn('"schema_version":1', raw)
        path.write_text(
            raw.replace('"schema_version":1', '"schema_version":1,"schema_version":1', 1),
            encoding="utf-8",
        )
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()

    def test_lock_fifo_is_rejected_without_blocking(self):
        os.mkfifo(self.store.lock_path)
        with self.assertRaisesRegex(ValueError, "not a regular file"):
            self.store.persist(candidate())

    def test_attestation_record_symlink_is_rejected_without_following_target(self):
        target = self.store.base_path / "outside.json"
        target.write_text("{}", encoding="utf-8")
        path = self.store.records_path / ("a" * 32 + ".json")
        path.symlink_to(target)
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()

    def test_attestation_record_fifo_is_rejected_without_blocking(self):
        path = self.store.records_path / ("a" * 32 + ".json")
        os.mkfifo(path)
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()

    def test_candidate_text_with_unpaired_surrogate_is_rejected(self):
        value = candidate()
        value["request_id"] = "request-" + chr(0xD800)
        with self.assertRaisesRegex(ValueError, "valid Unicode scalar values"):
            self.store.persist(value)

    def test_invalid_unicode_in_attestation_json_fails_closed(self):
        self.store.persist(candidate())
        path = self.store.records_path / ("a" * 32 + ".json")
        raw = path.read_text(encoding="utf-8")
        self.assertIn("request-attestation-store", raw)
        path.write_text(
            raw.replace("request-attestation-store", r"\ud800", 1),
            encoding="utf-8",
        )
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()

    def test_deeply_nested_attestation_json_fails_closed(self):
        path = self.store.records_path / ("a" * 32 + ".json")
        path.write_bytes(b"[" * 2000 + b"]" * 2000)
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()

    def test_oversized_attestation_record_is_rejected(self):
        path = self.store.records_path / ("a" * 32 + ".json")
        path.write_bytes(b"x" * (self.store.MAX_RECORD_BYTES + 1))
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.read()


if __name__ == "__main__":
    unittest.main()
