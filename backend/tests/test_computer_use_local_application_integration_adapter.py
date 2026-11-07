import json
import unittest
from unittest.mock import Mock

from agent.computer_use.capability import CapabilityAccessMode
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.local_application_integration_adapter import (
    LocalApplicationIntegrationAdapter,
)


class LocalApplicationIntegrationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.registry = TrustedCapabilityRegistry()
        self.bridge = Mock()
        self.bridge.discover.return_value = {
            "schema_version": 1,
            "application_id": "com.example.notes",
            "application_version": "4.2.0",
            "bridge_version": "1.0.0",
            "capabilities": ["read_application_state", "read_active_document"],
        }
        self.adapter = LocalApplicationIntegrationAdapter(self.registry, self.bridge)
        self.registry.register(self.adapter)

    def _response(self, request):
        return {
            "schema_version": 1,
            "request_id": request["request_id"],
            "application_id": request["application_id"],
            "application_version": "4.2.0",
            "bridge_version": "1.0.0",
            "operation": request["operation"],
            "completeness": "complete",
            "payload": {"title": "Example", "body": "untrusted content"},
        }

    def test_declares_only_read_only_allowlisted_operations(self):
        descriptor = self.adapter.capabilities[0]
        self.assertEqual(descriptor.capability_id, "local_application.read_only")
        self.assertEqual(descriptor.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertEqual(
            descriptor.operations,
            ("read_active_document", "read_application_state", "read_document_metadata", "read_open_documents"),
        )
        self.assertFalse(hasattr(self.adapter, "execute"))

    def test_missing_bridge_is_explicitly_unavailable(self):
        adapter = LocalApplicationIntegrationAdapter(self.registry)
        self.assertEqual(
            adapter.discover(),
            {"available": False, "reason": "bridge_unavailable", "capabilities": []},
        )
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            adapter.collect(
                request_id="request-1",
                application_id="com.example.notes",
                operation="read_application_state",
            )

    def test_collects_exact_target_and_request_bound_untrusted_evidence(self):
        self.bridge.collect.side_effect = self._response
        envelope = self.adapter.collect(
            request_id="request-1",
            application_id="com.example.notes",
            operation="read_active_document",
        )
        self.assertEqual(envelope.request_id, "request-1")
        self.assertEqual(envelope.target_kind, "application")
        self.assertEqual(envelope.target_id, "com.example.notes")
        self.assertEqual(envelope.source_adapter_id, "local_application.integration")
        self.assertEqual(envelope.source_kind.value, "local_application_api")
        self.assertEqual(envelope.trust_class.value, "local_source_untrusted_content")
        content = self.adapter.read_evidence(
            request_id="request-1", content_ref=envelope.content_ref
        )
        self.assertEqual(json.loads(content)["payload"]["body"], "untrusted content")
        self.assertIsNone(self.adapter.read_evidence(
            request_id="other-request", content_ref=envelope.content_ref
        ))

    def test_rejects_wrong_target_and_unadvertised_operation(self):
        with self.assertRaisesRegex(RuntimeError, "does not support"):
            self.adapter.collect(
                request_id="request-1",
                application_id="com.example.other",
                operation="read_active_document",
            )
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.adapter.collect(
                request_id="request-1",
                application_id="com.example.notes",
                operation="execute_command",
            )

    def test_rejects_response_identity_mismatch(self):
        def mismatched(request):
            response = self._response(request)
            response["request_id"] = "foreign-request"
            return response
        self.bridge.collect.side_effect = mismatched
        with self.assertRaisesRegex(ValueError, "identity"):
            self.adapter.collect(
                request_id="request-1",
                application_id="com.example.notes",
                operation="read_active_document",
            )

    def test_rejects_bridge_version_drift(self):
        def changed(request):
            response = self._response(request)
            response["bridge_version"] = "2.0.0"
            return response
        self.bridge.collect.side_effect = changed
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.adapter.collect(
                request_id="request-1",
                application_id="com.example.notes",
                operation="read_active_document",
            )

    def test_rejects_oversized_payload(self):
        self.bridge.collect.side_effect = lambda request: {
            **self._response(request), "payload": {"text": "x" * (256 * 1024)}
        }
        with self.assertRaisesRegex(ValueError, "byte limit"):
            self.adapter.collect(
                request_id="request-1",
                application_id="com.example.notes",
                operation="read_active_document",
            )

    def test_rejects_non_finite_json_values(self):
        self.bridge.collect.side_effect = lambda request: {
            **self._response(request), "payload": {"score": float("nan")}
        }
        with self.assertRaisesRegex(ValueError, "JSON compliant"):
            self.adapter.collect(
                request_id="request-1",
                application_id="com.example.notes",
                operation="read_active_document",
            )

    def test_rejects_unknown_capability_and_duplicate_capability(self):
        self.bridge.discover.return_value["capabilities"] = ["execute_command"]
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.adapter.discover()
        self.bridge.discover.return_value["capabilities"] = ["read_active_document", "read_active_document"]
        with self.assertRaisesRegex(ValueError, "duplicates"):
            self.adapter.discover()


if __ (name__ == "__main__"):
    unittest.main()
