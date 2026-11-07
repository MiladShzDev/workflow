import json
import unittest
from unittest.mock import Mock

from agent.computer_use.capability import CapabilityAccessMode
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import EvidenceSourceKind, EvidenceTrustClass
from agent.computer_use.ide_integration_adapter import IDEIntegrationAdapter


class IDEIntegrationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.registry = TrustedCapabilityRegistry()
        self.bridge = Mock()
        self.bridge.discover.return_value = {
            "schema_version": 1,
            "ide_id": "com.example.editor",
            "ide_version": "1.2.3",
            "bridge_version": "1.0.0",
            "capabilities": ["read_diagnostics", "read_open_files"],
        }
        self.adapter = IDEIntegrationAdapter(self.registry, self.bridge)
        self.registry.register(self.adapter)

    def _response(self, request):
        return {
            "schema_version": 1,
            "request_id": request["request_id"],
            "project_id": request["project_id"],
            "workspace_id": request["workspace_id"],
            "application_id": request["application_id"],
            "ide_id": "com.example.editor",
            "ide_version": "1.2.3",
            "bridge_version": "1.0.0",
            "operation": request["operation"],
            "completeness": "complete",
            "payload": {"diagnostics": [{"message": "untrusted provider text"}]},
        }

    def test_declares_only_read_only_capabilities_and_no_dispatch(self):
        descriptor, = self.adapter.capabilities
        self.assertEqual(descriptor.capability_id, "ide.read_only")
        self.assertEqual(descriptor.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertEqual(descriptor.target_kinds, ("workspace",))
        self.assertFalse(hasattr(self.adapter, "execute"))

    def test_discovery_negotiates_only_allowlisted_capabilities(self):
        result = self.adapter.discover()
        self.assertEqual(result["capabilities"], ["read_diagnostics", "read_open_files"])
        self.assertTrue(result["available"])

    def test_absent_bridge_is_explicit_and_fails_closed(self):
        adapter = IDEIntegrationAdapter(self.registry)
        self.assertFalse(adapter.discover()["available"])
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="read_diagnostics",
            )

    def test_collect_binds_identity_and_captures_untrusted_evidence(self):
        self.bridge.collect.side_effect = lambda request: self._response(request)
        envelope = self.adapter.collect(
            request_id="req-1", project_id="project-1", workspace_id="workspace-1",
            application_id="com.example.editor", operation="read_diagnostics",
        )
        raw = self.adapter.read_evidence(request_id="req-1", content_ref=envelope.content_ref)
        self.assertEqual(envelope.source_kind, EvidenceSourceKind.IDE_INTEGRATION)
        self.assertEqual(envelope.target_id, "workspace-1")
        self.assertEqual(envelope.trust_class, EvidenceTrustClass.LOCAL_SOURCE_UNTRUSTED_CONTENT)
        self.assertEqual(json.loads(raw)["payload"]["diagnostics"][0]["message"], "untrusted provider text")
        self.assertIsNone(self.adapter.read_evidence(request_id="req-2", content_ref=envelope.content_ref))
        sent = self.bridge.collect.call_args.args[0]
        self.assertEqual(sent["project_id"], "project-1")
        self.assertEqual(sent["workspace_id"], "workspace-1")
        self.assertEqual(sent["application_id"], "com.example.editor")

    def test_rejects_malformed_collection_schema(self):
        self.bridge.collect.side_effect = lambda request: {
            **self._response(request), "unexpected": "field"
        }
        with self.assertRaisesRegex(ValueError, "fields"):
            self.adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="read_diagnostics",
            )

    def test_rejects_unsupported_discovery_schema_version(self):
        self.bridge.discover.return_value["schema_version"] = 2
        with self.assertRaisesRegex(ValueError, "discovery schema"):
            self.adapter.discover()

    def test_rejects_identity_mismatch(self):
        def wrong_identity(request):
            response = self._response(request)
            response["workspace_id"] = "other-workspace"
            return response
        self.bridge.collect.side_effect = wrong_identity
        with self.assertRaisesRegex(ValueError, "identity"):
            self.adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="read_diagnostics",
            )

    def test_rejects_bridge_identity_change_after_discovery(self):
        def changed_bridge(request):
            response = self._response(request)
            response["bridge_version"] = "2.0.0"
            return response
        self.bridge.collect.side_effect = changed_bridge
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="read_diagnostics",
            )

    def test_rejects_unsupported_or_unadvertised_operation(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="execute_command",
            )
        with self.assertRaisesRegex(RuntimeError, "does not support"):
            self.adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="read_test_results",
            )

    def test_rejects_oversized_payload(self):
        self.bridge.collect.side_effect = lambda request: {
            **self._response(request), "payload": {"text": "x" * (256 * 1024)}
        }
        with self.assertRaisesRegex(ValueError, "byte limit"):
            self.adapter.collect(
                request_id="req-1", project_id="project-1", workspace_id="workspace-1",
                application_id="com.example.editor", operation="read_diagnostics",
            )

    def test_rejects_unknown_advertised_capability(self):
        self.bridge.discover.return_value["capabilities"] = ["execute_command"]
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.adapter.discover()


if __name__ == "__main__":
    unittest.main()
