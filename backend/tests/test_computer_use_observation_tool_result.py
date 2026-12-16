from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest

from agent.computer_use.observation_tool_result import (
    ObservationToolResultAssembler,
    ObservationToolResultError,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall


def _stamp(delta_seconds=120):
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_seconds)).isoformat()


class _RequestFence:
    def __init__(self, state):
        self.state = deepcopy(state)

    def run_computer_use_session_transition(self, request_id, *, session_binding, transition):
        self.assert_binding = session_binding
        if self.state["request_id"] != request_id:
            raise RuntimeError("request mismatch")
        return transition(deepcopy(self.state))


class _SessionStore:
    def __init__(self, snapshot):
        self.snapshot = deepcopy(snapshot)
        self.reads = 0

    def get(self, session_id):
        self.reads += 1
        if self.snapshot["session_id"] != session_id:
            return None
        return deepcopy(self.snapshot)


class _ObservationRegistry:
    def __init__(self, snapshot):
        self.snapshot = snapshot

    def get(self, reference, *, request_id, application_id):
        if (
            self.snapshot is None
            or reference != self.snapshot.observation_ref
            or request_id != self.snapshot.request_id
            or application_id != self.snapshot.application_id
        ):
            return None
        return self.snapshot


class _VisualEvidenceStore:
    def __init__(self, metadata):
        self.metadata = metadata
        self.last_identity = None

    def get_metadata(self, reference, **identity):
        self.last_identity = (reference, identity)
        if reference != "visual-ref":
            return None
        if identity != {
            "operation_id": "1" * 32,
            "approval_id": "2" * 32,
            "request_id": "request-1",
            "conversation_id": "3" * 32,
            "operation_digest": "4" * 64,
        }:
            return None
        return deepcopy(self.metadata)


