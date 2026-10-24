"""Candidate-bound, explicit runtime consent values.

This module records a caller's approval decision for one exact candidate identity.
It does not fetch, persist, download, install, or activate artifacts.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from agent.inference.runtime_manifest_loader import TrustedRuntimePackageManifest
from agent.inference.runtime_packages import RuntimePackage

_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class RuntimeConsentError(ValueError):
    """A consent request or response is not bound to a valid candidate."""


@dataclass(frozen=True, slots=True)
class RuntimeCandidateConsentRequest:
    """Immutable identity the user must review before consenting."""

    manifest_sequence: int
    manifest_sha256: str
    runtime_id: str
    version: str
    os_name: str
    architecture: str
    backend: str
    abi: str
    package_url: str
    size_bytes: int
    package_sha256: str
    minimum_app_version: str | None
    license_id: str
    source_url: str
    provenance_url: str
    source_revision: str
    candidate_fingerprint: str

    @classmethod
    def from_trusted_manifest(
        cls, manifest: TrustedRuntimePackageManifest, package: RuntimePackage
    ) -> "RuntimeCandidateConsentRequest":
        if not isinstance(manifest, TrustedRuntimePackageManifest):
            raise RuntimeConsentError("trusted_manifest_required")
        if not isinstance(package, RuntimePackage) or not package.has_review_metadata:
            raise RuntimeConsentError("runtime_candidate_review_metadata_incomplete")
        sequence = manifest.verified.manifest_sequence
        digest = manifest.verified.payload_sha256
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise RuntimeConsentError("runtime_manifest_identity_invalid")
        if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
            raise RuntimeConsentError("runtime_manifest_identity_invalid")
        identity = {
            "manifest_sequence": sequence,
            "manifest_sha256": digest,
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
        canonical = json.dumps(
            identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
        return cls(
            manifest_sequence=sequence,
            manifest_sha256=digest,
            runtime_id=package.runtime_id,
            version=package.version,
            os_name=package.os_name,
            architecture=package.architecture,
            backend=package.backend,
            abi=package.abi,
            package_url=package.url,
            size_bytes=package.size_bytes,
            package_sha256=package.sha256,
            minimum_app_version=package.minimum_app_version,
            license_id=package.license_id or "",
            source_url=package.source_url or "",
            provenance_url=package.provenance_url or "",
            source_revision=package.source_revision or "",
            candidate_fingerprint=hashlib.sha256(canonical).hexdigest(),
        )


@dataclass(frozen=True, slots=True)
class RuntimeCandidateConsent:
    """Explicit approval or decline bound to the exact request fingerprint."""

    manifest_sequence: int
    manifest_sha256: str
    candidate_fingerprint: str
    approved: bool

    @classmethod
    def approve(cls, request: RuntimeCandidateConsentRequest) -> "RuntimeCandidateConsent":
        return cls._for_request(request, True)

    @classmethod
    def decline(cls, request: RuntimeCandidateConsentRequest) -> "RuntimeCandidateConsent":
        return cls._for_request(request, False)

    @classmethod
    def _for_request(
        cls, request: RuntimeCandidateConsentRequest, approved: bool
    ) -> "RuntimeCandidateConsent":
        if not isinstance(request, RuntimeCandidateConsentRequest):
            raise RuntimeConsentError("runtime_consent_request_required")
        return cls(
            manifest_sequence=request.manifest_sequence,
            manifest_sha256=request.manifest_sha256,
            candidate_fingerprint=request.candidate_fingerprint,
            approved=approved,
        )

    def matches(self, request: RuntimeCandidateConsentRequest) -> bool:
        # bool is an int subclass in Python, so equality alone would let True
        # match manifest sequence 1. Validate the serialized decision's identity
        # fields before comparing it to the reviewed candidate.
        if not isinstance(request, RuntimeCandidateConsentRequest):
            return False
        if (
            isinstance(self.manifest_sequence, bool)
            or not isinstance(self.manifest_sequence, int)
            or self.manifest_sequence < 1
            or not isinstance(self.manifest_sha256, str)
            or not _DIGEST.fullmatch(self.manifest_sha256)
            or not isinstance(self.candidate_fingerprint, str)
            or not _DIGEST.fullmatch(self.candidate_fingerprint)
            or type(self.approved) is not bool
        ):
            return False
        return (
            self.manifest_sequence == request.manifest_sequence
            and self.manifest_sha256 == request.manifest_sha256
            and self.candidate_fingerprint == request.candidate_fingerprint
        )
