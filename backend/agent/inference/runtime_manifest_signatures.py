"""Side-effect-free verification for signed runtime manifest payloads.

This module verifies detached Ed25519 signatures over exact payload bytes. It does
not fetch manifests, persist replay state, download packages, or install runtimes.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from types import MappingProxyType
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


class RuntimeManifestVerificationError(ValueError):
    """A signed runtime manifest cannot be trusted under the current policy."""


@dataclass(frozen=True, slots=True)
class ManifestReplayState:
    """Caller-owned anti-replay checkpoint loaded from trusted local storage.

    To bootstrap a new trust domain, the application must explicitly provision
    initialized=True, highest_sequence=0, last_payload_sha256=None in reviewed
    application state. The verifier never creates or persists this state itself.
    """

    initialized: bool
    highest_sequence: int
    last_payload_sha256: str | None


@dataclass(frozen=True, slots=True)
class VerifiedRuntimeManifest:
    """Verified manifest metadata; payload remains the exact signed byte string."""

    payload: bytes
    manifest: Mapping[str, Any]
    manifest_sequence: int
    payload_sha256: str
    issued_at: datetime
    expires_at: datetime


_KEY_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_BASE64URL_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
_UTC_TIMESTAMP_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$"
)
_REQUIRED_FIELDS = {
    "schema_version", "manifest_sequence", "issued_at", "expires_at", "packages"
}


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeManifestVerificationError("duplicate_json_key")
        result[key] = value
    return result


def _reject_nonfinite_number(value: str) -> None:
    raise RuntimeManifestVerificationError("non_finite_json_number")


def _freeze_json(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json(item) for item in value)
    return value


def _parse_utc_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not _UTC_TIMESTAMP_PATTERN.fullmatch(value):
        raise RuntimeManifestVerificationError(f"invalid_{field}")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")  # noqa: FURB162 - preserve explicit Z normalization across supported Python versions
    except ValueError as exc:
        raise RuntimeManifestVerificationError(f"invalid_{field}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != UTC.utcoffset(parsed):
        raise RuntimeManifestVerificationError(f"invalid_{field}")
    return parsed


class RuntimeManifestSignatureVerifier:
    """Verify signed payloads against a release-controlled Ed25519 trust store.

    The caller must supply trusted raw 32-byte Ed25519 public keys and a durable
    anti-replay checkpoint. No network or filesystem operations are performed.
    """

    def __init__(
        self,
        *,
        trusted_public_keys: Mapping[str, bytes],
        max_payload_bytes: int = 2 * 1024 * 1024,
        trust_domain: str | None = None,
    ) -> None:
        if trust_domain is not None and (
            not isinstance(trust_domain, str)
            or not trust_domain.strip()
            or trust_domain != trust_domain.strip()
            or len(trust_domain) > 128
        ):
            raise ValueError("trust_domain must be a non-empty trimmed string of at most 128 characters")
        self.trust_domain = trust_domain
        if not trusted_public_keys:
            raise ValueError("trusted_public_keys must not be empty")
        if isinstance(max_payload_bytes, bool) or not isinstance(max_payload_bytes, int) or max_payload_bytes < 1:
            raise ValueError("max_payload_bytes must be a positive integer")
        normalized: dict[str, bytes] = {}
        for key_id, key_bytes in trusted_public_keys.items():
            if not isinstance(key_id, str) or not _KEY_ID_PATTERN.fullmatch(key_id):
                raise ValueError("invalid trusted key identifier")
            if not isinstance(key_bytes, bytes) or len(key_bytes) != 32:
                raise ValueError("Ed25519 public keys must be exactly 32 raw bytes")
            normalized[key_id] = key_bytes
        self._trusted_public_keys = MappingProxyType(normalized)
        self._max_payload_bytes = max_payload_bytes

    def verify(
        self,
        payload: bytes,
        envelope: Mapping[str, Any],
        *,
        replay_state: ManifestReplayState,
        now: datetime | None = None,
    ) -> VerifiedRuntimeManifest:
        if not isinstance(payload, bytes) or not payload:
            raise RuntimeManifestVerificationError("empty_or_invalid_payload")
        if len(payload) > self._max_payload_bytes:
            raise RuntimeManifestVerificationError("payload_too_large")
        if not isinstance(envelope, Mapping) or set(envelope) != {"algorithm", "key_id", "signature"}:
            raise RuntimeManifestVerificationError("invalid_signature_envelope")
        if envelope.get("algorithm") != "Ed25519":
            raise RuntimeManifestVerificationError("unsupported_signature_algorithm")
        key_id = envelope.get("key_id")
        if not isinstance(key_id, str) or not _KEY_ID_PATTERN.fullmatch(key_id):
            raise RuntimeManifestVerificationError("invalid_key_id")
        public_key_bytes = self._trusted_public_keys.get(key_id)
        if public_key_bytes is None:
            raise RuntimeManifestVerificationError("unknown_trusted_key")
        encoded_signature = envelope.get("signature")
        if (
            not isinstance(encoded_signature, str)
            or not _BASE64URL_PATTERN.fullmatch(encoded_signature)
            or len(encoded_signature) != 86
        ):
            raise RuntimeManifestVerificationError("invalid_signature_encoding")
        try:
            signature = base64.b64decode(
                encoded_signature + "==", altchars=b"-_", validate=True
            )
        except (binascii.Error, ValueError) as exc:
            raise RuntimeManifestVerificationError("invalid_signature_encoding") from exc
        if len(signature) != 64 or base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=") != encoded_signature:
            raise RuntimeManifestVerificationError("invalid_signature_encoding")
        try:
            Ed25519PublicKey.from_public_bytes(public_key_bytes).verify(signature, payload)
        except (InvalidSignature, ValueError) as exc:
            raise RuntimeManifestVerificationError("invalid_signature") from exc

        if not isinstance(replay_state, ManifestReplayState) or not replay_state.initialized:
            raise RuntimeManifestVerificationError("replay_state_uninitialized")
        if (
            isinstance(replay_state.highest_sequence, bool)
            or not isinstance(replay_state.highest_sequence, int)
            or replay_state.highest_sequence < 0
        ):
            raise RuntimeManifestVerificationError("invalid_replay_state")
        previous_digest = replay_state.last_payload_sha256
        if replay_state.highest_sequence == 0:
            if previous_digest is not None:
                raise RuntimeManifestVerificationError("invalid_replay_state")
        elif (
            not isinstance(previous_digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", previous_digest)
        ):
            raise RuntimeManifestVerificationError("invalid_replay_state")

        try:
            decoded = payload.decode("utf-8", errors="strict")
            document = json.loads(
                decoded,
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_nonfinite_number,
            )
        except RuntimeManifestVerificationError:
            raise
        except (UnicodeDecodeError, ValueError, RecursionError) as exc:
            raise RuntimeManifestVerificationError("invalid_manifest_json") from exc
        if not isinstance(document, dict) or not _REQUIRED_FIELDS.issubset(document):
            raise RuntimeManifestVerificationError("missing_manifest_fields")
        if (
            isinstance(document["schema_version"], bool)
            or not isinstance(document["schema_version"], int)
            or document["schema_version"] not in (1, 2)
        ):
            raise RuntimeManifestVerificationError("unsupported_manifest_schema")
        sequence = document["manifest_sequence"]
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise RuntimeManifestVerificationError("invalid_manifest_sequence")
        if (
            not isinstance(document["packages"], list)
            or not document["packages"]
            or any(not isinstance(package, dict) for package in document["packages"])
        ):
            raise RuntimeManifestVerificationError("invalid_manifest_packages")

        issued_at = _parse_utc_timestamp(document["issued_at"], "issued_at")
        expires_at = _parse_utc_timestamp(document["expires_at"], "expires_at")
        current_time = datetime.now(UTC) if now is None else now
        if (
            not isinstance(current_time, datetime)
            or current_time.tzinfo is None
            or current_time.utcoffset() is None
        ):
            raise RuntimeManifestVerificationError("invalid_verification_clock")
        current_time = current_time.astimezone(UTC)
        if expires_at <= issued_at:
            raise RuntimeManifestVerificationError("invalid_manifest_validity_window")
        if issued_at > current_time:
            raise RuntimeManifestVerificationError("manifest_not_yet_valid")
        if expires_at <= current_time:
            raise RuntimeManifestVerificationError("manifest_expired")

        digest = hashlib.sha256(payload).hexdigest()
        if sequence < replay_state.highest_sequence:
            raise RuntimeManifestVerificationError("manifest_replay_or_downgrade")
        if sequence == replay_state.highest_sequence and digest != previous_digest:
            raise RuntimeManifestVerificationError("manifest_sequence_payload_mismatch")

        return VerifiedRuntimeManifest(
            payload=payload,
            manifest=_freeze_json(document),
            manifest_sequence=sequence,
            payload_sha256=digest,
            issued_at=issued_at,
            expires_at=expires_at,
        )
