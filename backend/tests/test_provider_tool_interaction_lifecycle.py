from __future__ import annotations

import asyncio
import hashlib
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from agent.computer_use.approval_store import ComputerUseApprovalStore
from agent.computer_use.operation_coordinator import (
    OperationCoordinator,
    OperationCoordinatorError,
)
from agent.computer_use.provider_tool_admission import ProviderToolAdmission
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_definitions import (
    build_computer_use_tool_registry,
)
from agent.computer_use.provider_tool_interaction_lifecycle import (
    ProviderToolInteractionLifecycle,
    ProviderToolInteractionLifecycleError,
)
from agent.computer_use.provider_tool_response_ingress import (
    ProviderToolResponseAdmission,
)
from agent.computer_use.session_domain import (
    build_policy_fingerprint,
    canonical_json,
    create_session_snapshot,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.trusted_tool_consumer import (
    TrustedProviderToolConsumer,
    TrustedToolHandlerResult,
)
from agent.core.request_state import RequestStateManager
from agent.execution.request_worker import RequestWorker
from agent.storage.request_store import RequestStore


class ProviderToolInteractionLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.requests = RequestStateManager(RequestStore(str(root / "requests")))
        self.sessions = ComputerUseSessionStore(root / "sessions")
        now = datetime.now(UTC)
        snapshot = create_session_snapshot(
            session_id="a" * 32,
            request_id="request-1",
            conversation_id="b" * 32,
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="c" * 64,
            policy_fingerprint=build_policy_fingerprint(),
            created_at=now,
            deadline_at=now + timedelta(minutes=10),
        )
        self.sessions.create(snapshot, idempotency_key="session-create:request-1")
        self.requests.requests["request-1"] = {
            "request_id": "request-1",
            "conversation_id": "b" * 32,
            "computer_use_provider_id": "provider-local",
            "computer_use_model_id": "model-local",
            "computer_use_provider_fingerprint": "c" * 64,
            "computer_use_enabled": True,
            "computer_use_execution_admitted": False,
            "status": "running",
            "deadline_at": (now + timedelta(minutes=10)).isoformat(),
        }
        self.lifecycle = ProviderToolInteractionLifecycle(
            request_state_manager=self.requests,
            session_store=self.sessions,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_constructor_requires_trusted_dependencies(self):
        with self.assertRaises(TypeError):
            ProviderToolInteractionLifecycle(
                request_state_manager=object(), session_store=self.sessions,
            )

    def test_iteration_and_interaction_events_use_backend_generated_ids(self):
        self.lifecycle.activate("a" * 32)
        iteration = self.lifecycle.start_iteration("a" * 32)
        iteration_id = iteration["active_iteration_id"]
        self.assertRegex(iteration_id, r"^[0-9a-f]{32}$")
        interaction = self.lifecycle.start_provider_interaction(
            "a" * 32, iteration_id=iteration_id,
        )
        interaction_id = interaction["active_provider_interaction_id"]
        self.assertRegex(interaction_id, r"^[0-9a-f]{32}$")
        completed = self.lifecycle.complete_provider_interaction(
            "a" * 32, iteration_id=iteration_id,
            provider_interaction_id=interaction_id,
        )
        self.assertIsNone(completed["active_provider_interaction_id"])
        closed = self.lifecycle.complete_iteration("a" * 32, iteration_id=iteration_id)
        self.assertIsNone(closed["active_iteration_id"])

    def test_request_turn_opens_and_closes_iteration_atomically(self):
        handle = self.lifecycle.begin_request_interaction("request-1")
        active = self.sessions.get("a" * 32)
        self.assertEqual(active["active_iteration_id"], handle.iteration_id)
        self.assertEqual(
            active["active_provider_interaction_id"],
            handle.provider_interaction_id,
        )
        completed = self.lifecycle.complete_request_interaction(handle)
        self.assertIsNone(completed["active_iteration_id"])
        self.assertIsNone(completed["active_provider_interaction_id"])
        event_types = [event["event_type"] for event in self.sessions.list_events("a" * 32)]
        self.assertIn("SessionActivated", event_types)
        self.assertIn("IterationStarted", event_types)
        self.assertIn("ProviderInteractionStarted", event_types)
        self.assertIn("ProviderInteractionCompleted", event_types)
        self.assertIn("IterationCompleted", event_types)

    def test_request_worker_wraps_computer_use_provider_execution(self):
        self.requests.requests["request-1"]["status"] = "queued"
        # This test isolates Provider-turn lifecycle; model the separately
        # verified Task-completion callback required by the Request contract.
        self.requests._before_complete = lambda _request_id: True

        class _Engine:
            async def execute(self, *args, **kwargs):
                return {"success": True, "status": "completed"}

        async def prepare_tool_turn(request_id, interaction):
            self.assertEqual(request_id, interaction.request_id)
            return object()

        worker = RequestWorker(
            _Engine(),
            computer_use_interaction_lifecycle=self.lifecycle,
            prepare_computer_use_tool_turn=prepare_tool_turn,
        )
        result = asyncio.run(
            worker.process(
                request_id="request-1",
                project_id="default",
                capability="text-generation",
                task="perform a task",
                request_manager=self.requests,
                provider_name="provider-local",
            )
        )
        self.assertTrue(result["success"])
        self.assertEqual(self.requests.get("request-1")["status"], "completed")
        session = self.sessions.get("a" * 32)
        self.assertIsNone(session["active_iteration_id"])
        self.assertIsNone(session["active_provider_interaction_id"])
        event_types = [
            event["event_type"] for event in self.sessions.list_events("a" * 32)
        ]
        self.assertEqual(event_types.count("IterationStarted"), 1)
        self.assertEqual(event_types.count("IterationCompleted"), 1)
        self.assertEqual(event_types.count("ProviderInteractionStarted"), 1)
        self.assertEqual(event_types.count("ProviderInteractionCompleted"), 1)

    def test_request_tool_call_rejection_clears_only_the_exact_active_call(self):
        handle = self.lifecycle.begin_request_interaction("request-1")
        call_id = "f" * 32
        current = self.sessions.get(handle.session_id)
        self.sessions.record_event(
            handle.session_id,
            expected_revision=current["revision"],
            event_type="ToolCallAdmitted",
            payload={
                "iteration_id": handle.iteration_id,
                "provider_interaction_id": handle.provider_interaction_id,
                "tool_call_id": call_id,
            },
            idempotency_key="test-tool-call-admitted-rejection",
        )
        rejected = self.lifecycle.reject_request_tool_call(
            handle,
            tool_call_id=call_id,
        )
        self.assertIsNone(rejected["active_tool_call_id"])
        closed = self.lifecycle.complete_request_interaction(handle)
        self.assertIsNone(closed["active_iteration_id"])
        event_types = [
            event["event_type"]
            for event in self.sessions.list_events(handle.session_id)
        ]
        self.assertIn("ToolCallRejected", event_types)
        self.assertIn("ProviderInteractionCompleted", event_types)
        self.assertIn("IterationCompleted", event_types)

    def test_primary_tool_result_continuation_claim_is_bound_and_at_most_once(self):
        handle = self.lifecycle.begin_request_interaction("request-1")
        claimed = self.lifecycle.claim_primary_tool_result_continuation(
            handle,
            tool_call_id="d" * 32,
            tool_result_sha256="e" * 64,
            primary_provider_id="provider-local",
            primary_model_id="model-local",
            primary_provider_fingerprint="c" * 64,
        )
        self.assertEqual(claimed["active_provider_interaction_id"], handle.provider_interaction_id)
        event = next(
            item for item in self.sessions.list_events(handle.session_id)
            if item["event_type"] == "PrimaryToolResultContinuationStarted"
        )
        self.assertEqual(event["payload"]["request_id"], "request-1")
        self.assertEqual(event["payload"]["session_id"], handle.session_id)
        self.assertEqual(event["payload"]["tool_call_id"], "d" * 32)
        self.assertEqual(event["payload"]["primary_provider_id"], "provider-local")
        self.assertEqual(event["payload"]["primary_model_id"], "model-local")
        self.assertEqual(event["payload"]["primary_provider_fingerprint"], "c" * 64)
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.claim_primary_tool_result_continuation(
                handle,
                tool_call_id="d" * 32,
                tool_result_sha256="e" * 64,
                primary_provider_id="provider-local",
                primary_model_id="model-local",
                primary_provider_fingerprint="c" * 64,
            )

    def test_primary_tool_result_continuation_rejects_primary_identity_drift(self):
        handle = self.lifecycle.begin_request_interaction("request-1")
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.claim_primary_tool_result_continuation(
                handle,
                tool_call_id="d" * 32,
                tool_result_sha256="e" * 64,
                primary_provider_id="provider-other",
                primary_model_id="model-local",
                primary_provider_fingerprint="c" * 64,
            )
        events = self.sessions.list_events(handle.session_id)
        self.assertFalse(
            any(
                item["event_type"] == "PrimaryToolResultContinuationStarted"
                for item in events
            )
        )

    def test_request_worker_rejects_admitted_call_without_dispatcher(self):
        self.requests.requests["request-1"]["status"] = "queued"
        active_handle = {}

        class _Engine:
            async def execute(_self, *args, **kwargs):
                handle = active_handle["handle"]
                call = ProviderToolCall.from_untrusted({
                    "schema_version": "1.0",
                    "session_id": handle.session_id,
                    "iteration_id": handle.iteration_id,
                    "provider_interaction_id": handle.provider_interaction_id,
                    "tool_call_id": "e" * 32,
                    "tool_name": "computer_use.inspect_window",
                    "arguments": {},
                    "idempotency_key": "tc:test",
                })
                current = self.sessions.get(handle.session_id)
                self.sessions.record_event(
                    handle.session_id,
                    expected_revision=current["revision"],
                    event_type="ToolCallAdmitted",
                    payload={
                        "iteration_id": handle.iteration_id,
                        "provider_interaction_id": handle.provider_interaction_id,
                        "tool_call_id": call.tool_call_id,
                    },
                    idempotency_key="test-worker-tool-call-admitted",
                )
                receipt = ProviderToolAdmission(
                    session_id=handle.session_id,
                    session_revision=current["revision"] + 1,
                    tool_call_id=call.tool_call_id,
                    event_id="event-1",
                    event_sequence=current["revision"] + 1,
                    call_sha256="a" * 64,
                )
                return {
                    "success": False,
                    "status": "failed",
                    "reason": "computer_use_tool_dispatch_unavailable",
                    "tool_call_admission": ProviderToolResponseAdmission(
                        call=call,
                        admission=receipt,
                    ),
                }

        async def prepare_tool_turn(request_id, interaction):
            active_handle["handle"] = interaction
            return object()

        worker = RequestWorker(
            _Engine(),
            computer_use_interaction_lifecycle=self.lifecycle,
            prepare_computer_use_tool_turn=prepare_tool_turn,
        )
        result = asyncio.run(worker.process(
            request_id="request-1",
            project_id="default",
            capability="text-generation",
            task="perform a task",
            request_manager=self.requests,
            provider_name="provider-local",
        ))
        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "computer_use_tool_dispatch_unavailable",
        )
        self.assertEqual(self.requests.get("request-1")["status"], "failed")
        session = self.sessions.get("a" * 32)
        self.assertIsNone(session["active_tool_call_id"])
        self.assertIsNone(session["active_provider_interaction_id"])
        self.assertIsNone(session["active_iteration_id"])

    def test_request_worker_returns_read_only_observation_to_same_provider(self):
        self.requests.requests["request-1"]["status"] = "queued"
        self.requests._before_complete = lambda _request_id: True
        active_handle = {}
        observed_projection = {
            "accessibility": {
                "status": "complete",
                "application_id": "com.apple.TextEdit",
                "elements": [{"role": "AXTextArea", "value": "sample text"}],
            },
            "visual_capture": {"status": "not_requested"},
            "image_processing_consent": {"status": "not_requested"},
            "content_trust": "untrusted_observation",
            "media_bytes_included": False,
        }

        def observe_handler(_call, _session):
            return TrustedToolHandlerResult(
                result=observed_projection,
                evidence_refs=("e" * 32,),
            )

        consumer = TrustedProviderToolConsumer(
            request_state_manager=self.requests,
            session_store=self.sessions,
            schema_registry=build_computer_use_tool_registry(),
            handlers={"observe_application": observe_handler},
        )

        class _Engine:
            async def execute(_self, *args, **kwargs):
                handle = active_handle["handle"]
                call = ProviderToolCall.from_untrusted({
                    "schema_version": "1.0",
                    "session_id": handle.session_id,
                    "iteration_id": handle.iteration_id,
                    "provider_interaction_id": handle.provider_interaction_id,
                    "tool_call_id": "d" * 32,
                    "tool_name": "observe_application",
                    "arguments": {"application_id": "com.apple.TextEdit"},
                    "idempotency_key": "tc:request-worker-observation",
                })
                current = self.sessions.get(handle.session_id)
                admitted = self.sessions.record_event(
                    handle.session_id,
                    expected_revision=current["revision"],
                    event_type="ToolCallAdmitted",
                    payload={
                        "iteration_id": handle.iteration_id,
                        "provider_interaction_id": handle.provider_interaction_id,
                        "tool_call_id": call.tool_call_id,
                    },
                    idempotency_key="test-worker-observation-admitted",
                )
                latest = self.sessions.get(handle.session_id)
                receipt = ProviderToolAdmission(
                    session_id=handle.session_id,
                    session_revision=latest["revision"],
                    tool_call_id=call.tool_call_id,
                    event_id=admitted["event"]["event_id"],
                    event_sequence=admitted["event"]["sequence"],
                    call_sha256=hashlib.sha256(canonical_json(call.to_dict())).hexdigest(),
                )
                return {
                    "success": True,
                    "status": "tool_call_admitted",
                    "tool_call_admission": ProviderToolResponseAdmission(
                        call=call,
                        admission=receipt,
                    ),
                }

            async def continue_computer_use_provider_turn(
                _self, provider_name, prompt, request_id, computer_use_tool_turn
            ):
                self.assertEqual(provider_name, "provider-local")
                self.assertEqual(request_id, "request-1")
                self.assertIn("Original user task:\nObserve TextEdit", prompt)
                self.assertIn('"content_trust":"untrusted_observation"', prompt)
                self.assertIsNotNone(computer_use_tool_turn)
                # continue_computer_use_provider_turn delegates directly to
                # ProviderBridge.execute, whose success envelope is the raw
                # Provider result (not ExecutionEngine's response_completed wrapper).
                return {
                    "success": True,
                    "result": "TextEdit contains the sample text.",
                    "actions": [],
                }

        async def prepare_tool_turn(request_id, interaction):
            self.assertEqual(request_id, interaction.request_id)
            active_handle["handle"] = interaction
            return object()

        worker = RequestWorker(
            _Engine(),
            computer_use_interaction_lifecycle=self.lifecycle,
            prepare_computer_use_tool_turn=prepare_tool_turn,
            computer_use_tool_consumer=consumer,
        )
        result = asyncio.run(worker.process(
            request_id="request-1",
            project_id="default",
            capability="text-generation",
            task="Observe TextEdit",
            request_manager=self.requests,
            provider_name="provider-local",
        ))

        self.assertTrue(result["success"], result)
        self.assertEqual(result["result"], "TextEdit contains the sample text.")
        self.assertEqual(self.requests.get("request-1")["status"], "completed")
        session = self.sessions.get("a" * 32)
        self.assertIsNone(session["active_tool_call_id"])
        self.assertIsNone(session["active_provider_interaction_id"])
        self.assertIsNone(session["active_iteration_id"])
        events = self.sessions.list_events("a" * 32)
        continuation_events = [
            event for event in events
            if event["event_type"] == "PrimaryToolResultContinuationStarted"
        ]
        self.assertEqual(len(continuation_events), 1)
        continuation_payload = continuation_events[0]["payload"]
        self.assertEqual(continuation_payload["request_id"], "request-1")
        self.assertEqual(continuation_payload["primary_provider_id"], "provider-local")
        self.assertEqual(continuation_payload["primary_model_id"], "model-local")
        self.assertEqual(
            continuation_payload["primary_provider_fingerprint"], "c" * 64
        )
        event_types = [event["event_type"] for event in events]
        self.assertEqual(event_types.count("IterationStarted"), 2)
        self.assertEqual(event_types.count("IterationCompleted"), 2)
        self.assertEqual(event_types.count("ProviderInteractionStarted"), 2)
        self.assertEqual(event_types.count("ProviderInteractionCompleted"), 2)
        self.assertIn("ToolCallCompleted", event_types)
        completed_event = next(
            event
            for event in self.sessions.list_events("a" * 32)
            if event["event_type"] == "ToolCallCompleted"
        )
        self.assertEqual(completed_event["payload"]["tool_name"], "observe_application")
        self.assertEqual(
            completed_event["payload"]["application_id"],
            "com.apple.TextEdit",
        )
        self.assertEqual(completed_event["payload"]["result_status"], "succeeded")
        self.assertEqual(
            completed_event["payload"]["evidence_refs"],
            ["e" * 32],
        )

    def test_operation_coordinator_rejects_unverifiable_or_unbound_success_conditions(self):
        with self.assertRaises(OperationCoordinatorError):
            OperationCoordinator._validate_terminal_success_conditions({
                "intent": {"success_conditions": ["application_running", "file_content_matches"]},
                "scope": {"allowed_action_types": ["LAUNCH_APPLICATION"]},
            })
        with self.assertRaises(OperationCoordinatorError):
            OperationCoordinator._validate_terminal_success_conditions({
                "intent": {"success_conditions": ["application_focused"]},
                "scope": {"allowed_action_types": ["LAUNCH_APPLICATION"]},
            })

    def test_request_worker_dispatches_only_to_the_reviewed_operation_consumer(self):
        self.requests.requests["request-1"]["status"] = "queued"
        approval_store = ComputerUseApprovalStore(str(Path(self.temp.name) / "approvals"))
        active_handle = {}
        proposal = {
            "intent": {
                "goal": "Open the editor",
                "success_conditions": ["application_running"],
            },
            "scope": {
                "application_targets": ["com.example.editor"],
                "allowed_paths": [],
                "allowed_effects": ["application.launch"],
                "allowed_action_types": ["LAUNCH_APPLICATION"],
                "max_action_count": 1,
                "deadline_seconds": 60,
            },
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": False,
                "remote_provider_disclosure_allowed": False,
            },
        }

        class _Stager:
            def prepare(self, value, *, request_id):
                self_request_id = request_id
                if self_request_id != "request-1":
                    raise ValueError("wrong Request")
                return value

        coordinator = OperationCoordinator(
            request_state_manager=self.requests,
            session_store=self.sessions,
            approval_store=approval_store,
            policy_version_resolver=lambda _session: "policy-v1",
            allowed_action_types_resolver=lambda _session: frozenset({"LAUNCH_APPLICATION"}),
            workspace_root_id_resolver=lambda _session: "workspace-1",
            proposal_stager=_Stager(),
        )
        consumer = TrustedProviderToolConsumer(
            request_state_manager=self.requests,
            session_store=self.sessions,
            schema_registry=build_computer_use_tool_registry(),
            operation_coordinator=coordinator,
        )

        class _Engine:
            async def execute(_self, *args, **kwargs):
                handle = active_handle["handle"]
                call = ProviderToolCall.from_untrusted({
                    "schema_version": "1.0",
                    "session_id": handle.session_id,
                    "iteration_id": handle.iteration_id,
                    "provider_interaction_id": handle.provider_interaction_id,
                    "tool_call_id": "e" * 32,
                    "tool_name": "propose_operation",
                    "arguments": {"proposal": proposal},
                    "idempotency_key": "tc:request-worker-proposal",
                })
                current = self.sessions.get(handle.session_id)
                admitted = self.sessions.record_event(
                    handle.session_id,
                    expected_revision=current["revision"],
                    event_type="ToolCallAdmitted",
                    payload={
                        "iteration_id": handle.iteration_id,
                        "provider_interaction_id": handle.provider_interaction_id,
                        "tool_call_id": call.tool_call_id,
                    },
                    idempotency_key="test-worker-reviewed-tool-admitted",
                )
                latest = self.sessions.get(handle.session_id)
                receipt = ProviderToolAdmission(
                    session_id=handle.session_id,
                    session_revision=latest["revision"],
                    tool_call_id=call.tool_call_id,
                    event_id=admitted["event"]["event_id"],
                    event_sequence=admitted["event"]["sequence"],
                    call_sha256=hashlib.sha256(canonical_json(call.to_dict())).hexdigest(),
                )
                return {
                    "success": True,
                    "status": "tool_call_admitted",
                    "tool_call_admission": ProviderToolResponseAdmission(
                        call=call,
                        admission=receipt,
                    ),
                }

        async def prepare_tool_turn(request_id, interaction):
            active_handle["handle"] = interaction
            return object()

        worker = RequestWorker(
            _Engine(),
            computer_use_interaction_lifecycle=self.lifecycle,
            prepare_computer_use_tool_turn=prepare_tool_turn,
            computer_use_tool_consumer=consumer,
        )
        result = asyncio.run(worker.process(
            request_id="request-1",
            project_id="default",
            capability="text-generation",
            task="Open the editor",
            request_manager=self.requests,
            provider_name="provider-local",
        ))
        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "awaiting_computer_use")
        self.assertEqual(self.requests.get("request-1")["status"], "awaiting_computer_use")
        self.assertEqual(
            self.requests.get("request-1")["computer_use_operation_id"],
            result["operation_id"],
        )
        session = self.sessions.get("a" * 32)
        self.assertEqual(session["status"], "waiting_approval")
        self.assertIsNone(session["active_tool_call_id"])
        self.assertIsNone(session["active_provider_interaction_id"])
        self.assertIsNone(session["active_iteration_id"])
        event_types = [
            event["event_type"] for event in self.sessions.list_events("a" * 32)
        ]
        self.assertIn("ToolCallCompleted", event_types)
        self.assertIn("OperationProposed", event_types)
        self.assertIn("ProviderInteractionCompleted", event_types)
        self.assertIn("IterationCompleted", event_types)
        self.assertEqual(
            approval_store.get_operation(result["operation_id"])["status"],
            "awaiting_user_approval",
        )

    def test_stale_interaction_completion_is_rejected(self):
        self.lifecycle.activate("a" * 32)
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.complete_provider_interaction(
                "a" * 32, iteration_id="d" * 32,
                provider_interaction_id="e" * 32,
            )

    def test_terminal_request_blocks_session_transition(self):
        self.requests.requests["request-1"]["status"] = "cancelled"
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.activate("a" * 32)

    def test_request_session_identity_drift_blocks_transition(self):
        self.requests.requests["request-1"]["computer_use_model_id"] = "other-model"
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.activate("a" * 32)

    def test_active_tool_call_prevents_interaction_completion(self):
        self.lifecycle.activate("a" * 32)
        iteration = self.lifecycle.start_iteration("a" * 32)
        iteration_id = iteration["active_iteration_id"]
        interaction = self.lifecycle.start_provider_interaction(
            "a" * 32, iteration_id=iteration_id,
        )
        current = self.sessions.get("a" * 32)
        self.sessions.record_event(
            "a" * 32,
            expected_revision=current["revision"],
            event_type="ToolCallAdmitted",
            payload={
                "iteration_id": iteration_id,
                "provider_interaction_id": interaction["active_provider_interaction_id"],
                "tool_call_id": "f" * 32,
            },
            idempotency_key="test-tool-call-admitted",
        )
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.complete_provider_interaction(
                "a" * 32, iteration_id=iteration_id,
                provider_interaction_id=interaction["active_provider_interaction_id"],
            )


if __name__ == "__main__":
    unittest.main()
