import unittest
from dataclasses import FrozenInstanceError

from agent.computer_use.evidence import (
    EvidenceCompleteness,
    EvidenceEnvelope,
    EvidenceSourceKind,
    EvidenceTrustClass,
)
from agent.computer_use import EvidenceEnvelope as ExportedEvidenceEnvelope


def _envelope(**overrides):
    values = {
        "request_id": "request-1",
        "source_adapter_id": "ui.accessibility",
        "source_kind": EvidenceSourceKind.MACOS_ACCESSIBILITY,
        "target_kind": "application",
        "target_id": "com.apple.TextEdit",
        "locator": "focused-window:window-1",
        "observed_at": "2026-11-05T10:00:00+00:00",
        "content_ref": "opaque-evidence-reference-00000001",
        "content_sha256": "a" * 64,
        "content_type": "application/json",
        "completeness": EvidenceCompleteness.COMPLETE,
        "trust_class": EvidenceTrustClass.LOCAL_SOURCE_UNTRUSTED_CONTENT,
    }
    values.update(overrides)
    return EvidenceEnvelope(**values)


class EvidenceEnvelopeContractTests(unittest.TestCase):
    def test_accepts_local_evidence_with_explicit_provenance(self):
        envelope = _envelope()
        self.assertEqual(envelope.request_id, "request-1")
        self.assertEqual(envelope.source_kind, EvidenceSourceKind.MACOS_ACCESSIBILITY)
        self.assertEqual(envelope.target_id, "com.apple.TextEdit")
        self.assertEqual(envelope.trust_class, EvidenceTrustClass.LOCAL_SOURCE_UNTRUSTED_CONTENT)

    def test_evidence_envelope_is_exported_from_package(self):
        self.assertIs(ExportedEvidenceEnvelope, EvidenceEnvelope)

    def test_envelope_is_immutable(self):
        envelope = _envelope()
        with self.assertRaises(FrozenInstanceError):
            envelope.request_id = "request-2"

    def test_serialization_is_canonical_and_keeps_content_untrusted(self):
        envelope = _envelope(
            completeness=EvidenceCompleteness.TRUNCATED,
            trust_class=EvidenceTrustClass.UNVERIFIED_SOURCE_UNTRUSTED_CONTENT,
        )
        payload = envelope.to_dict()
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["source_kind"], "macos_accessibility")
        self.assertEqual(payload["completeness"], "truncated")
        self.assertEqual(payload["trust_class"], "unverified_source_untrusted_content")
        self.assertEqual(payload["trust_class"], "unverified_source_untrusted_content")

    def test_supports_each_declared_local_source_family(self):
        for source_kind in EvidenceSourceKind:
            with self.subTest(source_kind=source_kind):
                self.assertEqual(_envelope(source_kind=source_kind).source_kind, source_kind)

    def test_rejects_invalid_schema_and_enum_values(self):
        invalid = (
            {"schema_version": True},
            {"schema_version": 2},
            {"source_kind": "browser"},
            {"completeness": "unknown"},
            {"trust_class": "trusted_content"},
        )
        for override in invalid:
            with self.subTest(override=override), self.assertRaises(ValueError):
                _envelope(**override)

    def test_rejects_invalid_identifiers_and_target(self):
        invalid = (
            {"request_id": " request-1"},
            {"request_id": "request\n1"},
            {"source_adapter_id": "UI.Accessibility"},
            {"source_adapter_id": "x" * 65},
            {"target_kind": "Application"},
            {"target_id": "../TextEdit"},
            {"target_id": "com.apple.TextEdit "},
        )
        for override in invalid:
            with self.subTest(override=override), self.assertRaises(ValueError):
                _envelope(**override)

    def test_rejects_invalid_locator_and_content_reference(self):
        invalid = (
            {"locator": ""},
            {"locator": "bad\nlocator"},
            {"locator": "x" * 513},
            {"content_ref": "../payload"},
            {"content_ref": "folder\\payload"},
            {"content_ref": " "},
        )
        for override in invalid:
            with self.subTest(override=override), self.assertRaises(ValueError):
                _envelope(**override)

    def test_rejects_naive_or_invalid_timestamp(self):
        for value in ("2026-11-05T10:00:00", "not-a-timestamp"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _envelope(observed_at=value)

    def test_rejects_invalid_digest_and_non_text_content_type(self):
        invalid = (
            {"content_sha256": "A" * 64},
            {"content_sha256": "0" * 63},
            {"content_sha256": "g" * 64},
            {"content_type": "image/png"},
            {"content_type": "application/octet-stream"},
        )
        for override in invalid:
            with self.subTest(override=override), self.assertRaises(ValueError):
                _envelope(**override)

    def test_no_execution_or_resolution_entrypoint_is_exposed(self):
        self.assertFalse(hasattr(EvidenceEnvelope, "execute"))
        self.assertFalse(hasattr(EvidenceEnvelope, "resolve"))


if __name__ == "__main__":
    unittest.main()
