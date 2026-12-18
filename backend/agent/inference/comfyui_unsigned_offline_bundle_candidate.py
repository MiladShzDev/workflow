"""Immutable ComfyUI candidate derived only from a reverified unsigned bundle."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from agent.inference.comfyui_unsigned_offline_bundle import (
    ComfyUIUnsignedBundleError,
    VerifiedComfyUIUnsignedBundle,
    verify_comfyui_unsigned_offline_bundle,
)

_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class ComfyUIUnsignedCandidateError(ValueError):
    """A verified ComfyUI bundle cannot form a stable candidate."""


@dataclass(frozen=True, slots=True)
class ComfyUIUnsignedRuntimeCandidate:
    version: str
    upstream_commit: str
    python_abi: str
    bundle_fingerprint: str
    archive_sha256: str
    archive_size_bytes: int
    packages: tuple[tuple[str, str, str, int, str], ...]
    candidate_fingerprint: str

    @classmethod
    def from_verified_bundle(cls, bundle: VerifiedComfyUIUnsignedBundle) -> ComfyUIUnsignedRuntimeCandidate:
        if not isinstance(bundle, VerifiedComfyUIUnsignedBundle):
            raise ComfyUIUnsignedCandidateError("comfyui_bundle_candidate_input_invalid")
        try:
            current = verify_comfyui_unsigned_offline_bundle(
                bundle.archive_path,
                expected_archive_sha256=bundle.archive_sha256,
            )
        except (ComfyUIUnsignedBundleError, OSError, ValueError) as exc:
            raise ComfyUIUnsignedCandidateError("comfyui_bundle_candidate_reverification_failed") from exc
        if (
            current.archive_sha256 != bundle.archive_sha256
            or current.archive_size_bytes != bundle.archive_size_bytes
            or current.bundle_fingerprint != bundle.bundle_fingerprint
            or current.manifest != bundle.manifest
            or current.artifact_members != bundle.artifact_members
        ):
            raise ComfyUIUnsignedCandidateError("comfyui_bundle_candidate_changed")
        packages = tuple(
            (
                item["kind"],
                item["package_name"],
                item["package_version"],
                item["size_bytes"],
                item["sha256"],
            )
            for item in sorted(current.manifest["artifacts"], key=lambda entry: entry["path"])
        )
        identity = {
            "schema": "myagent.comfyui-unsigned-runtime-candidate.v1",
            "source_kind": "comfyui_offline_bundle",
            "runtime_id": "comfyui",
            "version": current.manifest["upstream_version"],
            "upstream_commit": current.manifest["upstream_commit"],
            "target": current.manifest["target"],
            "python_abi": current.manifest["python_abi"],
            "bundle_fingerprint": current.bundle_fingerprint,
            "archive_sha256": current.archive_sha256,
            "archive_size_bytes": current.archive_size_bytes,
            "packages": packages,
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
        }
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        return cls(
            version=current.manifest["upstream_version"],
            upstream_commit=current.manifest["upstream_commit"],
            python_abi=current.manifest["python_abi"],
            bundle_fingerprint=current.bundle_fingerprint,
            archive_sha256=current.archive_sha256,
            archive_size_bytes=current.archive_size_bytes,
            packages=packages,
            candidate_fingerprint=hashlib.sha256(encoded).hexdigest(),
        )

    @property
    def installable(self) -> bool:
        # Dependency closure, license/SBOM and target install probes are separate gates.
        return False

    def to_dict(self) -> dict[str, object]:
        return {
            "source_kind": "comfyui_offline_bundle",
            "runtime_id": "comfyui",
            "version": self.version,
            "upstream_commit": self.upstream_commit,
            "target": ["darwin", "arm64", "metal", "macos-arm64"],
            "python_abi": self.python_abi,
            "bundle_fingerprint": self.bundle_fingerprint,
            "archive_sha256": self.archive_sha256,
            "archive_size_bytes": self.archive_size_bytes,
            "candidate_fingerprint": self.candidate_fingerprint,
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
            "installable": False,
            "installation_status": "not_installed",
            "packages": [
                {"kind": kind, "name": name, "version": version, "size_bytes": size, "sha256": digest}
                for kind, name, version, size, digest in self.packages
            ],
        }
    