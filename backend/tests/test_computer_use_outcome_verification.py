import hashlib
import unittest
from datetime import datetime
from types import SimpleNamespace

from agent.computer_use.outcome_verification import (
    ActionOutcomeAttestation,
    ActionOutcomeVerificationRequest,
    ActionOutcomeVerificationService,
    ActionOutcomeVerificationStatus,
)


class _Registry:
    def __init__(self, content=b'{"postcondition":true}', *, adapter_id="ui.accessibility"):
        self.content = content
        self.adapter_id = adapter_id

    def resolve(self, capability_id, *, operation, target_kind, read_only=True):
        if capability_id != "ui.accessibility" or operation != "observe_ui_text" or target_kind != "application" or read_only is not True:
            return None
        return SimpleNamespace(adapter_id=self.adapter_id)

    def read_evidence(self, *, request_id, content_ref):
        if request_id != "request-1" or content_ref != "evidence-1":
            return None
        return self.content


class _Verifier:
    def __init__(self, attestation=None, *, error=None):
        self.attestation = attestation
        self.error = error
        self.requests = []

    def verify(self, request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return self.attestation


def _service(verifier, registry):
    return ActionOutcomeVerificationService(
        verifier,
        registry,
        clock=lambda: datetime.fromisoformat("2026-11-07T10:00:02+00:00"),
    )


def _request(**changes):
    values = {
        "request_id": "request-1",
        "execution_id": "execution-1",
        "action": "type_text",
        "target_kind": "application",
        "target_id": "com.apple.TextEdit",
        "postcondition_id": "focused_text_contains_expected",
        "dispatched_at": "2026-11-07T10:00:00+00:00",
        "parameters_sha256": "a" * 64,
    }
    values.update(changes)
    return ActionOutcomeVerificationRequest(**values)


def _attestation(content, **changes):
    values = {
        "request_id": "request-1",
        "execution_id": "execution-1",
        "action": "type_text",
        "target_kind": "application",
        "target_id": "com.apple.TextEdit",
        "parameters_sha256": "a" * 64,
        "source_adapter_id": "ui.accessibility",
        "capability_id": "ui.accessibility",
        "operation": "observe_ui_text",
        "evidence_ref": "evidence-1",
        "evidence_sha256": hashlib.sha256(content).hexdigest(),
        "observed_at": "2026-11-07T10:00:01+00:00",
        "completeness": "complete",
        "trust_class": "local_source_untrusted_content",
        "postcondition_id": "focused_text_contains_expected",
        "postcondition_matched": True,
    }
    values.update(changes)
    return ActionOutcomeAttestation(**values)


class ActionOutcomeVerificationTests(unittest.TestCase):
    def setUp(self):
        self.content = b'{"postcondition":true}'
        self.registry = _Registry(self.content)
        self.attestation = _attestation(self.content)
        self.verifier = _Verifier(self.attestation)
        self.service = _service(self.verifier, self.registry)

    def test_verified_requires_exact_request_action_target_and_parameter_binding(self):
        result = self.service.verify(_request())
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.VERIFIED)
        self.assertEqual(result.result_code, "action_outcome_verified")
        self.assertEqual(self.verifier.requests, [_request()])

    def test_identity_mismatch_is_unverified(self):
        result = self.service.verify(_request(target_id="com.apple.Other"))
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.UNVERIFIED)
        self.assertEqual(result.result_code, "outcome_attestation_identity_mismatch")

    def test_parameter_digest_mismatch_is_unverified(self):
        result = self.service.verify(_request(parameters_sha256="b" * 64))
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.UNVERIFIED)

    def test_unregistered_source_is_unverified(self):
        registry = _Registry(self.content, adapter_id="foreign.adapter")
        service = _service(self.verifier, registry)
        result = service.verify(_request())
        self.assertEqual(result.result_code, "outcome_evidence_source_not_trusted_registered")

    def test_partial_or_truncated_evidence_is_unverified(self):
        attestation = _attestation(self.content, completeness="partial")
        result = _service(_Verifier(attestation), self.registry).verify(_request())
        self.assertEqual(result.result_code, "outcome_evidence_incomplete")

    def test_unverified_provenance_is_unverified(self):
        attestation = _attestation(self.content, trust_class="unverified_source_untrusted_content")
        result = _service(_Verifier(attestation), self.registry).verify(_request())
        self.assertEqual(result.result_code, "outcome_evidence_source_unverified")

    def test_stale_evidence_is_unverified(self):
        attestation = _attestation(self.content, observed_at="2026-11-07T09:59:59+00:00")
        result = _service(_Verifier(attestation), self.registry).verify(_request())
        self.assertEqual(result.result_code, "outcome_evidence_invalid_or_stale")

    def test_digest_mismatch_is_unverified(self):
        attestation = _attestation(self.content, evidence_sha256="b" * 64)
        result = _service(_Verifier(attestation), self.registry).verify(_request())
        self.assertEqual(result.result_code, "outcome_evidence_invalid_or_stale")

    def test_missing_evidence_is_unverified(self):
        registry = _Registry(None)
        result = _service(self.verifier, registry).verify(_request())
        self.assertEqual(result.result_code, "outcome_evidence_invalid_or_stale")

    def test_confirmed_postcondition_miss_is_failed(self):
        attestation = _attestation(self.content, postcondition_matched=False)
        result = _service(_Verifier(attestation), self.registry).verify(_request())
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.FAILED)
        self.assertEqual(result.result_code, "action_postcondition_not_met")

    def test_verifier_exception_or_missing_attestation_is_unverified(self):
        failed = _service(_Verifier(error=OSError()), self.registry).verify(_request())
        missing = _service(_Verifier(None), self.registry).verify(_request())
        self.assertEqual(failed.status, ActionOutcomeVerificationStatus.UNVERIFIED)
        self.assertEqual(missing.status, ActionOutcomeVerificationStatus.UNVERIFIED)

    def test_postcondition_contract_accepts_backend_defined_action_identifiers(self):
        request = _request(action="click", postcondition_id="document_state_verified")
        self.assertEqual(request.action, "click")
        self.assertEqual(request.postcondition_id, "document_state_verified")

    def test_type_text_semantic_verification_requires_complete_hash_only_binding(self):
        with self.assertRaises(ValueError):
            _request(target_kind="semantic_element", target_locator={"application_id": "com.example.editor"})

    def test_semantic_click_and_tab_requests_require_action_specific_target_contracts(self):
        locator = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "ax_identifier": "consent-checkbox",
        }
        click = _request(
            action="click",
            target_kind="semantic_element",
            target_id="semantic-element:v1:" + "a" * 64,
            postcondition_id="checkbox_state_toggled",
            target_locator=locator,
        )
        self.assertEqual(click.target_locator["role"], "AXCheckBox")
        with self.assertRaises(ValueError):
            _request(
                action="click", target_kind="semantic_element",
                postcondition_id="target_control_state_changed",
                target_locator=locator,
            )
        with self.assertRaises(ValueError):
            _request(
                action="click", target_kind="semantic_element",
                postcondition_id="checkbox_state_toggled",
                target_locator={**locator, "role": "AXButton"},
            )
        with self.assertRaises(ValueError):
            _request(
                action="press_key", target_kind="semantic_element",
                postcondition_id="focus_moved_to_other_control",
                target_locator={**locator, "ax_identifier": None},
            )

    def test_invalid_naive_timestamps_are_rejected(self):
        with self.assertRaises(ValueError):
            _request(dispatched_at="2026-11-07T10:00:00")
        with self.assertRaises(ValueError):
            _attestation(self.content, observed_at="2026-11-07T10:00:01")


if __name__ == "__main__":
    unittest.main()
