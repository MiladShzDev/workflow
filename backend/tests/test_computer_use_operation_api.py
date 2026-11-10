import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.actions.models import ActionRequest
from agent.computer_use.operation_action_admission import OperationActionAdmissionResult
from agent.computer_use.operation_action_execution import (
    OperationActionExecutionRequest,
    OperationActionExecutionResult,
    OperationActionExecutionStatus,
)
from agent.computer_use.operation_terminal_verification import (
    OperationTerminalVerificationRequest,
    OperationTerminalVerificationResult,
    OperationTerminalVerificationStatus,
)
from api import computer_use_approvals as approval_api
from api import local_client_auth


class _FakeActionExecutor:
    enabled = True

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
    enabled = True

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

    def test_action_admission_constructs_fixed_backend_action_envelope(self):
        admitted = OperationActionAdmissionResult(
            True,
            "admitted",
            action={"action_id": self.action_id, "status": "admitted"},
        )
        with patch.object(
            approval_api, "operation_action_execution_use_case",
            type("Enabled", (), {"enabled": True})(),
        ), patch.object(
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

    def test_action_admission_is_not_created_when_execution_gate_is_disabled(self):
        with patch.object(
            approval_api, "operation_action_execution_use_case",
            type("Disabled", (), {"enabled": False})(),
        ), patch.object(approval_api, "admit_operation_action") as admit:
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/actions",
                json=self.admission_payload,
            )
        self.assertEqual(response.json()["status"], "disabled")
        admit.assert_not_called()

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


    def test_action_execution_is_not_invoked_when_execution_gate_is_disabled(self):
        executor = _FakeActionExecutor()
        executor.enabled = False
        with patch.object(approval_api, "operation_action_execution_use_case", executor):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/actions/{self.action_id}/execute",
                json=self.identity_payload,
            )
        self.assertEqual(response.json()["status"], "disabled")
        self.assertIsNone(executor.request)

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

    def test_terminal_finalization_is_disabled_with_the_verifier_gate(self):
        verifier = _FakeTerminalVerifier()
        verifier.enabled = False
        with patch.object(approval_api, "operation_terminal_verification_use_case", verifier):
            response = self.client.post(
                f"/api/v1/computer-use/operations/{self.operation_id}/finalize",
                json={
                    "conversation_id": self.conversation_id,
                    "request_id": self.request_id,
                    "digest": self.digest,
                },
            )
        self.assertEqual(response.json()["status"], "disabled")
        self.assertIsNone(verifier.request)

    def test_operation_action_routes_require_local_desktop_authentication(self):
        response = self.unauthenticated_client.post(
            f"/api/v1/computer-use/operations/{self.operation_id}/actions",
            json=self.admission_payload,
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
