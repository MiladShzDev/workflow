"""Fail-closed, request-bound postcondition verification for Computer Use.

The verifier is injected only by trusted Backend composition. Provider output and
Action dispatch receipts are never accepted as verification evidence.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from types import MappingProxyType
from typing import Callable, Mapping, Protocol


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_ACTION_POSTCONDITIONS = {
    "launch_application": "application_running",
    "focus_application": "application_focused",
    "click": "target_control_state_changed",
    "type_text": "target_contains_approved_text",
    "press_key": "key_effect_observed",
    "import_payload": "target_document_contains_payload",
}


def expected_postcondition_for_action(action: str) -> str | None:
    return _ACTION_POSTCONDITIONS.get(action) if isinstance(action, str) else None


class ActionOutcomeVerificationStatus(str, Enum):
    VERIFIED = "verified"
    FAILED = "failed"
    UNVERIFIED = "unverified"



def _validated_semantic_target_locator(
    locator: Mapping[str, object],
    *,
    allowed_roles: frozenset[str] | None = None,
    require_stable_identifier: bool = False,
) -> Mapping[str, object]:
    if not isinstance(locator, Mapping) or set(locator) != {
        "observation_ref", "application_id", "window_id", "element_id",
        "process_id", "process_instance_id", "role", "label", "ax_identifier",
    }:
        raise ValueError("semantic verification target locator is invalid")
    for name in (
        "observation_ref", "application_id", "window_id", "element_id",
        "process_instance_id", "role",
    ):
        value = locator.get(name)
        if (
            not isinstance(value, str) or not value or value != value.strip()
            or len(value) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"semantic verification target {name} is invalid")
    label = locator.get("label")
    if not isinstance(label, str) or not label or label != label.strip() or len(label) > 256:
        raise ValueError("semantic verification target label is invalid")
    if any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in label):
        raise ValueError("semantic verification target label contains control characters")
    if type(locator.get("process_id")) is not int or locator["process_id"] <= 0:
        raise ValueError("semantic verification target process_id is invalid")
    ax_identifier = locator.get("ax_identifier")
    if ax_identifier is not None and (
        not isinstance(ax_identifier, str) or not ax_identifier
        or ax_identifier != ax_identifier.strip() or len(ax_identifier) > 256
        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in ax_identifier)
    ):
        raise ValueError("semantic verification AX identifier is invalid")
    if allowed_roles is not None and locator.get("role") not in allowed_roles:
        raise ValueError("semantic verification target role is unsupported")
    if require_stable_identifier and (
        not isinstance(ax_identifier, str) or not ax_identifier
        or locator.get("element_id") != ax_identifier
    ):
        raise ValueError("semantic verification requires a stable AX identifier")
    return MappingProxyType(dict(locator))


@dataclass(frozen=True, slots=True)
class ActionOutcomeVerificationRequest:
    request_id: str
    execution_id: str
    action: str
    target_kind: str
    target_id: str
    postcondition_id: str
    dispatched_at: str
    parameters_sha256: str
    target_locator: Mapping[str, object] | None = None
    expected_value_sha256: str | None = None
    expected_value_byte_length: int | None = None

    def __post_init__(self) -> None:
        for name, value, maximum in (
            ("request_id", self.request_id, 256),
            ("execution_id", self.execution_id, 64),
            ("action", self.action, 64),
            ("target_kind", self.target_kind, 64),
            ("target_id", self.target_id, 256),
            ("postcondition_id", self.postcondition_id, 128),
        ):
            if not isinstance(value, str) or not value or value != value.strip() or len(value) > maximum:
                raise ValueError(f"{name} must be normalized bounded text")
        # The exact postcondition is supplied only by the Backend-owned Action spec.
        # Keep the transport contract generic rather than maintaining a global switch.
        if not _IDENTIFIER.fullmatch(self.action):
            raise ValueError("action must be a canonical identifier")
        if not _IDENTIFIER.fullmatch(self.postcondition_id):
            raise ValueError("postcondition_id is not a canonical identifier")
        if not _SHA256.fullmatch(self.parameters_sha256):
            raise ValueError("parameters_sha256 must be a lowercase SHA-256 digest")
        _parse_timestamp(self.dispatched_at)
        supplied = (
            self.target_locator is not None,
            self.expected_value_sha256 is not None,
            self.expected_value_byte_length is not None,
        )
        if self.action == "type_text":
            if any(supplied):
                if not all(supplied) or self.target_kind != "semantic_element":
                    raise ValueError("text verification requires a complete semantic target binding")
                object.__setattr__(
                    self, "target_locator",
                    _validated_semantic_target_locator(
                        self.target_locator,
                        allowed_roles=frozenset({"AXTextField", "AXTextArea"}),
                    ),
                )
                if not isinstance(self.expected_value_sha256, str) or not _SHA256.fullmatch(self.expected_value_sha256):
                    raise ValueError("expected value digest is invalid")
                if type(self.expected_value_byte_length) is not int or not 1 <= self.expected_value_byte_length <= 40:
                    raise ValueError("expected value length is invalid")
        elif self.action in {"click", "press_key"} and any(supplied):
            expected_postcondition = {
                "click": "checkbox_state_toggled",
                "press_key": "focus_moved_to_other_control",
            }[self.action]
            if (
                self.target_kind != "semantic_element"
                or self.target_locator is None
                or self.expected_value_sha256 is not None
                or self.expected_value_byte_length is not None
                or self.postcondition_id != expected_postcondition
            ):
                raise ValueError("semantic input verification contract is incomplete")
            object.__setattr__(
                self, "target_locator",
                _validated_semantic_target_locator(
                    self.target_locator,
                    allowed_roles=frozenset({"AXCheckBox"}) if self.action == "click" else None,
                    require_stable_identifier=True,
                ),
            )
        elif any(supplied):
            raise ValueError("target verification fields are unsupported for this action")


@dataclass(frozen=True, slots=True)
class ActionOutcomeAttestation:
    """Trusted verifier output; evidence content itself remains untrusted."""
    request_id: str
    execution_id: str
    action: str
    target_kind: str
    target_id: str
    parameters_sha256: str
    source_adapter_id: str
    capability_id: str
    operation: str
    evidence_ref: str
    evidence_sha256: str
    observed_at: str
    completeness: str
    trust_class: str
    postcondition_id: str
    postcondition_matched: bool

    def __post_init__(self) -> None:
        for name, value, maximum in (
            ("request_id", self.request_id, 256),
            ("execution_id", self.execution_id, 64),
            ("action", self.action, 64),
            ("target_kind", self.target_kind, 64),
            ("target_id", self.target_id, 256),
            ("source_adapter_id", self.source_adapter_id, 64),
            ("capability_id", self.capability_id, 64),
            ("operation", self.operation, 64),
            ("evidence_ref", self.evidence_ref, 256),
            ("postcondition_id", self.postcondition_id, 128),
        ):
            if not isinstance(value, str) or not value or value != value.strip() or len(value) > maximum:
                raise ValueError(f"{name} must be normalized bounded text")
        if not _SHA256.fullmatch(self.parameters_sha256):
            raise ValueError("parameters_sha256 must be a lowercase SHA-256 digest")
        if not _IDENTIFIER.fullmatch(self.source_adapter_id):
            raise ValueError("source_adapter_id is invalid")
        if not _IDENTIFIER.fullmatch(self.capability_id) or not _IDENTIFIER.fullmatch(self.operation):
            raise ValueError("capability_id and operation must be normalized identifiers")
        if "/" in self.evidence_ref or "\\" in self.evidence_ref:
            raise ValueError("evidence_ref must be opaque")
        if not _SHA256.fullmatch(self.evidence_sha256):
            raise ValueError("evidence_sha256 must be a lowercase SHA-256 digest")
        _parse_timestamp(self.observed_at)
        if self.completeness not in {"complete", "partial", "truncated"}:
            raise ValueError("invalid evidence completeness")
        if self.trust_class not in {
            "local_source_untrusted_content",
            "unverified_source_untrusted_content",
        }:
            raise ValueError("invalid evidence trust class")
        if type(self.postcondition_matched) is not bool:
            raise ValueError("postcondition_matched must be a boolean")


@dataclass(frozen=True, slots=True)
class ActionOutcomeVerificationResult:
    status: str
    result_code: str
    attestation: ActionOutcomeAttestation | None = None


def _parse_timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be text")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def semantic_target_verification_id(locator: Mapping[str, object]) -> str:
    """Stable opaque ID for a fully bound semantic target; contains no UI text."""
    if not isinstance(locator, Mapping):
        raise ValueError("semantic target locator is required")
    canonical = json.dumps(
        dict(locator), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "semantic-element:v1:" + hashlib.sha256(canonical).hexdigest()


class ActionOutcomeVerifier(Protocol):
    """Trusted Backend verifier for one action-specific postcondition."""

    def verify(
        self,
        request: ActionOutcomeVerificationRequest,
    ) -> ActionOutcomeAttestation | None:
        ...


class ActionOutcomeVerificationService:
    """Validate a trusted adapter's deterministic postcondition attestation.

    verifier and evidence_reader are trusted Backend dependencies. The verifier
    must acquire fresh, exact-target evidence and evaluate an action-specific
    postcondition; this service independently checks identity, freshness,
    completeness, provenance class, and the digest of the request-owned bytes.
    """

    def __init__(self, verifier, capability_registry, *, clock: Callable[[], datetime] | None = None):
        if not callable(getattr(verifier, "verify", None)):
            raise TypeError("verifier must expose verify(request)")
        if not callable(getattr(capability_registry, "resolve", None)) or not callable(
            getattr(capability_registry, "read_evidence", None)
        ):
            raise TypeError("capability_registry must expose resolve and read_evidence")
        if clock is not None and not callable(clock):
            raise TypeError("clock must be callable")
        self._verifier = verifier
        self._capability_registry = capability_registry
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def verify(self, request: ActionOutcomeVerificationRequest) -> ActionOutcomeVerificationResult:
        if not isinstance(request, ActionOutcomeVerificationRequest):
            raise TypeError("request must be ActionOutcomeVerificationRequest")
        try:
            attestation = self._verifier.verify(request)
        except Exception:
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_verifier_unavailable",
            )
        if not isinstance(attestation, ActionOutcomeAttestation):
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_attestation_missing_or_invalid",
            )

        expected = (
            request.request_id, request.execution_id, request.action,
            request.target_kind, request.target_id,
        )
        actual = (
            attestation.request_id, attestation.execution_id, attestation.action,
            attestation.target_kind, attestation.target_id,
        )
        if (
            actual != expected
            or attestation.parameters_sha256 != request.parameters_sha256
            or attestation.postcondition_id != request.postcondition_id
        ):
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_attestation_identity_mismatch",
            )
        try:
            registration = self._capability_registry.resolve(
                attestation.capability_id,
                operation=attestation.operation,
                target_kind=attestation.target_kind,
                read_only=True,
            )
        except Exception:
            registration = None
        if registration is None or registration.adapter_id != attestation.source_adapter_id:
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_evidence_source_not_trusted_registered",
                attestation,
            )
        if attestation.completeness != "complete":
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_evidence_incomplete",
                attestation,
            )
        if attestation.trust_class != "local_source_untrusted_content":
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_evidence_source_unverified",
                attestation,
            )
        try:
            observed_at = _parse_timestamp(attestation.observed_at)
            dispatched_at = _parse_timestamp(request.dispatched_at)
            now = self._clock()
            if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
                raise ValueError("clock must return a timezone-aware datetime")
            if observed_at <= dispatched_at:
                raise ValueError("evidence predates dispatch")
            if observed_at > now + timedelta(seconds=2):
                raise ValueError("evidence timestamp is in the future")
            if now - observed_at > timedelta(seconds=30):
                raise ValueError("evidence is stale")
            content = self._capability_registry.read_evidence(
                request_id=request.request_id,
                content_ref=attestation.evidence_ref,
            )
            if not isinstance(content, bytes) or not content:
                raise ValueError("evidence is unavailable")
            digest = hashlib.sha256(content).hexdigest()
            if digest != attestation.evidence_sha256:
                raise ValueError("evidence digest mismatch")
        except Exception:
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.UNVERIFIED,
                "outcome_evidence_invalid_or_stale",
                attestation,
            )

        if attestation.postcondition_matched is True:
            return ActionOutcomeVerificationResult(
                ActionOutcomeVerificationStatus.VERIFIED,
                "action_outcome_verified",
                attestation,
            )
        return ActionOutcomeVerificationResult(
            ActionOutcomeVerificationStatus.FAILED,
            "action_postcondition_not_met",
            attestation,
        )