class ObservationToolResultAssemblerTests(unittest.TestCase):
    def setUp(self):
        self.call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.example.editor"},
            "idempotency_key": "tc:observation-1",
        })
        self.session = {
            "session_id": "a" * 32,
            "request_id": "request-1",
            "conversation_id": "3" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
            "provider_fingerprint": "provider-fingerprint",
            "revision": 8,
            "status": "active",
            "cancellation_state": "not_cancelled",
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": "d" * 32,
            "active_operation_id": None,
            "deadline_at": _stamp(180),
        }
        self.request = {
            "request_id": "request-1",
            "computer_use_enabled": True,
            "computer_use_provider_id": "provider-1",
            "computer_use_model_id": "model-1",
            "computer_use_provider_fingerprint": "provider-fingerprint",
            "status": "running",
        }
        self.ax_snapshot = SimpleNamespace(
            observation_ref="ax-ref",
            request_id="request-1",
            application_id="com.example.editor",
            window_id="window-1",
            observed_at=datetime.now(timezone.utc).isoformat(),
            status="complete",
            process_id=1234,
            process_instance_id="1234:123456",
            elements=(
                SimpleNamespace(
                    element_id="button-1", role="AXButton", label="Save",
                    value="", enabled=True, focused=False, editable=False,
                    ax_identifier="save-button", bounds=None,
                ),
                SimpleNamespace(
                    element_id="password-1", role="AXSecureTextField",
                    label="Password", value="must-not-leak", enabled=True,
                    focused=True, editable=False, ax_identifier="password",
                    bounds=None,
                ),
                SimpleNamespace(
                    element_id="field-1", role="AXTextField", label="Search",
                    value="private query", enabled=True, focused=True,
                    editable=True, ax_identifier="search", bounds=None,
                ),
            ),
        )
        self.request_fence = _RequestFence(self.request)
        self.session_store = _SessionStore(self.session)
        self.observation_registry = _ObservationRegistry(self.ax_snapshot)
        self.visual_store = _VisualEvidenceStore({
            "reference": "visual-ref",
            "application_id": "com.example.editor",
            "sha256": "5" * 64,
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": _stamp(20),
            "window_id": 44,
            "width": 800,
            "height": 600,
        })
        self.assembler = ObservationToolResultAssembler(
            request_state_manager=self.request_fence,
            session_store=self.session_store,
            observation_registry=self.observation_registry,
            visual_evidence_store=self.visual_store,
        )

    def test_ax_result_is_correlated_bounded_and_redacts_sensitive_values(self):
        result = self.assembler.assemble(
            self.call,
            application_id="com.example.editor",
            authorized_application_ids={"com.example.editor"},
            observation_ref="ax-ref",
        )
        payload = result.to_dict()
        self.assertEqual(payload["status"], "succeeded")
        self.assertEqual(payload["session_id"], "a" * 32)
        self.assertEqual(payload["result"]["accessibility"]["status"], "complete")
        elements = payload["result"]["accessibility"]["elements"]
        self.assertEqual(elements[0]["value"], "")
        self.assertEqual(elements[1]["value"], "")
        self.assertTrue(elements[1]["value_redacted"])
        self.assertEqual(elements[2]["value"], "")
        self.assertTrue(elements[2]["value_redacted"])
        self.assertNotIn("process_id", payload["result"]["accessibility"])
        self.assertNotIn("process_instance_id", payload["result"]["accessibility"])
        self.assertNotIn("must-not-leak", str(payload))
        self.assertNotIn("private query", str(payload))
        self.assertEqual(len(payload["evidence_refs"]), 1)
        self.assertEqual(len(payload["evidence_refs"][0]), 32)
        self.assertFalse(payload["result"]["media_bytes_included"])

    def test_visual_result_requires_operation_scoped_capture_and_separate_processing_consent(self):
        operation = {
            "operation_id": "1" * 32,
            "approval_id": "2" * 32,
            "request_id": "request-1",
            "conversation_id": "3" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
            "operation_digest": "4" * 64,
            "decision_request_digest": "6" * 64,
            "status": "approved",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 120,
                },
                "visual_observation": {
                    "local_capture_allowed": True,
                    "remote_provider_disclosure_allowed": False,
                    "desktop_consent": {
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": "1" * 32,
                        "request_id": "request-1",
                        "conversation_id": "3" * 32,
                        "approved_proposal_digest": "6" * 64,
                        "target_application_id": "com.example.editor",
                        "target_scope": "unique_visible_application_window",
                        "capture_mode": "one_shot",
                        "max_frames": 1,
                        "retention_seconds": 30,
                    },
                    "api_model_consent": {
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": "1" * 32,
                        "request_id": "request-1",
                        "conversation_id": "3" * 32,
                        "approved_proposal_digest": "6" * 64,
                        "provider_id": "provider-1",
                        "model_id": "model-1",
                        "destination": "exact_api_provider_model",
                        "destination_sha256": "7" * 64,
                    },
                },
            },
        }
        self.session["active_operation_id"] = "1" * 32
        self.request["status"] = "awaiting_computer_use"
        self.request["computer_use_operation_id"] = "1" * 32
        self.request_fence = _RequestFence(self.request)
        self.assembler = ObservationToolResultAssembler(
            request_state_manager=self.request_fence,
            session_store=self.session_store,
            observation_registry=self.observation_registry,
            visual_evidence_store=self.visual_store,
        )
        self.session_store.snapshot = deepcopy(self.session)
        result = self.assembler.assemble(
            self.call,
            application_id="com.example.editor",
            authorized_application_ids={"com.example.editor"},
            visual_evidence_ref="visual-ref",
            operation_record=operation,
        )
        payload = result.to_dict()
        self.assertEqual(payload["operation_id"], "1" * 32)
        self.assertEqual(payload["result"]["visual_capture"]["status"], "complete")
        self.assertEqual(
            payload["result"]["image_processing_consent"]["destination"],
            "exact_api_provider_model",
        )
        self.assertEqual(
            payload["result"]["image_processing_consent"]["status"],
            "consented_not_dispatched",
        )
        self.assertNotIn("image", payload["result"])
        self.assertFalse(payload["result"]["media_bytes_included"])
        self.assertEqual(len(payload["evidence_refs"]), 1)

    def test_rejects_provider_selected_target_outside_trusted_intent(self):
        with self.assertRaises(ObservationToolResultError):
            self.assembler.assemble(
                self.call,
                application_id="com.example.editor",
                authorized_application_ids={"com.example.other"},
                observation_ref="ax-ref",
            )

    def test_rejects_stale_or_foreign_ax_reference(self):
        self.observation_registry.snapshot = None
        with self.assertRaises(ObservationToolResultError):
            self.assembler.assemble(
                self.call,
                application_id="com.example.editor",
                authorized_application_ids={"com.example.editor"},
                observation_ref="ax-ref",
            )

    def test_rejects_visual_capture_without_operation_scoped_consent(self):
        operation = {
            "operation_id": "1" * 32,
            "approval_id": "2" * 32,
            "request_id": "request-1",
            "conversation_id": "3" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
            "operation_digest": "4" * 64,
            "status": "approved",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {
                    "local_capture_allowed": True,
                    "remote_provider_disclosure_allowed": False,
                },
            },
        }
        self.session["active_operation_id"] = "1" * 32
        self.session_store.snapshot = deepcopy(self.session)
        self.request["status"] = "awaiting_computer_use"
        self.request["computer_use_operation_id"] = "1" * 32
        self.request_fence = _RequestFence(self.request)
        self.assembler = ObservationToolResultAssembler(
            request_state_manager=self.request_fence,
            session_store=self.session_store,
            observation_registry=self.observation_registry,
            visual_evidence_store=self.visual_store,
        )
        with self.assertRaises(ObservationToolResultError):
            self.assembler.assemble(
                self.call,
                application_id="com.example.editor",
                authorized_application_ids={"com.example.editor"},
                visual_evidence_ref="visual-ref",
                operation_record=operation,
            )

    def test_rejects_both_local_and_api_image_processing_consents(self):
        visual = {
            "local_model_consent": {"granted": True},
            "api_model_consent": {"granted": True},
        }
        with self.assertRaises(ObservationToolResultError):
            ObservationToolResultAssembler._processing_consent(
                visual,
                operation_id="1" * 32,
                request_id="request-1",
                conversation_id="3" * 32,
                operation={
                    "decision_request_digest": "6" * 64,
                    "provider_id": "provider-1",
                    "model_id": "model-1",
                },
            )

    def test_rejects_session_revision_change_before_result_publication(self):
        class ChangingSessionStore(_SessionStore):
            def get(inner_self, session_id):
                value = super(ChangingSessionStore, inner_self).get(session_id)
                if inner_self.reads > 1:
                    value["revision"] += 1
                return value

        self.session_store = ChangingSessionStore(self.session)
        self.assembler = ObservationToolResultAssembler(
            request_state_manager=self.request_fence,
            session_store=self.session_store,
            observation_registry=self.observation_registry,
            visual_evidence_store=self.visual_store,
        )
        with self.assertRaises(ObservationToolResultError):
            self.assembler.assemble(
                self.call,
                application_id="com.example.editor",
                authorized_application_ids={"com.example.editor"},
                observation_ref="ax-ref",
            )


if __name__ == "__main__":
    unittest.main()
