import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.computer_use.approval_store import ComputerUseApprovalStore
from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
from agent.computer_use.payload_store import ComputerUsePayloadStore
from api import computer_use_approvals as approval_api
from api import local_client_auth
from api import task as task_api


class ComputerUseApprovalApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUseApprovalStore(self.temp.name)
        self.app = FastAPI()
        self.app.include_router(approval_api.router)
        self.auth_token = "a" * 64
        self.auth_environment = patch.object(local_client_auth, "_LOCAL_CLIENT_TOKEN", self.auth_token)
        self.auth_environment.start()
        self.addCleanup(self.auth_environment.stop)
        self.client = TestClient(self.app, headers={"Authorization": "Bearer " + self.auth_token})
        self.unauthenticated_client = TestClient(self.app)
        self.conversation_id = "a" * 32
        self.payload = {
            "schema_version": 1,
            "computer_use_enabled": True,
            "conversation_id": self.conversation_id,
            "request_id": "local-request-1",
            "provider_id": "provider-local",
            "model_id": "model.gguf",
            "action": "focus_application",
            "parameters": {"application": "TextEdit"},
            "timeout_seconds": 30,
            "destructive": False,
            "idempotency_key": "local-request-1-action-1",
        }

    def tearDown(self):
        self.temp.cleanup()

    def _patch_dependencies(self):
        return (
            patch.object(approval_api, "approval_store", self.store),
            patch.object(approval_api.conversation_store, "get", return_value={"conversation_id": self.conversation_id}),
            patch.object(approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id),
            patch.object(approval_api.container.request_manager, "get", return_value={
                "request_id": self.payload["request_id"],
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": self.payload["provider_id"],
                "computer_use_model_id": self.payload["model_id"],
                "prompt": "User: focus TextEdit",
            }),
            patch.object(approval_api.container.computer_use_engine, "validate_proposal_request", return_value=None),
        )

    def test_complete_session_closes_only_an_idle_owned_computer_use_request(self):
        with patch.object(
            approval_api, "approval_store", self.store,
        ), patch.object(
            approval_api.conversation_store,
            "find_request_conversation",
            return_value=self.conversation_id,
        ), patch.object(
            approval_api.container.request_manager,
            "complete_computer_use_session",
            return_value=True,
        ) as complete_session:
            response = self.client.post(
                "/api/v1/computer-use/sessions/local-request-1/complete",
                json={"conversation_id": self.conversation_id},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True, "status": "completed"})
        complete_session.assert_called_once_with("local-request-1")

    def test_complete_session_refuses_to_close_while_an_action_is_admitted(self):
        with patch.object(
            approval_api, "approval_store", self.store,
        ), patch.object(
            approval_api.conversation_store,
            "find_request_conversation",
            return_value=self.conversation_id,
        ), patch.object(
            approval_api.container.request_manager,
            "complete_computer_use_session",
            return_value=False,
        ) as complete_session:
            response = self.client.post(
                "/api/v1/computer-use/sessions/local-request-1/complete",
                json={"conversation_id": self.conversation_id},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "session_not_idle")
        complete_session.assert_called_once_with("local-request-1")

    def test_computer_use_api_rejects_missing_or_invalid_bearer_token(self):
        response = self.unauthenticated_client.get(
            "/api/v1/computer-use/proposals",
            params={"conversation_id": self.conversation_id},
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"]["code"], "LOCAL_CLIENT_UNAUTHORIZED")

        invalid = TestClient(
            self.app,
            headers={"Authorization": "Bearer " + "b" * 64},
        ).get(
            "/api/v1/computer-use/proposals",
            params={"conversation_id": self.conversation_id},
        )
        self.assertEqual(invalid.status_code, 401)

    def test_computer_use_api_fails_closed_when_auth_is_not_configured(self):
        with patch.object(local_client_auth, "_LOCAL_CLIENT_TOKEN", "invalid"):
            response = self.client.get(
                "/api/v1/computer-use/proposals",
                params={"conversation_id": self.conversation_id},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "LOCAL_CLIENT_AUTH_NOT_CONFIGURED")

    def test_create_and_decide_are_review_only_while_runtime_gate_is_enabled(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        created = self.client.post("/api/v1/computer-use/proposals", json=self.payload)
        self.assertEqual(created.status_code, 201)
        body = created.json()
        self.assertTrue(body["success"])
        self.assertIs(body["execution_enabled"], approval_api._execution_enabled())
        proposal = body["proposal"]
        self.assertEqual(proposal["status"], "pending_approval")

        decided = self.client.post(
            f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/decision",
            json={
                "conversation_id": self.conversation_id,
                "digest": proposal["digest"],
                "decision": "approved",
            },
        )
        self.assertEqual(decided.status_code, 200)
        self.assertEqual(decided.json()["proposal"]["status"], "approved")
        self.assertIs(decided.json()["execution_enabled"], approval_api._execution_enabled())

    def test_global_discovery_canonicalizes_legacy_targeted_observation(self):
        prompt = (
            "User: فقط فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده آن‌ها را "
            "با استفاده از مشاهده متنی macOS Accessibility ارائه کن. هیچ برنامه‌ای را باز یا "
            "فعال نکن، کلیک یا تایپ نکن و هیچ اسکرین‌شات یا محتوای تصویری دریافت یا ارسال نکن."
        )
        response = self._post_intent_bound_action(
            "observe_ui_text", {"application_id": "com.apple.textedit"}, prompt
        )
        self.assertEqual(response.status_code, 201)
        proposal = response.json()["proposal"]
        self.assertEqual(proposal["action"], "observe_running_applications")
        self.assertEqual(proposal["parameters"], {})

    def test_global_discovery_rejects_model_selected_window_and_unrequested_scope(self):
        prompt = (
            "User: فقط فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده آن‌ها را "
            "با استفاده از مشاهده متنی macOS Accessibility ارائه کن."
        )
        response = self._post_intent_bound_action(
            "observe_ui_text",
            {"application_id": "com.apple.textedit", "window_id": "Document"},
            prompt,
        )
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(
            response.json()["reason"],
            "running_application_discovery_proposal_shape_invalid",
        )
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_direct_running_application_discovery_accepts_explicit_global_intent(self):
        prompt = (
            "User: فقط فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده آن‌ها را "
            "با استفاده از مشاهده متنی macOS Accessibility ارائه کن."
        )
        response = self._post_intent_bound_action(
            "observe_running_applications", {}, prompt
        )
        self.assertEqual(response.status_code, 201)
        proposal = response.json()["proposal"]
        self.assertEqual(proposal["action"], "observe_running_applications")
        self.assertEqual(proposal["parameters"], {})

    def test_running_application_discovery_action_requires_global_user_intent(self):
        response = self._post_intent_bound_action(
            "observe_running_applications", {}, "User: inspect TextEdit UI"
        )
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(
            response.json()["reason"],
            "running_application_discovery_does_not_match_explicit_user_intent",
        )
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def _create_executing_proposal(self, action="click", parameters=None):
        proposal = self.store.create(
            request_id=self.payload["request_id"],
            conversation_id=self.conversation_id,
            provider_id=self.payload["provider_id"],
            model_id=self.payload["model_id"],
            action=action,
            parameters=(parameters if parameters is not None else ({"x": 10, "y": 20} if action == "click" else {})),
            timeout_seconds=30,
            destructive=False,
            idempotency_key=f"cancel-{action}-proposal",
        )
        self.store.decide(
            proposal["proposal_id"],
            decision="approved",
            expected_digest=proposal["digest"],
        )
        self.store.claim_for_execution(
            proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id=self.payload["request_id"],
            conversation_id=self.conversation_id,
            provider_id=self.payload["provider_id"],
            model_id=self.payload["model_id"],
        )
        return proposal

    def test_cancel_execution_requires_admitted_executing_proposal(self):
        proposal = self._create_executing_proposal()
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_execution_admitted": True,
            },
        ), patch.object(
            approval_api.container.computer_use_engine,
            "cancel",
            return_value=True,
        ) as cancel:
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/cancel"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "cancellation_confirmed")
        self.assertEqual(response.json()["outcome"], "unknown")
        cancel.assert_called_once_with(self.payload["request_id"])

    def test_cancel_execution_does_not_claim_unconfirmed_termination(self):
        proposal = self._create_executing_proposal()
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_execution_admitted": True,
            },
        ), patch.object(
            approval_api.container.computer_use_engine,
            "cancel",
            return_value=False,
        ):
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/cancel"
            )

        self.assertEqual(response.json()["status"], "cancellation_unconfirmed")
        self.assertIs(response.json()["success"], False)
        self.assertEqual(response.json()["outcome"], "unknown")

    def test_cancel_execution_supports_managed_text_observation(self):
        proposal = self._create_executing_proposal(action="observe_ui_text")
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_execution_admitted": True,
            },
        ), patch.object(
            approval_api.container.computer_use_engine,
            "cancel",
            return_value=True,
        ) as cancel:
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/cancel"
            )

        self.assertEqual(response.json()["status"], "cancellation_confirmed")
        self.assertEqual(response.json()["outcome"], "unknown")
        cancel.assert_called_once_with(self.payload["request_id"])

    def test_cancel_execution_supports_managed_running_application_discovery(self):
        proposal = self._create_executing_proposal(action="observe_running_applications")
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_execution_admitted": True,
            },
        ), patch.object(
            approval_api.container.computer_use_engine,
            "cancel",
            return_value=True,
        ) as cancel:
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/cancel"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "cancellation_confirmed")
        self.assertEqual(response.json()["outcome"], "unknown")
        cancel.assert_called_once_with(self.payload["request_id"])

    def test_global_inventory_approval_cannot_execute_while_runtime_gate_is_off(self):
        from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
        from agent.computer_use.execution_use_case import ComputerUseExecutionUseCase

        prompt = (
            "User: فقط فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده آن‌ها را "
            "با استفاده از مشاهده متنی macOS Accessibility ارائه کن. هیچ برنامه‌ای را باز یا "
            "فعال نکن، کلیک یا تایپ نکن و هیچ اسکرین‌شات یا محتوای تصویری دریافت یا ارسال نکن."
        )
        created = self._post_intent_bound_action(
            "observe_running_applications", {}, prompt
        )
        self.assertEqual(created.status_code, 201)
        proposal = created.json()["proposal"]
        self.assertEqual(proposal["action"], "observe_running_applications")
        self.assertEqual(proposal["parameters"], {})

        decided = self.client.post(
            f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/decision",
            json={
                "conversation_id": self.conversation_id,
                "digest": proposal["digest"],
                "decision": "approved",
            },
        )
        self.assertEqual(decided.status_code, 200)
        self.assertEqual(decided.json()["proposal"]["status"], "approved")

        coordinator = ComputerUseExecutionCoordinator(max_concurrent=1)
        self.addCleanup(lambda: coordinator.shutdown(wait=True))
        action_executor = Mock()
        disabled_use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=action_executor,
            coordinator=coordinator,
            request_state_getter=lambda _request_id: {},
            conversation_id_for_request=lambda _request_id: self.conversation_id,
            request_admission=lambda _request_id, operation: (True, operation()),
            enabled=False,
        )
        with patch.object(approval_api, "execution_use_case", disabled_use_case), patch.object(
            approval_api, "approval_store", self.store
        ), patch.object(
            approval_api.conversation_store,
            "find_request_conversation",
            return_value=self.conversation_id,
        ):
            executed = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/execute",
                json={"digest": proposal["digest"]},
            )

        self.assertEqual(executed.status_code, 200)
        self.assertFalse(executed.json()["success"])
        self.assertEqual(executed.json()["status"], "disabled")
        self.assertEqual(executed.json()["result_code"], "execution_disabled")
        self.assertIs(executed.json()["execution_enabled"], False)
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "approved")
        action_executor.execute.assert_not_called()

    def test_cancel_execution_rejects_legacy_read_screen(self):
        proposal = self._create_executing_proposal(action="read_screen")
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_execution_admitted": True,
            },
        ), patch.object(
            approval_api.container.computer_use_engine,
            "cancel",
            return_value=True,
        ) as cancel:
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/cancel"
            )

        self.assertEqual(response.json()["status"], "unsupported")
        self.assertEqual(
            response.json()["reason"],
            "action_has_no_managed_cancellation_boundary",
        )
        cancel.assert_not_called()

    def test_cancel_execution_supports_managed_payload_import(self):
        proposal = self._create_executing_proposal(
            action="import_payload",
            parameters={
                "payload_ref": "opaque-payload-ref",
                "sha256": "a" * 64,
                "media_type": "text/plain",
                "target_application": "Preview",
            },
        )
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "computer_use_execution_admitted": True,
            },
        ), patch.object(
            approval_api.container.computer_use_engine,
            "cancel",
            return_value=True,
        ) as cancel:
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/cancel"
            )

        self.assertEqual(response.json()["status"], "cancellation_confirmed")
        self.assertEqual(response.json()["outcome"], "unknown")
        cancel.assert_called_once_with(self.payload["request_id"])

    def test_execute_response_reports_runtime_gate_independently_of_result_status(self):
        from types import SimpleNamespace
        from agent.computer_use.execution_models import ComputerUseExecutionStatus

        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        created = self.client.post("/api/v1/computer-use/proposals", json=self.payload).json()["proposal"]
        approved = self.client.post(
            f"/api/v1/computer-use/proposals/{created['proposal_id']}/decision",
            json={
                "conversation_id": self.conversation_id,
                "digest": created["digest"],
                "decision": "approved",
            },
        )
        self.assertTrue(approved.json()["success"])
        with patch.object(
            approval_api.execution_use_case,
            "execute",
            return_value=SimpleNamespace(
                status=ComputerUseExecutionStatus.DISABLED,
                proposal_id=created["proposal_id"],
                result_code="execution_disabled",
            ),
        ):
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{created['proposal_id']}/execute",
                json={"digest": created["digest"]},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "disabled")
        self.assertIs(response.json()["execution_enabled"], approval_api._execution_enabled())

    def test_proposal_requires_a_registered_opted_in_request(self):
        with patch.object(approval_api, "approval_store", self.store), patch.object(
            approval_api.conversation_store, "get", return_value={"conversation_id": self.conversation_id}
        ), patch.object(
            approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id
        ), patch.object(
            approval_api.container.request_manager, "get", return_value=None
        ):
            response = self.client.post("/api/v1/computer-use/proposals", json=self.payload)
        self.assertEqual(response.json()["status"], "request_identity_invalid")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_proposal_cannot_rebind_request_to_another_provider_or_model(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        for payload in (
            dict(self.payload, provider_id="other-provider"),
            dict(self.payload, model_id="other-model"),
        ):
            with self.subTest(payload=payload):
                response = self.client.post("/api/v1/computer-use/proposals", json=payload)
                self.assertEqual(response.json()["status"], "request_destination_mismatch")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_disabled_computer_use_cannot_create_proposal(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        payload = dict(self.payload, computer_use_enabled=False)
        response = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "computer_use_disabled")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_launch_proposal_rejects_application_that_differs_from_user_request(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "request_id": self.payload["request_id"],
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": self.payload["provider_id"],
                "computer_use_model_id": self.payload["model_id"],
                "prompt": "User: ماشین حساب را باز کن",
            },
        ):
            payload = dict(
                self.payload,
                action="launch_application",
                parameters={"application": "TextEdit"},
            )
            response = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(
            response.json()["reason"],
            "launch_target_does_not_match_explicit_user_intent",
        )
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_launch_proposal_accepts_exact_requested_application(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "request_id": self.payload["request_id"],
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": self.payload["provider_id"],
                "computer_use_model_id": self.payload["model_id"],
                "prompt": "User: ماشین حساب را باز کن",
            },
        ):
            payload = dict(
                self.payload,
                action="launch_application",
                parameters={"application": "Calculator"},
            )
            response = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["success"])
        self.assertEqual(
            response.json()["proposal"]["parameters"]["application"],
            "Calculator",
        )

    def test_second_launch_proposal_for_same_request_is_rejected(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        request_state = {
            "request_id": self.payload["request_id"],
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "provider": self.payload["provider_id"],
            "computer_use_model_id": self.payload["model_id"],
            "prompt": "User: TextEdit را باز کن",
        }
        with patch.object(
            approval_api.container.request_manager, "get", return_value=request_state
        ):
            first = dict(
                self.payload,
                action="launch_application",
                parameters={"application": "TextEdit"},
            )
            created = self.client.post("/api/v1/computer-use/proposals", json=first)
            self.assertEqual(created.status_code, 201)
            duplicate = dict(
                first,
                idempotency_key="a-different-launch-step",
            )
            denied = self.client.post("/api/v1/computer-use/proposals", json=duplicate)
        self.assertEqual(denied.json()["status"], "conflict")
        self.assertIn("already has an active or completed", denied.json()["message"])
        self.assertEqual(
            len([
                item for item in self.store.list_for_conversation(self.conversation_id)
                if item["action"] == "launch_application"
            ]),
            1,
        )

    def test_launch_proposal_fails_closed_when_user_intent_is_not_explicit(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "request_id": self.payload["request_id"],
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": self.payload["provider_id"],
                "computer_use_model_id": self.payload["model_id"],
                "prompt": "User: please help me with my work",
            },
        ):
            payload = dict(
                self.payload,
                action="launch_application",
                parameters={"application": "TextEdit"},
            )
            response = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_destructive_close_application_is_denied_by_trusted_policy(self):
        with patch.object(approval_api, "approval_store", self.store), patch.object(
            approval_api.conversation_store, "get", return_value={"conversation_id": self.conversation_id}
        ), patch.object(
            approval_api.conversation_store, "find_request_conversation", return_value=self.conversation_id
        ), patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "request_id": self.payload["request_id"],
                "status": "awaiting_computer_use",
                "computer_use_enabled": True,
                "provider": self.payload["provider_id"],
                "computer_use_model_id": self.payload["model_id"],
            },
        ):
            payload = dict(self.payload, action="close_application", parameters={"application": "Calculator"})
            payload.pop("destructive", None)
            response = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_task_cancellation_invalidates_pending_computer_use_proposals(self):
        proposal = self.store.create(
            request_id="cancelled-request",
            conversation_id=self.conversation_id,
            provider_id="provider-local",
            model_id="model.gguf",
            action="click",
            parameters={"x": 10, "y": 20},
            timeout_seconds=30,
            destructive=False,
            idempotency_key="cancelled-request-action-1",
        )
        running = {"request_id": "cancelled-request", "status": "running"}
        cancelled = {"request_id": "cancelled-request", "status": "cancelled"}
        app = FastAPI()
        app.include_router(task_api.router)
        client = TestClient(app)
        with patch.object(approval_api, "approval_store", self.store), patch.object(
            task_api.runner, "get_status", side_effect=[running, cancelled]
        ), patch.object(task_api.runner, "cancel", return_value=True), patch.object(
            task_api, "_persist_terminal_conversation_turn"
        ):
            response = client.post("/api/v1/task/cancelled-request/cancel")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["invalidated_computer_use_proposals"], 1)
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "cancelled")

    def test_startup_reconciliation_invalidates_cancelled_request_approvals(self):
        proposal = self.store.create(
            request_id="restart-cancelled-request",
            conversation_id=self.conversation_id,
            provider_id="provider-local",
            model_id="model.gguf",
            action="click",
            parameters={"x": 10, "y": 20},
            timeout_seconds=30,
            destructive=False,
            idempotency_key="restart-cancelled-action-1",
        )
        with patch.object(approval_api, "approval_store", self.store), patch.object(
            task_api.runner.request_manager,
            "requests",
            {"restart-cancelled-request": {"status": "cancelled"}},
        ), patch.object(
            task_api.runner, "get_status",
            return_value={"request_id": "restart-cancelled-request", "status": "cancelled"},
        ), patch.object(
            task_api.conversation_store, "find_request_conversation", return_value=None
        ):
            reconciled = task_api.reconcile_terminal_conversation_turns()

        self.assertEqual(reconciled, 0)
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "cancelled")

    def test_cancellation_racing_proposal_persistence_invalidates_new_record(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            side_effect=[
                {
                    "request_id": self.payload["request_id"],
                    "status": "awaiting_computer_use",
                    "computer_use_enabled": True,
                    "provider": self.payload["provider_id"],
                    "computer_use_model_id": self.payload["model_id"],
                    "prompt": "User: focus TextEdit",
                },
                {
                    "request_id": self.payload["request_id"],
                    "status": "cancelled",
                    "computer_use_enabled": True,
                    "provider": self.payload["provider_id"],
                    "computer_use_model_id": self.payload["model_id"],
                },
            ],
        ):
            response = self.client.post("/api/v1/computer-use/proposals", json=self.payload)
        self.assertEqual(response.json()["status"], "request_cancelled")
        records = self.store.list_for_conversation(self.conversation_id)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["status"], "cancelled")

    def test_cancelled_request_cannot_create_a_late_proposal(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={
                "request_id": self.payload["request_id"],
                "status": "cancelled",
                "computer_use_enabled": True,
            },
        ):
            response = self.client.post("/api/v1/computer-use/proposals", json=self.payload)
        self.assertEqual(response.json()["status"], "request_cancelled")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_cancelled_request_cannot_receive_a_late_approval(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        created = self.client.post("/api/v1/computer-use/proposals", json=self.payload).json()["proposal"]
        with patch.object(
            approval_api.container.request_manager,
            "get",
            return_value={"request_id": self.payload["request_id"], "status": "cancelled"},
        ):
            response = self.client.post(
                f"/api/v1/computer-use/proposals/{created['proposal_id']}/decision",
                json={
                    "conversation_id": self.conversation_id,
                    "digest": created["digest"],
                    "decision": "approved",
                },
            )
        self.assertEqual(response.json()["status"], "cancelled")
        self.assertIs(response.json()["execution_enabled"], approval_api._execution_enabled())
        self.assertEqual(self.store.get(created["proposal_id"])["status"], "cancelled")

    def test_decision_requires_matching_conversation_and_digest(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        created = self.client.post("/api/v1/computer-use/proposals", json=self.payload).json()["proposal"]
        wrong_conversation = self.client.post(
            f"/api/v1/computer-use/proposals/{created['proposal_id']}/decision",
            json={"conversation_id": "b" * 32, "digest": created["digest"], "decision": "approved"},
        )
        self.assertEqual(wrong_conversation.json()["status"], "conversation_mismatch")
        wrong_digest = self.client.post(
            f"/api/v1/computer-use/proposals/{created['proposal_id']}/decision",
            json={"conversation_id": self.conversation_id, "digest": "0" * 64, "decision": "approved"},
        )
        self.assertEqual(wrong_digest.json()["status"], "conflict")
        self.assertEqual(self.store.get(created["proposal_id"])["status"], "pending_approval")



    def _post_intent_bound_action(self, action, parameters, prompt):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        request_state = {
            "request_id": self.payload["request_id"],
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "provider": self.payload["provider_id"],
            "computer_use_model_id": self.payload["model_id"],
            "prompt": prompt,
        }
        with patch.object(approval_api.container.request_manager, "get", return_value=request_state):
            payload = dict(self.payload, action=action, parameters=parameters)
            return self.client.post("/api/v1/computer-use/proposals", json=payload)


    def test_click_proposal_requires_a_live_request_owned_observation_binding(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        payload = dict(
            self.payload,
            action="click",
            parameters={
                "x": 60, "y": 40, "target_application": "TextEdit",
                "observation_ref": "missing-observation",
                "application_id": "com.apple.TextEdit",
                "window_id": "Document",
                "element_id": "save-button",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
        )
        denied = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(denied.json()["status"], "denied")
        self.assertIn("ui_observation_binding", denied.json()["reason"])
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_click_proposal_digest_binds_exact_observation_and_element_identity(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-05T10:00:00+00:00",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "text": "Save",
            "elements": [{
                "element_id": "save-button",
                "ax_identifier": "save-button",
                "identity_stable": True,
                "role": "AXButton",
                "label": "Save",
                "value": "",
                "enabled": True,
                "focused": False,
                "editable": False,
                "bounds": {"x": 10, "y": 20, "width": 100, "height": 40},
            }],
        }
        reference = approval_api.container.computer_use_observation_registry.register(
            request_id=self.payload["request_id"],
            observation=observation,
        )
        payload = dict(
            self.payload,
            action="click",
            parameters={
                "x": 60, "y": 40, "target_application": "TextEdit",
                "observation_ref": reference,
                "application_id": "com.apple.TextEdit",
                "window_id": "Document",
                "element_id": "save-button",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
        )
        created = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(created.status_code, 201)
        approved = created.json()["proposal"]
        self.assertEqual(approved["parameters"]["observation_ref"], reference)
        self.assertEqual(approved["parameters"]["element_id"], "save-button")
        self.assertEqual(approved["parameters"]["process_id"], 4321)


    def test_type_text_proposal_requires_exact_focused_editable_observation(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-05T10:00:00+00:00",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "text": "Document",
            "elements": [{
                "element_id": "document-field",
                "ax_identifier": "document-field",
                "identity_stable": True,
                "role": "AXTextArea",
                "label": "Document",
                "value": "Existing",
                "enabled": True,
                "focused": True,
                "editable": True,
                "bounds": {"x": 10, "y": 20, "width": 300, "height": 200},
            }],
        }
        reference = approval_api.container.computer_use_observation_registry.register(
            request_id=self.payload["request_id"],
            observation=observation,
        )
        payload = dict(
            self.payload,
            action="type_text",
            parameters={
                "text": "Approved exact text",
                "target_application": "TextEdit",
                "observation_ref": reference,
                "application_id": "com.apple.TextEdit",
                "window_id": "Document",
                "element_id": "document-field",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
        )
        created = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(
            created.json()["proposal"]["parameters"]["text"],
            "Approved exact text",
        )

    def test_type_text_accepts_unique_focused_editable_path_without_ax_identifier(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-05T10:00:00+00:00",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "text": "Document",
            "elements": [{
                "element_id": "window.0.1.2",
                "ax_identifier": None,
                "identity_stable": False,
                "role": "AXTextArea",
                "label": "",
                "value": "",
                "enabled": True,
                "focused": True,
                "editable": True,
                "bounds": None,
            }],
        }
        reference = approval_api.container.computer_use_observation_registry.register(
            request_id=self.payload["request_id"],
            observation=observation,
        )
        payload = dict(
            self.payload,
            action="type_text",
            parameters={
                "text": "سلام",
                "target_application": "TextEdit",
                "observation_ref": reference,
                "application_id": "com.apple.TextEdit",
                "window_id": "Document",
                "element_id": "window.0.1.2",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
        )
        created = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["proposal"]["parameters"]["element_id"], "window.0.1.2")

    def test_type_text_proposal_rejects_nonfocused_observed_element(self):
        patches = self._patch_dependencies()
        for item in patches:
            item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-05T10:00:00+00:00",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "text": "Document",
            "elements": [{
                "element_id": "document-field",
                "ax_identifier": "document-field",
                "identity_stable": True,
                "role": "AXTextArea",
                "label": "Document",
                "value": "Existing",
                "enabled": True,
                "focused": False,
                "editable": True,
                "bounds": {"x": 10, "y": 20, "width": 300, "height": 200},
            }],
        }
        reference = approval_api.container.computer_use_observation_registry.register(
            request_id=self.payload["request_id"],
            observation=observation,
        )
        payload = dict(
            self.payload,
            action="type_text",
            parameters={
                "text": "Do not dispatch",
                "target_application": "TextEdit",
                "observation_ref": reference,
                "application_id": "com.apple.TextEdit",
                "window_id": "Document",
                "element_id": "document-field",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
        )
        denied = self.client.post("/api/v1/computer-use/proposals", json=payload)
        self.assertEqual(denied.json()["status"], "denied")
        self.assertEqual(denied.json()["reason"], "ui_text_target_not_focused_and_editable")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_focus_application_requires_explicit_matching_focus_intent(self):
        denied = self._post_intent_bound_action(
            "focus_application", {"application": "TextEdit"}, "User: open TextEdit"
        )
        self.assertEqual(denied.json()["status"], "denied")
        self.assertEqual(
            denied.json()["reason"], "focus_target_does_not_match_explicit_user_intent"
        )
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_focus_application_accepts_exact_explicit_focus_intent(self):
        accepted = self._post_intent_bound_action(
            "focus_application", {"application": "TextEdit"}, "User: focus TextEdit"
        )
        self.assertEqual(accepted.status_code, 201)
        self.assertEqual(accepted.json()["proposal"]["action"], "focus_application")

    def test_observe_ui_text_requires_explicit_matching_application_intent(self):
        denied = self._post_intent_bound_action(
            "observe_ui_text", {"application_id": "com.apple.TextEdit"},
            "User: focus TextEdit",
        )
        self.assertEqual(denied.json()["status"], "denied")
        self.assertEqual(
            denied.json()["reason"], "observation_target_does_not_match_explicit_user_intent"
        )
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_observe_ui_text_accepts_exact_app_and_focused_window_scope(self):
        accepted = self._post_intent_bound_action(
            "observe_ui_text", {"application_id": "com.apple.TextEdit"},
            "User: read the text in TextEdit",
        )
        self.assertEqual(accepted.status_code, 201)
        self.assertEqual(accepted.json()["proposal"]["action"], "observe_ui_text")

    def test_observe_ui_text_rejects_model_supplied_window_selector(self):
        denied = self._post_intent_bound_action(
            "observe_ui_text",
            {"application_id": "com.apple.TextEdit", "window_id": "Document"},
            "User: read the text in TextEdit",
        )
        self.assertEqual(denied.json()["status"], "denied")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])


    def test_press_key_proposal_requires_exact_user_key_and_target(self):
        response = self._post_intent_bound_action(
            "press_key",
            {"key": "TAB", "target_application": "TextEdit"},
            "User: press Tab in TextEdit",
        )
        self.assertEqual(response.status_code, 201)
        proposal = response.json()["proposal"]
        self.assertEqual(proposal["parameters"]["key"], "tab")
        self.assertEqual(proposal["parameters"]["target_application"], "TextEdit")
        self.assertEqual(proposal["status"], "pending_approval")

    def test_press_key_mismatch_is_rejected_before_approval_persistence(self):
        response = self._post_intent_bound_action(
            "press_key",
            {"key": "return", "target_application": "TextEdit"},
            "User: press Tab in TextEdit",
        )
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(
            response.json()["reason"],
            "press_key_does_not_match_explicit_user_intent",
        )
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])

    def test_import_payload_binds_request_destination_digest_and_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            payload_store = ComputerUsePayloadStore(temp_dir)
            data = b"approved text payload"
            envelope = payload_store.stage(
                data=data,
                direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                media_type="text/plain",
                source="provider-local:model.gguf",
                destination="TextEdit",
                request_id=self.payload["request_id"],
                sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
            )
            params = {
                "payload_ref": envelope.payload_ref,
                "sha256": envelope.sha256,
                "media_type": envelope.media_type,
                "target_application": "TextEdit",
            }
            with patch.object(approval_api.container, "computer_use_payload_store", payload_store):
                response = self._post_intent_bound_action(
                    "import_payload", params, "User: import this into TextEdit"
                )
            self.assertEqual(response.status_code, 201)
            approved_parameters = response.json()["proposal"]["parameters"]
            self.assertEqual(approved_parameters["payload_source"], "provider-local:model.gguf")
            self.assertEqual(approved_parameters["sha256"], envelope.sha256)
            payload_store.close()

    def test_import_payload_rejects_digest_or_target_mismatch_before_persistence(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            payload_store = ComputerUsePayloadStore(temp_dir)
            envelope = payload_store.stage(
                data=b"approved text payload",
                direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                media_type="text/plain",
                source="provider-local:model.gguf",
                destination="TextEdit",
                request_id=self.payload["request_id"],
            )
            bad_digest = {
                "payload_ref": envelope.payload_ref,
                "sha256": "0" * 64,
                "media_type": "text/plain",
                "target_application": "TextEdit",
            }
            wrong_target = dict(bad_digest, sha256=envelope.sha256, target_application="Preview")
            with patch.object(approval_api.container, "computer_use_payload_store", payload_store):
                digest_response = self._post_intent_bound_action(
                    "import_payload", bad_digest, "User: import this into TextEdit"
                )
                target_response = self._post_intent_bound_action(
                    "import_payload", wrong_target, "User: import this into Preview"
                )
            self.assertEqual(digest_response.json()["status"], "denied")
            self.assertEqual(target_response.json()["status"], "denied")
            self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])
            payload_store.close()

    def test_import_payload_rejects_foreign_request_reference(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            payload_store = ComputerUsePayloadStore(temp_dir)
            envelope = payload_store.stage(
                data=b"approved text payload",
                direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                media_type="text/plain",
                source="provider-local:model.gguf",
                destination="TextEdit",
                request_id="another-request",
            )
            params = {
                "payload_ref": envelope.payload_ref,
                "sha256": envelope.sha256,
                "media_type": envelope.media_type,
                "target_application": "TextEdit",
            }
            with patch.object(approval_api.container, "computer_use_payload_store", payload_store):
                response = self._post_intent_bound_action(
                    "import_payload", params, "User: import this into TextEdit"
                )
            self.assertEqual(response.json()["status"], "denied")
            self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])
            payload_store.close()


    def test_import_payload_rejects_wrong_direction_and_mime_before_persistence(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            payload_store = ComputerUsePayloadStore(temp_dir)
            wrong_direction = payload_store.stage(
                data=b"approved text payload",
                direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
                media_type="text/plain",
                source="local-app",
                destination="TextEdit",
                request_id=self.payload["request_id"],
            )
            wrong_mime = payload_store.stage(
                data=b"approved text payload",
                direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                media_type="text/plain",
                source="provider-local:model.gguf",
                destination="TextEdit",
                request_id=self.payload["request_id"],
            )
            with patch.object(approval_api.container, "computer_use_payload_store", payload_store):
                direction_response = self._post_intent_bound_action(
                    "import_payload",
                    {
                        "payload_ref": wrong_direction.payload_ref,
                        "sha256": wrong_direction.sha256,
                        "media_type": wrong_direction.media_type,
                        "target_application": "TextEdit",
                    },
                    "User: import this into TextEdit",
                )
                mime_response = self._post_intent_bound_action(
                    "import_payload",
                    {
                        "payload_ref": wrong_mime.payload_ref,
                        "sha256": wrong_mime.sha256,
                        "media_type": "text/markdown",
                        "target_application": "TextEdit",
                    },
                    "User: import this into TextEdit",
                )
            self.assertEqual(direction_response.json()["reason"], "payload_import_direction_mismatch")
            self.assertEqual(mime_response.json()["reason"], "payload_import_media_type_mismatch")
            self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])
            payload_store.close()

    def test_context_sensitive_press_key_is_denied_until_separate_confirmation_exists(self):
        response = self._post_intent_bound_action(
            "press_key",
            {"key": "Delete", "target_application": "TextEdit"},
            "User: press Delete in TextEdit",
        )
        self.assertEqual(response.json()["status"], "denied")
        self.assertEqual(response.json()["reason"], "press_key_requires_separate_confirmation")
        self.assertEqual(self.store.list_for_conversation(self.conversation_id), [])


    def test_execution_status_endpoint_uses_scoped_execution_projection(self):
        proposal = self.store.create(
            request_id=self.payload["request_id"],
            conversation_id=self.conversation_id,
            provider_id=self.payload["provider_id"],
            model_id=self.payload["model_id"],
            action="focus_application",
            parameters={"application": "TextEdit"},
            timeout_seconds=30,
            destructive=False,
            idempotency_key="status-projection-test",
        )
        self.store.decide(
            proposal["proposal_id"],
            decision="approved",
            expected_digest=proposal["digest"],
        )
        claim = self.store.claim_for_execution(
            proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id=self.payload["request_id"],
            conversation_id=self.conversation_id,
            provider_id=self.payload["provider_id"],
            model_id=self.payload["model_id"],
        )
        self.store.finish_execution(
            proposal["proposal_id"],
            execution_id=claim["execution_id"],
            outcome="unknown",
            result_code="dispatch_unconfirmed",
            result_data={"detail": "verification pending"},
        )

        with patch.object(approval_api, "approval_store", self.store):
            response = self.client.get(
                f"/api/v1/computer-use/proposals/{proposal['proposal_id']}/execution"
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["execution_id"], claim["execution_id"])
        self.assertEqual(body["result_code"], "dispatch_unconfirmed")
        self.assertEqual(body["result_data"], {"detail": "verification pending"})
        self.assertNotIn("execution_id", self.store.get(proposal["proposal_id"]))


if __name__ == "__main__":
    unittest.main()
