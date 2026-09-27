from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from hashlib import sha256
from typing import Mapping

from agent.domain.project_artifact import ProjectArtifact
from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind, ProjectTarget


MAX_REVISION_ID_LENGTH = 128
MAX_REVISION_HISTORY_ENTRIES = 2048
MAX_FINGERPRINT_LENGTH = 128


def _text(value: str, field_name: str, maximum: int = 128) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > maximum:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class ProjectRevisionVersionError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProjectVersionedState:
    project_id: str
    workspace_id: str
    project_version: str
    parent_project_version: str | None
    revision_id: str
    change_request_id: str
    created_at: datetime
    state_snapshot: tuple[tuple[str, str], ...]
    active_execution_lineage_id: str | None = None

    def __post_init__(self) -> None:
        _text(self.project_id, "versioned_state.project_id")
        _text(self.workspace_id, "versioned_state.workspace_id")
        _text(self.project_version, "versioned_state.project_version")
        if self.parent_project_version is not None:
            _text(self.parent_project_version, "versioned_state.parent_project_version")
            if self.parent_project_version == self.project_version:
                raise ProjectRevisionVersionError("project version cannot parent itself")
        _text(self.revision_id, "versioned_state.revision_id", MAX_REVISION_ID_LENGTH)
        _text(self.change_request_id, "versioned_state.change_request_id")
        if not isinstance(self.created_at, datetime):
            raise ProjectRevisionVersionError("created_at must be a datetime")
        snapshot = tuple(self.state_snapshot)
        if any(
            not isinstance(key, str) or not key.strip()
            or not isinstance(value, str)
            for key, value in snapshot
        ):
            raise ProjectRevisionVersionError("state_snapshot must contain string key/value pairs")
        if len({key for key, _ in snapshot}) != len(snapshot):
            raise ProjectRevisionVersionError("state_snapshot keys must be unique")
        object.__setattr__(self, "state_snapshot", tuple(sorted(snapshot)))
        if self.active_execution_lineage_id is not None:
            _text(
                self.active_execution_lineage_id,
                "versioned_state.active_execution_lineage_id",
            )


@dataclass(frozen=True, slots=True)
class RevisionVersionCandidate:
    revision_id: str
    parent_project_version: str
    resulting_project_version: str
    change_request_id: str
    idempotency_key: str

    def __post_init__(self) -> None:
        _text(self.revision_id, "revision.revision_id", MAX_REVISION_ID_LENGTH)
        _text(self.parent_project_version, "revision.parent_project_version")
        _text(self.resulting_project_version, "revision.resulting_project_version")
        if self.parent_project_version == self.resulting_project_version:
            raise ProjectRevisionVersionError("revision must produce a new project version")
        _text(self.change_request_id, "revision.change_request_id")
        _text(self.idempotency_key, "revision.idempotency_key", 256)


class ProjectVersioningBoundary:
    """Pure version/lineage admission; persistence is intentionally deferred."""

    def prepare(
        self,
        request: ProjectChangeRequest,
        *,
        current_project_version: str,
        revision_id: str,
        resulting_project_version: str,
        existing_idempotency_keys: tuple[str, ...] = (),
    ) -> RevisionVersionCandidate:
        if not isinstance(request, ProjectChangeRequest):
            raise ProjectRevisionVersionError("request must be ProjectChangeRequest")
        current_project_version = _text(current_project_version, "current_project_version")
        revision_id = _text(revision_id, "revision_id", MAX_REVISION_ID_LENGTH)
        resulting_project_version = _text(resulting_project_version, "resulting_project_version")
        keys = tuple(_text(key, "existing_idempotency_key", 256) for key in existing_idempotency_keys)
        if request.base_project_version != current_project_version:
            raise ProjectRevisionVersionError("stale change request base version")
        if request.idempotency_key in keys:
            raise ProjectRevisionVersionError("idempotency key already has a revision")
        if resulting_project_version == current_project_version:
            raise ProjectRevisionVersionError("resulting version must differ from current version")
        return RevisionVersionCandidate(
            revision_id=revision_id,
            parent_project_version=current_project_version,
            resulting_project_version=resulting_project_version,
            change_request_id=request.request_id,
            idempotency_key=request.idempotency_key,
        )

    @staticmethod
    def deterministic_revision_id(request: ProjectChangeRequest) -> str:
        if not isinstance(request, ProjectChangeRequest):
            raise ProjectRevisionVersionError("request must be ProjectChangeRequest")
        digest = sha256(
            f"{request.project_id}|{request.base_project_version}|{request.idempotency_key}".encode()
        ).hexdigest()
        return "revision-" + digest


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
    managed_by_agent: bool

    def __post_init__(self) -> None:
        if not isinstance(self.ownership, ArtifactOwnership):
            raise ValueError("ownership must be ArtifactOwnership")
        if not isinstance(self.origin, ArtifactOrigin):
            raise ValueError("origin must be ArtifactOrigin")
        _text(self.last_known_project_version, "last_known_project_version")
        if not isinstance(self.managed_by_agent, bool):
            raise ValueError("managed_by_agent must be boolean")
        if self.ownership is ArtifactOwnership.USER and self.managed_by_agent:
            raise ValueError("user-owned artifacts cannot be agent-managed")


