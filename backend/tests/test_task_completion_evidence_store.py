import hashlib
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.task_completion_evidence_store import (
    TaskCompletionEvidenceStore,
    TaskEvidenceConflict,
)


class TaskCompletionEvidenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = TaskCompletionEvidenceStore(self.root)
        self.binding = {
            "request_id": "request-task-1",
            "session_id": "a" * 32,
            "conversation_id": "conversation-task-1",
            "task_sha256": hashlib.sha256(b"open editor").hexdigest(),
            "manifest_sha256": hashlib.sha256(b"manifest").hexdigest(),
            "application_id": "com.example.editor",
            "condition": "application_running",
            "verifier_id": "macos.operation_state.v1",
            "evidence_source": "macos.accessibility",
            "source_evidence_ref": "local-observation-1",
            "observed_at": "2026-11-14T10:00:00+00:00",
            "content": json.dumps({
                "application_id": "com.example.editor",
                "running": True,
                "pid": 123,
            }).encode(),
            "idempotency_key": "task-observation-1",
        }

    def tearDown(self):
        self.temp.cleanup()

    def store_record(self, **overrides):
        values = dict(self.binding)
        values.update(overrides)
        return self.store.store_observation(**values)

    def read_record(self, evidence_id, **overrides):
        values = {
            key: self.binding[key]
            for key in (
                "request_id", "session_id", "conversation_id", "task_sha256",
                "manifest_sha256", "application_id", "condition",
            )
        }
        values.update(overrides)
        return self.store.read_observation(evidence_id=evidence_id, **values)

    def test_store_and_read_are_durable_across_store_recreation(self):
        record = self.store_record()
        reopened = TaskCompletionEvidenceStore(self.root)
        metadata, content = reopened.read_observation(
            evidence_id=record["evidence_id"],
            request_id=self.binding["request_id"],
            session_id=self.binding["session_id"],
            conversation_id=self.binding["conversation_id"],
            task_sha256=self.binding["task_sha256"],
            manifest_sha256=self.binding["manifest_sha256"],
            application_id=self.binding["application_id"],
            condition=self.binding["condition"],
        )
        self.assertEqual(metadata, record)
        self.assertEqual(content, self.binding["content"])
        self.assertEqual(metadata["content_sha256"], hashlib.sha256(content).hexdigest())

    def test_matching_idempotent_retry_returns_same_record(self):
        first = self.store_record()
        second = self.store_record()
        self.assertEqual(first, second)
        self.assertEqual(len(list((self.root / "records").glob("*.json"))), 1)

    def test_reusing_idempotency_key_with_changed_content_is_rejected(self):
        self.store_record()
        with self.assertRaises(TaskEvidenceConflict):
            self.store_record(content=b'{"running":false}')

    def test_reusing_idempotency_key_with_changed_manifest_is_rejected(self):
        self.store_record()
        with self.assertRaises(TaskEvidenceConflict):
            self.store_record(manifest_sha256=hashlib.sha256(b"other").hexdigest())

    def test_batch_persists_all_records_and_supports_idempotent_retry(self):
        first = dict(self.binding)
        second = dict(
            self.binding,
            condition="application_focused",
            source_evidence_ref="local-observation-2",
            idempotency_key="task-observation-2",
        )
        stored = self.store.store_observations([first, second])
        retried = self.store.store_observations([first, second])
        self.assertEqual(stored, retried)
        self.assertEqual(len(list((self.root / "records").glob("*.json"))), 2)

    def test_batch_rolls_back_new_records_when_a_publish_fails(self):
        first = dict(self.binding)
        second = dict(
            self.binding,
            condition="application_focused",
            source_evidence_ref="local-observation-2",
            idempotency_key="task-observation-2",
        )
        real_replace = os.replace
        replace_count = 0

        def fail_second_publish(source, target):
            nonlocal replace_count
            replace_count += 1
            if replace_count == 2:
                raise OSError("simulated second-record publish failure")
            return real_replace(source, target)

        with (
            patch(
                "agent.computer_use.task_completion_evidence_store.os.replace",
                side_effect=fail_second_publish,
            ),
            self.assertRaises(OSError),
        ):
            self.store.store_observations([first, second])

        self.assertEqual(
            list((self.root / "records").glob("*.json")),
            [],
        )
        self.assertEqual(
            list((self.root / "records").glob(".task-evidence-*.tmp")),
            [],
        )

    def test_reader_waits_until_batch_publication_finishes(self):
        first = dict(self.binding)
        second = dict(
            self.binding,
            condition="application_focused",
            source_evidence_ref="local-observation-2",
            idempotency_key="task-observation-2",
        )
        evidence_id = self.store._build_record(**first)["evidence_id"]
        publish_paused = threading.Event()
        allow_publish = threading.Event()
        read_started = threading.Event()
        read_finished = threading.Event()
        read_result = {}
        real_replace = os.replace
        replace_count = 0

        def pause_first_publish(source, target):
            nonlocal replace_count
            replace_count += 1
            if replace_count == 1:
                publish_paused.set()
                if not allow_publish.wait(timeout=2):
                    raise TimeoutError("test did not release paused publication")
            return real_replace(source, target)

        def write_batch():
            self.store.store_observations([first, second])

        def read_record():
            read_started.set()
            read_result["value"] = self.read_record(evidence_id)
            read_finished.set()

        with patch(
            "agent.computer_use.task_completion_evidence_store.os.replace",
            side_effect=pause_first_publish,
        ):
            writer = threading.Thread(target=write_batch)
            writer.start()
            self.assertTrue(publish_paused.wait(timeout=2))
            reader = threading.Thread(target=read_record)
            reader.start()
            self.assertTrue(read_started.wait(timeout=2))
            self.assertFalse(read_finished.wait(timeout=0.05))
            allow_publish.set()
            writer.join(timeout=2)
            reader.join(timeout=2)

        self.assertFalse(writer.is_alive())
        self.assertFalse(reader.is_alive())
        self.assertEqual(read_result["value"][0]["evidence_id"], evidence_id)

    def test_failed_rollback_preserves_journal_for_startup_recovery(self):
        first = dict(self.binding)
        second = dict(
            self.binding,
            condition="application_focused",
            source_evidence_ref="local-observation-2",
            idempotency_key="task-observation-2",
        )
        evidence_id = self.store._build_record(**first)["evidence_id"]
        real_replace = os.replace
        real_unlink = Path.unlink
        replace_count = 0

        def fail_second_publish(source, target):
            nonlocal replace_count
            replace_count += 1
            if replace_count == 2:
                raise OSError("simulated second-record publish failure")
            return real_replace(source, target)

        def fail_published_record_unlink(path, *args, **kwargs):
            if path.name == f"{evidence_id}.json":
                raise OSError("simulated rollback unlink failure")
            return real_unlink(path, *args, **kwargs)

        with (
            patch(
                "agent.computer_use.task_completion_evidence_store.os.replace",
                side_effect=fail_second_publish,
            ),
            patch.object(Path, "unlink", autospec=True, side_effect=fail_published_record_unlink),
            self.assertRaises(OSError),
        ):
            self.store.store_observations([first, second])

        self.assertTrue((self.root / "records" / f"{evidence_id}.json").exists())
        journals = list((self.root / "records").glob(".task-evidence-batch-*.txn"))
        self.assertEqual(len(journals), 1)

        reopened = TaskCompletionEvidenceStore(self.root)
        self.assertFalse((self.root / "records" / f"{evidence_id}.json").exists())
        self.assertEqual(list((self.root / "records").glob(".task-evidence-batch-*.txn")), [])

    def test_store_recovery_rolls_back_batch_left_by_process_crash(self):
        records = self.root / "records"
        evidence_id = "b" * 32
        (records / f"{evidence_id}.json").write_text('{"partial":true}')
        journal = records / ".task-evidence-batch-recovery.txn"
        journal.write_text(json.dumps({
            "schema_version": 1,
            "evidence_ids": [evidence_id],
        }))
        (records / ".task-evidence-stale.tmp").write_bytes(b"staged")

        reopened = TaskCompletionEvidenceStore(self.root)

        self.assertFalse((records / f"{evidence_id}.json").exists())
        self.assertFalse(journal.exists())
        self.assertEqual(list(records.glob(".task-evidence-*.tmp")), [])
        self.assertEqual(list(records.glob("*.json")), [])

    def test_store_recovery_fails_closed_on_corrupt_batch_journal(self):
        records = self.root / "records"
        journal = records / ".task-evidence-batch-corrupt.txn"
        journal.write_text('{"schema_version":1,"evidence_ids":["../escape"]}')

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.exists())

    def test_store_recovery_rejects_fifo_journal_without_blocking(self):
        records = self.root / "records"
        journal = records / ".task-evidence-batch-fifo.txn"
        os.mkfifo(journal)

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.exists())

    def test_store_recovery_rejects_symlink_journal_without_following_target(self):
        records = self.root / "records"
        target = self.root / "outside.txn"
        target.write_text(json.dumps({
            "schema_version": 1,
            "evidence_ids": ["c" * 32],
        }))
        journal = records / ".task-evidence-batch-symlink.txn"
        journal.symlink_to(target)

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.is_symlink())
        self.assertTrue(target.exists())
        self.assertFalse((records / f"{'c' * 32}.json").exists())

    def test_store_recovery_rejects_oversized_journal_before_read(self):
        records = self.root / "records"
        journal = records / ".task-evidence-batch-oversized.txn"
        journal.write_bytes(b"x" * 8193)

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.exists())

    def test_store_recovery_rejects_boolean_journal_schema_version(self):
        records = self.root / "records"
        journal = records / ".task-evidence-batch-boolean-version.txn"
        journal.write_text(json.dumps({
            "schema_version": True,
            "evidence_ids": ["e" * 32],
        }))

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.exists())

    def test_store_recovery_rejects_deeply_nested_journal(self):
        records = self.root / "records"
        journal = records / ".task-evidence-batch-nested.txn"
        journal.write_bytes(b"[" * 2000 + b"]" * 2000)

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.exists())

    def test_store_recovery_rejects_duplicate_journal_keys(self):
        records = self.root / "records"
        journal = records / ".task-evidence-batch-duplicate.txn"
        journal.write_text(
            '{"schema_version":1,"schema_version":1,"evidence_ids":["'
            + "d" * 32
            + '"]}'
        )

        with self.assertRaises(TaskEvidenceConflict):
            TaskCompletionEvidenceStore(self.root)

        self.assertTrue(journal.exists())

    def test_read_rejects_cross_request_session_or_manifest_binding(self):
        record = self.store_record()
        for override in (
            {"request_id": "other-request"},
            {"session_id": "b" * 32},
            {"manifest_sha256": hashlib.sha256(b"other").hexdigest()},
            {"application_id": "com.example.other"},
            {"condition": "application_focused"},
        ):
            with (
                self.subTest(override=override),
                self.assertRaises(TaskEvidenceConflict),
            ):
                self.read_record(record["evidence_id"], **override)

    def test_candidate_text_with_unpaired_surrogate_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid Unicode scalar values"):
            self.store_record(request_id="request-" + chr(0xD800))
        self.assertEqual(list((self.root / "records").glob("*.json")), [])

    def test_persisted_unpaired_surrogate_fails_closed_without_encoding_error(self):
        record = self.store_record()
        path = self.root / "records" / f"{record['evidence_id']}.json"
        raw = path.read_text(encoding="utf-8")
        raw = raw.replace(
            self.binding["request_id"],
            r"request-\ud800",
            1,
        )
        path.write_text(raw, encoding="utf-8")
        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(record["evidence_id"])

    def test_invalid_verifier_source_condition_and_timestamp_fail_closed(self):
        invalid = (
            {"verifier_id": "provider.claim"},
            {"evidence_source": "provider.output"},
            {"condition": "provider_says_done"},
            {"observed_at": "2026-11-14T10:00:00"},
        )
        for override in invalid:
            with (
                self.subTest(override=override),
                self.assertRaises(ValueError),
            ):
                self.store_record(**override)

    def test_batch_rejects_unknown_record_fields_before_writing(self):
        values = dict(self.binding)
        values["provider_claim"] = True
        with self.assertRaises(ValueError):
            self.store.store_observations([values])
        self.assertEqual(list((self.root / "records").glob("*.json")), [])

    def test_empty_and_oversized_evidence_are_rejected(self):
        with self.assertRaises(ValueError):
            self.store_record(content=b"")
        with self.assertRaises(ValueError):
            self.store_record(content=b"x" * (self.store.MAX_CONTENT_BYTES + 1))

    def test_record_with_boolean_schema_version_is_rejected(self):
        record = self.store_record()
        path = self.root / "records" / f"{record['evidence_id']}.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["schema_version"] = True
        path.write_text(json.dumps(payload), encoding="utf-8")

        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(record["evidence_id"])

    def test_record_with_duplicate_json_keys_is_rejected(self):
        record = self.store_record()
        path = self.root / "records" / f"{record['evidence_id']}.json"
        raw = path.read_text(encoding="utf-8")
        raw = raw.replace(
            '{"application_id":',
            '{"schema_version":1,"application_id":',
            1,
        )
        path.write_text(raw, encoding="utf-8")

        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(record["evidence_id"])

    def test_deeply_nested_record_is_rejected_on_read(self):
        evidence_id = "a" * 32
        path = self.root / "records" / f"{evidence_id}.json"
        path.write_bytes(b"[" * 2000 + b"]" * 2000)

        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(evidence_id)

    def test_corrupted_record_is_rejected_on_read(self):
        record = self.store_record()
        path = self.root / "records" / f"{record['evidence_id']}.json"
        data = json.loads(path.read_text())
        data["content_sha256"] = "0" * 64
        path.write_text(json.dumps(data))
        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(record["evidence_id"])

    def test_symlinked_record_is_rejected(self):
        record = self.store_record()
        path = self.root / "records" / f"{record['evidence_id']}.json"
        target = self.root / "outside.json"
        target.write_text(path.read_text())
        path.unlink()
        path.symlink_to(target)
        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(record["evidence_id"])

    def test_lock_fifo_is_rejected_without_blocking(self):
        self.store.lock_path.unlink(missing_ok=True)
        os.mkfifo(self.store.lock_path)
        with self.assertRaisesRegex(ValueError, "not a regular file"):
            self.store_record()

    def test_record_fifo_is_rejected_without_blocking(self):
        evidence_id = hashlib.sha256(
            json.dumps({
                "request_id": self.binding["request_id"],
                "session_id": self.binding["session_id"],
                "idempotency_key": self.binding["idempotency_key"],
            }, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:32]
        os.mkfifo(self.root / "records" / f"{evidence_id}.json")
        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(evidence_id)

    def test_oversized_record_is_rejected_before_read(self):
        evidence_id = hashlib.sha256(
            json.dumps({
                "request_id": self.binding["request_id"],
                "session_id": self.binding["session_id"],
                "idempotency_key": self.binding["idempotency_key"],
            }, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:32]
        path = self.root / "records" / f"{evidence_id}.json"
        path.write_bytes(b"x" * (self.store.MAX_RECORD_BYTES + 1))
        with self.assertRaises(TaskEvidenceConflict):
            self.read_record(evidence_id)


if __name__ == "__main__":
    unittest.main()
