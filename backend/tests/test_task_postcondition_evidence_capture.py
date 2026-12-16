import os
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.session_domain import build_task_postcondition_manifest
from agent.computer_use.task_completion_evidence_store import (
    TaskCompletionEvidenceStore,
)
from agent.computer_use.task_postcondition_evidence_capture import (
    TaskPostconditionEvidenceCapture,
)
from agent.computer_use.task_postcondition_verifier import TaskPostconditionVerifier


class FakeTaskObservationAdapter:
    def __init__(self, *, missing_condition=None, observed=True):
        self.missing_condition = missing_condition
        self.observed = observed
        self.calls = []

    def capture_task_postcondition(self, *, request_id, application_id, condition):
        self.calls.append((request_id, application_id, condition))
        if condition == self.missing_condition:
            return None
        return {
            "schema_version": 1,
            "application_id": application_id,
            "condition": condition,
            "observed": self.observed,
            "pid": 321,
            "process_instance_id": "321:1793872800000",
            "observed_at": datetime.now(UTC).isoformat(),
            "source_adapter_id": "macos.accessibility",
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }


class FakeSessionStore:
    def __init__(self, events=None):
        self.events = events if events is not None else [
            {
                "event_type": "ToolCallCompleted",
                "payload": {
                    "tool_name": "observe_application",
                    "application_id": "com.example.editor",
                    "result_status": "succeeded",
                    "evidence_refs": ["accessibility:observation-1"],
                },
            },
        ]

    def list_events(self, session_id):
        return list(self.events)


class TaskPostconditionEvidenceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = TaskCompletionEvidenceStore(Path(self.temp.name))
        self.manifest = build_task_postcondition_manifest(
            "Open and focus the editor",
            [
                {"condition": "application_running", "application_id": "com.example.editor"},
                {
                    "condition": "application_focused",
                    "application_id": "com.example.editor",
                    "required_tool": "observe_application",
                },
            ],
        )
        self.session_store = FakeSessionStore()
        self.session = {
            "session_id": "a" * 32,
            "request_id": "request-capture-1",
            "conversation_id": "conversation-capture-1",
            "revision": 1,
            "task_postcondition_manifest": self.manifest,
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_focus_completion_requires_successful_observation_tool_event(self):
        adapter = FakeTaskObservationAdapter()
        capture = TaskPostconditionEvidenceCapture(
            adapter=adapter,
            evidence_store=self.store,
            session_store=FakeSessionStore(events=[]),
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_observation_tool_not_completed")
        self.assertEqual(adapter.calls, [])
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])

    def test_focus_only_task_does_not_require_reading_application_content(self):
        focus_manifest = build_task_postcondition_manifest(
            "Focus the editor",
            [{"condition": "application_focused", "application_id": "com.example.editor"}],
        )
        focus_session = {
            **self.session,
            "task_postcondition_manifest": focus_manifest,
        }
        capture = TaskPostconditionEvidenceCapture(
            adapter=FakeTaskObservationAdapter(),
            evidence_store=self.store,
            session_store=FakeSessionStore(events=[]),
        )
        result = capture.capture(
            session=focus_session,
            request_id=focus_session["request_id"],
        )
        self.assertEqual(result.status, "captured")

    def test_capture_persists_exact_manifest_coverage_and_verifier_accepts_it(self):
        adapter = FakeTaskObservationAdapter()
        capture = TaskPostconditionEvidenceCapture(
            adapter=adapter,
            evidence_store=self.store,
            session_store=self.session_store,
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "captured")
        self.assertEqual(
            set(result.evidence_ids),
            {
                "application_running:com.example.editor",
                "application_focused:com.example.editor",
            },
        )
        verification = TaskPostconditionVerifier(self.store).verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=result.evidence_ids,
        )
        self.assertEqual(verification.status, "verified")
        self.assertEqual(len(adapter.calls), 2)

    def test_capture_is_all_or_nothing_when_one_observation_is_unavailable(self):
        adapter = FakeTaskObservationAdapter(missing_condition="application_focused")
        capture = TaskPostconditionEvidenceCapture(
            adapter=adapter,
            evidence_store=self.store,
            session_store=self.session_store,
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_postcondition_capture_unavailable")
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])

    def test_capture_rolls_back_partial_evidence_batch_on_storage_failure(self):
        adapter = FakeTaskObservationAdapter()
        capture = TaskPostconditionEvidenceCapture(
            adapter=adapter,
            evidence_store=self.store,
            session_store=self.session_store,
        )
        real_replace = os.replace
        replace_count = 0

        def fail_second_publish(source, target):
            nonlocal replace_count
            replace_count += 1
            if replace_count == 2:
                raise OSError("simulated evidence storage failure")
            return real_replace(source, target)

        with patch(
            "agent.computer_use.task_completion_evidence_store.os.replace",
            side_effect=fail_second_publish,
        ):
            result = capture.capture(
                session=self.session,
                request_id=self.session["request_id"],
            )

        self.assertEqual(result.status, "unverified")
        self.assertEqual(
            result.reason,
            "task_postcondition_evidence_persistence_failed",
        )
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])
        self.assertEqual(
            list(self.store.records_path.glob(".task-evidence-*.tmp")),
            [],
        )

    def test_capture_fails_closed_on_unexpected_adapter_exception(self):
        class BrokenAdapter(FakeTaskObservationAdapter):
            def capture_task_postcondition(self, *, request_id, application_id, condition):
                raise LookupError("unexpected adapter failure")

        capture = TaskPostconditionEvidenceCapture(
            adapter=BrokenAdapter(),
            evidence_store=self.store,
            session_store=self.session_store,
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_postcondition_capture_unavailable")
        self.assertEqual(result.evidence_ids, {})
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])

    def test_capture_fails_closed_on_unexpected_persistence_exception(self):
        capture = TaskPostconditionEvidenceCapture(
            adapter=FakeTaskObservationAdapter(),
            evidence_store=self.store,
            session_store=self.session_store,
        )
        with patch.object(
            self.store,
            "store_observations",
            side_effect=LookupError("unexpected persistence failure"),
        ):
            result = capture.capture(
                session=self.session,
                request_id=self.session["request_id"],
            )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(
            result.reason,
            "task_postcondition_evidence_persistence_failed",
        )
        self.assertEqual(result.evidence_ids, {})

    def test_capture_rejects_malformed_pid_before_persisting_any_observation(self):
        class MalformedAdapter(FakeTaskObservationAdapter):
            def capture_task_postcondition(self, *, request_id, application_id, condition):
                value = super().capture_task_postcondition(
                    request_id=request_id,
                    application_id=application_id,
                    condition=condition,
                )
                value["pid"] = True
                return value

        capture = TaskPostconditionEvidenceCapture(
            adapter=MalformedAdapter(),
            evidence_store=self.store,
            session_store=self.session_store,
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])


    def test_capture_rejects_unknown_observation_schema_version(self):
        class MalformedAdapter(FakeTaskObservationAdapter):
            def capture_task_postcondition(self, *, request_id, application_id, condition):
                value = super().capture_task_postcondition(
                    request_id=request_id,
                    application_id=application_id,
                    condition=condition,
                )
                value["schema_version"] = 2
                return value

        capture = TaskPostconditionEvidenceCapture(
            adapter=MalformedAdapter(),
            evidence_store=self.store,
            session_store=self.session_store,
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])

    def test_capture_rejects_malformed_process_instance_before_persisting(self):
        class MalformedAdapter(FakeTaskObservationAdapter):
            def capture_task_postcondition(self, *, request_id, application_id, condition):
                value = super().capture_task_postcondition(
                    request_id=request_id,
                    application_id=application_id,
                    condition=condition,
                )
                value["process_instance_id"] = "999:invalid"
                return value

        capture = TaskPostconditionEvidenceCapture(
            adapter=MalformedAdapter(),
            evidence_store=self.store,
            session_store=self.session_store,
        )
        result = capture.capture(
            session=self.session,
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(list(self.store.records_path.glob("*.json")), [])


if __name__ == "__main__":
    unittest.main()