@dataclass(frozen=True, slots=True)
class ArtifactMutationDecision:
    allowed: bool
    requires_conflict_check: bool
    requires_authorization: bool
    requires_verification: bool
    reason: str


class UserOwnedArtifactPolicy:
    """Pure policy boundary; it never mutates or deletes an artifact."""

    def evaluate(
        self,
        artifact: ProjectArtifact,
        *,
        destructive: bool,
        explicit_impact_evidence: bool,
        authorization_granted: bool,
        verification_required: bool,
    ) -> ArtifactMutationDecision:
        if not isinstance(artifact, ProjectArtifact):
            raise ValueError("artifact must be ProjectArtifact")
        if not isinstance(destructive, bool):
            raise ValueError("destructive must be boolean")
        if not isinstance(explicit_impact_evidence, bool):
            raise ValueError("explicit_impact_evidence must be boolean")
        if not isinstance(authorization_granted, bool):
            raise ValueError("authorization_granted must be boolean")
        if not isinstance(verification_required, bool):
            raise ValueError("verification_required must be boolean")
        user_owned = getattr(artifact, "ownership", ArtifactOwnership.AGENT) is ArtifactOwnership.USER
        if not user_owned:
            return ArtifactMutationDecision(
                allowed=True,
                requires_conflict_check=False,
                requires_authorization=False,
                requires_verification=verification_required,
                reason="artifact is not user-owned",
            )
        if not destructive:
            return ArtifactMutationDecision(
                allowed=True,
                requires_conflict_check=True,
                requires_authorization=False,
                requires_verification=verification_required,
                reason="user-owned artifact requires conflict evaluation before non-destructive revision",
            )
        allowed = explicit_impact_evidence and authorization_granted and verification_required
        return ArtifactMutationDecision(
            allowed=allowed,
            requires_conflict_check=True,
            requires_authorization=True,
            requires_verification=True,
            reason=(
                "user-owned destructive mutation admitted only with impact evidence, "
                "authorization and verification"
                if allowed
                else "user-owned destructive mutation is blocked until required safeguards are present"
            ),
        )


class ConflictOutcome(StrEnum):
    ACCEPT_USER = "accept_user"
    ACCEPT_AGENT = "accept_agent"
    MERGE = "merge"
    REQUIRE_USER_DECISION = "require_user_decision"
    ABORT = "abort"


@dataclass(frozen=True, slots=True)
class RevisionStateFingerprint:
    target: ProjectTarget
    fingerprint: str

    def __post_init__(self) -> None:
        if not isinstance(self.target, ProjectTarget):
            raise ValueError("fingerprint.target must be ProjectTarget")
        fingerprint = _text(self.fingerprint, "fingerprint", MAX_FINGERPRINT_LENGTH)
        object.__setattr__(self, "fingerprint", fingerprint)


@dataclass(frozen=True, slots=True)
class RevisionConflict:
    target: ProjectTarget
    base: RevisionStateFingerprint
    user_change: RevisionStateFingerprint | None
    agent_change: RevisionStateFingerprint | None
    current: RevisionStateFingerprint
    reason: str

    def __post_init__(self) -> None:
        values = [self.base, self.current, self.user_change, self.agent_change]
        if any(value is not None and value.target != self.target for value in values):
            raise ValueError("all conflict fingerprints must target the same target")
        _text(self.reason, "conflict.reason", 2048)


@dataclass(frozen=True, slots=True)
class ConflictAnalysis:
    conflicts: tuple[RevisionConflict, ...]
    outcome: ConflictOutcome

    def __post_init__(self) -> None:
        conflicts = tuple(self.conflicts)
        keys = [(item.target.kind, item.target.reference) for item in conflicts]
        if len(keys) != len(set(keys)):
            raise ValueError("conflicts must contain unique targets")
        object.__setattr__(self, "conflicts", tuple(sorted(
            conflicts,
            key=lambda item: (item.target.kind.value, item.target.reference),
        )))


