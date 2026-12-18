"""Durable, candidate-bound Runtime consent decisions.

This module is a policy/persistence boundary only. It never fetches manifests,
downloads packages, creates an install root, or invokes an installer. Callers
must supply server-resolved candidate reviews and re-resolve the exact source
identity immediately before accepting an approval.
"""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from agent.inference.runtime_catalog import RuntimeCatalogCandidate

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
# Diffusers Direct PyPI consent remains fail-closed unless the current signed
# XPC Service capability probe attests that this Debug build can execute safely.
_ACTIONS = frozenset({"approve", "decline", "defer"})
_MAX_STORE_BYTES = 1024 * 1024
_CONSENT_STORE_LOCK = threading.RLock()


class RuntimeConsentWorkflowError(RuntimeError):
    """A runtime consent decision cannot be safely accepted or persisted."""


@dataclass(frozen=True, slots=True)
class RuntimeConsentIdentity:
    """Exact source-specific identity for a candidate approved for Runtime installation."""

    manifest_sequence: int | None
    manifest_sha256: str | None
    candidate_fingerprint: str
    runtime_id: str
    version: str
    target: tuple[str, str, str, str]
    source_kind: Literal["signed_manifest_v2", "direct_upstream_pypi", "direct_upstream_release", "offline_bundle", "comfyui_offline_bundle"] = "signed_manifest_v2"
    bundle_fingerprint: str | None = None
    archive_sha256: str | None = None
    archive_size_bytes: int | None = None
    upstream_source: str | None = None
    wheelhouse_fingerprint: str | None = None
    python_version: str | None = None
    release_repository: str | None = None
    release_tag: str | None = None
    asset_name: str | None = None
    asset_url: str | None = None
    asset_size_bytes: int | None = None
    publisher_sha256: str | None = None
    upstream_commit: str | None = None

    def __post_init__(self) -> None:
        common_invalid = (
            not isinstance(self.candidate_fingerprint, str)
            or not _DIGEST.fullmatch(self.candidate_fingerprint)
            or not isinstance(self.runtime_id, str)
            or not self.runtime_id.strip()
            or len(self.runtime_id) > 128
            or not isinstance(self.version, str)
            or not self.version.strip()
            or len(self.version) > 128
            or not isinstance(self.target, tuple)
            or len(self.target) != 4
            or any(not isinstance(value, str) or not value.strip() for value in self.target)
        )
        if common_invalid:
            raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")

        if self.source_kind == "signed_manifest_v2":
            if (
                isinstance(self.manifest_sequence, bool)
                or not isinstance(self.manifest_sequence, int)
                or self.manifest_sequence < 1
                or not isinstance(self.manifest_sha256, str)
                or not _DIGEST.fullmatch(self.manifest_sha256)
                or any(value is not None for value in (
                    self.upstream_source, self.wheelhouse_fingerprint, self.python_version,
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.publisher_sha256,
                    self.bundle_fingerprint, self.archive_sha256, self.archive_size_bytes, self.upstream_commit,
                ))
            ):
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
            return

        if self.source_kind == "direct_upstream_pypi":
            if (
                self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or (self.runtime_id, self.target) not in {
                    ("openvino", ("darwin", "arm64", "cpu", "macos-arm64")),
                    ("mlx-lm", ("darwin", "arm64", "metal", "macos-arm64")),
                    ("diffusers", ("darwin", "arm64", "metal", "macos-arm64")),
                }
                or self.upstream_source != "https://pypi.org"
                or not isinstance(self.wheelhouse_fingerprint, str)
                or not _DIGEST.fullmatch(self.wheelhouse_fingerprint)
                or not isinstance(self.python_version, str)
                or self.python_version not in {"3.11", "3.12", "3.13", "3.14"}
                or any(value is not None for value in (
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.publisher_sha256,
                    self.bundle_fingerprint, self.archive_sha256, self.archive_size_bytes, self.upstream_commit,
                ))
            ):
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
            return

        if self.source_kind == "direct_upstream_release":
            from urllib.parse import urlsplit

            try:
                parsed = urlsplit(self.asset_url or "")
                port = parsed.port
            except ValueError:
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity") from None
            if (
                (self.runtime_id, self.target) not in {
                    ("llama.cpp-cli", ("darwin", "arm64", "metal", "macos-arm64")),
                    ("stable-diffusion.cpp", ("darwin", "arm64", "cpu", "macos-arm64")),
                }
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source != (
                    "https://github.com/ggml-org/llama.cpp"
                    if self.runtime_id == "llama.cpp-cli"
                    else "https://github.com/leejet/stable-diffusion.cpp"
                )
                or any(value is not None for value in (
                    self.wheelhouse_fingerprint, self.python_version,
                    self.bundle_fingerprint, self.archive_sha256, self.archive_size_bytes, self.upstream_commit,
                ))
                or self.release_repository != (
                    "ggml-org/llama.cpp"
                    if self.runtime_id == "llama.cpp-cli"
                    else "leejet/stable-diffusion.cpp"
                )
                or not isinstance(self.release_tag, str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", self.release_tag)
                or self.release_tag != self.version
                or not isinstance(self.asset_name, str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,256}", self.asset_name)
                or not self.asset_name.lower().endswith((".tar.gz", ".zip"))
                or isinstance(self.asset_size_bytes, bool)
                or not isinstance(self.asset_size_bytes, int)
                or not 1 <= self.asset_size_bytes <= 2 * 1024**3
                or (
                    self.publisher_sha256 is not None
                    and (
                        not isinstance(self.publisher_sha256, str)
                        or not _DIGEST.fullmatch(self.publisher_sha256)
                    )
                )
                or parsed.scheme != "https"
                or parsed.hostname != "github.com"
                or parsed.username is not None
                or parsed.password is not None
                or port not in (None, 443)
                or parsed.query
                or parsed.fragment
                or parsed.path != (
                    f"/{self.release_repository}/releases/download/"
                    f"{self.release_tag}/{self.asset_name}"
                )
            ):
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
            return

        if self.source_kind == "offline_bundle":
            if (
                (self.runtime_id, self.target) != (
                    "diffusers", ("darwin", "arm64", "metal", "macos-arm64")
                )
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source is not None
                or self.wheelhouse_fingerprint is not None
                or self.python_version != "3.14"
                or any(value is not None for value in (
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.publisher_sha256,
                    self.upstream_commit,
                ))
                or not isinstance(self.bundle_fingerprint, str)
                or not _DIGEST.fullmatch(self.bundle_fingerprint)
                or not isinstance(self.archive_sha256, str)
                or not _DIGEST.fullmatch(self.archive_sha256)
                or isinstance(self.archive_size_bytes, bool)
                or not isinstance(self.archive_size_bytes, int)
                or not 1 <= self.archive_size_bytes <= 2 * 1024**3
            ):
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
            return

        if self.source_kind == "comfyui_offline_bundle":
            if (
                (self.runtime_id, self.target) != (
                    "comfyui", ("darwin", "arm64", "metal", "macos-arm64")
                )
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source != "https://github.com/comfyanonymous/ComfyUI"
                or self.python_version != "3.13"
                or any(value is not None for value in (
                    self.wheelhouse_fingerprint, self.release_repository,
                    self.release_tag, self.asset_name, self.asset_url,
                    self.asset_size_bytes, self.publisher_sha256,
                ))
                or not isinstance(self.upstream_commit, str)
                or not re.fullmatch(r"[0-9a-f]{40}", self.upstream_commit)
                or not isinstance(self.bundle_fingerprint, str)
                or not _DIGEST.fullmatch(self.bundle_fingerprint)
                or not isinstance(self.archive_sha256, str)
                or not _DIGEST.fullmatch(self.archive_sha256)
                or isinstance(self.archive_size_bytes, bool)
                or not isinstance(self.archive_size_bytes, int)
                or not 1 <= self.archive_size_bytes <= 12 * 1024**3
            ):
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
            return

        raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")

    @classmethod
    def from_comfyui_unsigned_candidate(cls, candidate) -> RuntimeConsentIdentity:
        from agent.inference.comfyui_unsigned_offline_bundle_candidate import (
            ComfyUIUnsignedRuntimeCandidate,
        )
        if (
            not isinstance(candidate, ComfyUIUnsignedRuntimeCandidate)
            or candidate.installable is not False
        ):
            raise RuntimeConsentWorkflowError("comfyui_unsigned_candidate_invalid")
        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="comfyui",
            version=candidate.version,
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="comfyui_offline_bundle",
            upstream_source="https://github.com/comfyanonymous/ComfyUI",
            python_version="3.13",
            bundle_fingerprint=candidate.bundle_fingerprint,
            archive_sha256=candidate.archive_sha256,
            archive_size_bytes=candidate.archive_size_bytes,
            upstream_commit=candidate.upstream_commit,
        )

    @classmethod
    def from_candidate(cls, candidate: RuntimeCatalogCandidate) -> RuntimeConsentIdentity:
        if not isinstance(candidate, RuntimeCatalogCandidate):
            raise RuntimeConsentWorkflowError("trusted_runtime_candidate_required")
        return cls(
            manifest_sequence=candidate.manifest_sequence,
            manifest_sha256=candidate.manifest_sha256,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id=candidate.runtime_id,
            version=candidate.version,
            target=candidate.target,
        )

    @classmethod
    def from_openvino_direct_candidate(cls, candidate) -> RuntimeConsentIdentity:
        """Bind consent to an acquired OpenVINO wheelhouse without inventing a manifest."""
        from agent.inference.openvino_runtime_candidate import (
            OpenVinoDirectUpstreamCandidate,
        )

        if not isinstance(candidate, OpenVinoDirectUpstreamCandidate):
            raise RuntimeConsentWorkflowError("openvino_direct_upstream_candidate_required")
        from agent.inference.openvino_wheelhouse_contract import (
            MAX_WHEEL_BYTES,
            MAX_WHEELHOUSE_BYTES,
            OPENVINO_WHEELHOUSE_ROOTS,
        )

        if (
            candidate.installable is not False
            or not isinstance(candidate.python_version, str)
            or candidate.python_version not in {"3.11", "3.12", "3.13", "3.14"}
            or not isinstance(candidate.wheelhouse_id, str)
            or not _DIGEST.fullmatch(candidate.wheelhouse_id)
            or not isinstance(candidate.candidate_fingerprint, str)
            or not _DIGEST.fullmatch(candidate.candidate_fingerprint)
            or not isinstance(candidate.packages, tuple)
            or not 1 <= len(candidate.packages) <= 128
        ):
            raise RuntimeConsentWorkflowError("openvino_direct_upstream_candidate_invalid")

        versions: dict[str, str] = {}
        total_size = 0
        for package in candidate.packages:
            if (
                not isinstance(package, tuple)
                or len(package) != 4
                or not isinstance(package[0], str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", package[0])
                or not isinstance(package[1], str)
                or not package[1]
                or len(package[1]) > 128
                or isinstance(package[2], bool)
                or not isinstance(package[2], int)
                or not 1 <= package[2] <= MAX_WHEEL_BYTES
                or not isinstance(package[3], str)
                or not _DIGEST.fullmatch(package[3])
                or package[0] in versions
            ):
                raise RuntimeConsentWorkflowError("openvino_direct_upstream_candidate_invalid")
            versions[package[0]] = package[1]
            total_size += package[2]
            if total_size > MAX_WHEELHOUSE_BYTES:
                raise RuntimeConsentWorkflowError("openvino_direct_upstream_candidate_invalid")

        if any(versions.get(name) != version for name, version in OPENVINO_WHEELHOUSE_ROOTS.items()):
            raise RuntimeConsentWorkflowError("openvino_direct_upstream_candidate_invalid")
        version = versions["openvino"]
        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="openvino",
            version=version,
            target=("darwin", "arm64", "cpu", "macos-arm64"),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint=candidate.wheelhouse_id,
            python_version=candidate.python_version,
        )

    @classmethod
    def from_mlx_lm_direct_candidate(cls, candidate) -> RuntimeConsentIdentity:
        """Bind MLX-LM consent to the exact acquired PyPI wheelhouse."""
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
        )
        from agent.inference.mlx_lm_wheelhouse_contract import (
            MAX_WHEEL_BYTES,
            MAX_WHEELHOUSE_BYTES,
            MLX_LM_WHEELHOUSE_ROOTS,
        )

        if (
            not isinstance(candidate, MlxLmDirectUpstreamCandidate)
            or candidate.installable is not False
            or not isinstance(candidate.python_version, str)
            or candidate.python_version not in {"3.11", "3.12", "3.13", "3.14"}
            or not isinstance(candidate.wheelhouse_id, str)
            or not _DIGEST.fullmatch(candidate.wheelhouse_id)
            or not isinstance(candidate.candidate_fingerprint, str)
            or not _DIGEST.fullmatch(candidate.candidate_fingerprint)
            or not isinstance(candidate.packages, tuple)
            or not 1 <= len(candidate.packages) <= 128
        ):
            raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_candidate_invalid")

        versions: dict[str, str] = {}
        total_size = 0
        for item in candidate.packages:
            if (
                not isinstance(item, tuple)
                or len(item) != 4
                or not isinstance(item[0], str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item[0])
                or not isinstance(item[1], str)
                or not item[1]
                or len(item[1]) > 128
                or isinstance(item[2], bool)
                or not isinstance(item[2], int)
                or not 1 <= item[2] <= MAX_WHEEL_BYTES
                or not isinstance(item[3], str)
                or not _DIGEST.fullmatch(item[3])
                or item[0] in versions
            ):
                raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_candidate_invalid")
            versions[item[0]] = item[1]
            total_size += item[2]
            if total_size > MAX_WHEELHOUSE_BYTES:
                raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_candidate_invalid")

        if any(
            versions.get(name) != version
            for name, version in MLX_LM_WHEELHOUSE_ROOTS.items()
        ):
            raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_candidate_invalid")
        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="mlx-lm",
            version=versions["mlx-lm"],
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint=candidate.wheelhouse_id,
            python_version=candidate.python_version,
        )


    @classmethod
    def from_diffusers_direct_candidate(cls, candidate) -> RuntimeConsentIdentity:
        """Bind Diffusers consent to the exact reviewed PyPI wheelhouse."""
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
        )
        from agent.inference.diffusers_wheelhouse_contract import (
            DIFFUSERS_WHEELHOUSE_ROOTS,
            MAX_WHEEL_BYTES,
            MAX_WHEELHOUSE_BYTES,
        )

        if (
            not isinstance(candidate, DiffusersDirectUpstreamCandidate)
            or candidate.installable is not False
            or not isinstance(candidate.python_version, str)
            or candidate.python_version not in {"3.11", "3.12", "3.13", "3.14"}
            or not isinstance(candidate.wheelhouse_id, str)
            or not _DIGEST.fullmatch(candidate.wheelhouse_id)
            or not isinstance(candidate.candidate_fingerprint, str)
            or not _DIGEST.fullmatch(candidate.candidate_fingerprint)
            or not isinstance(candidate.packages, tuple)
            or not 1 <= len(candidate.packages) <= 128
        ):
            raise RuntimeConsentWorkflowError("diffusers_direct_upstream_candidate_invalid")

        versions: dict[str, str] = {}
        total_size = 0
        for item in candidate.packages:
            if (
                not isinstance(item, tuple)
                or len(item) != 4
                or not isinstance(item[0], str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item[0])
                or not isinstance(item[1], str)
                or not item[1]
                or len(item[1]) > 128
                or isinstance(item[2], bool)
                or not isinstance(item[2], int)
                or not 1 <= item[2] <= MAX_WHEEL_BYTES
                or not isinstance(item[3], str)
                or not _DIGEST.fullmatch(item[3])
                or item[0] in versions
            ):
                raise RuntimeConsentWorkflowError("diffusers_direct_upstream_candidate_invalid")
            versions[item[0]] = item[1]
            total_size += item[2]
            if total_size > MAX_WHEELHOUSE_BYTES:
                raise RuntimeConsentWorkflowError("diffusers_direct_upstream_candidate_invalid")

        if any(
            versions.get(name) != version
            for name, version in DIFFUSERS_WHEELHOUSE_ROOTS.items()
        ):
            raise RuntimeConsentWorkflowError("diffusers_direct_upstream_candidate_invalid")
        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="diffusers",
            version=versions["diffusers"],
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint=candidate.wheelhouse_id,
            python_version=candidate.python_version,
        )

    @classmethod
    def from_diffusers_offline_candidate(cls, candidate) -> RuntimeConsentIdentity:
        """Bind consent to the exact verified offline archive, not PyPI metadata."""
        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
        )
        from agent.inference.diffusers_offline_bundle_contract import (
            DIFFUSERS_OFFLINE_ROOTS,
            DIFFUSERS_OFFLINE_TARGET,
            MAX_OFFLINE_BUNDLE_TOTAL_BYTES,
            MAX_OFFLINE_BUNDLE_WHEEL_BYTES,
            MAX_OFFLINE_BUNDLE_WHEELS,
        )

        if (
            not isinstance(candidate, DiffusersOfflineRuntimeCandidate)
            or candidate.installable is not False
            or candidate.python_version != "3.14"
            or not isinstance(candidate.packages, tuple)
            or not isinstance(candidate.candidate_fingerprint, str)
            or not _DIGEST.fullmatch(candidate.candidate_fingerprint)
            or not isinstance(candidate.bundle_fingerprint, str)
            or not _DIGEST.fullmatch(candidate.bundle_fingerprint)
            or not isinstance(candidate.archive_sha256, str)
            or not _DIGEST.fullmatch(candidate.archive_sha256)
            or isinstance(candidate.archive_size_bytes, bool)
            or not isinstance(candidate.archive_size_bytes, int)
            or not 1 <= candidate.archive_size_bytes <= (
                MAX_OFFLINE_BUNDLE_TOTAL_BYTES + 16 * 1024 * 1024
            )
        ):
            raise RuntimeConsentWorkflowError("diffusers_offline_candidate_invalid")

        packages: dict[str, tuple[str, int, str]] = {}
        total_size = 0
        for item in candidate.packages:
            if (
                not isinstance(item, tuple)
                or len(item) != 4
                or not isinstance(item[0], str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item[0])
                or item[0] in packages
                or not isinstance(item[1], str)
                or not item[1]
                or len(item[1]) > 128
                or isinstance(item[2], bool)
                or not isinstance(item[2], int)
                or not 1 <= item[2] <= MAX_OFFLINE_BUNDLE_WHEEL_BYTES
                or not isinstance(item[3], str)
                or not _DIGEST.fullmatch(item[3])
            ):
                raise RuntimeConsentWorkflowError("diffusers_offline_candidate_invalid")
            packages[item[0]] = (item[1], item[2], item[3])
            total_size += item[2]
        if (
            any(
                name not in packages or packages[name][0] != version
                for name, version in DIFFUSERS_OFFLINE_ROOTS.items()
            )
            or len(packages) > MAX_OFFLINE_BUNDLE_WHEELS
            or total_size > MAX_OFFLINE_BUNDLE_TOTAL_BYTES
            or candidate.archive_size_bytes < total_size
        ):
            raise RuntimeConsentWorkflowError("diffusers_offline_candidate_invalid")

        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="diffusers",
            version=packages["diffusers"][0],
            target=(
                DIFFUSERS_OFFLINE_TARGET["os"],
                DIFFUSERS_OFFLINE_TARGET["architecture"],
                DIFFUSERS_OFFLINE_TARGET["backend"],
                "macos-arm64",
            ),
            source_kind="offline_bundle",
            python_version=candidate.python_version,
            bundle_fingerprint=candidate.bundle_fingerprint,
            archive_sha256=candidate.archive_sha256,
            archive_size_bytes=candidate.archive_size_bytes,
        )

    def to_document(self) -> dict[str, Any]:
        if self.source_kind == "signed_manifest_v2":
            # Preserve the persisted v1 identity shape for existing decisions.
            return {
                "manifest_sequence": self.manifest_sequence,
                "manifest_sha256": self.manifest_sha256,
                "candidate_fingerprint": self.candidate_fingerprint,
                "runtime_id": self.runtime_id,
                "version": self.version,
                "target": list(self.target),
            }
        if self.source_kind == "direct_upstream_pypi":
            return {
                "source_kind": self.source_kind,
                "upstream_source": self.upstream_source,
                "wheelhouse_fingerprint": self.wheelhouse_fingerprint,
                "python_version": self.python_version,
                "candidate_fingerprint": self.candidate_fingerprint,
                "runtime_id": self.runtime_id,
                "version": self.version,
                "target": list(self.target),
            }
        if self.source_kind == "comfyui_offline_bundle":
            return {
                "source_kind": self.source_kind,
                "upstream_source": self.upstream_source,
                "upstream_commit": self.upstream_commit,
                "python_version": self.python_version,
                "bundle_fingerprint": self.bundle_fingerprint,
                "archive_sha256": self.archive_sha256,
                "archive_size_bytes": self.archive_size_bytes,
                "candidate_fingerprint": self.candidate_fingerprint,
                "runtime_id": self.runtime_id,
                "version": self.version,
                "target": list(self.target),
            }
        if self.source_kind == "offline_bundle":
            return {
                "source_kind": self.source_kind,
                "python_version": self.python_version,
                "bundle_fingerprint": self.bundle_fingerprint,
                "archive_sha256": self.archive_sha256,
                "archive_size_bytes": self.archive_size_bytes,
                "candidate_fingerprint": self.candidate_fingerprint,
                "runtime_id": self.runtime_id,
                "version": self.version,
                "target": list(self.target),
            }
        return {
            "source_kind": self.source_kind,
            "upstream_source": self.upstream_source,
            "release_repository": self.release_repository,
            "release_tag": self.release_tag,
            "asset_name": self.asset_name,
            "asset_url": self.asset_url,
            "asset_size_bytes": self.asset_size_bytes,
            "publisher_sha256": self.publisher_sha256,
            "candidate_fingerprint": self.candidate_fingerprint,
            "runtime_id": self.runtime_id,
            "version": self.version,
            "target": list(self.target),
        }


