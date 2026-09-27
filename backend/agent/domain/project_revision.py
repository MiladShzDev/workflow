from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Mapping, Protocol, runtime_checkable


MAX_REQUEST_ID_LENGTH = 128
MAX_PROJECT_VERSION_LENGTH = 128
MAX_IDEMPOTENCY_KEY_LENGTH = 256
MAX_TARGET_REFERENCE_LENGTH = 512
MAX_CHANGE_LENGTH = 4096
MAX_ACTOR_LENGTH = 256
MAX_CONSTRAINT_LENGTH = 2048


def _text(value: str, field_name: str, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


def _mapping(value: Mapping[str, str], field_name: str) -> tuple[tuple[str, str], ...]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field_name} must be a mapping")
    items = []
    for key, item in value.items():
        items.append(
            (
                _text(key, f"{field_name}.key", 128),
                _text(item, f"{field_name}[{key!r}]", MAX_CONSTRAINT_LENGTH),
            )
        )
    return tuple(sorted(items))


class ProjectRevisionTargetKind(StrEnum):
    PROJECT = "project"
    MISSION = "mission"
    ARCHITECTURE = "architecture"
    PHASE = "phase"
    BATCH = "batch"
    TASK = "task"
    FILE = "file"
    ARTIFACT = "artifact"
    VERIFICATION = "verification"


class TargetResolutionStatus(StrEnum):
    RESOLVED = "resolved"
    NOT_FOUND = "not_found"
    AMBIGUOUS = "ambiguous"
    CROSS_PROJECT = "cross_project"
    OUTSIDE_WORKSPACE = "outside_workspace"
    STALE_REFERENCE = "stale_reference"


@dataclass(frozen=True, slots=True)
class ProjectChangeRequest:
    """Immutable admission contract for a user-requested project revision."""

    request_id: str
    project_id: str
    target_kind: ProjectRevisionTargetKind
    target_reference: str
    requested_change: str
    constraints: Mapping[str, str] = field(default_factory=dict)
    expected_scope: str | None = None
    base_project_version: str = ""
    created_at: datetime | None = None
    idempotency_key: str = ""
    actor_id: str | None = None

    def __post_init__(self) -> None:
        _text(self.request_id, "change_request.request_id", MAX_REQUEST_ID_LENGTH)
        _text(self.project_id, "change_request.project_id", MAX_REQUEST_ID_LENGTH)
        if not isinstance(self.target_kind, ProjectRevisionTargetKind):
            raise ValueError("change_request.target_kind must be ProjectRevisionTargetKind")
        _text(
            self.target_reference,
            "change_request.target_reference",
            MAX_TARGET_REFERENCE_LENGTH,
        )
        _text(
            self.requested_change,
            "change_request.requested_change",
            MAX_CHANGE_LENGTH,
        )
        object.__setattr__(
            self,
            "constraints",
            _mapping(self.constraints, "change_request.constraints"),
        )
        if self.expected_scope is not None:
            _text(self.expected_scope, "change_request.expected_scope", 64)
        _text(
            self.base_project_version,
            "change_request.base_project_version",
            MAX_PROJECT_VERSION_LENGTH,
        )
        if self.created_at is None or not isinstance(self.created_at, datetime):
            raise ValueError("change_request.created_at must be a datetime")
        _text(
            self.idempotency_key,
            "change_request.idempotency_key",
            MAX_IDEMPOTENCY_KEY_LENGTH,
        )
        if self.actor_id is not None:
            _text(self.actor_id, "change_request.actor_id", MAX_ACTOR_LENGTH)


@dataclass(frozen=True, slots=True)
class ProjectTarget:
    """Canonical target identity returned by an authoritative target catalog."""

    project_id: str
    workspace_id: str
    kind: ProjectRevisionTargetKind
    reference: str
    project_version: str
    relative_path: str | None = None

    def __post_init__(self) -> None:
        _text(self.project_id, "target.project_id", MAX_REQUEST_ID_LENGTH)
        _text(self.workspace_id, "target.workspace_id", MAX_REQUEST_ID_LENGTH)
        if not isinstance(self.kind, ProjectRevisionTargetKind):
            raise ValueError("target.kind must be ProjectRevisionTargetKind")
        _text(self.reference, "target.reference", MAX_TARGET_REFERENCE_LENGTH)
        _text(self.project_version, "target.project_version", MAX_PROJECT_VERSION_LENGTH)
        if self.relative_path is not None:
            path = _text(self.relative_path, "target.relative_path", MAX_TARGET_REFERENCE_LENGTH)
            if path.startswith("/") or path.startswith("\\"):
                raise ValueError("target.relative_path must be workspace-relative")
            if any(part == ".." for part in path.replace("\\", "/").split("/")):
                raise ValueError("target.relative_path cannot escape workspace")
            object.__setattr__(self, "relative_path", path)


