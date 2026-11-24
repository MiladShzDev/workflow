"""Publisher-bound Ed25519 admission for signed Runtime Extension descriptors.

A valid Descriptor v1 document is not trusted until its exact UTF-8 bytes are
verified against a release-owned key explicitly bound to its publisher.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from agent.inference.runtime_extension_contract import (
    MAX_DESCRIPTOR_BYTES,
    RuntimeExtensionContractError,
    RuntimeExtensionDescriptor,
    parse_runtime_extension_descriptor,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore

MAX_DESCRIPTOR_SIGNATURE_ENVELOPE_BYTES = 16 * 1024
_KEY_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_SIGNATURE = re.compile(r"^[A-Za-z0-9_-]{86}$")
_PUBLISHER_ID = re.compile(r"^[a-z][a-z0-9][a-z0-9._:-]{0,127}$")


class RuntimeExtensionDescriptorTrustError(ValueError):
    """A Runtime Extension descriptor cannot be admitted under release trust."""


@dataclass(frozen=True, slots=True)
class VerifiedRuntimeExtensionDescriptor:
    descriptor: RuntimeExtensionDescriptor
    signing_key_id: str
    payload_sha256: str


def parse_descriptor_signature_envelope(
    payload: bytes,
) -> Mapping[str, str]:
    """Parse a bounded detached-signature envelope with duplicate-key rejection."""
    if (
        not isinstance(payload, bytes)
        or not payload
        or len(payload) > MAX_DESCRIPTOR_SIGNATURE_ENVELOPE_BYTES
    ):
        raise RuntimeExtensionDescriptorTrustError(
            "descriptor_signature_envelope_size_invalid"
        )

    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_signature_envelope_duplicate_key"
                )
            result[key] = value
        return result

    try:
        document = json.loads(
            payload.decode("utf-8", errors="strict"),
            object_pairs_hook=reject_duplicates,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                RuntimeExtensionDescriptorTrustError(
                    "descriptor_signature_envelope_non_finite_number"
                )
            ),
        )
    except RuntimeExtensionDescriptorTrustError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise RuntimeExtensionDescriptorTrustError(
            "descriptor_signature_envelope_invalid"
        ) from exc
    if not isinstance(document, dict) or set(document) != {
        "algorithm", "key_id", "signature"
    }:
        raise RuntimeExtensionDescriptorTrustError(
            "descriptor_signature_envelope_schema_invalid"
        )
    return document


class RuntimeExtensionDescriptorTrustPolicy:
    """Verify exact Descriptor v1 bytes against release-owned publisher bindings."""

    def __init__(
        self,
        *,
        trust_store: RuntimeManifestTrustStore,
        publisher_by_key_id: Mapping[str, str],
        revoked_descriptor_ids: frozenset[str] = frozenset(),
    ) -> None:
        if not isinstance(trust_store, RuntimeManifestTrustStore):
            raise TypeError("descriptor_trust_store_required")
        if not trust_store.trust_domain.startswith("runtime-extension-"):
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_trust_domain_invalid"
            )
        if not isinstance(publisher_by_key_id, Mapping) or not publisher_by_key_id:
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_publisher_map_required"
            )
        publishers: dict[str, str] = {}
        for key_id, publisher_id in publisher_by_key_id.items():
            if (
                not isinstance(key_id, str)
                or not _KEY_ID.fullmatch(key_id)
                or key_id not in trust_store.trusted_public_keys
                or not isinstance(publisher_id, str)
                or not _PUBLISHER_ID.fullmatch(publisher_id)
            ):
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_publisher_map_invalid"
                )
            publishers[key_id] = publisher_id
        if (
            not isinstance(revoked_descriptor_ids, frozenset)
            or any(
                not isinstance(item, str) or not _PUBLISHER_ID.fullmatch(item)
                for item in revoked_descriptor_ids
            )
        ):
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_revocation_policy_invalid"
            )
        self._trust_store = trust_store
        self._publisher_by_key_id = publishers
        self._revoked_descriptor_ids = revoked_descriptor_ids

    def verify(
        self,
        descriptor_payload: bytes,
        signature_envelope: Mapping[str, Any] | bytes,
    ) -> VerifiedRuntimeExtensionDescriptor:
        if (
            not isinstance(descriptor_payload, bytes)
            or not descriptor_payload
            or len(descriptor_payload) > MAX_DESCRIPTOR_BYTES
        ):
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_payload_size_invalid"
            )
        if isinstance(signature_envelope, bytes):
            signature_envelope = parse_descriptor_signature_envelope(
                signature_envelope
            )
        if not isinstance(signature_envelope, Mapping) or set(signature_envelope) != {
            "algorithm", "key_id", "signature"
        }:
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_signature_envelope_schema_invalid"
            )
        if signature_envelope.get("algorithm") != "Ed25519":
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_signature_algorithm_unsupported"
            )
        key_id = signature_envelope.get("key_id")
        encoded_signature = signature_envelope.get("signature")
        if not isinstance(key_id, str) or not _KEY_ID.fullmatch(key_id):
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_signing_key_id_invalid"
            )
        if not isinstance(encoded_signature, str) or not _SIGNATURE.fullmatch(
            encoded_signature
        ):
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_signature_encoding_invalid"
            )
        try:
            descriptor = parse_runtime_extension_descriptor(descriptor_payload)
        except RuntimeExtensionContractError as exc:
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_structure_invalid"
            ) from exc
        if descriptor.descriptor_id in self._revoked_descriptor_ids:
            raise RuntimeExtensionDescriptorTrustError("descriptor_revoked")
        if self._publisher_by_key_id.get(key_id) != descriptor.publisher_id:
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_publisher_key_mismatch"
            )
        try:
            signature = base64.urlsafe_b64decode(encoded_signature + "==")
            if (
                len(signature) != 64
                or base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")
                != encoded_signature
            ):
                raise ValueError("invalid_signature")
            Ed25519PublicKey.from_public_bytes(
                self._trust_store.trusted_public_keys[key_id]
            ).verify(signature, descriptor_payload)
        except (binascii.Error, ValueError, InvalidSignature, KeyError) as exc:
            raise RuntimeExtensionDescriptorTrustError(
                "descriptor_signature_invalid"
            ) from exc
        return VerifiedRuntimeExtensionDescriptor(
            descriptor=descriptor,
            signing_key_id=key_id,
            payload_sha256=hashlib.sha256(descriptor_payload).hexdigest(),
        )
