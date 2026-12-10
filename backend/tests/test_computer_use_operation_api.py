import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.actions.models import ActionRequest
from agent.computer_use.operation_action_admission import OperationActionAdmissionResult
from agent.computer_use.operation_action_execution import (
    OperationActionExecutionRequest,
    OperationActionExecutionResult,
    OperationActionExecutionStatus,
)
from agent.computer_use.operation_content_preview import OperationContentPreviewResolver
from agent.computer_use.operation_terminal_verification import (
    OperationTerminalVerificationRequest,
    OperationTerminalVerificationResult,
    OperationTerminalVerificationStatus,
)
from agent.providers.models import ProviderType
from api import computer_use_approvals as approval_api
from api import local_client_auth


class _FakeActionExecutor:

    def __init__(self):
        self.request = None

    def execute(self, request):
        self.request = request
        return OperationActionExecutionResult(
            operation_id=request.operation_id,
            action_id=request.action_id,
            status=OperationActionExecutionStatus.SUCCEEDED,
            result_code="action_postcondition_verified",
        )


class _FakeTerminalVerifier:

    def __init__(self):
        self.request = None

    def verify_and_finalize(self, request):
        self.request = request
        return OperationTerminalVerificationResult(
            operation_id=request.operation_id,
            status=OperationTerminalVerificationStatus.SUCCEEDED,
            result_code="operation_terminal_verified",
        )


class ComputerUseOperationApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(approval_api.router)
        self.auth_token = "a" * 64
        self.auth_patch = patch.object(local_client_auth, "_LOCAL_CLIENT_TOKEN", self.auth_token)
        self.auth_patch.start()
        self.addCleanup(self.auth_patch.stop)
        self.client = TestClient(
            self.app,
            headers={"Authorization": "Bearer " + self.auth_token},
        )
        self.unauthenticated_client = TestClient(self.app)
        self.operation_id = "b" * 32
        self.action_id = "c" * 32
        self.approval_id = "d" * 32
        self.conversation_id = "e" * 32
        self.digest = "f" * 64
        self.request_id = "request-operation-api"
        self.admission_payload = {
            "conversation_id": self.conversation_id,
            "request_id": self.request_id,
            "approval_id": self.approval_id,
            "digest": self.digest,
            "action": "launch_application",
            "parameters": {"application": "Calculator"},
            "idempotency_key": "operation-action-1",
        }
        self.identity_payload = {
            "conversation_id": self.conversation_id,
            "request_id": self.request_id,
            "approval_id": self.approval_id,
            "digest": self.digest,
        }

    def tearDown(self):
        approval_api.visual_evidence_store.clear_operation(self.operation_id)

    def test_unknown_action_reconciliation_route_uses_exact_backend_operation_identity(self):
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "unknown",
        }
        result = OperationActionExecutionResult(
            operation_id=self.operation_id,
            action_id=self.action_id,
            status=OperationActionExecutionStatus.SUCCEEDED,
            result_code="action_outcome_reconciled_operation_still_requires_terminal_verification",
        )
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(
                approval_api.operation_action_execution_use_case,
                "reconcile_unknown_action",
                return_value=result,
            ) as reconcile,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/actions/{self.action_id}/reconcile",
                json=self.identity_payload,
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["status"], "succeeded")
        request = reconcile.call_args.args[0]
        self.assertEqual(request.operation_id, self.operation_id)
        self.assertEqual(request.action_id, self.action_id)
        self.assertEqual(request.approval_id, self.approval_id)
        self.assertEqual(request.expected_operation_digest, self.digest)
        self.assertEqual(request.request_id, self.request_id)
        self.assertEqual(request.conversation_id, self.conversation_id)

    def test_unknown_action_reconciliation_route_rejects_operation_identity_mismatch(self):
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "operation_digest": "0" * 64,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "unknown",
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.operation_action_execution_use_case,
                "reconcile_unknown_action",
            ) as reconcile,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/actions/{self.action_id}/reconcile",
                json=self.identity_payload,
            )
        self.assertEqual(response.json()["status"], "operation_identity_mismatch")
        reconcile.assert_not_called()

    def test_pending_operation_content_preview_returns_exact_text_to_owning_conversation(self):
        from agent.computer_use.operation_content_preview import OperationContentPreview

        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "awaiting_user_approval",
        }
        preview = OperationContentPreview(
            operation_id=self.operation_id,
            operation_digest=self.digest,
            content_id="payload-ref",
            sha256="1" * 64,
            byte_length=5,
            text="Hello",
        )
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value={"request_id": self.request_id}),
            patch.object(OperationContentPreviewResolver, "resolve", return_value=preview) as resolve,
        ):
            response = self.client.get(
                f"/api/v1/computer-use/operations/{self.operation_id}/content-preview",
                params={"conversation_id": self.conversation_id},
            )
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["preview"]["text"], "Hello")
        self.assertEqual(response.json()["preview"]["content_id"], "payload-ref")
        self.assertEqual(resolve.call_args.kwargs["conversation_id"], self.conversation_id)

    def test_pending_operation_content_preview_rejects_other_conversation(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": "0" * 32,
            "status": "awaiting_user_approval",
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(OperationContentPreviewResolver, "resolve") as resolve,
        ):
            response = self.client.get(
                f"/api/v1/computer-use/operations/{self.operation_id}/content-preview",
                params={"conversation_id": self.conversation_id},
            )
        self.assertEqual(response.json()["status"], "conversation_mismatch")
        resolve.assert_not_called()

    def test_approval_binds_operation_before_it_can_be_observed(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
        }
        request_state = {
            "request_id": self.request_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "conversation_id": self.conversation_id,
            "provider": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "computer_use_provider_id": "provider-api",
            "computer_use_provider_fingerprint": "2" * 64,
            "computer_use_operation_id": self.operation_id,
        }
        order = []
        session = {
            "session_id": "1" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "provider_fingerprint": "2" * 64,
            "policy_fingerprint": "3" * 64,
            "status": "waiting_approval",
            "active_operation_id": self.operation_id,
            "revision": 7,
        }

        def bind(*args, **kwargs):
            order.append("bind")
            return True

        def decide(*args, **kwargs):
            order.append("decide")
            return {**operation, "status": "approved"}

        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value={
                **request_state,
                "computer_use_provider_id": "provider-api",
                "computer_use_provider_fingerprint": "2" * 64,
                "computer_use_operation_id": self.operation_id,
            }),
            patch.object(
                approval_api.container.request_manager,
                "bind_computer_use_operation",
                side_effect=bind,
            ) as bind_operation,
            patch.object(
                approval_api.container.request_manager,
                "run_if_operation_scope_active",
                side_effect=lambda _request_id, _operation_id, callback: (True, callback()),
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value=session,
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "record_event",
                return_value={"session": {**session, "status": "active"}},
            ) as record_session_event,
            patch.object(approval_api.approval_store, "decide_operation", side_effect=decide) as decide_operation,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "approved",
                },
            )

        self.assertTrue(response.json()["success"])
        self.assertEqual(order, ["bind", "decide"])
        record_session_event.assert_called_once()
        bind_operation.assert_called_once_with(
            self.request_id,
            self.operation_id,
            provider_id="provider-api",
            model_id="gpt-4o-mini",
        )
        decide_operation.assert_called_once()

    def test_rejected_operation_is_session_recorded_and_routes_bounded_feedback(self):
        from api import task as task_api

        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
        }
        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_provider_id": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "computer_use_provider_fingerprint": "2" * 64,
            "computer_use_operation_id": self.operation_id,
        }
        session = {
            "session_id": "1" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "provider_fingerprint": "2" * 64,
            "policy_fingerprint": "3" * 64,
            "status": "waiting_approval",
            "active_operation_id": self.operation_id,
            "active_iteration_id": None,
            "active_provider_interaction_id": None,
            "active_tool_call_id": None,
            "revision": 7,
        }
        rejected = {
            **operation,
            "status": "rejected",
            "decision_at": "2026-11-30T12:00:00+00:00",
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value=request_state),
            patch.object(
                approval_api.container.request_manager,
                "run_if_operation_scope_active",
                side_effect=lambda _request_id, _operation_id, callback: (True, callback()),
            ),
            patch.object(
                approval_api.container.request_manager,
                "release_operation_scope",
                return_value=True,
            ) as release_scope,
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value=session,
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "record_event",
                return_value={"session": {**session, "status": "active", "active_operation_id": None}},
            ) as record_event,
            patch.object(approval_api.approval_store, "decide_operation", return_value=rejected),
            patch.object(
                task_api.runner,
                "resume_computer_use_feedback",
                new_callable=AsyncMock,
                return_value={"success": True, "status": "queued"},
            ) as resume_feedback,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "rejected",
                },
            )

        self.assertTrue(response.json()["success"])
        event_payload = record_event.call_args.kwargs["payload"]
        self.assertEqual(event_payload["decision"], "rejected")
        self.assertEqual(event_payload["feedback"]["outcome"], "approval_rejected")
        self.assertEqual(event_payload["feedback"]["operation_id"], self.operation_id)
        release_scope.assert_not_called()
        resume_feedback.assert_awaited_once_with(self.request_id, self.operation_id)

    def test_rejected_feedback_retry_requires_existing_session_decision_event(self):
        from api import task as task_api

        rejected = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "status": "rejected",
            "decision_at": "2026-11-30T12:00:00+00:00",
        }
        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_provider_id": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "computer_use_provider_fingerprint": "2" * 64,
            "computer_use_operation_id": None,
        }
        session = {
            "session_id": "1" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "provider_fingerprint": "2" * 64,
            "policy_fingerprint": "3" * 64,
            "status": "active",
            "active_operation_id": None,
            "revision": 8,
        }
        event = {
            "event_type": "ApprovalDecided",
            "payload": {
                "operation_id": self.operation_id,
                "decision": "rejected",
                "operation_digest": self.digest,
                "feedback": {"outcome": "approval_rejected"},
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=rejected),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value=request_state),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value=session,
            ) as find_session,
            patch.object(
                approval_api.container.computer_use_session_store,
                "list_events",
                return_value=[event],
            ) as list_events,
            patch.object(
                approval_api.container.computer_use_session_store,
                "record_event",
            ) as record_event,
            patch.object(approval_api.approval_store, "decide_operation", return_value=rejected),
            patch.object(
                task_api.runner,
                "resume_computer_use_feedback",
                new_callable=AsyncMock,
                return_value={"success": True, "status": "queued"},
            ) as resume_feedback,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "rejected",
                },
            )

        self.assertTrue(response.json()["success"])
        record_event.assert_not_called()
        resume_feedback.assert_awaited_once_with(self.request_id, self.operation_id)
        find_session.assert_called_once_with(self.request_id)
        list_events.assert_called_once_with(session["session_id"])

    def test_rejection_retry_rejects_malformed_session_event_ledger(self):
        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_provider_id": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "computer_use_provider_fingerprint": "2" * 64,
        }
        session = {
            "session_id": "1" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "provider_fingerprint": "2" * 64,
        }
        valid_event = {
            "event_type": "ApprovalDecided",
            "payload": {
                "operation_id": self.operation_id,
                "decision": "rejected",
                "feedback": {"outcome": "approval_rejected"},
            },
        }
        store = Mock()
        store.find_by_request.return_value = session
        store.list_events.return_value = [valid_event, None]

        self.assertFalse(approval_api._has_durable_approval_rejection_event(
            store,
            request_state,
            self.request_id,
            self.operation_id,
        ))
        store.find_by_request.assert_called_once_with(self.request_id)
        store.list_events.assert_called_once_with(session["session_id"])

    def test_rejection_retry_requires_exact_builtin_ledger_proof_types(self):
        class ListSubclass(list):
            pass

        class DictSubclass(dict):
            pass

        class StringSubclass(str):
            pass

        class EqualityBomb:
            def __eq__(self, other):
                raise AssertionError("untrusted equality must not execute")

        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_provider_id": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "computer_use_provider_fingerprint": "2" * 64,
        }
        session = {
            "session_id": "1" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "provider_fingerprint": "2" * 64,
        }
        valid_payload = {
            "operation_id": self.operation_id,
            "decision": "rejected",
            "feedback": {"outcome": "approval_rejected"},
        }
        valid_event = {"event_type": "ApprovalDecided", "payload": valid_payload}
        malformed_ledgers = (
            ListSubclass([valid_event]),
            [DictSubclass(valid_event)],
            [{"event_type": StringSubclass("ApprovalDecided"), "payload": valid_payload}],
            [{"event_type": "ApprovalDecided", "payload": DictSubclass(valid_payload)}],
            [
                valid_event,
                {"event_type": "ApprovalDecided", "payload": {
                    "operation_id": EqualityBomb(),
                    "decision": "rejected",
                    "feedback": {},
                }},
            ],
        )

        store = Mock()
        store.find_by_request.return_value = session
        for ledger in malformed_ledgers:
            with self.subTest(ledger_type=type(ledger).__name__):
                store.list_events.return_value = ledger
                self.assertFalse(approval_api._has_durable_approval_rejection_event(
                    store,
                    request_state,
                    self.request_id,
                    self.operation_id,
                ))

    def test_rejection_retry_requires_session_to_match_caller_request_id(self):
        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_provider_id": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "computer_use_provider_fingerprint": "2" * 64,
        }
        session = {
            "session_id": "1" * 32,
            "request_id": "another-request",
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "provider_fingerprint": "2" * 64,
        }
        store = Mock()
        store.find_by_request.return_value = session

        self.assertFalse(approval_api._has_durable_approval_rejection_event(
            store,
            request_state,
            self.request_id,
            self.operation_id,
        ))
        store.find_by_request.assert_called_once_with(self.request_id)
        store.list_events.assert_not_called()

    def test_approval_stops_when_operation_cannot_be_bound_to_request(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "request_id": self.request_id,
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": "provider-api",
                "computer_use_model_id": "gpt-4o-mini",
            }),
            patch.object(
                approval_api.container.request_manager,
                "bind_computer_use_operation",
                return_value=False,
            ),
            patch.object(approval_api.approval_store, "decide_operation") as decide_operation,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "approved",
                },
            )

        self.assertEqual(response.json()["status"], "computer_use_operation_bind_rejected")
        decide_operation.assert_not_called()

    def test_api_image_consent_binds_the_configured_endpoint(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
        }
        provider = Mock(
            provider_type=ProviderType.API,
            enabled=True,
            capabilities=("chat", "text-generation", "vision", "image-input"),
            configuration={
                "vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini",
                "body": {"model": "gpt-4o-mini"},
            },
            endpoint="https://api.example.test/v1/chat/completions",
        )
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "request_id": self.request_id,
                "conversation_id": self.conversation_id,
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": "provider-api",
                "computer_use_provider_id": "provider-api",
                "computer_use_model_id": "gpt-4o-mini",
                "computer_use_provider_fingerprint": "2" * 64,
                "computer_use_operation_id": self.operation_id,
            }),
            patch.object(
                approval_api.container.request_manager,
                "bind_computer_use_operation",
                return_value=True,
            ),
            patch.object(
                approval_api.container.request_manager,
                "run_if_operation_scope_active",
                side_effect=lambda _request_id, _operation_id, callback: (True, callback()),
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value={
                    "session_id": "1" * 32,
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "provider_id": "provider-api",
                    "model_id": "gpt-4o-mini",
                    "provider_fingerprint": "2" * 64,
                    "policy_fingerprint": "3" * 64,
                    "status": "waiting_approval",
                    "active_operation_id": self.operation_id,
                    "revision": 7,
                },
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "record_event",
                return_value={"session": {"status": "active"}},
            ),
            patch.object(approval_api.container.provider_registry, "get", return_value=provider),
            patch.object(approval_api.approval_store, "decide_operation", return_value={
                **operation,
                "status": "approved",
            }) as decide_operation,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "approved",
                    "visual_capture_consent": True,
                    "visual_api_processing_consent": True,
                },
            )

        self.assertTrue(response.json()["success"])
        self.assertEqual(
            decide_operation.call_args.kwargs["visual_api_destination_sha256"],
            approval_api._api_destination_digest(
                "provider-api",
                "gpt-4o-mini",
                "openai_chat_completions",
                "https://api.example.test/v1/chat/completions",
            ),
        )

    def test_operation_decision_rejects_local_ocr_without_capture_before_binding(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-local",
            "model_id": "model-local",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "status": "awaiting_user_approval",
        }
        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "computer_use_operation_id": self.operation_id,
            "provider": "provider-local",
            "computer_use_model_id": "model-local",
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value=request_state),
            patch.object(
                approval_api.container.provider_registry,
                "get",
                return_value=Mock(provider_type=ProviderType.LOCAL, enabled=True, configuration={"model_kind": "ollama", "model_id": "model-local"}),
            ),
            patch.object(approval_api.container.request_manager, "bind_computer_use_operation") as bind,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "approved",
                    "visual_capture_consent": False,
                    "visual_local_ocr_consent": True,
                },
            )
        self.assertEqual(
            response.json()["status"],
            "local_ocr_requires_visual_capture_consent",
        )
        bind.assert_not_called()

    def test_operation_decision_persists_local_ocr_consent_flag(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-local",
            "model_id": "model-local",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "status": "awaiting_user_approval",
        }
        request_state = {
            "request_id": self.request_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "computer_use_operation_id": None,
            "provider": "provider-local",
            "computer_use_model_id": "model-local",
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value=request_state),
            patch.object(
                approval_api.container.provider_registry,
                "get",
                return_value=Mock(provider_type=ProviderType.LOCAL, enabled=True, configuration={"model_kind": "ollama", "model_id": "model-local"}),
            ),
            patch.object(approval_api.container.request_manager, "bind_computer_use_operation", return_value=True),
            patch.object(approval_api.approval_store, "decide_operation", return_value={
                **operation,
                "status": "approved",
            }) as decide_operation,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "decision": "approved",
                    "visual_capture_consent": True,
                    "visual_local_ocr_consent": True,
                },
            )
        self.assertTrue(response.json()["success"])
        self.assertTrue(decide_operation.call_args.kwargs["visual_local_ocr_consent"])
        self.assertTrue(decide_operation.call_args.kwargs["visual_capture_consent"])

    def test_local_ocr_route_requires_distinct_consent_before_evidence_access(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-local",
            "model_id": "model-local",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {
                    "desktop_consent": {
                        "granted": True,
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                    },
                },
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.visual_evidence_store, "get_metadata") as get_metadata,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/local-ocr",
                json={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "evidence_ref": "evidence-1",
                },
            )
        self.assertEqual(
            response.json()["status"],
            "local_ocr_consent_or_operation_mismatch",
        )
        get_metadata.assert_not_called()

    def test_local_ocr_route_uses_exact_evidence_and_untrusted_result(self):
        from types import SimpleNamespace

        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-local",
            "model_id": "model-local",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {
                    "desktop_consent": {
                        "schema_version": 1,
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                        "approved_proposal_digest": self.digest,
                        "target_application_id": "com.example.editor",
                        "target_scope": "unique_visible_application_window",
                        "capture_mode": "one_shot",
                        "max_frames": 1,
                    },
                    "local_ocr_consent": {"schema_version": 1, "granted": True, "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id, "request_id": self.request_id,
                        "conversation_id": self.conversation_id, "approved_proposal_digest": self.digest,
                        "provider_id": "provider-local", "model_id": "model-local", "destination": "local_ocr"},
                },
            },
        }
        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True, "computer_use_operation_id": self.operation_id,
            "provider": "provider-local", "computer_use_model_id": "model-local",
        }
        metadata = {"application_id": "com.example.editor"}
        result = SimpleNamespace(to_dict=lambda: {
            "content_trust": "untrusted_observation", "text": "Visible label",
            "media_bytes_included": False,
        })

        def recognize_with_request_context(*args, **kwargs):
            self.assertEqual(
                approval_api.ProcessManager.current_request_id(),
                self.request_id,
            )
            return result

        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value=request_state),
            patch.object(
                approval_api.container.provider_registry,
                "get",
                return_value=Mock(provider_type=ProviderType.LOCAL, enabled=True, configuration={"model_kind": "ollama", "model_id": "model-local"}),
            ),
            patch.object(approval_api.visual_evidence_store, "get_metadata", return_value=metadata),
            patch.object(approval_api.visual_evidence_store, "get", return_value=b"png-bytes") as get_image,
            patch.object(
                approval_api.visual_evidence_store,
                "claim_local_ocr_attempt",
                side_effect=[True, False],
            ) as claim_ocr_attempt,
            patch.object(
                approval_api.LocalOCRService,
                "recognize",
                side_effect=recognize_with_request_context,
            ) as recognize,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/local-ocr",
                json={
                    "request_id": self.request_id, "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id, "digest": self.digest,
                    "evidence_ref": "evidence-1",
                },
            )
            self.assertTrue(response.json()["success"])
            self.assertEqual(response.json()["result"]["content_trust"], "untrusted_observation")
        self.assertFalse(response.json()["result"]["media_bytes_included"])
        get_image.assert_called_once()
        recognize.assert_called_once()
        self.assertEqual(recognize.call_args.args[0], b"png-bytes")
        self.assertEqual(recognize.call_args.kwargs["approved_proposal_digest"], self.digest)
        self.assertEqual(recognize.call_args.kwargs["provider_id"], "provider-local")
        self.assertEqual(recognize.call_args.kwargs["model_id"], "model-local")
        self.assertGreater(recognize.call_args.kwargs["deadline_epoch"], 0)
        self.assertIsNone(approval_api.ProcessManager.current_request_id())

            repeated = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/local-ocr",
                json={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "evidence_ref": "evidence-1",
                },
            )
            self.assertEqual(
                repeated.json()["status"],
                "local_ocr_attempt_already_consumed",
            )
            self.assertEqual(claim_ocr_attempt.call_count, 2)
            self.assertEqual(get_image.call_count, 1)
            self.assertEqual(recognize.call_count, 1)

    def test_api_image_inference_rejects_changed_endpoint_before_reading_evidence(self):
        original_digest = approval_api._api_destination_digest(
            "provider-api",
            "gpt-4o-mini",
            "openai_chat_completions",
            "https://api.example.test/v1/chat/completions",
        )
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 120,
                },
                "visual_observation": {
                    "desktop_consent": {
                        "granted": True,
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                    },
                    "api_model_consent": {
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                        "approved_proposal_digest": self.digest,
                        "provider_id": "provider-api",
                        "model_id": "gpt-4o-mini",
                        "destination": "exact_api_provider_model",
                        "destination_sha256": original_digest,
                    },
                },
            },
        }
        changed_provider = Mock(
            provider_type=ProviderType.API,
            enabled=True,
            capabilities=("chat", "text-generation", "vision", "image-input"),
            configuration={
                "vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini",
                "body": {"model": "gpt-4o-mini"},
            },
            endpoint="https://other.example.test/v1/chat/completions",
        )
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "request_id": self.request_id,
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_operation_id": self.operation_id,
                "provider": "provider-api",
                "computer_use_model_id": "gpt-4o-mini",
            }),
            patch.object(approval_api.container.provider_registry, "get", return_value=changed_provider),
            patch.object(approval_api.visual_evidence_store, "get_metadata") as get_metadata,
            patch.object(
                approval_api.ApiVisionInferenceService,
                "generate",
                new_callable=AsyncMock,
            ) as generate,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/vision-inference",
                json={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "evidence_ref": "evidence-1",
                    "prompt": "Describe the approved view.",
                },
            )

        self.assertEqual(
            response.json()["status"],
            "api_vision_destination_changed_or_model_not_supported",
        )
        get_metadata.assert_not_called()
        generate.assert_not_awaited()

    def test_api_image_inference_rejects_inactive_request_before_provider_or_evidence_access(self):
        destination_digest = approval_api._api_destination_digest(
            "provider-api",
            "gpt-4o-mini",
            "openai_chat_completions",
            "https://api.example.test/v1/chat/completions",
        )
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 120,
                },
                "visual_observation": {
                    "desktop_consent": {
                        "granted": True,
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                    },
                    "api_model_consent": {
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                        "approved_proposal_digest": self.digest,
                        "provider_id": "provider-api",
                        "model_id": "gpt-4o-mini",
                        "destination": "exact_api_provider_model",
                        "destination_sha256": destination_digest,
                    },
                },
            },
        }
        inactive_statuses = (
            "created",
            "queued",
            "running",
            "completed",
            "failed",
            "cancelled",
        )

        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.provider_registry, "get") as get_provider,
            patch.object(approval_api.visual_evidence_store, "get_metadata") as get_metadata,
            patch.object(approval_api.visual_evidence_store, "get") as get_evidence,
            patch.object(
                approval_api.ApiVisionInferenceService,
                "generate",
                new_callable=AsyncMock,
            ) as generate,
        ):
            for status in inactive_statuses:
                with self.subTest(request_status=status):
                    get_provider.reset_mock()
                    get_metadata.reset_mock()
                    get_evidence.reset_mock()
                    generate.reset_mock()
                    with patch.object(
                        approval_api.container.request_manager,
                        "get",
                        return_value={
                            "request_id": self.request_id,
                            "status": status,
                            "computer_use_enabled": True,
                            "computer_use_operation_id": self.operation_id,
                            "provider": "provider-api",
                            "computer_use_model_id": "gpt-4o-mini",
                        },
                    ):
                        response = self.client.post(
                            f"/api/v1/computer-use/operations/{self.operation_id}/vision-inference",
                            json={
                                "request_id": self.request_id,
                                "conversation_id": self.conversation_id,
                                "approval_id": self.approval_id,
                                "digest": self.digest,
                                "evidence_ref": "evidence-1",
                                "prompt": "Describe the approved view.",
                            },
                        )

                    self.assertEqual(
                        response.json()["status"],
                        "computer_use_session_not_active",
                    )
                    get_provider.assert_not_called()
                    get_metadata.assert_not_called()
                    get_evidence.assert_not_called()
                    generate.assert_not_awaited()


    def test_api_image_inference_rejects_expired_operation_before_provider_or_evidence_access(self):
        destination_digest = approval_api._api_destination_digest(
            "provider-api", "gpt-4o-mini", "openai_chat_completions",
            "https://api.example.test/v1/chat/completions",
        )
        operation = {
            "operation_id": self.operation_id, "request_id": self.request_id,
            "conversation_id": self.conversation_id, "provider_id": "provider-api",
            "model_id": "gpt-4o-mini", "approval_id": self.approval_id,
            "operation_digest": self.digest, "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": (datetime.now(UTC) - timedelta(seconds=180)).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 60},
                "visual_observation": {
                    "desktop_consent": {"granted": True, "operation_id": self.operation_id,
                        "request_id": self.request_id, "conversation_id": self.conversation_id},
                    "api_model_consent": {"granted": True, "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id, "request_id": self.request_id,
                        "conversation_id": self.conversation_id, "approved_proposal_digest": self.digest,
                        "provider_id": "provider-api", "model_id": "gpt-4o-mini",
                        "destination": "exact_api_provider_model", "destination_sha256": destination_digest},
                },
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "request_id": self.request_id, "status": "awaiting_computer_use",
                "computer_use_enabled": True, "computer_use_operation_id": self.operation_id,
                "provider": "provider-api", "computer_use_model_id": "gpt-4o-mini",
            }),
            patch.object(approval_api.container.provider_registry, "get") as get_provider,
            patch.object(approval_api.visual_evidence_store, "get_metadata") as get_metadata,
            patch.object(approval_api.visual_evidence_store, "get") as get_evidence,
            patch.object(approval_api.ApiVisionInferenceService, "generate", new_callable=AsyncMock) as generate,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/vision-inference",
                json={"request_id": self.request_id, "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id, "digest": self.digest,
                    "evidence_ref": "evidence-1", "prompt": "Describe the approved view."},
            )
        self.assertEqual(response.json()["status"], "operation_deadline_expired")
        get_provider.assert_not_called()
        get_metadata.assert_not_called()
        get_evidence.assert_not_called()
        generate.assert_not_awaited()

    def test_api_image_inference_rechecks_request_before_remote_image_disclosure(self):
        destination_digest = approval_api._api_destination_digest(
            "provider-api", "gpt-4o-mini", "openai_chat_completions",
            "https://api.example.test/v1/chat/completions",
        )
        operation = {
            "operation_id": self.operation_id, "request_id": self.request_id,
            "conversation_id": self.conversation_id, "provider_id": "provider-api",
            "model_id": "gpt-4o-mini", "approval_id": self.approval_id,
            "operation_digest": self.digest, "decision_request_digest": self.digest,
            "status": "approved", "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {
                    "desktop_consent": {"granted": True, "operation_id": self.operation_id,
                        "request_id": self.request_id, "conversation_id": self.conversation_id},
                    "api_model_consent": {"granted": True, "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id, "request_id": self.request_id,
                        "conversation_id": self.conversation_id, "approved_proposal_digest": self.digest,
                        "provider_id": "provider-api", "model_id": "gpt-4o-mini",
                        "destination": "exact_api_provider_model", "destination_sha256": destination_digest},
                },
            },
        }
        provider = Mock(
            provider_type=ProviderType.API, enabled=True,
            configuration={"vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini", "body": {"model": "gpt-4o-mini"}},
            endpoint="https://api.example.test/v1/chat/completions",
        )
        active = {"request_id": self.request_id, "status": "awaiting_computer_use",
            "computer_use_enabled": True, "computer_use_operation_id": self.operation_id,
            "provider": "provider-api", "computer_use_model_id": "gpt-4o-mini"}
        cancelled = {**active, "status": "cancelled"}
        image = b"operation-owned-image"
        with (
            patch.object(approval_api.approval_store, "get_operation",
                side_effect=[operation, operation]),
            patch.object(approval_api.conversation_store, "find_request_conversation",
                return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get",
                side_effect=[active, active, cancelled]),
            patch.object(approval_api.container.provider_registry, "get", return_value=provider),
            patch.object(approval_api.visual_evidence_store, "get_metadata",
                return_value={"application_id": "com.example.editor"}) as get_metadata,
            patch.object(approval_api.visual_evidence_store, "get", return_value=image) as get_evidence,
            patch.object(approval_api.container.provider_credential_resolver, "resolve",
                return_value=Mock(values={"Authorization": "Bearer test"})) as resolve_credentials,
            patch.object(approval_api.ApiVisionInferenceService, "generate", new_callable=AsyncMock) as generate,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/vision-inference",
                json={"request_id": self.request_id, "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id, "digest": self.digest,
                    "evidence_ref": "evidence-1", "prompt": "Describe the approved view."},
            )
        self.assertEqual(response.json()["status"], "computer_use_session_not_active")
        get_metadata.assert_called_once()
        get_evidence.assert_called_once()
        resolve_credentials.assert_called_once_with(provider)
        generate.assert_not_awaited()

    def test_api_image_inference_sends_only_bound_evidence_to_exact_consented_destination(self):
        destination_digest = approval_api._api_destination_digest(
            "provider-api", "gpt-4o-mini", "openai_chat_completions",
            "https://api.example.test/v1/chat/completions",
        )
        operation = {
            "operation_id": self.operation_id, "request_id": self.request_id,
            "conversation_id": self.conversation_id, "provider_id": "provider-api",
            "model_id": "gpt-4o-mini", "approval_id": self.approval_id,
            "operation_digest": self.digest, "decision_request_digest": self.digest,
            "status": "approved", "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {
                    "desktop_consent": {"granted": True, "operation_id": self.operation_id,
                        "request_id": self.request_id, "conversation_id": self.conversation_id},
                    "api_model_consent": {"granted": True, "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id, "request_id": self.request_id,
                        "conversation_id": self.conversation_id, "approved_proposal_digest": self.digest,
                        "provider_id": "provider-api", "model_id": "gpt-4o-mini",
                        "destination": "exact_api_provider_model", "destination_sha256": destination_digest},
                },
            },
        }
        provider = Mock(
            provider_type=ProviderType.API, enabled=True,
            configuration={"vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini", "body": {"model": "gpt-4o-mini"}},
            endpoint="https://api.example.test/v1/chat/completions",
        )
        active = {"request_id": self.request_id, "status": "awaiting_computer_use",
            "computer_use_enabled": True, "computer_use_operation_id": self.operation_id,
            "provider": "provider-api", "computer_use_model_id": "gpt-4o-mini"}
        image = b"operation-owned-image"
        with (
            patch.object(approval_api.approval_store, "get_operation",
                side_effect=[operation, operation]),
            patch.object(approval_api.conversation_store, "find_request_conversation",
                return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get",
                side_effect=[active, active, active]),
            patch.object(approval_api.container.provider_registry, "get", return_value=provider),
            patch.object(approval_api.visual_evidence_store, "get_metadata",
                return_value={"application_id": "com.example.editor"}),
            patch.object(approval_api.visual_evidence_store, "get", return_value=image),
            patch.object(approval_api.container.provider_credential_resolver, "resolve",
                return_value=Mock(values={"Authorization": "Bearer test"})),
            patch.object(approval_api.ApiVisionInferenceService, "generate", new_callable=AsyncMock,
                return_value={"model_id": "gpt-4o-mini", "response": "visible control"}) as generate,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/vision-inference",
                json={"request_id": self.request_id, "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id, "digest": self.digest,
                    "evidence_ref": "evidence-1", "prompt": "Describe the approved view."},
            )
        self.assertEqual(response.json(), {
            "success": True, "model_id": "gpt-4o-mini", "response": "visible control",
        })
        generate.assert_awaited_once_with(
            protocol="openai_chat_completions", model_id="gpt-4o-mini",
            endpoint="https://api.example.test/v1/chat/completions",
            credentials={"Authorization": "Bearer test"},
            prompt="Describe the approved view.", image=image, media_type="image/png",
        )

    def test_api_computer_use_inference_uses_exact_configured_provider_and_advances_session(self):
        state = {
            "request_id": self.request_id,
            "status": "created",
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_model_id": "gpt-4o-mini",
            "prompt": "Return one bounded proposal.",
        }

        class RequestManager:
            def __init__(self, request_id):
                self.request_id = request_id

            def get(self, request_id):
                return dict(state) if request_id == self.request_id else None

            def update_status(self, request_id, status):
                if request_id != self.request_id:
                    return False
                state["status"] = status
                return True

        provider = Mock(
            provider_type=ProviderType.API,
            enabled=True,
            capabilities=("chat", "text-generation", "vision", "image-input"),
            configuration={
                "vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini",
                "body": {"model": "gpt-4o-mini"},
            },
            endpoint="https://api.example.test/v1/chat/completions",
        )
        with (
            patch.object(approval_api.conversation_store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(
                approval_api.container,
                "request_manager",
                RequestManager(self.request_id),
            ),
            patch.object(approval_api.container.provider_registry, "get", return_value=provider),
            patch.object(
                approval_api.container.provider_credential_resolver,
                "resolve",
                return_value=Mock(values={"Authorization": "Bearer test"}),
            ),
            patch.object(
                approval_api.ApiVisionInferenceService,
                "generate_text",
                new_callable=AsyncMock,
                return_value={"model_id": "gpt-4o-mini", "response": '{"type":"computer_use_operation"}'},
            ) as generate_text,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/api-inference",
                json={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "provider_id": "provider-api",
                    "model_id": "gpt-4o-mini",
                    "prompt": "Return one bounded proposal.",
                },
            )

        self.assertTrue(response.json()["success"])
        self.assertEqual(state["status"], "awaiting_computer_use")
        generate_text.assert_awaited_once()
        self.assertEqual(generate_text.call_args.kwargs["protocol"], "openai_chat_completions")
        self.assertEqual(generate_text.call_args.kwargs["model_id"], "gpt-4o-mini")

    def test_api_computer_use_inference_rejects_unconfigured_model_before_network(self):
        state = {
            "request_id": self.request_id,
            "status": "created",
            "computer_use_enabled": True,
            "provider": "provider-api",
            "computer_use_model_id": "gpt-4o",
            "prompt": "prompt",
        }
        provider = Mock(
            provider_type=ProviderType.API,
            enabled=True,
            capabilities=("chat", "text-generation", "vision", "image-input"),
            configuration={
                "vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini",
            },
            endpoint="https://api.example.test/v1/chat/completions",
        )
        with (
            patch.object(approval_api.conversation_store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value=state),
            patch.object(approval_api.container.provider_registry, "get", return_value=provider),
            patch.object(approval_api.ApiVisionInferenceService, "generate_text", new_callable=AsyncMock) as generate_text,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/api-inference",
                json={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "provider_id": "provider-api",
                    "model_id": "gpt-4o",
                    "prompt": "prompt",
                },
            )

        self.assertEqual(response.json()["status"], "api_provider_or_model_not_supported")
        generate_text.assert_not_awaited()

    def test_api_text_target_resolution_uses_bound_operation_without_image_consent(self):
        operation = {
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "approval_id": self.approval_id,
            "operation_digest": self.digest,
            "provider_id": "provider-api",
            "model_id": "gpt-4o-mini",
            "status": "approved",
        }
        provider = Mock(
            provider_type=ProviderType.API,
            enabled=True,
            capabilities=("chat", "text-generation"),
            configuration={
                "vision_protocol": "openai_chat_completions",
                "model_id": "gpt-4o-mini",
                "body": {"model": "gpt-4o-mini"},
            },
            endpoint="https://api.example.test/v1/chat/completions",
        )
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "request_id": self.request_id,
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_operation_id": self.operation_id,
                "provider": "provider-api",
                "computer_use_model_id": "gpt-4o-mini",
            }),
            patch.object(approval_api.container.provider_registry, "get", return_value=provider),
            patch.object(
                approval_api.container.provider_credential_resolver,
                "resolve",
                return_value=Mock(values={"Authorization": "Bearer test"}),
            ),
            patch.object(
                approval_api.ApiVisionInferenceService,
                "generate_text",
                new_callable=AsyncMock,
                return_value={"model_id": "gpt-4o-mini", "response": '{"parameters":{}}'},
            ) as generate_text,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/text-inference",
                json={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "approval_id": self.approval_id,
                    "digest": self.digest,
                    "prompt": "Resolve the exact AX target.",
                },
            )

        self.assertTrue(response.json()["success"])
        self.assertEqual(generate_text.call_args.kwargs["prompt"], "Resolve the exact AX target.")
        self.assertNotIn("image", generate_text.call_args.kwargs)

    def test_action_admission_constructs_fixed_backend_action_envelope(self):
        admitted = OperationActionAdmissionResult(
            True,
            "admitted",
            action={"action_id": self.action_id, "status": "admitted"},
        )
        with patch.object(
            approval_api, "admit_operation_action", return_value=admitted
        ) as admit:
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/actions",
                json=self.admission_payload,
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "admitted")
        self.assertEqual(response.json()["action"]["action_id"], self.action_id)
        action = admit.call_args.args[0]
        self.assertIsInstance(action, ActionRequest)
        self.assertEqual(action.name, "computer_use")
        self.assertEqual(action.request_id, self.request_id)
        self.assertEqual(
            action.parameters,
            {
                "action": "launch_application",
                "parameters": {"application": "Calculator"},
                "timeout_seconds": 30,
                "destructive": False,
                "confirmation_required": False,
            },
        )
        self.assertEqual(admit.call_args.kwargs["operation_id"], self.operation_id)
        self.assertEqual(admit.call_args.kwargs["expected_digest"], self.digest)

    def test_action_execution_passes_exact_durable_identity_to_use_case(self):
        executor = _FakeActionExecutor()
        with patch.object(approval_api, "operation_action_execution_use_case", executor):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/actions/{self.action_id}/execute",
                json=self.identity_payload,
            )
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["status"], "succeeded")
        self.assertEqual(
            executor.request,
            OperationActionExecutionRequest(
                operation_id=self.operation_id,
                action_id=self.action_id,
                approval_id=self.approval_id,
                expected_operation_digest=self.digest,
                request_id=self.request_id,
                conversation_id=self.conversation_id,
            ),
        )


    def test_terminal_finalization_passes_exact_operation_identity(self):
        verifier = _FakeTerminalVerifier()
        with patch.object(approval_api, "operation_terminal_verification_use_case", verifier):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/finalize",
                json={
                    "conversation_id": self.conversation_id,
                    "request_id": self.request_id,
                    "digest": self.digest,
                },
            )
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["status"], "succeeded")
        self.assertEqual(
            verifier.request,
            OperationTerminalVerificationRequest(
                operation_id=self.operation_id,
                expected_operation_digest=self.digest,
                request_id=self.request_id,
                conversation_id=self.conversation_id,
            ),
        )

    def test_operation_action_routes_require_local_desktop_authentication(self):
        response = self.unauthenticated_client.post(
            f"/api/v1/computer-use/operations/{self.operation_id}/actions",
            json=self.admission_payload,
        )
        self.assertEqual(response.status_code, 401)


    def test_dual_observation_keeps_ax_and_visual_results_independent_and_hides_image_bytes(self):
        import base64
        from datetime import datetime

        image = b"\x89PNG\r\n\x1a\n" + b"private-image-payload"
        consent = {
            "schema_version": 1,
            "granted": True,
            "source": "authenticated_desktop_decision",
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "approved_proposal_digest": self.digest,
            "target_application_id": "com.example.editor",
            "capture_mode": "one_shot",
            "max_frames": 1,
            "retention_seconds": 30,
        }
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "executing",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {"desktop_consent": consent},
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_operation_id": self.operation_id,
            }),
            patch.object(approval_api.MacOSAccessibilityObserver, "observe", return_value={
                "status": "unsupported", "application_id": "com.example.editor",
                "window_id": None, "observed_at": None, "process_id": None,
                "process_instance_id": None, "text": "", "elements": [],
            }),
            patch.object(approval_api.visual_evidence_store, "put", return_value={
                "reference": "visual-ref", "sha256": "1" * 64,
                "window_id": 42,
                "window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
                "observed_at": datetime.now(UTC).isoformat(),
                "expires_at": datetime.now(UTC).isoformat(),
            }) as put,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/observations",
                json={
                    **self.identity_payload,
                    "ax_requested": True,
                    "visual_capture_status": "complete",
                    "visual_image_base64": base64.b64encode(image).decode("ascii"),
                    "visual_window_id": 42,
                    "visual_window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
                },
            )
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["ax"]["status"], "unavailable")
        self.assertEqual(response.json()["visual"]["status"], "complete")
        self.assertEqual(response.json()["visual"]["reference"], "visual-ref")
        self.assertEqual(put.call_args.args[0], image)
        self.assertEqual(put.call_args.kwargs["window_id"], 42)
        self.assertEqual(put.call_args.kwargs["window_frame"], {
            "x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0,
        })
        self.assertNotIn("private-image-payload", response.text)
        self.assertNotIn("visual_image_base64", response.json())

    def test_backend_consumes_visual_capture_attempt_after_native_failure(self):
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 120,
                },
                "visual_observation": {
                    "desktop_consent": {
                        "schema_version": 1,
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": self.operation_id,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                        "approved_proposal_digest": self.digest,
                        "target_application_id": "com.example.editor",
                        "capture_mode": "one_shot",
                        "max_frames": 1,
                        "retention_seconds": 30,
                    },
                },
            },
        }
        request_state = {
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "computer_use_operation_id": self.operation_id,
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(approval_api.container.request_manager, "get", return_value=request_state),
        ):
            first = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/observations",
                json={
                    **self.identity_payload,
                    "ax_requested": False,
                    "visual_capture_status": "unavailable",
                },
            )
            second = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/observations",
                json={
                    **self.identity_payload,
                    "ax_requested": False,
                    "visual_capture_status": "unavailable",
                },
            )

        self.assertTrue(first.json()["success"])
        self.assertEqual(first.json()["visual"]["status"], "unavailable")
        self.assertTrue(second.json()["success"])
        self.assertEqual(second.json()["visual"]["status"], "failed")
        self.assertEqual(
            second.json()["visual"]["reason"],
            "visual_capture_attempt_already_consumed",
        )

    def test_visual_capture_rejects_consent_bound_to_another_operation(self):
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 120,
                },
                "visual_observation": {
                    "desktop_consent": {
                        "schema_version": 1,
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": "x" * 32,
                        "request_id": self.request_id,
                        "conversation_id": self.conversation_id,
                        "approved_proposal_digest": self.digest,
                        "target_application_id": "com.example.editor",
                        "capture_mode": "one_shot",
                        "max_frames": 1,
                        "retention_seconds": 30,
                    },
                },
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(
                approval_api.container.request_manager,
                "get",
                return_value={
                    "status": "awaiting_computer_use",
                    "computer_use_enabled": True,
                    "computer_use_operation_id": self.operation_id,
                },
            ),
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/observations",
                json={
                    **self.identity_payload,
                    "ax_requested": False,
                    "visual_capture_status": "unavailable",
                },
            )

        self.assertEqual(
            response.json()["status"],
            "visual_capture_consent_scope_mismatch",
        )
        self.assertTrue(
            approval_api.visual_evidence_store.claim_capture_attempt(
                operation_id=self.operation_id,
                approval_id=self.approval_id,
                request_id=self.request_id,
                conversation_id=self.conversation_id,
                operation_digest=self.digest,
                application_id="com.example.editor",
                retention_seconds=30,
            )
        )

    def test_visual_bytes_are_rejected_without_backend_verified_consent(self):
        import base64
        from datetime import datetime

        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {},
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "status": "awaiting_computer_use", "computer_use_enabled": True,
                "computer_use_operation_id": self.operation_id,
            }),
            patch.object(approval_api.visual_evidence_store, "put") as put,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/observations",
                json={
                    **self.identity_payload,
                    "visual_capture_status": "complete",
                    "visual_image_base64": base64.b64encode(b"image").decode("ascii"),
                    "visual_window_id": 42,
                    "visual_window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
                },
            )
        self.assertEqual(response.json()["status"], "visual_capture_consent_missing")
        put.assert_not_called()


    def test_visual_capture_failure_does_not_erase_successful_ax_observation(self):
        from datetime import datetime

        consent = {
            "schema_version": 1,
            "granted": True,
            "source": "authenticated_desktop_decision",
            "operation_id": self.operation_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "approved_proposal_digest": self.digest,
            "target_application_id": "com.example.editor",
            "capture_mode": "one_shot",
            "max_frames": 1,
            "retention_seconds": 30,
        }
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "decision_request_digest": self.digest,
            "status": "executing",
            "created_at": datetime.now(UTC).isoformat(),
            "envelope": {
                "scope": {"application_targets": ["com.example.editor"], "deadline_seconds": 120},
                "visual_observation": {"desktop_consent": consent},
            },
        }
        with (
            patch.object(approval_api.approval_store, "get_operation", return_value=operation),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "status": "awaiting_computer_use", "computer_use_enabled": True,
                "computer_use_operation_id": self.operation_id,
            }),
            patch.object(approval_api.MacOSAccessibilityObserver, "observe", return_value={
                "status": "complete", "application_id": "com.example.editor",
                "window_id": "Main", "observed_at": datetime.now(UTC).isoformat(),
                "process_id": 123, "process_instance_id": "instance-1",
                "text": "Local AX text", "elements": [{"element_id": "e1"}],
            }),
            patch.object(approval_api.container.computer_use_observation_registry, "register", return_value="ax-ref"),
        ):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/observations",
                json={
                    **self.identity_payload,
                    "visual_capture_status": "unavailable",
                },
            )
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["ax"]["status"], "complete")
        self.assertEqual(body["ax"]["reference"], "ax-ref")
        self.assertEqual(body["ax"]["text"], "Local AX text")
        self.assertEqual(body["visual"]["status"], "unavailable")



    def test_session_completion_uses_backend_evidence_before_request_commit(self):
        from types import SimpleNamespace

        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "computer_use_enabled": True,
            "status": "awaiting_computer_use",
        }
        session = {
            "session_id": "1" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
        }
        prepared = SimpleNamespace(
            status="prepared",
            reason="task_completion_attestation_persisted",
        )
        with (
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(
                approval_api.container.request_manager,
                "get",
                side_effect=[request_state, {**request_state, "status": "completed"}],
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value=session,
            ),
            patch.object(
                approval_api.container.computer_use_task_completion_finalizer,
                "prepare",
                return_value=prepared,
            ) as prepare,
            patch.object(
                approval_api,
                "run_in_threadpool",
                new=AsyncMock(return_value=prepared),
            ) as run_capture,
            patch.object(
                approval_api.container.request_manager,
                "set_response",
                return_value=True,
            ) as set_response,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/complete",
                json={"conversation_id": self.conversation_id},
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["status"], "completed")
        run_capture.assert_awaited_once()
        self.assertIs(run_capture.await_args.args[0], prepare)
        self.assertEqual(
            run_capture.await_args.kwargs,
            {"session_id": session["session_id"], "request_id": self.request_id},
        )
        set_response.assert_called_once_with(
            self.request_id,
            {
                "success": True,
                "status": "completed",
                "reason": "computer_use_task_completion_verified",
            },
            completion_prepared=True,
        )


    def test_session_completion_does_not_claim_success_when_request_commit_fails(self):
        from types import SimpleNamespace

        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "computer_use_enabled": True,
            "status": "awaiting_computer_use",
        }
        session = {
            "session_id": "4" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
        }
        prepared = SimpleNamespace(status="prepared", reason="attestation_persisted")
        with (
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(
                approval_api.container.request_manager,
                "get",
                side_effect=[request_state, {**request_state, "status": "failed"}],
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value=session,
            ),
            patch.object(
                approval_api,
                "run_in_threadpool",
                new=AsyncMock(return_value=prepared),
            ),
            patch.object(
                approval_api.container.request_manager,
                "set_response",
                return_value=True,
            ),
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/complete",
                json={"conversation_id": self.conversation_id},
            )

        self.assertEqual(response.json(), {
            "success": False,
            "status": "task_completion_commit_rejected",
        })

    def test_session_completion_unverified_evidence_keeps_request_open(self):
        from types import SimpleNamespace

        request_state = {
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "computer_use_enabled": True,
            "status": "awaiting_computer_use",
        }
        session = {
            "session_id": "2" * 32,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
        }
        unverified = SimpleNamespace(
            status="unverified",
            reason="task_postcondition_not_satisfied",
        )
        with (
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(
                approval_api.container.request_manager,
                "get",
                return_value=request_state,
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value=session,
            ),
            patch.object(
                approval_api,
                "run_in_threadpool",
                new=AsyncMock(return_value=unverified),
            ),
            patch.object(
                approval_api.container.request_manager,
                "set_response",
            ) as set_response,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/complete",
                json={"conversation_id": self.conversation_id},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "success": False,
            "status": "task_completion_unverified",
            "reason": "task_postcondition_not_satisfied",
        })
        set_response.assert_not_called()

    def test_session_completion_rejects_non_awaiting_request_before_evidence_capture(self):
        with (
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(
                approval_api.container.request_manager,
                "get",
                return_value={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "computer_use_enabled": True,
                    "status": "completed",
                },
            ),
            patch.object(
                approval_api.container.computer_use_task_completion_finalizer,
                "prepare",
            ) as prepare,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/complete",
                json={"conversation_id": self.conversation_id},
            )

        self.assertEqual(response.json(), {
            "success": False,
            "status": "request_not_awaiting_computer_use",
        })
        prepare.assert_not_called()

    def test_session_completion_rejects_mismatched_session_before_evidence_capture(self):
        with (
            patch.object(
                approval_api.conversation_store,
                "find_request_conversation",
                return_value=self.conversation_id,
            ),
            patch.object(
                approval_api.container.request_manager,
                "get",
                return_value={
                    "request_id": self.request_id,
                    "conversation_id": self.conversation_id,
                    "computer_use_enabled": True,
                    "status": "awaiting_computer_use",
                },
            ),
            patch.object(
                approval_api.container.computer_use_session_store,
                "find_by_request",
                return_value={
                    "session_id": "3" * 32,
                    "request_id": self.request_id,
                    "conversation_id": "9" * 32,
                },
            ),
            patch.object(
                approval_api.container.computer_use_task_completion_finalizer,
                "prepare",
            ) as prepare,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/sessions/{self.request_id}/complete",
                json={"conversation_id": self.conversation_id},
            )

        self.assertEqual(response.json(), {
            "success": False,
            "status": "task_session_identity_mismatch",
        })
        prepare.assert_not_called()



if __name__ == "__main__":
    unittest.main()
