"""Exact, fail-closed resolution of canonical video model packages.

This module owns package readiness only. Runtime activation, Driver qualification,
Provider registration and generation routing remain with their existing owners.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent.inference.video_generation_execution_contract import (
    VideoModelArtifact,
    VideoModelIdentity,
)
from agent.inference.video_model_package import (
    VideoCapabilityDescriptor,
    VideoModelPackageError,
    VideoModelPackageManifest,
    parse_video_model_package_manifest,
)


@dataclass(frozen=True, slots=True)
class VideoModelComponentReadiness:
    """Evidence for one exact manifest role or a mode-required missing role."""

    role: str
    required: bool
    state: str
    reason_code: str | None = None
    path: Path | None = None
    size_bytes: int | None = None
    sha256: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.role, str)
            or not self.role
            or type(self.required) is not bool
            or self.state not in {"verified", "missing_optional", "missing", "invalid"}
            or (self.reason_code is not None and not isinstance(self.reason_code, str))
            or (self.path is not None and not isinstance(self.path, Path))
            or (self.state == "verified" and (
                self.path is None or not self.path.is_absolute()
                or type(self.size_bytes) is not int or self.size_bytes <= 0
                or not isinstance(self.sha256, str) or len(self.sha256) != 64
                or any(ch not in "0123456789abcdef" for ch in self.sha256)
                or self.reason_code is not None
            ))
            or (self.state != "verified" and (
                self.path is not None or self.size_bytes is not None
                or self.sha256 is not None or self.reason_code is None
            ))
            or (self.state == "missing_optional" and self.required)
            or (self.state == "missing" and not self.required)
        ):
            raise ValueError("video_model_component_readiness_invalid")


@dataclass(frozen=True, slots=True)
class VideoModelResolution:
    """Immutable model/package readiness result; ready means artifacts are verified."""

    model: VideoModelIdentity
    state: str
    manifest_fingerprint: str | None
    capabilities: VideoCapabilityDescriptor | None
    components: tuple[VideoModelComponentReadiness, ...]
    artifacts: tuple[VideoModelArtifact, ...]
    reason_code: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.model, VideoModelIdentity)
            or self.state not in {"ready", "blocked"}
            or (self.manifest_fingerprint is not None
                and (len(self.manifest_fingerprint) != 64
                     or any(ch not in "0123456789abcdef" for ch in self.manifest_fingerprint)))
            or (self.capabilities is not None
                and not isinstance(self.capabilities, VideoCapabilityDescriptor))
            or not isinstance(self.components, tuple)
            or any(not isinstance(item, VideoModelComponentReadiness) for item in self.components)
            or not isinstance(self.artifacts, tuple)
            or any(not isinstance(item, VideoModelArtifact) for item in self.artifacts)
            or (self.reason_code is not None and not isinstance(self.reason_code, str))
            or (self.state == "ready" and (
                self.reason_code is not None
                or self.manifest_fingerprint is None
                or self.capabilities is None
                or self.capabilities.state != "known"
                or not self.artifacts
                or any(item.state not in {"verified", "missing_optional"}
                       for item in self.components)
                or any(item.required and item.state != "verified"
                       for item in self.components)
            ))
            or (self.state == "blocked" and not self.reason_code)
        ):
            raise ValueError("video_model_resolution_invalid")

    @property
    def ready(self) -> bool:
        return self.state == "ready"

    def execution_artifacts(self) -> tuple[VideoModelArtifact, ...]:
        """Expose dispatch inputs only after complete package verification."""
        if not self.ready:
            raise VideoModelPackageError(
                self.reason_code or "VIDEO_MODEL_PACKAGE_NOT_READY"
            )
        return self.artifacts


class VideoModelPackageResolver:
    """Resolve only a trusted inventory identity and a completed local manifest."""

    def resolve(
        self,
        *,
        expected_model: VideoModelIdentity,
        manifest: VideoModelPackageManifest | str | bytes | Mapping[str, Any],
        package_root: Path,
        required_artifact_roles: tuple[str, ...] = (),
        mode: str | None = None,
    ) -> VideoModelResolution:
        if not isinstance(expected_model, VideoModelIdentity):
            raise TypeError("video_model_expected_identity_invalid")
        if expected_model.task != "video_generation":
            return self._blocked(expected_model, "VIDEO_TASK_UNSUPPORTED")
        if (
            not isinstance(required_artifact_roles, tuple)
            or any(not isinstance(role, str) or not role.strip() for role in required_artifact_roles)
            or len(set(required_artifact_roles)) != len(required_artifact_roles)
        ):
            raise ValueError("video_model_required_artifact_roles_invalid")
        if mode is not None and (
            not isinstance(mode, str) or not mode or mode != mode.strip()
        ):
            raise ValueError("video_model_mode_invalid")

        try:
            parsed = (
                manifest
                if isinstance(manifest, VideoModelPackageManifest)
                else parse_video_model_package_manifest(manifest)
            )
        except VideoModelPackageError as exc:
            return self._blocked(expected_model, "MODEL_ARTIFACT_MANIFEST_INVALID")

        if parsed.model != expected_model:
            reason = (
                "MODEL_IDENTITY_UNRESOLVED"
                if parsed.model.model_id != expected_model.model_id
                else "MODEL_REVISION_UNVERIFIED"
                if parsed.model.revision != expected_model.revision
                else "MODEL_ARTIFACT_MANIFEST_INVALID"
            )
            return self._blocked(expected_model, reason, manifest=parsed)

        if parsed.capabilities.state != "known":
            reason = (
                "VIDEO_MODEL_CAPABILITIES_UNKNOWN"
                if parsed.capabilities.state == "unknown"
                else "VIDEO_MODEL_CAPABILITIES_UNSUPPORTED"
            )
            return self._blocked(expected_model, reason, manifest=parsed)
        if mode is not None and mode not in parsed.capabilities.modes:
            return self._blocked(
                expected_model, "VIDEO_MODE_UNSUPPORTED", manifest=parsed
            )

        declared = {entry.role: entry for entry in parsed.artifacts}
        required_roles = set(required_artifact_roles)
        components: list[VideoModelComponentReadiness] = []
        artifacts: list[VideoModelArtifact] = []
        first_failure: str | None = None

        for missing_role in sorted(required_roles - set(declared)):
            components.append(VideoModelComponentReadiness(
                role=missing_role,
                required=True,
                state="missing",
                reason_code="VIDEO_MODEL_COMPONENT_MISSING",
            ))
            first_failure = first_failure or "MODEL_COMPONENT_MISSING"

        for entry in parsed.artifacts:
            required = entry.required or entry.role in required_roles
            try:
                artifact = entry.resolve(package_root)
            except VideoModelPackageError as exc:
                if exc.code == "VIDEO_MODEL_ARTIFACT_MISSING" and not required:
                    components.append(VideoModelComponentReadiness(
                        role=entry.role,
                        required=False,
                        state="missing_optional",
                        reason_code=exc.code,
                    ))
                    continue
                state = (
                    "missing" if exc.code == "VIDEO_MODEL_ARTIFACT_MISSING"
                    else "invalid"
                )
                components.append(VideoModelComponentReadiness(
                    role=entry.role,
                    required=required,
                    state=state,
                    reason_code=(
                        "VIDEO_MODEL_COMPONENT_MISSING"
                        if state == "missing" else exc.code
                    ),
                ))
                mapped_reason = (
                    "MODEL_COMPONENT_MISSING"
                    if state == "missing"
                    else "MODEL_COMPONENT_DIGEST_MISMATCH"
                    if exc.code == "VIDEO_MODEL_ARTIFACT_DIGEST_MISMATCH"
                    else "MODEL_ARTIFACT_MANIFEST_INVALID"
                )
                first_failure = first_failure or mapped_reason
                continue

            artifacts.append(artifact)
            components.append(VideoModelComponentReadiness(
                role=entry.role,
                required=required,
                state="verified",
                path=artifact.path,
                size_bytes=artifact.size_bytes,
                sha256=artifact.sha256,
            ))

        if first_failure is not None:
            return VideoModelResolution(
                model=expected_model,
                state="blocked",
                manifest_fingerprint=parsed.manifest_fingerprint,
                capabilities=parsed.capabilities,
                components=tuple(components),
                artifacts=tuple(artifacts),
                reason_code=first_failure,
            )

        return VideoModelResolution(
            model=expected_model,
            state="ready",
            manifest_fingerprint=parsed.manifest_fingerprint,
            capabilities=parsed.capabilities,
            components=tuple(components),
            artifacts=tuple(artifacts),
        )

    @staticmethod
    def _blocked(
        model: VideoModelIdentity,
        reason_code: str,
        *,
        manifest: VideoModelPackageManifest | None = None,
    ) -> VideoModelResolution:
        return VideoModelResolution(
            model=model,
            state="blocked",
            manifest_fingerprint=(
                manifest.manifest_fingerprint if manifest is not None else None
            ),
            capabilities=manifest.capabilities if manifest is not None else None,
            components=(),
            artifacts=(),
            reason_code=reason_code,
        )
