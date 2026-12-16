"""Validated source contracts for curated and user-supplied local models.

This module deliberately validates identifiers and metadata only. It does not fetch,
download, install, trust, or execute model artifacts.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlsplit


class ModelTrustTier(str, Enum):
    CURATED = "curated"
    USER_SUPPLIED = "user_supplied"


class ModelSourceKind(str, Enum):
    LOCAL_FILE = "local_file"
    OLLAMA = "ollama"
    HUGGING_FACE = "hugging_face"


class ModelSourceValidationError(ValueError):
    """A model source reference or its review metadata is invalid."""


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_HF_REVISION_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_OLLAMA_NAME_RE = re.compile(
    r"^[a-zA-Z0-9][a-zA-Z0-9._/-]{0,199}(?::[a-zA-Z0-9][a-zA-Z0-9._-]{0,127})?$"
)
_HF_REPO_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")


def _required_text(value: str, field_name: str, *, max_length: int = 512) -> str:
    if not isinstance(value, str):
        raise ModelSourceValidationError(f"{field_name} must be text")
    normalized = value.strip()
    if not normalized:
        raise ModelSourceValidationError(f"{field_name} is required")
    if len(normalized) > max_length:
        raise ModelSourceValidationError(f"{field_name} exceeds the length limit")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in normalized):
        raise ModelSourceValidationError(f"{field_name} contains control characters")
    return normalized


def validate_sha256(value: str) -> str:
    normalized = _required_text(value, "sha256", max_length=64).lower()
    if not _SHA256_RE.fullmatch(normalized):
        raise ModelSourceValidationError("sha256 must contain exactly 64 hexadecimal characters")
    return normalized


def validate_https_metadata_url(value: str, field_name: str) -> str:
    normalized = _required_text(value, field_name, max_length=2048)
    parsed = urlsplit(normalized)
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise ModelSourceValidationError(f"{field_name} must be an HTTPS URL without credentials or fragment")
    try:
        parsed.port
    except ValueError as exc:
        raise ModelSourceValidationError(f"{field_name} has an invalid port") from exc
    return normalized


def validate_ollama_model_name(value: str) -> str:
    normalized = _required_text(value, "ollama_model", max_length=200)
    # Ollama's local model name/tag syntax is intentionally treated as an identifier,
    # not a URL or command line. Reject path-like traversal and URL/option injection.
    if (
        not _OLLAMA_NAME_RE.fullmatch(normalized)
        or ".." in normalized
        or normalized.startswith(("/", "-"))
        or "://" in normalized
        or "\\" in normalized
    ):
        raise ModelSourceValidationError("ollama_model is not a valid model identifier")
    return normalized


def validate_hugging_face_repo_id(value: str) -> str:
    normalized = _required_text(value, "hugging_face_repo_id", max_length=193)
    if not _HF_REPO_ID_RE.fullmatch(normalized) or ".." in normalized:
        raise ModelSourceValidationError("hugging_face_repo_id must be an owner/repository identifier")
    return normalized


def validate_hugging_face_revision(value: str) -> str:
    normalized = _required_text(value, "hugging_face_revision", max_length=40)
    if not _HF_REVISION_RE.fullmatch(normalized):
        raise ModelSourceValidationError("hugging_face_revision must be an immutable 40-character commit SHA")
    return normalized.lower()


@dataclass(frozen=True, slots=True)
class ModelSourceReference:
    """A typed source reference; a valid reference is not a trust or safety verdict."""

    source_kind: ModelSourceKind
    trust_tier: ModelTrustTier
    model_id: str
    revision: str | None = None
    artifact_filename: str | None = None
    expected_sha256: str | None = None
    license_id: str | None = None
    source_url: str | None = None
    provenance_url: str | None = None
    expected_git_sha1: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source_kind, ModelSourceKind):
            raise ModelSourceValidationError("source_kind must be a ModelSourceKind")
        if not isinstance(self.trust_tier, ModelTrustTier):
            raise ModelSourceValidationError("trust_tier must be a ModelTrustTier")

        if self.source_kind is ModelSourceKind.OLLAMA:
            normalized_id = validate_ollama_model_name(self.model_id)
        elif self.source_kind is ModelSourceKind.HUGGING_FACE:
            normalized_id = validate_hugging_face_repo_id(self.model_id)
            if self.revision is None:
                raise ModelSourceValidationError("Hugging Face sources require an immutable commit revision")
            object.__setattr__(self, "revision", validate_hugging_face_revision(self.revision))
            if self.artifact_filename is None:
                raise ModelSourceValidationError("Hugging Face sources require an explicit artifact filename")
            filename = _required_text(self.artifact_filename, "artifact_filename", max_length=512)
            if (
                filename.startswith("/") or "\\" in filename
                or any(part in {"", ".", ".."} or part.startswith(".") for part in filename.split("/"))
            ):
                raise ModelSourceValidationError("artifact_filename must be a safe relative path")
            object.__setattr__(self, "artifact_filename", filename)
        else:
            normalized_id = _required_text(self.model_id, "local_model_path", max_length=4096)

        object.__setattr__(self, "model_id", normalized_id)

        if self.expected_sha256 is not None:
            object.__setattr__(self, "expected_sha256", validate_sha256(self.expected_sha256))
        if self.expected_git_sha1 is not None and (
            not isinstance(self.expected_git_sha1, str)
            or not re.fullmatch(r"[0-9a-fA-F]{40}", self.expected_git_sha1)
        ):
            raise ModelSourceValidationError("expected_git_sha1 must be a 40-character Git object hash")
        if self.expected_git_sha1 is not None:
            object.__setattr__(self, "expected_git_sha1", self.expected_git_sha1.lower())
        if self.license_id is not None:
            object.__setattr__(self, "license_id", _required_text(self.license_id, "license_id", max_length=128))
        if self.source_url is not None:
            object.__setattr__(self, "source_url", validate_https_metadata_url(self.source_url, "source_url"))
        if self.provenance_url is not None:
            object.__setattr__(self, "provenance_url", validate_https_metadata_url(self.provenance_url, "provenance_url"))

    @property
    def review_metadata_complete(self) -> bool:
        """Whether the minimum provenance/license/integrity fields are present."""
        return bool(
            self.license_id and self.source_url and self.provenance_url
            and (self.expected_sha256 or self.expected_git_sha1)
        )
