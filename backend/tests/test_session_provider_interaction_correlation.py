import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from agent.computer_use.session_domain import (
    SessionConflict,
    create_session_snapshot,
    new_session_id,
    utc_now,
)
from agent.computer_use.session_store import ComputerUseSessionStore


class ProviderInteractionCorrelationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = ComputerUseSessionStore(self.root)
        now = utc_now()
        snapshot = create_session_snapshot(
            session_id=new_session_id(),
            request_id="request-provider-interaction",
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="a" * 64,
            policy_fingerprint="b" * 64,
            created_at=now,
            deadline_at=now + timedelta(minutes=10),
        )
        self.session = self.store.create(
            snapshot, idempotency_key="create-provider-interaction-session",
        )
        self.session = self.store.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate-provider-interaction-session",
        )["session"]
        self.session = self.store.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type="IterationStarted",
            payload={"iteration_id": "1" * 32},
            idempotency_key="start-provider-interaction-iteration",
        )["session"]

    def tearDown(self):
        self.temp.cleanup()

    def record(self, event_type, payload, key):
        self.session = self.store.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type=event_type,
            payload=payload,
            idempotency_key=key,
        )["session"]
        return self.session

    def start_interaction(self, interaction_id="2" * 32):
        return self.record(
            "ProviderInteractionStarted",
            {
                "iteration_id": "1" * 32,
                "provider_interaction_id": interaction_id,
            },
            "provider-interaction-start-" + interaction_id,
        )

    def test_interaction_identity_is_persisted_and_cleared_on_completion(self):
        started = self.start_interaction()
        self.assertEqual(started["active_provider_interaction_id"], "2" * 32)

        completed = self.record(
            "ProviderInteractionCompleted",
            {
                "iteration_id": "1" * 32,
                "provider_interaction_id": "2" * 32,
            },
            "provider-interaction-completed",
        )
        self.assertIsNone(completed["active_provider_interaction_id"])

        iteration_completed = self.record(
            "IterationCompleted",
            {"iteration_id": "1" * 32},
            "provider-interaction-iteration-completed",
        )
        self.assertIsNone(iteration_completed["active_iteration_id"])

        reopened = ComputerUseSessionStore(self.root)
        self.assertEqual(reopened.get(iteration_completed["session_id"]), iteration_completed)

    def test_only_one_provider_interaction_can_be_active(self):
        self.start_interaction()
        with self.assertRaises(SessionConflict):
            self.record(
                "ProviderInteractionStarted",
                {
                    "iteration_id": "1" * 32,
                    "provider_interaction_id": "3" * 32,
                },
                "overlapping-provider-interaction",
            )

    def test_tool_call_must_correlate_to_active_interaction_and_iteration(self):
        self.start_interaction()
        with self.assertRaises(SessionConflict):
            self.record(
                "ToolCallAdmitted",
                {
                    "iteration_id": "1" * 32,
                    "provider_interaction_id": "3" * 32,
                    "tool_call_id": "4" * 32,
                },
                "tool-call-wrong-interaction",
            )
        with self.assertRaises(SessionConflict):
            self.record(
                "ToolCallAdmitted",
                {
                    "iteration_id": "5" * 32,
                    "provider_interaction_id": "2" * 32,
                    "tool_call_id": "4" * 32,
                },
                "tool-call-wrong-iteration",
            )
        self.assertIsNone(self.session["active_tool_call_id"])
        self.assertEqual(self.session["tool_calls_used"], 0)

    def test_tool_result_and_interaction_completion_require_exact_correlation(self):
        self.start_interaction()
        self.record(
            "ToolCallAdmitted",
            {
                "iteration_id": "1" * 32,
                "provider_interaction_id": "2" * 32,
                "tool_call_id": "4" * 32,
            },
            "tool-call-admitted",
        )
        with self.assertRaises(SessionConflict):
            self.record(
                "ToolCallCompleted",
                {
                    "iteration_id": "1" * 32,
                    "provider_interaction_id": "3" * 32,
                    "tool_call_id": "4" * 32,
                },
                "tool-call-result-wrong-interaction",
            )
        with self.assertRaises(SessionConflict):
            self.record(
                "ProviderInteractionCompleted",
                {
                    "iteration_id": "1" * 32,
                    "provider_interaction_id": "2" * 32,
                },
                "interaction-completed-with-active-tool",
            )
        self.assertEqual(self.session["active_tool_call_id"], "4" * 32)

    def test_iteration_cannot_complete_with_active_provider_interaction(self):
        self.start_interaction()
        with self.assertRaises(SessionConflict):
            self.record(
                "IterationCompleted",
                {"iteration_id": "1" * 32},
                "iteration-completed-too-early",
            )
        self.assertEqual(self.session["active_iteration_id"], "1" * 32)

    def test_terminal_session_clears_active_provider_interaction(self):
        self.start_interaction()
        terminal = self.record(
            "SessionFailed",
            {"reason": "request-terminal"},
            "terminal-with-active-provider-interaction",
        )
        self.assertEqual(terminal["status"], "failed")
        self.assertIsNone(terminal["active_iteration_id"])
        self.assertIsNone(terminal["active_provider_interaction_id"])

    def test_recovery_defers_operation_proposal_with_active_provider_interaction(self):
        self.start_interaction()
        proposed = self.record(
            "OperationProposed",
            {"operation_id": "8" * 32},
            "operation-proposed-during-provider-interaction",
        )
        self.assertEqual(proposed["status"], "waiting_approval")
        self.assertEqual(proposed["active_provider_interaction_id"], "2" * 32)

        recovered = ComputerUseSessionStore(self.root)
        result = recovered.recover_interrupted()
        restored = recovered.get(proposed["session_id"])

        self.assertEqual(result["deferred_provider_interactions"], 1)
        self.assertEqual(restored, proposed)
        self.assertEqual(
            [event["event_type"] for event in recovered.list_events(proposed["session_id"])],
            [
                "SessionCreated",
                "SessionActivated",
                "IterationStarted",
                "ProviderInteractionStarted",
                "OperationProposed",
            ],
        )

    def test_legacy_snapshot_and_tool_events_remain_recoverable(self):
        now = utc_now()
        legacy_snapshot = create_session_snapshot(
            session_id=new_session_id(),
            request_id="legacy-provider-interaction",
            conversation_id="d" * 32,
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="a" * 64,
            policy_fingerprint="b" * 64,
            created_at=now,
            deadline_at=now + timedelta(minutes=10),
        )
        legacy_snapshot.pop("active_provider_interaction_id")
        legacy_store = ComputerUseSessionStore(self.root / "legacy")
        legacy = legacy_store.create(
            legacy_snapshot, idempotency_key="legacy-create",
        )
        legacy = legacy_store.record_event(
            legacy["session_id"], expected_revision=legacy["revision"],
            event_type="SessionActivated", payload={}, idempotency_key="legacy-activate",
        )["session"]
        legacy = legacy_store.record_event(
            legacy["session_id"], expected_revision=legacy["revision"],
            event_type="IterationStarted", payload={"iteration_id": "6" * 32},
            idempotency_key="legacy-iteration",
        )["session"]
        legacy = legacy_store.record_event(
            legacy["session_id"], expected_revision=legacy["revision"],
            event_type="ToolCallAdmitted", payload={"tool_call_id": "7" * 32},
            idempotency_key="legacy-tool-admit",
        )["session"]
        legacy = legacy_store.record_event(
            legacy["session_id"], expected_revision=legacy["revision"],
            event_type="ToolCallCompleted", payload={"tool_call_id": "7" * 32},
            idempotency_key="legacy-tool-complete",
        )["session"]
        reopened = ComputerUseSessionStore(self.root / "legacy")
        self.assertEqual(reopened.get(legacy["session_id"]), legacy)
        self.assertNotIn("active_provider_interaction_id", legacy)


if __name__ == "__main__":
    unittest.main()
