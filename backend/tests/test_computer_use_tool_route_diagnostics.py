import tempfile
import unittest

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore
from agent.task_runner import TaskRunner


class ComputerUseToolRouteDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.manager = RequestStateManager(RequestStore(self.directory.name))
        self.request_id = "route-diagnostic-request"
        self.manager.create(self.request_id, "provider-primary", "open and verify editor", computer_use_enabled=True)
        self.assertTrue(self.manager.update_status(self.request_id, "queued"))
        self.assertTrue(self.manager.update_status(self.request_id, "running"))

    def _record(self, **overrides):
        values = {"session_id": "1" * 32, "iteration_id": "2" * 32, "provider_interaction_id": "3" * 32,
            "route": "native_provider", "status": "selected", "provider_id": "primary",
            "model_id": "model-a", "protocol": "openai_chat_completions_v1"}
        values.update(overrides)
        return self.manager.record_computer_use_tool_route(self.request_id, **values)

    def test_records_and_persists_native_route(self):
        self.assertTrue(self._record())
        state = self.manager.get(self.request_id)
        route = state["computer_use_tool_routes"][0]
        self.assertEqual(route["request_id"], self.request_id)
        self.assertEqual(route["route"], "native_provider")
        restored = RequestStateManager(RequestStore(self.directory.name))
        self.assertEqual(restored.get(self.request_id)["computer_use_tool_routes"], state["computer_use_tool_routes"])

    def test_records_mediator_identity_without_prompt_or_arguments(self):
        self.assertTrue(self._record(route="mediator", mediator_provider_id="provider-mediator", mediator_model_id="model-m", protocol="openai_chat_completions"))
        route = self.manager.get(self.request_id)["computer_use_tool_routes"][0]
        self.assertEqual(route["mediator_provider_id"], "provider-mediator")
        self.assertNotIn("prompt", route)
        self.assertNotIn("arguments", route)

    def test_unavailable_reason_is_allowlisted(self):
        self.assertTrue(self._record(route="unavailable", status="unavailable", reason_code="no_compatible_route", provider_id=None, model_id=None, protocol=None))
        self.assertFalse(self._record(route="unavailable", status="unavailable", reason_code="raw_exception_text", provider_id=None, model_id=None, protocol=None))

    def test_rejects_conflicting_duplicate_interaction(self):
        self.assertTrue(self._record())
        self.assertFalse(self._record(route="structured_output"))

    def test_task_status_projection_exposes_backend_route_records(self):
        self.assertTrue(self._record())
        runner = TaskRunner.__new__(TaskRunner)
        runner.request_manager = self.manager
        snapshot = runner.get_status(self.request_id)
        self.assertEqual(
            snapshot["computer_use_tool_routes"],
            self.manager.get(self.request_id)["computer_use_tool_routes"],
        )

    def test_rejects_terminal_request_and_invalid_interaction_id(self):
        self.assertTrue(self.manager.set_response(self.request_id, {"success": False, "status": "failed"}))
        self.assertFalse(self._record())
        self.assertFalse(self._record(provider_interaction_id="invalid"))
