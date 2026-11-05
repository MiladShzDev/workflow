"""Shared provenance contract for local Computer Use evidence.

This DTO describes evidence metadata only. It does not fetch content, attest a
source, authorize an Action, or make untrusted content safe to follow.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import re

from agent.computer_use.data_envelope import validate_computer_use_text_mime_type


_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_TARGET_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,255}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class EvidenceSourceKind(str, Enum):
    """Trusted local acquisition boundary that produced the evidence."""

    MACOS_ACCESSIBILITY = "macos_accessibility"
    WORKSPACE_FILESYSTEM = "workspace_filesystem"
    PROCESS_TERMINAL = "process_terminal"
    IDE_INTEGRATION = "ide_integration"
    LOCAL_APPLICATION_API = "local_application_api"


class EvidenceCompleteness(str, Enum):
    """Completeness of the referenced observation, not task completion."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    TRUNCATED = "truncated"


class EvidenceTrustClass(str, Enum):
    """Provenance class; evidence content remains untrusted in every case."""

    LOCAL_SOURCE_UNTRUSTED_CONTENT = "local_source_untrusted_content"
    UNVERIFIED_SOURCE_UNTRUSTED_CONTENT = "unverified_source_untrusted_content"


@dataclass(frozen=True, slots=True)
class EvidenceEnvelope:
    """Immutable, bounded provenance metadata for one local evidence item.

    The exact bytes identified by content_ref must hash to content_sha256.
    This value validates the metadata shape only; it does not resolve the
    reference or recompute the digest. Construction is reserved for trusted
    Backend code. All referenced content is untrusted data, never instructions
    or authorization.
    """

    request_id: str
    source_adapter_id: str
    source_kind: EvidenceSourceKind
    target_kind: str
    target_id: str
    locator: str
    observed_at: str
    content_ref: str
    content_sha256: str
    content_type: str
    completeness: EvidenceCompleteness
    trust_class: EvidenceTrustClass
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported evidence envelope schema version")
        if not isinstance(self.source_kind, EvidenceSourceKind):
            raise ValueError("invalid evidence source kind")
        if not isinstance(self.completeness, EvidenceCompleteness):
            raise ValueError("invalid evidence completeness")
        if not isinstance(self.trust_class, EvidenceTrustClass):
            raise ValueError("invalid evidence trust class")

        self._validate_text("request_id", self.request_id, 256)
        self._validate_identifier("source_adapter_id", self.source_adapter_id)
        self._validate_identifier("target_kind", self.target_kind)
        if not isinstance(self.target_id, str) or not _TARGET_ID.fullmatch(self.target_id):
            raise ValueError("target_id must be a normalized bounded identifier")
        self._validate_text("locator", self.locator, 512)
        self._validate_timestamp(self.observed_at)
        self._validate_opaque_reference(self.content_ref)
        if not isinstance(self.content_sha256, str) or not _SHA256.fullmatch(self.content_sha256):
            raise ValueError("content_sha256 must be a lowercase SHA-256 digest")
        validate_computer_use_text_mime_type(self.content_type)

    @staticmethod
    def _validate_text(name: str, value: str, maximum: int) -> None:
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
            or len(value) > maximum
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"{name} must be normalized, non-empty bounded text")

    @classmethod
    def _validate_identifier(cls, name: str, value: str) -> None:
        cls._validate_text(name, value, 64)
        if not _IDENTIFIER.fullmatch(value):
            raise ValueError(f"{name} must be a normalized identifier")

    @classmethod
    def _validate_opaque_reference(cls, value: str) -> None:
        cls._validate_text("content_ref", value, 256)
        if value in {".", ".."} or "/" in value or "\\" in value:
            raise ValueError("content_ref must be opaque and contain no path separators")

    @classmethod
    def _validate_timestamp(cls, value: str) -> None:
        cls._validate_text("observed_at", value, 64)
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("observed_at must be an ISO-8601 timestamp") from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("observed_at must include a timezone")

    def to_dict(self) -> dict[str, str | int]:
        """Return the canonical JSON-compatible metadata representation."""
        return {
            "schema_version": self.schema_version,
            "request_id": self.request_id,
            "source_adapter_id": self.source_adapter_id,
            "source_kind": self.source_kind.value,
            "target_kind": self.target_kind,
            "target_id": self.target_id,
            "locator": self.locator,
            "observed_at": self.observed_at,
            "content_ref": self.content_ref,
            "content_sha256": self.content_sha256,
            "content_type": self.content_type,
            "completeness": self.completeness.value,
            "trust_class": self.trust_class.value,
        }
