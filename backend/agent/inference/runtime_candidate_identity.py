"""Versioned canonical identity for v1 runtime catalog candidates.

The catalog response and the explicit-consent layer must compute identical
fingerprints for the same trusted manifest/package pair. This helper is pure:
it performs no trust verification, network access, persistence, or installation.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from agent.inference.runtime_packages import RuntimePackage

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
RUNTIME_CANDIDATE_IDENTITY_VERSION = 1


class RuntimeCandidateIdentityError(ValueError):
    """A runtime candidate cannot be represented by the canonical v1 identity."""


def runtime_candidate_identity(
    manifest_sequence: int,
    manifest_sha256: str,
    package: RuntimePackage,
) -> dict[str, Any]:
    """Return the version-1 canonical identity used by catalog and consent.

    The field names and JSON canonicalization are compatibility-sensitive.
    Change the version if the identity schema changes.
    """
    if isinstance(manifest_sequence, bool) or not isinstance(manifest_sequence, int) or manifest_sequence < 1:
        raise RuntimeCandidateIdentityError("runtime_manifest_identity_invalid")
    if not isinstance(manifest_sha256, str) or not _DIGEST.fullmatch(manifest_sha256):
        raise RuntimeCandidateIdentityError("runtime_manifest_identity_invalid")
    if not isinstance(package, RuntimePackage):
        raise RuntimeCandidateIdentityError("runtime_package_identity_invalid")

    return {
        "manifest_sequence": manifest_sequence,
        "manifest_sha256": manifest_sha256,
        "runtime_id": package.runtime_id,
        "version": package.version,
        "os": package.os_name,
        "architecture": package.architecture,
        "backend": package.backend,
        "abi": package.abi,
        "url": package.url,
        "size_bytes": package.size_bytes,
        "sha256": package.sha256,
        "minimum_app_version": package.minimum_app_version,
        "license_id": package.license_id,
        "source_url": package.source_url,
        "provenance_url": package.provenance_url,
        "source_revision": package.source_revision,
        "review_metadata_complete": package.has_review_metadata,
    }


def runtime_candidate_fingerprint(identity: dict[str, Any]) -> str:
    """Hash an identity created by runtime_candidate_identity using v1 rules."""
    if not isinstance(identity, dict):
        raise RuntimeCandidateIdentityError("runtime_candidate_identity_invalid")
    canonical = json.dumps(
        identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()
