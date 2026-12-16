import hashlib
import unittest
from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor
from agent.computer_use.evidence import EvidenceCompleteness, EvidenceSourceKind
from agent.computer_use.capability_registry import TrustedCapabilityRegistry

class _Adapter:
    adapter_id = "macos.accessibility"
    @property
    def capabilities(self):
        return (CapabilityDescriptor("ui.accessibility", ("observe_ui_text",), ("application",), CapabilityAccessMode.READ_ONLY),)

class TrustedCapabilityRegistryTests(unittest.TestCase):
    def setUp(self):
        self.adapter = _Adapter()
        self.registry = TrustedCapabilityRegistry((self.adapter,))

    def test_exact_read_only_resolution(self):
        self.assertIs(self.registry.resolve("ui.accessibility", operation="observe_ui_text", target_kind="application").adapter, self.adapter)
        self.assertIsNone(self.registry.resolve("ui.accessibility", operation="write_file", target_kind="application"))
        self.assertIsNone(self.registry.resolve("ui.accessibility", operation="observe_ui_text", target_kind="workspace"))

    def test_duplicate_registrations_rejected(self):
        with self.assertRaisesRegex(ValueError, "already registered"):
            self.registry.register(self.adapter)
        with self.assertRaisesRegex(ValueError, "already registered"):
            self.registry.register(_Adapter())

    def test_provider_claim_cannot_register(self):
        class Claim:
            adapter_id = "macos.accessibility"
            capabilities = self.adapter.capabilities
        with self.assertRaises(ValueError):
            self.registry.register(Claim())

    def test_capture_hash_and_request_ownership(self):
        data = b'{"text":"untrusted"}'
        envelope = self.registry.capture_evidence(
            self.adapter, capability_id="ui.accessibility", operation="observe_ui_text",
            request_id="request-1", source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
            target_kind="application", target_id="com.apple.TextEdit",
            locator="focused-window:window-1", observed_at="2026-11-05T10:00:00+00:00",
            content=data, content_type="application/json", completeness=EvidenceCompleteness.COMPLETE,
        )
        self.assertEqual(envelope.content_sha256, hashlib.sha256(data).hexdigest())
        self.assertEqual(self.registry.read_evidence(request_id="request-1", content_ref=envelope.content_ref), data)
        self.assertIsNone(self.registry.read_evidence(request_id="request-2", content_ref=envelope.content_ref))

    def test_unregistered_adapter_cannot_attest(self):
        with self.assertRaisesRegex(ValueError, "not trusted-registered"):
            self.registry.capture_evidence(
                _Adapter(), capability_id="ui.accessibility", operation="observe_ui_text",
                request_id="request-1", source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                target_kind="application", target_id="com.apple.TextEdit",
                locator="focused-window:window-1", observed_at="2026-11-05T10:00:00+00:00",
                content=b"{}", content_type="application/json", completeness=EvidenceCompleteness.COMPLETE,
            )

    def test_mutating_capability_cannot_attest_evidence(self):
        class Writer:
            adapter_id = "workspace.writer"
            capabilities = (CapabilityDescriptor("workspace.writer", ("read_file",), ("workspace",), CapabilityAccessMode.MUTATION),)
        writer = Writer()
        registry = TrustedCapabilityRegistry((writer,))
        with self.assertRaisesRegex(ValueError, "not registered"):
            registry.capture_evidence(
                writer, capability_id="workspace.writer", operation="read_file",
                request_id="request-1", source_kind=EvidenceSourceKind.WORKSPACE_FILESYSTEM,
                target_kind="workspace", target_id="workspace-1", locator="root",
                observed_at="2026-11-05T10:00:00+00:00", content=b"x",
                content_type="text/plain", completeness=EvidenceCompleteness.COMPLETE,
            )

    def test_expiry_and_request_cleanup(self):
        now = [10.0]
        registry = TrustedCapabilityRegistry((self.adapter,), evidence_ttl_seconds=2,
            clock=lambda: now[0], token_factory=lambda: "opaque-evidence-ref-0001")
        envelope = registry.capture_evidence(
            self.adapter, capability_id="ui.accessibility", operation="observe_ui_text",
            request_id="request-1", source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
            target_kind="application", target_id="com.apple.TextEdit", locator="focused-window:window-1",
            observed_at="2026-11-05T10:00:00+00:00", content=b"{}", content_type="application/json",
            completeness=EvidenceCompleteness.COMPLETE)
        now[0] = 12.0
        self.assertIsNone(registry.read_evidence(request_id="request-1", content_ref=envelope.content_ref))
        now[0] = 13.0
        envelope = registry.capture_evidence(
            self.adapter, capability_id="ui.accessibility", operation="observe_ui_text",
            request_id="request-1", source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
            target_kind="application", target_id="com.apple.TextEdit", locator="focused-window:window-1",
            observed_at="2026-11-05T10:00:00+00:00", content=b"{}", content_type="application/json",
            completeness=EvidenceCompleteness.COMPLETE)
        self.assertEqual(registry.clear_request("request-1"), 1)
        self.assertIsNone(registry.read_evidence(request_id="request-1", content_ref=envelope.content_ref))

if __name__ == "__main__":
    unittest.main()
