"""Typed provenance for downloaded official Runtime release artifacts.

This record is descriptive evidence only. It is deliberately not a UMRP candidate,
does not carry signed-manifest identity, and cannot authorize installation.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path

from agent.inference.runtime_upstream_acquisition import (
    _GITHUB_RELEASE_ASSET_ADAPTERS,
    OfficialReleaseAsset,
    _matches_release_asset,
)

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_TAG = re.compile(r"[A-Za-z0-9._-]{1,128}\Z")
_ASSET = re.compile(r"[A-Za-z0-9._-]{1,256}\Z")


class UpstreamRuntimeProvenanceError(ValueError):
    """Downloaded release metadata cannot form a valid provenance record."""


@dataclass(frozen=True, slots=True)
class UpstreamRuntimeProvenance:
    """Bound release/asset/target/digest identity without signed-manifest claims."""

    repository: str
    release_tag: str
    release_url: str
    asset_name: str
    asset_url: str
    target_os: str
    target_architecture: str
    size_bytes: int
    publisher_sha256: str | None
    artifact_sha256: str
    publisher_digest_status: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.repository, str)
            or self.repository not in _GITHUB_RELEASE_ASSET_ADAPTERS
        ):
            raise UpstreamRuntimeProvenanceError("upstream_repository_not_allowlisted")
        if not isinstance(self.release_tag, str) or not _TAG.fullmatch(
            self.release_tag
        ):
            raise UpstreamRuntimeProvenanceError("upstream_release_tag_invalid")
        expected_release_url = (
            f"https://github.com/{self.repository}/releases/tag/{self.release_tag}"
        )
        if self.release_url != expected_release_url:
            raise UpstreamRuntimeProvenanceError("upstream_release_url_mismatch")
        if not isinstance(self.asset_name, str) or not _ASSET.fullmatch(
            self.asset_name
        ):
            raise UpstreamRuntimeProvenanceError("upstream_asset_name_invalid")
        expected_asset_prefix = (
            f"https://github.com/{self.repository}/releases/download/"
            f"{self.release_tag}/"
        )
        if (
            not isinstance(self.asset_url, str)
            or not self.asset_url.startswith(expected_asset_prefix)
            or self.asset_url[len(expected_asset_prefix):] != self.asset_name
        ):
            raise UpstreamRuntimeProvenanceError("upstream_asset_url_mismatch")
        if (
            not isinstance(self.target_os, str)
            or not isinstance(self.target_architecture, str)
            or self.target_os not in {"darwin", "windows"}
            or self.target_architecture not in {"arm64", "x86_64"}
            or not _matches_release_asset(
                self.repository,
                (self.target_os, self.target_architecture),
                self.asset_name,
            )
        ):
            raise UpstreamRuntimeProvenanceError("upstream_target_asset_mismatch")
        if (
            isinstance(self.size_bytes, bool)
            or not isinstance(self.size_bytes, int)
            or not 1 <= self.size_bytes <= 2 * 1024**3
        ):
            raise UpstreamRuntimeProvenanceError("upstream_asset_size_invalid")
        if not isinstance(self.artifact_sha256, str) or not _SHA256.fullmatch(
            self.artifact_sha256
        ):
            raise UpstreamRuntimeProvenanceError("upstream_artifact_digest_invalid")
        if self.publisher_sha256 is not None and (
            not isinstance(self.publisher_sha256, str)
            or not _SHA256.fullmatch(self.publisher_sha256)
        ):
            raise UpstreamRuntimeProvenanceError("upstream_publisher_digest_invalid")
        expected_status = (
            "verified" if self.publisher_sha256 is not None else "not_provided"
        )
        if self.publisher_digest_status != expected_status:
            raise UpstreamRuntimeProvenanceError(
                "upstream_publisher_digest_status_invalid"
            )
        if (
            self.publisher_sha256 is not None
            and self.publisher_sha256 != self.artifact_sha256
        ):
            raise UpstreamRuntimeProvenanceError("upstream_publisher_digest_mismatch")

    @classmethod
    def from_download(
        cls,
        asset: OfficialReleaseAsset,
        result: dict[str, object],
    ) -> UpstreamRuntimeProvenance:
        """Bind only the exact successful result returned for the resolved asset."""
        if not isinstance(asset, OfficialReleaseAsset) or not isinstance(result, dict):
            raise UpstreamRuntimeProvenanceError("upstream_download_result_invalid")
        expected = {
            "repository": asset.repository,
            "version": asset.tag_name,
            "asset_name": asset.name,
            "size_bytes": asset.size_bytes,
            "publisher_digest_status": (
                "verified" if asset.publisher_sha256 else "not_provided"
            ),
            "source_url": asset.release_url,
            "download_url": asset.download_url,
            "target": {
                "os": asset.target_os,
                "architecture": asset.target_architecture,
            },
        }
        if any(result.get(key) != value for key, value in expected.items()):
            raise UpstreamRuntimeProvenanceError("upstream_download_identity_mismatch")
        reported_digest = result.get("sha256")
        if not isinstance(reported_digest, str) or not _SHA256.fullmatch(
            reported_digest
        ):
            raise UpstreamRuntimeProvenanceError("upstream_download_digest_invalid")
        artifact_path = result.get("path")
        if not isinstance(artifact_path, str) or not Path(artifact_path).is_absolute():
            raise UpstreamRuntimeProvenanceError("upstream_download_path_invalid")
        path = Path(artifact_path)
        if path.is_symlink():
            raise UpstreamRuntimeProvenanceError("upstream_download_path_unsafe")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb") as stream:
                metadata = os.fstat(stream.fileno())
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_size != asset.size_bytes
                ):
                    raise UpstreamRuntimeProvenanceError(
                        "upstream_download_size_mismatch"
                    )
                digest_state = hashlib.sha256()
                while chunk := stream.read(1024 * 1024):
                    digest_state.update(chunk)
                digest = digest_state.hexdigest()
        except UpstreamRuntimeProvenanceError:
            raise
        except OSError as exc:
            raise UpstreamRuntimeProvenanceError(
                "upstream_download_path_unavailable"
            ) from exc
        if digest != reported_digest:
            raise UpstreamRuntimeProvenanceError(
                "upstream_download_artifact_digest_mismatch"
            )
        return cls(
            repository=asset.repository,
            release_tag=asset.tag_name,
            release_url=asset.release_url,
            asset_name=asset.name,
            asset_url=asset.download_url,
            target_os=asset.target_os,
            target_architecture=asset.target_architecture,
            size_bytes=asset.size_bytes,
            publisher_sha256=asset.publisher_sha256,
            artifact_sha256=digest,
            publisher_digest_status=str(expected["publisher_digest_status"]),
        )

    @property
    def trust_status(self) -> str:
        return "upstream_release_metadata_only"

    @property
    def installable(self) -> bool:
        return False

    @property
    def provenance_fingerprint(self) -> str:
        payload = {
            "schema": "myagent.upstream-runtime-provenance.v1",
            "repository": self.repository,
            "release_tag": self.release_tag,
            "release_url": self.release_url,
            "asset_name": self.asset_name,
            "asset_url": self.asset_url,
            "target_os": self.target_os,
            "target_architecture": self.target_architecture,
            "size_bytes": self.size_bytes,
            "publisher_sha256": self.publisher_sha256,
            "artifact_sha256": self.artifact_sha256,
            "publisher_digest_status": self.publisher_digest_status,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(canonical).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": "myagent.upstream-runtime-provenance.v1",
            "source_kind": "direct_upstream_release",
            "repository": self.repository,
            "release_tag": self.release_tag,
            "release_url": self.release_url,
            "asset_name": self.asset_name,
            "asset_url": self.asset_url,
            "target": {"os": self.target_os, "architecture": self.target_architecture},
            "size_bytes": self.size_bytes,
            "publisher_sha256": self.publisher_sha256,
            "artifact_sha256": self.artifact_sha256,
            "publisher_digest_status": self.publisher_digest_status,
            "trust_status": self.trust_status,
            "installable": False,
            "provenance_fingerprint": self.provenance_fingerprint,
        }


@dataclass(frozen=True, slots=True)
class OfficialRuntimeReleaseReview:
    """Exact, read-only release identity presented before download consent."""

    asset: OfficialReleaseAsset

    def __post_init__(self) -> None:
        asset = self.asset
        if not isinstance(asset, OfficialReleaseAsset):
            raise UpstreamRuntimeProvenanceError("upstream_release_asset_required")
        if asset.repository not in _GITHUB_RELEASE_ASSET_ADAPTERS:
            raise UpstreamRuntimeProvenanceError("upstream_repository_not_allowlisted")
        if not isinstance(asset.tag_name, str) or not _TAG.fullmatch(asset.tag_name):
            raise UpstreamRuntimeProvenanceError("upstream_release_tag_invalid")
        if asset.release_url != f"https://github.com/{asset.repository}/releases/tag/{asset.tag_name}":
            raise UpstreamRuntimeProvenanceError("upstream_release_url_mismatch")
        if not isinstance(asset.name, str) or not _ASSET.fullmatch(asset.name):
            raise UpstreamRuntimeProvenanceError("upstream_asset_name_invalid")
        prefix = f"https://github.com/{asset.repository}/releases/download/{asset.tag_name}/"
        if not isinstance(asset.download_url, str) or not asset.download_url.startswith(prefix) or asset.download_url[len(prefix):] != asset.name:
            raise UpstreamRuntimeProvenanceError("upstream_asset_url_mismatch")
        if asset.target_os not in {"darwin", "windows"} or asset.target_architecture not in {"arm64", "x86_64"} or not _matches_release_asset(asset.repository, (asset.target_os, asset.target_architecture), asset.name):
            raise UpstreamRuntimeProvenanceError("upstream_target_asset_mismatch")
        if isinstance(asset.size_bytes, bool) or not isinstance(asset.size_bytes, int) or not 1 <= asset.size_bytes <= 2 * 1024**3:
            raise UpstreamRuntimeProvenanceError("upstream_asset_size_invalid")
        if asset.publisher_sha256 is not None and (not isinstance(asset.publisher_sha256, str) or not _SHA256.fullmatch(asset.publisher_sha256)):
            raise UpstreamRuntimeProvenanceError("upstream_publisher_digest_invalid")

    @property
    def review_fingerprint(self) -> str:
        asset = self.asset
        payload = {
            "schema": "myagent.official-runtime-release-review.v1",
            "repository": asset.repository,
            "release_tag": asset.tag_name,
            "release_url": asset.release_url,
            "asset_name": asset.name,
            "asset_url": asset.download_url,
            "target_os": asset.target_os,
            "target_architecture": asset.target_architecture,
            "size_bytes": asset.size_bytes,
            "publisher_sha256": asset.publisher_sha256,
            "is_prerelease": asset.is_prerelease,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def to_dict(self) -> dict[str, object]:
        asset = self.asset
        return {
            "schema": "myagent.official-runtime-release-review.v1",
            "repository": asset.repository,
            "release_tag": asset.tag_name,
            "release_url": asset.release_url,
            "asset_name": asset.name,
            "asset_url": asset.download_url,
            "target": {"os": asset.target_os, "architecture": asset.target_architecture},
            "size_bytes": asset.size_bytes,
            "publisher_sha256": asset.publisher_sha256,
            "is_prerelease": asset.is_prerelease,
            "publisher_digest_status": "publisher_declared_unverified" if asset.publisher_sha256 is not None else "not_provided",
            "review_fingerprint": self.review_fingerprint,
            "trust_status": "upstream_release_metadata_only",
            "installable": False,
            "installation_status": "not_installed",
        }
