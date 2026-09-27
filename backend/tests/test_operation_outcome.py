from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_outcome import OperationOutcomeStatus
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.side_effect_classification import SideEffectClassification


class DurableOperationOutcomeTests(unittest.TestCase):
    def _intent(self, attempt: int = 1) -> OperationIntent:
        return OperationIntent.from_request(
            project_id="project-1",
            workspace_id="workspace-1",
            task_id="task-1",
            plan_id="plan-1",
            plan_revision_id="revision-1",
            execution_lineage_id="lineage-1",
            operation_id=f"operation-{attempt}",
            request=ActionRequest(name="write_file", parameters={"path": "a.txt", "content": "x"}),
            attempt=attempt,
        )

    def test_lifecycle_is_monotonic_and_durable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "outcomes.json"
            store = OperationOutcomeStore(path)
            intent = self._intent()
            self.assertEqual(
                store.ensure_not_started(
                    intent=intent,
                    classification=SideEffectClassification.RECONCILIATION_REQUIRED,
                ).status,
                OperationOutcomeStatus.NOT_STARTED,
            )
            self.assertEqual(store.mark_in_progress(intent).status, OperationOutcomeStatus.IN_PROGRESS)
            recreated = OperationOutcomeStore(path)
            self.assertEqual(recreated.load("operation-1", 1).status, OperationOutcomeStatus.IN_PROGRESS)
            self.assertEqual(recreated.mark_succeeded(intent).status, OperationOutcomeStatus.SUCCEEDED)
            self.assertEqual(recreated.load("operation-1", 1).status, OperationOutcomeStatus.SUCCEEDED)

    def test_restart_classifies_in_progress_as_ambiguous_without_retry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "outcomes.json"
            store = OperationOutcomeStore(path)
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            recreated = OperationOutcomeStore(path)
            unresolved = recreated.classify_unresolved()
            self.assertEqual(len(unresolved), 1)
            self.assertEqual(unresolved[0].status, OperationOutcomeStatus.IN_PROGRESS)
            unknown = recreated.mark_unknown(intent, reason="process_crash_after_side_effect")
            self.assertEqual(unknown.status, OperationOutcomeStatus.UNKNOWN)

    def test_terminal_outcome_cannot_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            store.mark_succeeded(intent)
            with self.assertRaises(ValueError):
                store.mark_failed(intent, reason="late failure")

    def test_intent_and_outcome_survive_independent_store_recreation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            intent_store = OperationIntentStore(Path(directory) / "intents.json")
            outcome_store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent(attempt=2)
            intent_store.record_intent(intent)
            outcome_store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            outcome_store.mark_in_progress(intent)
            recreated_intent = OperationIntentStore(Path(directory) / "intents.json")
            recreated_outcome = OperationOutcomeStore(Path(directory) / "outcomes.json")
            self.assertEqual(recreated_intent.assert_binding(intent), intent)
            self.assertEqual(
                recreated_outcome.load("operation-2", 2).status,
                OperationOutcomeStatus.IN_PROGRESS,
            )