@dataclass(frozen=True, slots=True)
class RuntimeConsentPackageArtifact:
    """One package in a multi-artifact Runtime review; digests retain source semantics."""

    project: str
    version: str
    filename: str
    artifact_url: str
    size_bytes: int
    sha256: str
    digest_source: str

    def to_document(self) -> dict[str, object]:
        return {
            "project": self.project,
            "version": self.version,
            "filename": self.filename,
            "artifact_url": self.artifact_url,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "digest_source": self.digest_source,
        }


@dataclass(frozen=True, slots=True)
class RuntimeConsentReview:
    """Candidate review payload assembled exclusively from a current source candidate."""

    identity: RuntimeConsentIdentity
    package_size_bytes: int
    package_sha256: str | None
    artifact_url: str | None
    license_id: str
    source_url: str
    source_revision: str
    provenance_url: str
    dependency_ids: tuple[str, ...]
    review_metadata_complete: bool
    is_update: bool
    installed_version: str | None
    package_artifacts: tuple[RuntimeConsentPackageArtifact, ...] = ()
    is_prerelease: bool = False
    backend_execution_available: bool = False
    backend_readiness_code: str = "not_checked"
    review_details: tuple[str, ...] = ()

    @property
    def approval_ready(self) -> bool:
        """Whether the current source-specific review has all installer inputs."""
        if self.identity.source_kind == "signed_manifest_v2":
            return self.review_metadata_complete
        if self.identity.source_kind in {"offline_bundle", "comfyui_offline_bundle"}:
            # Integrity-only archives do not establish publisher identity, dependency
            # closure, license/SBOM approval or the OS-enforced offline execution gate.
            return False
        if self.identity.source_kind == "direct_upstream_release":
            return (
                self.identity.runtime_id in {"llama.cpp-cli", "stable-diffusion.cpp"}
                and self.review_metadata_complete is False
                and self.package_sha256 is None
                and self.artifact_url == self.identity.asset_url
                and self.package_size_bytes == self.identity.asset_size_bytes
                and self.source_url == (
                    f"https://github.com/{self.identity.release_repository}/releases/tag/"
                    f"{self.identity.release_tag}"
                )
                and self.source_revision == self.identity.release_tag
                and self.provenance_url == self.source_url
                and not self.package_artifacts
                and type(self.is_prerelease) is bool
            )
        if (
            self.identity.source_kind == "direct_upstream_pypi"
            and self.identity.runtime_id == "diffusers"
            and self.backend_execution_available is not True
        ):
            return False
        if (
            self.identity.source_kind != "direct_upstream_pypi"
            or self.review_metadata_complete
            or self.package_sha256 is not None
            or self.artifact_url is not None
            or self.source_url != "https://pypi.org"
            or not self.package_artifacts
            or len(self.package_artifacts) > 128
            or self.identity.python_version not in {"3.11", "3.12", "3.13", "3.14"}
        ):
            return False
        from urllib.parse import urlsplit

        if self.identity.runtime_id == "openvino":
            from agent.inference.openvino_wheelhouse_contract import (
                OPENVINO_WHEELHOUSE_ROOTS as required_roots,
            )
        elif self.identity.runtime_id == "mlx-lm":
            from agent.inference.mlx_lm_wheelhouse_contract import (
                MLX_LM_WHEELHOUSE_ROOTS as required_roots,
            )
        elif self.identity.runtime_id == "diffusers":
            from agent.inference.diffusers_wheelhouse_contract import (
                DIFFUSERS_WHEELHOUSE_ROOTS as required_roots,
            )
        else:
            return False

        projects: dict[str, str] = {}
        total_size = 0
        for item in self.package_artifacts:
            if (
                not isinstance(item.project, str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item.project)
                or item.project in projects
                or not isinstance(item.version, str)
                or not item.version
                or not isinstance(item.filename, str)
                or not item.filename.endswith(".whl")
                or isinstance(item.size_bytes, bool)
                or not isinstance(item.size_bytes, int)
                or item.size_bytes < 1
                or not isinstance(item.sha256, str)
                or not _DIGEST.fullmatch(item.sha256)
                or item.digest_source != "pypi_release_metadata_unverified"
            ):
                return False
            try:
                parsed = urlsplit(item.artifact_url)
                port = parsed.port
            except ValueError:
                return False
            if (
                parsed.scheme != "https"
                or parsed.hostname != "files.pythonhosted.org"
                or parsed.username is not None
                or parsed.password is not None
                or port not in (None, 443)
                or parsed.query
                or parsed.fragment
                or parsed.path.rsplit("/", 1)[-1] != item.filename
            ):
                return False
            projects[item.project] = item.version
            total_size += item.size_bytes
        return (
            all(projects.get(name) == version for name, version in required_roots.items())
            and total_size == self.package_size_bytes
            and 1 <= total_size <= 1024 * 1024 * 1024
        )

    @classmethod
    def from_openvino_direct_candidate(
        cls,
        candidate,
        release_set,
        *,
        installed_version: str | None = None,
    ) -> RuntimeConsentReview:
        from agent.inference.openvino_pypi_acquisition import OpenVinoPyPiReleaseSet
        from agent.inference.openvino_runtime_candidate import (
            OpenVinoDirectUpstreamCandidate,
        )

        if (
            not isinstance(candidate, OpenVinoDirectUpstreamCandidate)
            or not isinstance(release_set, OpenVinoPyPiReleaseSet)
            or candidate.python_version != release_set.python_version
            or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint
        ):
            raise RuntimeConsentWorkflowError("openvino_direct_upstream_review_invalid")
        candidate_packages = {
            project: (version, size, digest)
            for project, version, size, digest in candidate.packages
        }
        release_projects = [wheel.project for wheel in release_set.wheels]
        if (
            len(candidate_packages) != len(candidate.packages)
            or len(release_projects) != len(candidate_packages)
            or len(set(release_projects)) != len(release_projects)
            or set(candidate_packages) != set(release_projects)
        ):
            raise RuntimeConsentWorkflowError("openvino_direct_upstream_review_invalid")

        artifacts = []
        total_size = 0
        for wheel in sorted(release_set.wheels, key=lambda item: item.project):
            expected = candidate_packages.get(wheel.project)
            if expected != (wheel.version, wheel.size_bytes, wheel.sha256):
                raise RuntimeConsentWorkflowError("openvino_direct_upstream_review_invalid")
            total_size += wheel.size_bytes
            artifacts.append(RuntimeConsentPackageArtifact(
                project=wheel.project,
                version=wheel.version,
                filename=wheel.filename,
                artifact_url=wheel.url,
                size_bytes=wheel.size_bytes,
                sha256=wheel.sha256,
                digest_source="pypi_release_metadata_unverified",
            ))
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        identity = RuntimeConsentIdentity.from_openvino_direct_candidate(candidate)
        return cls(
            identity=identity,
            package_size_bytes=total_size,
            package_sha256=None,
            artifact_url=None,
            license_id="",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=tuple(
                f"{item.project}@{item.version}"
                for item in artifacts
                if item.project not in {"openvino", "openvino-genai", "openvino-tokenizers"}
            ),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != identity.version,
            installed_version=installed_version,
            package_artifacts=tuple(artifacts),
        )

    @classmethod
    def from_mlx_lm_direct_candidate(
        cls,
        candidate,
        release_set,
        *,
        installed_version: str | None = None,
    ) -> RuntimeConsentReview:
        from agent.inference.mlx_lm_pypi_acquisition import MlxLmPyPiReleaseSet
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
        )

        if (
            not isinstance(candidate, MlxLmDirectUpstreamCandidate)
            or not isinstance(release_set, MlxLmPyPiReleaseSet)
            or candidate.python_version != release_set.python_version
            or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint
        ):
            raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_review_invalid")
        candidate_packages = {
            project: (version, size, digest)
            for project, version, size, digest in candidate.packages
        }
        release_projects = [wheel.project for wheel in release_set.wheels]
        if (
            len(candidate_packages) != len(candidate.packages)
            or len(release_projects) != len(candidate_packages)
            or len(set(release_projects)) != len(release_projects)
            or set(candidate_packages) != set(release_projects)
        ):
            raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_review_invalid")

        artifacts = []
        total_size = 0
        for wheel in sorted(release_set.wheels, key=lambda item: item.project):
            expected = candidate_packages.get(wheel.project)
            if expected != (wheel.version, wheel.size_bytes, wheel.sha256):
                raise RuntimeConsentWorkflowError("mlx_lm_direct_upstream_review_invalid")
            total_size += wheel.size_bytes
            artifacts.append(RuntimeConsentPackageArtifact(
                project=wheel.project,
                version=wheel.version,
                filename=wheel.filename,
                artifact_url=wheel.url,
                size_bytes=wheel.size_bytes,
                sha256=wheel.sha256,
                digest_source="pypi_release_metadata_unverified",
            ))
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        identity = RuntimeConsentIdentity.from_mlx_lm_direct_candidate(candidate)
        return cls(
            identity=identity,
            package_size_bytes=total_size,
            package_sha256=None,
            artifact_url=None,
            license_id="MIT",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=tuple(
                f"{item.project}@{item.version}"
                for item in artifacts
                if item.project not in {"mlx-lm"}
            ),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != identity.version,
            installed_version=installed_version,
            package_artifacts=tuple(artifacts),
        )


    @classmethod
    def from_diffusers_direct_candidate(
        cls,
        candidate,
        release_set,
        *,
        installed_version: str | None = None,
        backend_execution_available: bool = False,
        backend_readiness_code: str | None = None,
    ) -> RuntimeConsentReview:
        from agent.inference.diffusers_pypi_acquisition import DiffusersPyPiReleaseSet
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
        )

        if (
            not isinstance(candidate, DiffusersDirectUpstreamCandidate)
            or not isinstance(release_set, DiffusersPyPiReleaseSet)
            or candidate.python_version != release_set.python_version
            or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint
        ):
            raise RuntimeConsentWorkflowError("diffusers_direct_upstream_review_invalid")
        candidate_packages = {
            project: (version, size, digest)
            for project, version, size, digest in candidate.packages
        }
        release_projects = [wheel.project for wheel in release_set.wheels]
        if (
            len(candidate_packages) != len(candidate.packages)
            or len(release_projects) != len(candidate_packages)
            or len(set(release_projects)) != len(release_projects)
            or set(candidate_packages) != set(release_projects)
        ):
            raise RuntimeConsentWorkflowError("diffusers_direct_upstream_review_invalid")

        artifacts = []
        total_size = 0
        for wheel in sorted(release_set.wheels, key=lambda item: item.project):
            expected = candidate_packages.get(wheel.project)
            if expected != (wheel.version, wheel.size_bytes, wheel.sha256):
                raise RuntimeConsentWorkflowError("diffusers_direct_upstream_review_invalid")
            total_size += wheel.size_bytes
            artifacts.append(RuntimeConsentPackageArtifact(
                project=wheel.project,
                version=wheel.version,
                filename=wheel.filename,
                artifact_url=wheel.url,
                size_bytes=wheel.size_bytes,
                sha256=wheel.sha256,
                digest_source="pypi_release_metadata_unverified",
            ))
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        identity = RuntimeConsentIdentity.from_diffusers_direct_candidate(candidate)
        return cls(
            identity=identity,
            package_size_bytes=total_size,
            package_sha256=None,
            artifact_url=None,
            license_id="MIT",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=tuple(
                f"{item.project}@{item.version}"
                for item in artifacts
                if item.project not in {"diffusers"}
            ),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != identity.version,
            installed_version=installed_version,
            package_artifacts=tuple(artifacts),
            backend_execution_available=backend_execution_available is True,
            backend_readiness_code=(
                backend_readiness_code
                if isinstance(backend_readiness_code, str)
                and re.fullmatch(r"[a-z][a-z0-9_]{0,95}", backend_readiness_code)
                else (
                    "backend_local_python_available"
                    if backend_execution_available is True
                    else "backend_local_python_unavailable"
                )
            ),
        )

    @classmethod
    def from_stable_diffusion_cpp_release_review(
        cls,
        release_review,
        *,
        installed_version: str | None = None,
    ) -> RuntimeConsentReview:
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        if not isinstance(release_review, OfficialRuntimeReleaseReview):
            raise RuntimeConsentWorkflowError(
                "stable_diffusion_cpp_release_review_invalid"
            )
        asset = release_review.asset
        if asset.repository != "leejet/stable-diffusion.cpp" or (
            asset.target_os, asset.target_architecture
        ) != ("darwin", "arm64"):
            raise RuntimeConsentWorkflowError(
                "stable_diffusion_cpp_release_review_invalid"
            )
        identity = RuntimeConsentIdentity(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=release_review.review_fingerprint,
            runtime_id="stable-diffusion.cpp",
            version=asset.tag_name,
            target=("darwin", "arm64", "cpu", "macos-arm64"),
            source_kind="direct_upstream_release",
            upstream_source="https://github.com/leejet/stable-diffusion.cpp",
            release_repository=asset.repository,
            release_tag=asset.tag_name,
            asset_name=asset.name,
            asset_url=asset.download_url,
            asset_size_bytes=asset.size_bytes,
            publisher_sha256=asset.publisher_sha256,
        )
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        return cls(
            identity=identity,
            package_size_bytes=asset.size_bytes,
            package_sha256=None,
            artifact_url=asset.download_url,
            license_id="MIT",
            source_url=asset.release_url,
            source_revision=asset.tag_name,
            provenance_url=asset.release_url,
            dependency_ids=(),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != asset.tag_name,
            installed_version=installed_version,
            is_prerelease=asset.is_prerelease,
        )

    @classmethod
    def from_llama_cpp_release_review(
        cls,
        release_review,
        *,
        installed_version: str | None = None,
    ) -> RuntimeConsentReview:
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        if not isinstance(release_review, OfficialRuntimeReleaseReview):
            raise RuntimeConsentWorkflowError("llama_cpp_release_review_invalid")
        asset = release_review.asset
        identity = RuntimeConsentIdentity(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=release_review.review_fingerprint,
            runtime_id="llama.cpp-cli",
            version=asset.tag_name,
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="direct_upstream_release",
            upstream_source="https://github.com/ggml-org/llama.cpp",
            release_repository=asset.repository,
            release_tag=asset.tag_name,
            asset_name=asset.name,
            asset_url=asset.download_url,
            asset_size_bytes=asset.size_bytes,
            publisher_sha256=asset.publisher_sha256,
        )
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        release_url = asset.release_url
        return cls(
            identity=identity,
            package_size_bytes=asset.size_bytes,
            package_sha256=None,
            artifact_url=asset.download_url,
            license_id="MIT",
            source_url=release_url,
            source_revision=asset.tag_name,
            provenance_url=release_url,
            dependency_ids=(),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != asset.tag_name,
            installed_version=installed_version,
            is_prerelease=asset.is_prerelease,
        )

    @classmethod
    def from_diffusers_offline_candidate(
        cls,
        candidate,
        *,
        installed_version: str | None = None,
    ) -> RuntimeConsentReview:
        identity = RuntimeConsentIdentity.from_diffusers_offline_candidate(candidate)
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        return cls(
            identity=identity,
            package_size_bytes=identity.archive_size_bytes,
            package_sha256=identity.archive_sha256,
            artifact_url=None,
            license_id="",
            source_url="local://diffusers-offline-bundle",
            source_revision=identity.bundle_fingerprint,
            provenance_url="",
            dependency_ids=tuple(
                f"{name}@{version}"
                for name, version, _size, _digest in candidate.packages
                if name != "diffusers"
            ),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != identity.version,
            installed_version=installed_version,
        )

    @classmethod
    def from_candidate(
        cls,
        candidate: RuntimeCatalogCandidate,
        *,
        installed_version: str | None = None,
    ) -> RuntimeConsentReview:
        identity = RuntimeConsentIdentity.from_candidate(candidate)
        package = candidate.package
        if not candidate.review_metadata_complete:
            raise RuntimeConsentWorkflowError("runtime_candidate_review_metadata_incomplete")
        if (
            isinstance(package.archive.size_bytes, bool)
            or not isinstance(package.archive.size_bytes, int)
            or package.archive.size_bytes < 1
            or not _DIGEST.fullmatch(package.archive.sha256)
        ):
            raise RuntimeConsentWorkflowError("runtime_candidate_artifact_identity_invalid")
        is_update = installed_version is not None and installed_version != candidate.version
        if installed_version is not None and (
            not isinstance(installed_version, str) or not installed_version.strip()
        ):
            raise RuntimeConsentWorkflowError("invalid_installed_runtime_version")
        return cls(
            identity=identity,
            package_size_bytes=package.archive.size_bytes,
            package_sha256=package.archive.sha256,
            artifact_url=package.artifact_url,
            license_id=package.license_id or "",
            source_url=package.source_url or "",
            source_revision=package.source_revision or "",
            provenance_url=package.provenance_url or "",
            dependency_ids=tuple(
                f"{item.runtime_id}@{item.version}"
                for item in candidate.dependency_closure
                if item.runtime_id != candidate.runtime_id
            ),
            review_metadata_complete=candidate.review_metadata_complete,
            is_update=is_update,
            installed_version=installed_version,
        )