class ProjectConflictDetector:
    """Deterministic comparison of USER CHANGE / AGENT CHANGE / CURRENT STATE."""

    def compare(
        self,
        *,
        base: RevisionStateFingerprint,
        current: RevisionStateFingerprint,
        user_change: RevisionStateFingerprint | None,
        agent_change: RevisionStateFingerprint | None,
    ) -> ConflictAnalysis:
        if base.target != current.target:
            raise ValueError("base/current targets must match")
        if user_change is not None and user_change.target != base.target:
            raise ValueError("user change target must match base target")
        if agent_change is not None and agent_change.target != base.target:
            raise ValueError("agent change target must match base target")

        changed_since_base = current.fingerprint != base.fingerprint
        agent_diverged = agent_change is not None and agent_change.fingerprint != base.fingerprint
        user_diverged = user_change is not None and user_change.fingerprint != base.fingerprint

        if not changed_since_base and not agent_diverged:
            return ConflictAnalysis(conflicts=(), outcome=ConflictOutcome.ACCEPT_USER)

        if user_diverged and agent_diverged:
            if user_change.fingerprint == agent_change.fingerprint == current.fingerprint:
                return ConflictAnalysis(conflicts=(), outcome=ConflictOutcome.MERGE)
            conflict = RevisionConflict(
                target=base.target,
                base=base,
                user_change=user_change,
                agent_change=agent_change,
                current=current,
                reason="user and agent changes diverge from the same base state",
            )
            return ConflictAnalysis(
                conflicts=(conflict,),
                outcome=ConflictOutcome.REQUIRE_USER_DECISION,
            )

        if agent_diverged and not user_diverged:
            return ConflictAnalysis(conflicts=(), outcome=ConflictOutcome.ACCEPT_AGENT)

        if user_diverged and changed_since_base:
            conflict = RevisionConflict(
                target=base.target,
                base=base,
                user_change=user_change,
                agent_change=agent_change,
                current=current,
                reason="current project state changed after the requested base version",
            )
            return ConflictAnalysis(
                conflicts=(conflict,),
                outcome=ConflictOutcome.REQUIRE_USER_DECISION,
            )

        return ConflictAnalysis(conflicts=(), outcome=ConflictOutcome.ACCEPT_USER)


class ConflictResolutionPolicy:
    """Fail-closed policy for unresolved or non-deterministic conflicts."""

    def resolve(self, analysis: ConflictAnalysis, *, user_decision: ConflictOutcome | None = None) -> ConflictOutcome:
        if not isinstance(analysis, ConflictAnalysis):
            raise ValueError("analysis must be ConflictAnalysis")
        if not analysis.conflicts:
            return analysis.outcome
        if user_decision is None:
            return ConflictOutcome.REQUIRE_USER_DECISION
        if user_decision not in {
            ConflictOutcome.ACCEPT_USER,
            ConflictOutcome.ACCEPT_AGENT,
            ConflictOutcome.MERGE,
            ConflictOutcome.ABORT,
        }:
            raise ValueError("unsupported user conflict decision")
        if user_decision is ConflictOutcome.MERGE:
            raise ValueError("non-deterministic merge requires explicit merge implementation")
        return user_decision


@dataclass(frozen=True, slots=True)
class RevisionHistoryEntry:
    """Immutable candidate record; append-only persistence belongs to a later batch."""

    revision_id: str
    change_request_id: str
    actor_id: str | None
    target: ProjectTarget
    base_project_version: str
    resulting_project_version: str
    outcome: ConflictOutcome
    created_at: datetime

    def __post_init__(self) -> None:
        _text(self.revision_id, "history.revision_id", MAX_REVISION_ID_LENGTH)
        _text(self.change_request_id, "history.change_request_id")
        _text(self.base_project_version, "history.base_project_version")
        _text(self.resulting_project_version, "history.resulting_project_version")
        if not isinstance(self.target, ProjectTarget):
            raise ValueError("history.target must be ProjectTarget")
        if not isinstance(self.outcome, ConflictOutcome):
            raise ValueError("history.outcome must be ConflictOutcome")
        if not isinstance(self.created_at, datetime):
            raise ValueError("history.created_at must be datetime")
        if self.actor_id is not None:
            _text(self.actor_id, "history.actor_id")
