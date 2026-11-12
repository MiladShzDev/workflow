import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.actions.models import ActionRequest
from agent.computer_use.operation_action_admission import OperationActionAdmissionResult
from agent.computer_use.operation_content_preview import OperationContentPreviewResolver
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
        from datetime import datetime, timezone

        image = b"\x89PNG\r\n\x1a\n" + b"private-image-payload"
        consent = {
            "granted": True,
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
            "status": "executing",
            "created_at": datetime.now(timezone.utc).isoformat(),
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
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "expires_at": datetime.now(timezone.utc).isoformat(),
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

    def test_visual_bytes_are_rejected_without_backend_verified_consent(self):
        import base64
        from datetime import datetime, timezone

        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "status": "approved",
            "created_at": datetime.now(timezone.utc).isoformat(),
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
        from datetime import datetime, timezone

        consent = {
            "granted": True,
            "target_application_id": "com.example.editor",
            "capture_mode": "one_shot",
            "max_frames": 1,
        }
        operation = {
            "operation_id": self.operation_id,
            "approval_id": self.approval_id,
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "operation_digest": self.digest,
            "status": "executing",
            "created_at": datetime.now(timezone.utc).isoformat(),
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
                "window_id": "Main", "observed_at": datetime.now(timezone.utc).isoformat(),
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


if __name__ == "__main__":
    unittest.main()
