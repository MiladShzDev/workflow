from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.operation_intent import OperationIntent
from agent.domain.side_effect_reconciliation import EffectClassification, OperationIdentity, ReconciliationResult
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


    def _reconciliation(self, intent: OperationIntent, effect: EffectClassification, reason: str = "evidence") -> ReconciliationResult:
        return ReconciliationResult(
            identity=OperationIdentity.from_intent(intent),
            effect=effect,
            reason=reason,
        )

    def test_reconciliation_present_resolves_unknown_to_succeeded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            store.mark_unknown(intent, reason="crash")
            resolved = store.resolve_reconciliation(
                intent=intent,
                reconciliation=self._reconciliation(intent, EffectClassification.EFFECT_PRESENT),
            )
            self.assertEqual(resolved.status, OperationOutcomeStatus.SUCCEEDED)
            self.assertEqual(store.load(intent.operation_id, intent.attempt).status, OperationOutcomeStatus.SUCCEEDED)

    def test_reconciliation_absent_resolves_unknown_to_failed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            store.mark_unknown(intent, reason="crash")
            resolved = store.resolve_reconciliation(
                intent=intent,
                reconciliation=self._reconciliation(intent, EffectClassification.EFFECT_ABSENT, "effect_not_observed"),
            )
            self.assertEqual(resolved.status, OperationOutcomeStatus.FAILED)
            self.assertEqual(resolved.reason, "effect_not_observed")

    def test_reconciliation_unknown_remains_unknown_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            unknown = store.mark_unknown(intent, reason="crash")
            resolved = store.resolve_reconciliation(
                intent=intent,
                reconciliation=self._reconciliation(intent, EffectClassification.EFFECT_UNKNOWN, "ambiguous"),
            )
            self.assertEqual(resolved, unknown)
            self.assertEqual(store.load_unresolved()[0].status, OperationOutcomeStatus.UNKNOWN)

    def test_reconciliation_identity_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            other = self._intent(attempt=2)
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            store.mark_unknown(intent, reason="crash")
            with self.assertRaises(ValueError):
                store.resolve_reconciliation(
                    intent=intent,
                    reconciliation=self._reconciliation(other, EffectClassification.EFFECT_PRESENT),
                )

    def test_reconciliation_resolution_is_idempotent_for_terminal_result(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            store.mark_unknown(intent, reason="crash")
            reconciliation = self._reconciliation(intent, EffectClassification.EFFECT_PRESENT)
            first = store.resolve_reconciliation(intent=intent, reconciliation=reconciliation)
            second = store.resolve_reconciliation(intent=intent, reconciliation=reconciliation)
            self.assertEqual(first, second)
            self.assertEqual(second.status, OperationOutcomeStatus.SUCCEEDED)

    def test_conflicting_reconciliation_after_resolution_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = OperationOutcomeStore(Path(directory) / "outcomes.json")
            intent = self._intent()
            store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            store.mark_in_progress(intent)
            store.mark_unknown(intent, reason="crash")
            store.resolve_reconciliation(
                intent=intent,
                reconciliation=self._reconciliation(intent, EffectClassification.EFFECT_PRESENT),
            )
            with self.assertRaises(ValueError):
                store.resolve_reconciliation(
                    intent=intent,
                    reconciliation=self._reconciliation(intent, EffectClassification.EFFECT_ABSENT, "conflict"),
                )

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
