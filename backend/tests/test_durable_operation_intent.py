from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_precondition import DirectoryPrecondition, FilePrecondition, MovePrecondition
from agent.project.operation_intent_persistence import (
    OperationIntentPersistenceError,
    OperationIntentStore,
)


class TestDurableOperationIntent(unittest.TestCase):
    def _intent(self, *, operation_id: str = "op-1", content: str = "hello", task_id: str = "task-1"):
        return OperationIntent.from_request(
            project_id="project-1",
            workspace_id="workspace-1",
            task_id=task_id,
            plan_id="plan-1",
            plan_revision_id="revision-1",
            execution_lineage_id="lineage-1",
            operation_id=operation_id,
            request=ActionRequest("write_file", {"path": "a.txt", "content": content}),
            attempt=0,
        )

    def test_identity_and_immutable_payload_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = OperationIntentStore(Path(directory) / "operations.json")
            intent = self._intent()
            self.assertEqual(store.record_intent(intent), intent)
            self.assertEqual(store.load("op-1"), intent)
            self.assertEqual(store.assert_binding(intent), intent)
            self.assertEqual(intent.action_name, "write_file")
            self.assertNotEqual(intent.parameters_fingerprint, "")

    def test_filesystem_precondition_round_trips_durably(self):
        with tempfile.TemporaryDirectory() as directory:
            store = OperationIntentStore(Path(directory) / "operations.json")
            intent = replace(
                self._intent(),
                filesystem_precondition=FilePrecondition(
                    existed=True,
                    sha256="a" * 64,
                    size=5,
                ),
            )
            store.record_intent(intent)
            restored = OperationIntentStore(Path(directory) / "operations.json").load("op-1")
            self.assertEqual(restored, intent)
            self.assertEqual(restored.filesystem_precondition.size, 5)

    def test_directory_precondition_round_trips_durably(self):
        with tempfile.TemporaryDirectory() as directory:
            store = OperationIntentStore(Path(directory) / "operations.json")
            intent = replace(
                self._intent(),
                filesystem_precondition=DirectoryPrecondition(existed=False),
            )
            store.record_intent(intent)
            restored = OperationIntentStore(Path(directory) / "operations.json").load("op-1")
            self.assertEqual(restored, intent)
            self.assertFalse(restored.filesystem_precondition.existed)

    def test_move_precondition_round_trips_durably(self):
        with tempfile.TemporaryDirectory() as directory:
            store = OperationIntentStore(Path(directory) / "operations.json")
            intent = replace(
                self._intent(),
                filesystem_precondition=MovePrecondition(
                    source=FilePrecondition(existed=True, sha256="b" * 64, size=3),
                    destination=FilePrecondition(existed=False),
                ),
            )
            store.record_intent(intent)
            restored = OperationIntentStore(Path(directory) / "operations.json").load("op-1")
            self.assertEqual(restored, intent)

    def test_same_identity_is_idempotent_but_payload_conflict_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            store = OperationIntentStore(Path(directory) / "operations.json")
            intent = self._intent()
            self.assertEqual(store.record_intent(intent), intent)
            self.assertEqual(store.record_intent(intent), intent)
            with self.assertRaises(OperationIntentPersistenceError):
                store.record_intent(self._intent(content="changed"))

    def test_binding_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = OperationIntentStore(Path(directory) / "operations.json")
            intent = self._intent()
            store.record_intent(intent)
            mismatched = self._intent(task_id="task-2")
            with self.assertRaises(OperationIntentPersistenceError):
                store.assert_binding(mismatched)

    def test_restart_rehydrates_same_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "operations.json"
            OperationIntentStore(path).record_intent(self._intent())
            self.assertEqual(OperationIntentStore(path).load("op-1"), self._intent())

    def test_corrupt_record_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "operations.json"
            path.write_text(json.dumps({"schema_version": 1, "records": {"op-1": {"bad": True}}}), encoding="utf-8")
            with self.assertRaises(OperationIntentPersistenceError):
                OperationIntentStore(path).load("op-1")

    def test_invalid_identity_and_non_canonical_action_fail_closed(self):
        with self.assertRaises(ValueError):
            self._intent(operation_id=" ")
        with self.assertRaises(ValueError):
            OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id="lineage-1",
                operation_id="op-2",
                request=ActionRequest("write", {"path": "a.txt", "content": "hello"}),
                attempt=0,
            )


if __name__ == "__main__":
    unittest.main()