@runtime_checkable
class ProjectTargetCatalog(Protocol):
    def lookup(
        self,
        *,
        project_id: str,
        kind: ProjectRevisionTargetKind,
        reference: str,
    ) -> tuple[ProjectTarget, ...]:
        """Return exact catalog matches; never infer or fuzzy-match targets."""


@dataclass(frozen=True, slots=True)
class TargetResolution:
    status: TargetResolutionStatus
    request_id: str
    target: ProjectTarget | None = None
    reason: str | None = None

    def __post_init__(self) -> None:
        _text(self.request_id, "resolution.request_id", MAX_REQUEST_ID_LENGTH)
        if not isinstance(self.status, TargetResolutionStatus):
            raise ValueError("resolution.status must be TargetResolutionStatus")
        if self.status is TargetResolutionStatus.RESOLVED and self.target is None:
            raise ValueError("resolved target resolution requires a target")
        if self.status is not TargetResolutionStatus.RESOLVED and self.target is not None:
            raise ValueError("non-resolved target resolution cannot carry a target")
        if self.reason is not None:
            _text(self.reason, "resolution.reason", MAX_CONSTRAINT_LENGTH)


class TargetResolutionError(ValueError):
    """Raised only for invalid resolver inputs; target misses remain explicit results."""


class TargetResolver:
    """Deterministic, fail-closed resolver for Phase 24.1 canonical targets."""

    def __init__(self, catalog: ProjectTargetCatalog) -> None:
        if not isinstance(catalog, ProjectTargetCatalog):
            raise TypeError("catalog must implement ProjectTargetCatalog")
        self._catalog = catalog

    def resolve(
        self,
        request: ProjectChangeRequest,
        *,
        workspace_id: str,
        current_project_version: str,
    ) -> TargetResolution:
        if not isinstance(request, ProjectChangeRequest):
            raise TargetResolutionError("request must be ProjectChangeRequest")
        workspace_id = _text(workspace_id, "workspace_id", MAX_REQUEST_ID_LENGTH)
        current_project_version = _text(
            current_project_version,
            "current_project_version",
            MAX_PROJECT_VERSION_LENGTH,
        )

        matches = tuple(
            self._catalog.lookup(
                project_id=request.project_id,
                kind=request.target_kind,
                reference=request.target_reference,
            )
        )
        if not matches and hasattr(self._catalog, "lookup_any_project"):
            global_matches = tuple(
                self._catalog.lookup_any_project(
                    kind=request.target_kind,
                    reference=request.target_reference,
                )
            )
            if len(global_matches) == 1:
                cross_project = global_matches[0]
                if (
                    isinstance(cross_project, ProjectTarget)
                    and cross_project.project_id != request.project_id
                ):
                    return TargetResolution(
                        status=TargetResolutionStatus.CROSS_PROJECT,
                        request_id=request.request_id,
                        reason="exact target reference belongs to a different project",
                    )
            elif len(global_matches) > 1:
                return TargetResolution(
                    status=TargetResolutionStatus.AMBIGUOUS,
                    request_id=request.request_id,
                    reason="exact target reference is ambiguous across projects",
                )
        if not matches:
            return TargetResolution(
                status=TargetResolutionStatus.NOT_FOUND,
                request_id=request.request_id,
                reason="exact target was not found",
            )
        if len(matches) > 1:
            return TargetResolution(
                status=TargetResolutionStatus.AMBIGUOUS,
                request_id=request.request_id,
                reason="exact target reference resolved to multiple targets",
            )

        target = matches[0]
        if not isinstance(target, ProjectTarget):
            raise TargetResolutionError("catalog returned an invalid ProjectTarget")
        if target.project_id != request.project_id:
            return TargetResolution(
                status=TargetResolutionStatus.CROSS_PROJECT,
                request_id=request.request_id,
                reason="target belongs to a different project",
            )
        if target.workspace_id != workspace_id:
            return TargetResolution(
                status=TargetResolutionStatus.OUTSIDE_WORKSPACE,
                request_id=request.request_id,
                reason="target belongs to a different workspace",
            )
        if target.kind is not request.target_kind or target.reference != request.target_reference:
            return TargetResolution(
                status=TargetResolutionStatus.AMBIGUOUS,
                request_id=request.request_id,
                reason="catalog returned a non-exact target",
            )
        if target.project_version != current_project_version:
            return TargetResolution(
                status=TargetResolutionStatus.STALE_REFERENCE,
                request_id=request.request_id,
                reason="target is bound to a stale project version",
            )
        if request.base_project_version != current_project_version:
            return TargetResolution(
                status=TargetResolutionStatus.STALE_REFERENCE,
                request_id=request.request_id,
                reason="change request base project version is stale",
            )

        return TargetResolution(
            status=TargetResolutionStatus.RESOLVED,
            request_id=request.request_id,
            target=target,
        )
