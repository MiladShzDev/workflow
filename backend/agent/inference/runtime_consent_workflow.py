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
_ACTIONS = frozenset({"approve", "decline", "defer"})
_MAX_STORE_BYTES = 1024 * 1024
_CONSENT_STORE_LOCK = threading.RLock()


class RuntimeConsentWorkflowError(RuntimeError):
    """A runtime consent decision cannot be safely accepted or persisted."""


@dataclass(frozen=True, slots=True)
class RuntimeConsentIdentity:
    """Exact consent identity for either signed-manifest or direct-upstream candidates."""

    manifest_sequence: int | None
    manifest_sha256: str | None
    candidate_fingerprint: str
    runtime_id: str
    version: str
    target: tuple[str, str, str, str]
    source_kind: Literal["signed_manifest_v2", "direct_upstream_pypi"] = "signed_manifest_v2"
    upstream_source: str | None = None
    wheelhouse_fingerprint: str | None = None
    python_version: str | None = None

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
                    self.upstream_source, self.wheelhouse_fingerprint, self.python_version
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
                }
                or self.upstream_source != "https://pypi.org"
                or not isinstance(self.wheelhouse_fingerprint, str)
                or not _DIGEST.fullmatch(self.wheelhouse_fingerprint)
                or not isinstance(self.python_version, str)
                or self.python_version not in {"3.11", "3.12", "3.13", "3.14"}
            ):
                raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")
            return

        raise RuntimeConsentWorkflowError("invalid_runtime_consent_identity")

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

    @property
    def approval_ready(self) -> bool:
        """Whether the current source-specific review has all installer inputs."""
        if self.identity.source_kind == "signed_manifest_v2":
            return self.review_metadata_complete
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
    def from_mlx_lm_direct_candidate(cls, candidate) -> RuntimeConsentIdentity:
        """Bind consent to an acquired MLX-LM wheelhouse without inventing a manifest."""
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
        )

        if not isinstance(candidate, MlxLmDirectUpstreamCandidate):
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_required")
        from agent.inference.mlx_lm_wheelhouse_contract import (
            MAX_WHEEL_BYTES,
            MAX_WHEELHOUSE_BYTES,
            MLX_LM_WHEELHOUSE_ROOTS,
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")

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
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")
            versions[package[0]] = package[1]
            total_size += package[2]
            if total_size > MAX_WHEELHOUSE_BYTES:
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")

        if any(versions.get(name) != version for name, version in MLX_LM_WHEELHOUSE_ROOTS.items()):
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")
        version = versions["mlx-lm"]
        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="mlx-lm",
            version=version,
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint=candidate.wheelhouse_id,
            python_version=candidate.python_version,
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

    @property
    def approval_ready(self) -> bool:
        """Whether the current source-specific review has all installer inputs."""
        if self.identity.source_kind == "signed_manifest_v2":
            return self.review_metadata_complete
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

        if self.identity.runtime_id == "mlx-lm":
            from agent.inference.mlx_lm_wheelhouse_contract import (
                OPENVINO_WHEELHOUSE_ROOTS as required_roots,
            )
        elif self.identity.runtime_id == "mlx-lm":
            from agent.inference.mlx_lm_wheelhouse_contract import (
                MLX_LM_WHEELHOUSE_ROOTS as required_roots,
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")

        artifacts = []
        total_size = 0
        for wheel in sorted(release_set.wheels, key=lambda item: item.project):
            expected = candidate_packages.get(wheel.project)
            if expected != (wheel.version, wheel.size_bytes, wheel.sha256):
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")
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
            license_id="",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=tuple(
                f"{item.project}@{item.version}"
                for item in artifacts
                if item.project not in {"mlx-lm", "mlx-lm-genai", "mlx-lm-tokenizers"}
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")

        artifacts = []
        total_size = 0
        for wheel in sorted(release_set.wheels, key=lambda item: item.project):
            expected = candidate_packages.get(wheel.project)
            if expected != (wheel.version, wheel.size_bytes, wheel.sha256):
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")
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
            license_id="",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=tuple(
                f"{item.project}@{item.version}"
                for item in artifacts
                if item.project not in {"mlx-lm", "mlx-lm-genai", "mlx-lm-tokenizers"}
            ),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != identity.version,
            installed_version=installed_version,
            package_artifacts=tuple(artifacts),
        )

    @classmethod
    def from_mlx_lm_direct_candidate(cls, candidate) -> RuntimeConsentIdentity:
        """Bind consent to an acquired MLX-LM wheelhouse without inventing a manifest."""
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
        )

        if not isinstance(candidate, MlxLmDirectUpstreamCandidate):
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_required")
        from agent.inference.mlx_lm_wheelhouse_contract import (
            MAX_WHEEL_BYTES,
            MAX_WHEELHOUSE_BYTES,
            MLX_LM_WHEELHOUSE_ROOTS,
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")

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
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")
            versions[package[0]] = package[1]
            total_size += package[2]
            if total_size > MAX_WHEELHOUSE_BYTES:
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")

        if any(versions.get(name) != version for name, version in MLX_LM_WHEELHOUSE_ROOTS.items()):
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_candidate_invalid")
        version = versions["mlx-lm"]
        return cls(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_id="mlx-lm",
            version=version,
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint=candidate.wheelhouse_id,
            python_version=candidate.python_version,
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

    @property
    def approval_ready(self) -> bool:
        """Whether the current source-specific review has all installer inputs."""
        if self.identity.source_kind == "signed_manifest_v2":
            return self.review_metadata_complete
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

        if self.identity.runtime_id == "mlx-lm":
            from agent.inference.mlx_lm_wheelhouse_contract import (
                OPENVINO_WHEELHOUSE_ROOTS as required_roots,
            )
        elif self.identity.runtime_id == "mlx-lm":
            from agent.inference.mlx_lm_wheelhouse_contract import (
                MLX_LM_WHEELHOUSE_ROOTS as required_roots,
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")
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
            raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")

        artifacts = []
        total_size = 0
        for wheel in sorted(release_set.wheels, key=lambda item: item.project):
            expected = candidate_packages.get(wheel.project)
            if expected != (wheel.version, wheel.size_bytes, wheel.sha256):
                raise RuntimeConsentWorkflowError("mlx-lm_direct_upstream_review_invalid")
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
            license_id="",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=tuple(
                f"{item.project}@{item.version}"
                for item in artifacts
                if item.project not in {"mlx-lm", "mlx-lm-genai", "mlx-lm-tokenizers"}
            ),
            review_metadata_complete=False,
            is_update=installed_version is not None and installed_version != identity.version,
            installed_version=installed_version,
            package_artifacts=tuple(artifacts),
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
