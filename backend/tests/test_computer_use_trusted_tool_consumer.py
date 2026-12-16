import tempfile
import unittest
from pathlib import Path

from agent.computer_use.approval_store import ComputerUseApprovalStore
from agent.computer_use.operation_coordinator import OperationCoordinator
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.trusted_tool_consumer import (
    TrustedProviderToolConsumer,
    TrustedToolHandlerError,
)
from agent.core.request_state import RequestStateManager


class TrustedProviderToolConsumerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.requests = RequestStateManager()
        self.sessions = ComputerUseSessionStore(root / "sessions")
        self.registry = ProviderToolSchemaRegistry()
        self.call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.example.editor"},
            "idempotency_key": "tc:unit-test",
        })

    def tearDown(self):
        self.temp.cleanup()

    def test_constructor_rejects_handler_without_registered_schema(self):
        with self.assertRaises(ValueError):
            TrustedProviderToolConsumer(
                request_state_manager=self.requests,
                session_store=self.sessions,
                schema_registry=self.registry,
                handlers={"observe_application": lambda _call, _session: None},
            )

    def test_consumer_rejects_missing_admission_receipt(self):
        consumer = TrustedProviderToolConsumer(
            request_state_manager=self.requests,
            session_store=self.sessions,
            schema_registry=self.registry,
        )
        with self.assertRaises(TypeError):
            consumer.consume(call=self.call, admission=None)

    def test_trusted_handler_error_preserves_only_allowlisted_codes(self):
        error = TrustedToolHandlerError("observation_target_not_authorized")
        self.assertEqual(error.error_code, "observation_target_not_authorized")
        self.assertEqual(str(error), "observation_target_not_authorized")

        authorization_codes = (
            "request_identity_invalid",
            "request_authorization_state_unavailable",
            "request_not_active_for_observation",
            "task_target_manifest_unavailable",
            "task_target_manifest_invalid",
            "task_target_manifest_not_authorizing",
            "task_target_manifest_empty",
        )
        for code in authorization_codes:
            with self.subTest(error_code=code):
                preserved = TrustedToolHandlerError(code)
                self.assertEqual(preserved.error_code, code)
                self.assertEqual(str(preserved), code)

        with self.assertRaises(ValueError):
            TrustedToolHandlerError("sensitive runtime detail")

    def test_operation_coordinator_requires_trusted_policy_resolver(self):
        with self.assertRaises(TypeError):
            OperationCoordinator(
                request_state_manager=self.requests,
                session_store=self.sessions,
                approval_store=ComputerUseApprovalStore(str(Path(self.temp.name) / "approvals")),
                policy_version_resolver="untrusted",
                allowed_action_types_resolver=lambda _session: frozenset(),
                workspace_root_id_resolver=lambda _session: "workspace-1",
            )


if __name__ == "__main__":
    unittest.main()
