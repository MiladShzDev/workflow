from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from agent.domain.artifact_capability import (
    ArtifactContentKind,
    ArtifactRequirement,
    default_text_artifact_registry,
)
from agent.domain.project_lifecycle import MAX_OPERATION_ID_LENGTH, ProjectLifecycleIdentity
from agent.filesystem import FileSystemManager

MAX_ARTIFACT_ID_LENGTH = 128
MAX_ARTIFACT_PATH_LENGTH = 512
MAX_ARTIFACTS_PER_MANAGER = 256


def _text(value: str, field_name: str, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class ArtifactOwnership(StrEnum):
    AGENT = "agent"
    USER = "user"


class ArtifactOrigin(StrEnum):
    AGENT_GENERATED = "agent_generated"
    USER_PROVIDED = "user_provided"
    EXTERNAL = "external"


@dataclass(frozen=True, slots=True)
class ArtifactOwnershipMetadata:
    ownership: ArtifactOwnership
    origin: ArtifactOrigin
    last_known_project_version: str
    last_known_fingerprint: str
    managed_by_agent: bool

    def __post_init__(self) -> None:
        if not isinstance(self.ownership, ArtifactOwnership):
            raise ValueError("ownership must be ArtifactOwnership")
        if not isinstance(self.origin, ArtifactOrigin):
            raise ValueError("origin must be ArtifactOrigin")
        _text(self.last_known_project_version, "last_known_project_version", MAX_OPERATION_ID_LENGTH)
        _text(self.last_known_fingerprint, "last_known_fingerprint", 128)
        if not isinstance(self.managed_by_agent, bool):
            raise ValueError("managed_by_agent must be boolean")
        if self.ownership is ArtifactOwnership.USER and self.managed_by_agent:
            raise ValueError("user-owned artifacts cannot be agent-managed")


class ProjectArtifactKind(StrEnum):
    SOURCE = "source"
    BINARY = "binary"
    TEST_REPORT = "test-report"
    LOG = "log"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class ProjectArtifact:
    identity: ProjectLifecycleIdentity
    artifact_id: str
    operation_id: str
    kind: ProjectArtifactKind
    relative_path: str
    byte_size: int
    sha256: str
    ownership_metadata: ArtifactOwnershipMetadata = ArtifactOwnershipMetadata(
        ownership=ArtifactOwnership.AGENT,
        origin=ArtifactOrigin.AGENT_GENERATED,
        last_known_project_version="legacy",
        last_known_fingerprint="legacy",
        managed_by_agent=True,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.ownership_metadata, ArtifactOwnershipMetadata):
            raise ValueError("artifact.ownership_metadata must be ArtifactOwnershipMetadata")
        if not isinstance(self.identity, ProjectLifecycleIdentity):
            raise ValueError("artifact.identity must be ProjectLifecycleIdentity")
        _text(self.artifact_id, "artifact.artifact_id", MAX_ARTIFACT_ID_LENGTH)
        _text(self.operation_id, "artifact.operation_id", MAX_OPERATION_ID_LENGTH)
        if not isinstance(self.kind, ProjectArtifactKind):
            raise ValueError("artifact.kind must be ProjectArtifactKind")
        path = _text(self.relative_path, "artifact.relative_path", MAX_ARTIFACT_PATH_LENGTH)
        if Path(path).is_absolute():
            raise ValueError("artifact.relative_path must be relative")
        if any(part == ".." for part in Path(path).parts):
            raise ValueError("artifact.relative_path cannot contain parent traversal")
        if not isinstance(self.byte_size, int) or isinstance(self.byte_size, bool) or self.byte_size < 0:
            raise ValueError("artifact.byte_size must be a non-negative integer")
        if not isinstance(self.sha256, str) or len(self.sha256) != 64 or any(
            char not in "0123456789abcdef" for char in self.sha256
        ):
            raise ValueError("artifact.sha256 must be a lowercase SHA-256 hex digest")


class ArtifactManager:
    """Bounded in-memory artifact registry behind the canonical filesystem boundary."""

    def __init__(self, identity: ProjectLifecycleIdentity, filesystem: FileSystemManager) -> None:
        if not isinstance(identity, ProjectLifecycleIdentity):
            raise TypeError("identity must be ProjectLifecycleIdentity")
        if not isinstance(filesystem, FileSystemManager):
            raise TypeError("filesystem must be FileSystemManager")
        self._identity = identity
        self._filesystem = filesystem
        self._artifact_registry = default_text_artifact_registry()
        self._artifacts: dict[str, ProjectArtifact] = {}

    @property
    def identity(self) -> ProjectLifecycleIdentity:
        return self._identity

    @property
    def filesystem(self) -> FileSystemManager:
        """Expose the canonical filesystem boundary used for artifact metadata."""
        return self._filesystem

    def register(
        self,
        artifact_id: str,
        operation_id: str,
        kind: ProjectArtifactKind,
        relative_path: str,
        *,
        ownership_metadata: ArtifactOwnershipMetadata | None = None,
    ) -> ProjectArtifact:
        artifact_id = _text(artifact_id, "artifact_id", MAX_ARTIFACT_ID_LENGTH)
        operation_id = _text(operation_id, "operation_id", MAX_OPERATION_ID_LENGTH)
        if not isinstance(kind, ProjectArtifactKind):
            raise ValueError("kind must be ProjectArtifactKind")
        relative_path = _text(relative_path, "relative_path", MAX_ARTIFACT_PATH_LENGTH)

        if len(self._artifacts) >= MAX_ARTIFACTS_PER_MANAGER and artifact_id not in self._artifacts:
            raise ValueError("artifact registry capacity exceeded")
        if kind is ProjectArtifactKind.BINARY:
            raise ValueError(
                "binary artifact registration is not supported by the current text filesystem boundary"
            )

        format_id = self._artifact_registry.infer_format(relative_path)
        if format_id is not None:
            capability = self._artifact_registry.resolve(format_id, relative_path)
            if capability.content_kind is not ArtifactContentKind.TEXT:
                raise ValueError(
                    "binary artifact registration is not supported by the current text filesystem boundary"
                )

        # Every registered artifact must be read back through the secure text
        # filesystem boundary, including legacy/unknown extensions. Metadata-only
        # registration could otherwise admit an unreadable or changing file.
        try:
            observed = self._filesystem.read_file(relative_path)
        except IsADirectoryError as exc:
            raise ValueError("artifact path must reference a file, not a directory") from exc
        except UnicodeDecodeError as exc:
            raise ValueError(
                "artifact registration requires valid UTF-8 text read-back"
            ) from exc
        content = observed.get("content")
        if not isinstance(content, str):
            raise ValueError("artifact Workspace read-back did not return text content")
        content_bytes = content.encode("utf-8")
        expected_sha256 = hashlib.sha256(content_bytes).hexdigest()
        metadata = self._filesystem.file_metadata(relative_path)
        if metadata.get("size") != len(content_bytes):
            raise ValueError("artifact byte size changed during Workspace read-back")
        if metadata.get("sha256") != expected_sha256:
            raise ValueError("artifact SHA-256 does not match Workspace read-back content")

        if format_id is not None:
            validation = self._artifact_registry.validate(
                ArtifactRequirement(
                    task_id=artifact_id,
                    artifact_id=artifact_id,
                    relative_path=relative_path,
                    format_id=format_id,
                ),
                content,
            )
            if validation.size_bytes != len(content_bytes):
                raise ValueError("artifact byte size does not match format validation")
        if ownership_metadata is None:
            ownership_metadata = ArtifactOwnershipMetadata(
                ownership=ArtifactOwnership.AGENT,
                origin=ArtifactOrigin.AGENT_GENERATED,
                last_known_project_version="legacy",
                last_known_fingerprint=metadata["sha256"],
                managed_by_agent=True,
            )
        elif not isinstance(ownership_metadata, ArtifactOwnershipMetadata):
            raise ValueError("ownership_metadata must be ArtifactOwnershipMetadata")
        artifact = ProjectArtifact(
            identity=self._identity,
            artifact_id=artifact_id,
            operation_id=operation_id,
            kind=kind,
            relative_path=relative_path,
            byte_size=metadata["size"],
            sha256=metadata["sha256"],
            ownership_metadata=ownership_metadata,
        )
        existing = self._artifacts.get(artifact_id)
        if existing is not None and existing != artifact:
            raise ValueError("artifact_id is already registered with different metadata")
        self._artifacts[artifact_id] = artifact
        return artifact

    def get(self, artifact_id: str) -> ProjectArtifact | None:
        return self._artifacts.get(
            _text(artifact_id, "artifact_id", MAX_ARTIFACT_ID_LENGTH)
        )

    def list(self) -> tuple[ProjectArtifact, ...]:
        return tuple(self._artifacts.values())

    def remove(self, artifact_id: str) -> ProjectArtifact:
        artifact_id = _text(artifact_id, "artifact_id", MAX_ARTIFACT_ID_LENGTH)
        try:
            return self._artifacts.pop(artifact_id)
        except KeyError as exc:
            raise KeyError(f"artifact not found: {artifact_id}") from exc