@dataclass(frozen=True, slots=True)
class RuntimeConsentDecision:
    """A short-lived, one-candidate decision; approval is not installer authority."""

    decision_id: str
    action: Literal["approve", "decline", "defer", "review_required", "expired"]
    identity: RuntimeConsentIdentity
    created_at: datetime
    expires_at: datetime
    explicit_update_approval: bool
    installed_version: str | None = None
    consumed: bool = False

    @property
    def usable_approval(self) -> bool:
        return self.action == "approve" and not self.consumed and datetime.now(UTC) < self.expires_at


class RuntimeConsentDecisionStore:
    """Private, atomic decision journal under an already-existing app state root.

    The store creates only its own runtime-security directory after an explicit
    user decision. It never creates runtime staging/install directories.
    """

    _DIRECTORY = "runtime-security"
    _FILENAME = "runtime-consent-decisions.json"

    def __init__(self, app_state_root: str | os.PathLike[str], *, ttl: timedelta = timedelta(minutes=15)) -> None:
        root = Path(app_state_root)
        if not root.is_absolute() or root.is_symlink():
            raise RuntimeConsentWorkflowError("unsafe_app_state_root")
        if ttl <= timedelta(0) or ttl > timedelta(hours=1):
            raise RuntimeConsentWorkflowError("invalid_runtime_consent_ttl")
        self._root = root
        self._directory = root / self._DIRECTORY
        self._path = self._directory / self._FILENAME
        self._ttl = ttl
        self._lock = _CONSENT_STORE_LOCK

    @property
    def path(self) -> Path:
        return self._path

    def decide(
        self,
        *,
        reviewed: RuntimeConsentReview,
        current: RuntimeConsentReview | None,
        submitted_identity: RuntimeConsentIdentity,
        action: str,
        explicit_update_approval: bool = False,
        now: datetime | None = None,
    ) -> RuntimeConsentDecision:
        if not isinstance(action, str) or action not in _ACTIONS:
            raise RuntimeConsentWorkflowError("invalid_runtime_consent_action")
        if not isinstance(reviewed, RuntimeConsentReview):
            raise RuntimeConsentWorkflowError("runtime_consent_review_required")
        if not isinstance(submitted_identity, RuntimeConsentIdentity):
            raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
        moment = now or datetime.now(UTC)
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise RuntimeConsentWorkflowError("runtime_consent_clock_must_be_timezone_aware")
        if current is None or not isinstance(current, RuntimeConsentReview) or reviewed.identity != submitted_identity or current != reviewed:
            return RuntimeConsentDecision(
                decision_id=uuid.uuid4().hex,
                action="review_required",
                identity=reviewed.identity,
                created_at=moment,
                expires_at=moment,
                explicit_update_approval=False,
                installed_version=reviewed.installed_version,
            )
        if action == "approve" and not reviewed.approval_ready:
            if reviewed.identity.source_kind == "offline_bundle":
                raise RuntimeConsentWorkflowError(
                    "diffusers_offline_security_review_required"
                )
            if reviewed.identity.source_kind == "comfyui_offline_bundle":
                raise RuntimeConsentWorkflowError(
                    "comfyui_unsigned_bundle_installability_gates_incomplete"
                )
            raise RuntimeConsentWorkflowError("runtime_candidate_review_metadata_incomplete")
        if action != "approve" and explicit_update_approval is not False:
            raise RuntimeConsentWorkflowError("unexpected_update_approval_flag")
        if reviewed.is_update:
            if action == "approve" and explicit_update_approval is not True:
                raise RuntimeConsentWorkflowError("explicit_update_approval_required")
        elif explicit_update_approval is not False:
            raise RuntimeConsentWorkflowError("unexpected_update_approval_flag")

        decision = RuntimeConsentDecision(
            decision_id=uuid.uuid4().hex,
            action=action,  # type: ignore[arg-type]
            identity=reviewed.identity,
            created_at=moment,
            expires_at=moment + self._ttl,
            explicit_update_approval=explicit_update_approval,
            installed_version=reviewed.installed_version if reviewed.is_update else None,
        )
        with self._lock:
            records = self._load()
            records.append(self._serialize(decision))
            self._write(records[-256:])
        return decision

    def get(self, decision_id: str, *, now: datetime | None = None) -> RuntimeConsentDecision | None:
        if not isinstance(decision_id, str) or not re.fullmatch(r"[0-9a-f]{32}", decision_id):
            return None
        moment = now or datetime.now(UTC)
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise RuntimeConsentWorkflowError("runtime_consent_clock_must_be_timezone_aware")
        with self._lock:
            for record in reversed(self._load()):
                if record.get("decision_id") == decision_id:
                    decision = self._deserialize(record)
                    if moment >= decision.expires_at and decision.action in {"approve", "decline", "defer"}:
                        return RuntimeConsentDecision(
                            decision_id=decision.decision_id,
                            action="expired",
                            identity=decision.identity,
                            created_at=decision.created_at,
                            expires_at=decision.expires_at,
                            explicit_update_approval=decision.explicit_update_approval,
                            installed_version=decision.installed_version,
                        )
                    return decision
        return None

    def consume_approval(
        self,
        decision_id: str,
        *,
        identity: RuntimeConsentIdentity,
        installed_version: str | None = None,
        now: datetime | None = None,
    ) -> RuntimeConsentDecision | None:
        """Atomically consume one unexpired approval for the exact candidate."""
        moment = now or datetime.now(UTC)
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise RuntimeConsentWorkflowError("runtime_consent_clock_must_be_timezone_aware")
        if not isinstance(decision_id, str) or not re.fullmatch(r"[0-9a-f]{32}", decision_id):
            return None
        with self._lock:
            records = self._load()
            for index in range(len(records) - 1, -1, -1):
                record = records[index]
                if record.get("decision_id") != decision_id:
                    continue
                decision = self._deserialize(record)
                if (
                    decision.action != "approve"
                    or decision.consumed
                    or moment >= decision.expires_at
                    or decision.identity != identity
                    or decision.installed_version != installed_version
                ):
                    return None
                records[index] = {**record, "consumed": True}
                self._write(records)
                return RuntimeConsentDecision(
                    decision_id=decision.decision_id,
                    action=decision.action,
                    identity=decision.identity,
                    created_at=decision.created_at,
                    expires_at=decision.expires_at,
                    explicit_update_approval=decision.explicit_update_approval,
                    installed_version=decision.installed_version,
                    consumed=True,
                )
        return None

    def _load(self) -> list[dict[str, Any]]:
        if self._root.is_symlink() or not self._root.is_dir():
            raise RuntimeConsentWorkflowError("app_state_root_unavailable")
        if self._directory.is_symlink():
            raise RuntimeConsentWorkflowError("runtime_consent_directory_symlink_forbidden")
        if not self._directory.exists():
            return []
        try:
            info = self._directory.lstat()
            if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) & 0o077:
                raise RuntimeConsentWorkflowError("runtime_consent_directory_not_private")
            if self._path.is_symlink():
                raise RuntimeConsentWorkflowError("runtime_consent_store_symlink_forbidden")
            if not self._path.exists():
                return []
            file_info = self._path.lstat()
            if not stat.S_ISREG(file_info.st_mode) or stat.S_IMODE(file_info.st_mode) & 0o077 or file_info.st_size > _MAX_STORE_BYTES:
                raise RuntimeConsentWorkflowError("runtime_consent_store_invalid")
            raw = self._path.read_text(encoding="utf-8")
            document = json.loads(raw, object_pairs_hook=self._reject_duplicate_keys)
        except RuntimeConsentWorkflowError:
            raise
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise RuntimeConsentWorkflowError("runtime_consent_store_unavailable") from exc
        if not isinstance(document, dict) or set(document) != {"schema_version", "decisions"} or type(document["schema_version"]) is not int or document["schema_version"] != 1:
            raise RuntimeConsentWorkflowError("runtime_consent_store_invalid")
        decisions = document["decisions"]
        if not isinstance(decisions, list) or len(decisions) > 256 or any(not isinstance(item, dict) for item in decisions):
            raise RuntimeConsentWorkflowError("runtime_consent_store_invalid")
        for item in decisions:
            self._deserialize(item)
        return decisions

    def _write(self, decisions: list[dict[str, Any]]) -> None:
        try:
            if self._root.is_symlink() or not self._root.is_dir():
                raise RuntimeConsentWorkflowError("app_state_root_unavailable")
            if not self._directory.exists():
                self._directory.mkdir(mode=0o700)
            if self._directory.is_symlink() or not self._directory.is_dir():
                raise RuntimeConsentWorkflowError("runtime_consent_directory_unavailable")
            os.chmod(self._directory, 0o700)
            payload = json.dumps(
                {"schema_version": 1, "decisions": decisions},
                sort_keys=True, separators=(",", ":"), ensure_ascii=True,
            ).encode("utf-8")
            if len(payload) > _MAX_STORE_BYTES:
                raise RuntimeConsentWorkflowError("runtime_consent_store_limit")
            fd, temporary = tempfile.mkstemp(prefix=".runtime-consent-", dir=self._directory)
            try:
                if os.name != "nt":
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, "wb") as stream:
                    fd = -1
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                if self._path.is_symlink():
                    raise RuntimeConsentWorkflowError("runtime_consent_store_symlink_forbidden")
                os.replace(temporary, self._path)
                temporary = ""
                if os.name != "nt":
                    try:
                        directory_fd = os.open(self._directory, os.O_RDONLY)
                        try:
                            os.fsync(directory_fd)
                        finally:
                            os.close(directory_fd)
                    except OSError:
                        # Some supported filesystems do not permit directory fsync.
                        pass
            finally:
                if fd >= 0:
                    os.close(fd)
                if temporary:
                    try:
                        os.unlink(temporary)
                    except OSError:
                        pass
        except RuntimeConsentWorkflowError:
            raise
        except OSError as exc:
            raise RuntimeConsentWorkflowError("runtime_consent_persist_failed") from exc

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeConsentWorkflowError("runtime_consent_duplicate_json_key")
            result[key] = value
        return result

    @staticmethod
    def _serialize(decision: RuntimeConsentDecision) -> dict[str, Any]:
        return {
            "decision_id": decision.decision_id,
            "action": decision.action,
            "identity": decision.identity.to_document(),
            "created_at": decision.created_at.isoformat(),
            "expires_at": decision.expires_at.isoformat(),
            "explicit_update_approval": decision.explicit_update_approval,
            "installed_version": decision.installed_version,
            "consumed": decision.consumed,
        }

    @staticmethod
    def _deserialize(record: dict[str, Any]) -> RuntimeConsentDecision:
        if set(record) != {"decision_id", "action", "identity", "created_at", "expires_at", "explicit_update_approval", "installed_version", "consumed"}:
            raise RuntimeConsentWorkflowError("runtime_consent_record_invalid")
        raw_identity = record["identity"]
        if not isinstance(raw_identity, dict):
            raise RuntimeConsentWorkflowError("runtime_consent_record_invalid")
        if set(raw_identity) == {
            "manifest_sequence", "manifest_sha256", "candidate_fingerprint", "runtime_id", "version", "target"
        }:
            identity = RuntimeConsentIdentity(
                manifest_sequence=raw_identity["manifest_sequence"],
                manifest_sha256=raw_identity["manifest_sha256"],
                candidate_fingerprint=raw_identity["candidate_fingerprint"],
                runtime_id=raw_identity["runtime_id"],
                version=raw_identity["version"],
                target=tuple(raw_identity["target"]) if isinstance(raw_identity["target"], list) else raw_identity["target"],
            )
        elif set(raw_identity) == {
            "source_kind", "upstream_source", "wheelhouse_fingerprint", "python_version",
            "candidate_fingerprint", "runtime_id", "version", "target",
        }:
            identity = RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=raw_identity["candidate_fingerprint"],
                runtime_id=raw_identity["runtime_id"],
                version=raw_identity["version"],
                target=tuple(raw_identity["target"]) if isinstance(raw_identity["target"], list) else raw_identity["target"],
                source_kind=raw_identity["source_kind"],
                upstream_source=raw_identity["upstream_source"],
                wheelhouse_fingerprint=raw_identity["wheelhouse_fingerprint"],
                python_version=raw_identity["python_version"],
            )
        elif set(raw_identity) == {
            "source_kind", "upstream_source", "upstream_commit", "python_version",
            "bundle_fingerprint", "archive_sha256", "archive_size_bytes",
            "candidate_fingerprint", "runtime_id", "version", "target",
        }:
            identity = RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=raw_identity["candidate_fingerprint"],
                runtime_id=raw_identity["runtime_id"],
                version=raw_identity["version"],
                target=tuple(raw_identity["target"]) if isinstance(raw_identity["target"], list) else raw_identity["target"],
                source_kind=raw_identity["source_kind"],
                upstream_source=raw_identity["upstream_source"],
                upstream_commit=raw_identity["upstream_commit"],
                python_version=raw_identity["python_version"],
                bundle_fingerprint=raw_identity["bundle_fingerprint"],
                archive_sha256=raw_identity["archive_sha256"],
                archive_size_bytes=raw_identity["archive_size_bytes"],
            )
        elif set(raw_identity) == {
            "source_kind", "python_version", "bundle_fingerprint", "archive_sha256",
            "archive_size_bytes", "candidate_fingerprint", "runtime_id", "version", "target",
        }:
            identity = RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=raw_identity["candidate_fingerprint"],
                runtime_id=raw_identity["runtime_id"],
                version=raw_identity["version"],
                target=tuple(raw_identity["target"]) if isinstance(raw_identity["target"], list) else raw_identity["target"],
                source_kind=raw_identity["source_kind"],
                python_version=raw_identity["python_version"],
                bundle_fingerprint=raw_identity["bundle_fingerprint"],
                archive_sha256=raw_identity["archive_sha256"],
                archive_size_bytes=raw_identity["archive_size_bytes"],
            )
        elif set(raw_identity) == {
            "source_kind", "upstream_source", "release_repository", "release_tag",
            "asset_name", "asset_url", "asset_size_bytes", "publisher_sha256",
            "candidate_fingerprint", "runtime_id", "version", "target",
        }:
            identity = RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=raw_identity["candidate_fingerprint"],
                runtime_id=raw_identity["runtime_id"],
                version=raw_identity["version"],
                target=tuple(raw_identity["target"]) if isinstance(raw_identity["target"], list) else raw_identity["target"],
                source_kind=raw_identity["source_kind"],
                upstream_source=raw_identity["upstream_source"],
                release_repository=raw_identity["release_repository"],
                release_tag=raw_identity["release_tag"],
                asset_name=raw_identity["asset_name"],
                asset_url=raw_identity["asset_url"],
                asset_size_bytes=raw_identity["asset_size_bytes"],
                publisher_sha256=raw_identity["publisher_sha256"],
            )
        else:
            raise RuntimeConsentWorkflowError("runtime_consent_record_invalid")
        if (
            not isinstance(record["decision_id"], str)
            or not re.fullmatch(r"[0-9a-f]{32}", record["decision_id"])
            or not isinstance(record["action"], str)
            or record["action"] not in _ACTIONS
            or type(record["explicit_update_approval"]) is not bool
            or (record["installed_version"] is not None and (not isinstance(record["installed_version"], str) or not record["installed_version"].strip()))
            or (record["action"] == "approve" and (record["explicit_update_approval"] != (record["installed_version"] is not None)))
            or type(record["consumed"]) is not bool
        ):
            raise RuntimeConsentWorkflowError("runtime_consent_record_invalid")
        try:
            created = datetime.fromisoformat(record["created_at"])
            expires = datetime.fromisoformat(record["expires_at"])
        except (TypeError, ValueError) as exc:
            raise RuntimeConsentWorkflowError("runtime_consent_record_invalid") from exc
        if created.tzinfo is None or expires.tzinfo is None or expires <= created:
            raise RuntimeConsentWorkflowError("runtime_consent_record_invalid")
        return RuntimeConsentDecision(
            decision_id=record["decision_id"],
            action=record["action"],
            identity=identity,
            created_at=created.astimezone(UTC),
            expires_at=expires.astimezone(UTC),
            explicit_update_approval=record["explicit_update_approval"],
            installed_version=record["installed_version"],
            consumed=record["consumed"],
        )
