"""Offline-only Diffusers Runtime candidate identity derived from a verified bundle."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from agent.inference.diffusers_offline_bundle_contract import (
    DIFFUSERS_OFFLINE_PYTHON,
    DIFFUSERS_OFFLINE_TARGET,
)
from agent.inference.diffusers_offline_bundle_verifier import (
    DiffusersOfflineBundleVerificationError,
    VerifiedDiffusersOfflineBundle,
    verify_diffusers_offline_bundle,
)

_SHA256 = re.compile(r"[0-9a-f]{64}\\Z")


class DiffusersOfflineRuntimeCandidateError(ValueError):
    """A verified offline Diffusers bundle cannot form an exact candidate."""


@dataclass(frozen=True, slots=True)
class DiffusersOfflineRuntimeCandidate:
    """Immutable candidate identity bound to the exact transferred archive."""

    python_version: str
    bundle_fingerprint: str
    archive_sha256: str
    archive_size_bytes: int
    packages: tuple[tuple[str, str, int, str], ...]
    candidate_fingerprint: str

    @classmethod
    def from_verified_bundle(
        cls, bundle: VerifiedDiffusersOfflineBundle
    ) -> DiffusersOfflineRuntimeCandidate:
        """Re-verify the archive and derive identity without PyPI or package execution."""
        if not isinstance(bundle, VerifiedDiffusersOfflineBundle):
            raise DiffusersOfflineRuntimeCandidateError(
                "diffusers_offline_candidate_bundle_invalid"
            )
        if (
            not _SHA256.fullmatch(bundle.archive_sha256)
            or not _SHA256.fullmatch(bundle.bundle_fingerprint)
            or isinstance(bundle.archive_size_bytes, bool)
            or not isinstance(bundle.archive_size_bytes, int)
            or bundle.archive_size_bytes < 1
        ):
            raise DiffusersOfflineRuntimeCandidateError(
                "diffusers_offline_candidate_bundle_identity_invalid"
            )
        try:
            current = verify_diffusers_offline_bundle(
                bundle.archive_path,
                expected_archive_sha256=bundle.archive_sha256,
            )
        except (DiffusersOfflineBundleVerificationError, OSError, ValueError) as exc:
            raise DiffusersOfflineRuntimeCandidateError(
                "diffusers_offline_candidate_reverification_failed"
            ) from exc
        if (
            current.archive_sha256 != bundle.archive_sha256
            or current.archive_size_bytes != bundle.archive_size_bytes
            or current.bundle_fingerprint != bundle.bundle_fingerprint
            or current.manifest != bundle.manifest
            or current.installable is not False
        ):
            raise DiffusersOfflineRuntimeCandidateError(
                "diffusers_offline_candidate_bundle_changed"
            )

        packages = tuple(
            (wheel.project, wheel.version, wheel.size_bytes, wheel.sha256)
            for wheel in sorted(current.manifest.wheels, key=lambda item: item.filename)
        )
        identity = {
            "schema": "myagent.diffusers-offline-runtime-candidate.v1",
            "source_kind": "offline_bundle",
            "runtime_id": "diffusers",
            "target": DIFFUSERS_OFFLINE_TARGET,
            "python_implementation": DIFFUSERS_OFFLINE_PYTHON["implementation"],
            "python_version": DIFFUSERS_OFFLINE_PYTHON["version"],
            "bundle_fingerprint": current.bundle_fingerprint,
            "archive_sha256": current.archive_sha256,
            "archive_size_bytes": current.archive_size_bytes,
            "packages": [
                {"project": name, "version": version, "size_bytes": size, "sha256": digest}
                for name, version, size, digest in packages
            ],
            "trust_status": "bundle_integrity_verified_only",
        }
        encoded = json.dumps(
            identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
        return cls(
            python_version=DIFFUSERS_OFFLINE_PYTHON["version"],
            bundle_fingerprint=current.bundle_fingerprint,
            archive_sha256=current.archive_sha256,
            archive_size_bytes=current.archive_size_bytes,
            packages=packages,
            candidate_fingerprint=hashlib.sha256(encoded).hexdigest(),
        )

    @property
    def installable(self) -> bool:
        """Archive integrity alone never authorizes package execution."""
        return False

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": "myagent.diffusers-offline-runtime-candidate.v1",
            "source_kind": "offline_bundle",
            "runtime_id": "diffusers",
            "target": DIFFUSERS_OFFLINE_TARGET.copy(),
            "python_implementation": DIFFUSERS_OFFLINE_PYTHON["implementation"],
            "python_version": self.python_version,
            "bundle_fingerprint": self.bundle_fingerprint,
            "archive_sha256": self.archive_sha256,
            "archive_size_bytes": self.archive_size_bytes,
            "packages": [
                {"project": name, "version": version, "size_bytes": size, "sha256": digest}
                for name, version, size, digest in self.packages
            ],
            "candidate_fingerprint": self.candidate_fingerprint,
            "trust_status": "bundle_integrity_verified_only",
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
            "installable": False,
            "installation_status": "not_installed",
        }
