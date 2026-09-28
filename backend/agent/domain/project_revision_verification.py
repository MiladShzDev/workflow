from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget
from agent.domain.verification import VerificationResult, VerificationStatus


MAX_REVISION_VERIFICATION_REASON_LENGTH = 2048


def _text(value: str, field_name: str, maximum: int = MAX_REVISION_VERIFICATION_REASON_LENGTH) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > maximum:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class RevisionVerificationStatus(StrEnum):
    PRESERVED_VALID = "preserved_valid"
    INVALIDATED = "invalidated"
    REVERIFY_REQUIRED = "reverify_required"
    VERIFIED_NEW_REVISION = "verified_new_revision"


@dataclass(frozen=True, slots=True)
class RevisionVerificationRecord:
    """Immutable revision binding for evidence produced by the existing verifier."""

    project_id: str
    target_kind: ProjectRevisionTargetKind
    target_reference: str
    source_project_version: str
    source_revision_id: str
    status: RevisionVerificationStatus
    verification: VerificationResult
    reason: str

    def __post_init__(self) -> None:
        _text(self.project_id, "revision_verification.project_id")
        if not isinstance(self.target_kind, ProjectRevisionTargetKind):
            raise ValueError("revision_verification.target_kind must be ProjectRevisionTargetKind")
        _text(self.target_reference, "revision_verification.target_reference", 512)
        _text(self.source_project_version, "revision_verification.source_project_version")
        _text(self.source_revision_id, "revision_verification.source_revision_id")
        if not isinstance(self.status, RevisionVerificationStatus):
            raise ValueError("revision_verification.status must be RevisionVerificationStatus")
        if not isinstance(self.verification, VerificationResult):
            raise ValueError("revision_verification.verification must be VerificationResult")
        if self.verification.project_id != self.project_id:
            raise ValueError("verification project identity does not match revision binding")
        _text(self.reason, "revision_verification.reason")


class RevisionAwareVerificationError(ValueError):
    pass


class RevisionAwareVerificationBoundary:
    """Binds existing verification evidence to an exact project revision.

    This is an admission/classification boundary only. It never executes
    verification and never mutates project, task or artifact state.
    """

    def admit_new_revision(
        self,
        *,
        target: ProjectTarget,
        verification: VerificationResult,
        project_version: str,
        revision_id: str,
    ) -> RevisionVerificationRecord:
        self._require_target_and_verification(target, verification)
        project_version = _text(project_version, "project_version")
        revision_id = _text(revision_id, "revision_id")
        if target.project_version != project_version:
            raise RevisionAwareVerificationError(
                "target project version does not match verification project version"
            )

        if verification.status is not VerificationStatus.VERIFIED:
            return RevisionVerificationRecord(
                project_id=target.project_id,
                target_kind=target.kind,
                target_reference=target.reference,
                source_project_version=project_version,
                source_revision_id=revision_id,
                status=RevisionVerificationStatus.REVERIFY_REQUIRED,
                verification=verification,
                reason="new revision evidence is not verified",
            )

        return RevisionVerificationRecord(
            project_id=target.project_id,
            target_kind=target.kind,
            target_reference=target.reference,
            source_project_version=project_version,
            source_revision_id=revision_id,
            status=RevisionVerificationStatus.VERIFIED_NEW_REVISION,
            verification=verification,
            reason="verification evidence is bound to the exact committed revision",
        )

    def preserve(
        self,
        *,
        target: ProjectTarget,
        verification: VerificationResult,
        evidence_project_version: str,
        evidence_revision_id: str,
        current_project_version: str,
        current_revision_id: str,
    ) -> RevisionVerificationRecord:
        self._require_target_and_verification(target, verification)
        evidence_project_version = _text(
            evidence_project_version,
            "evidence_project_version",
        )
        evidence_revision_id = _text(evidence_revision_id, "evidence_revision_id")
        current_project_version = _text(current_project_version, "current_project_version")
        current_revision_id = _text(current_revision_id, "current_revision_id")

        if verification.status is not VerificationStatus.VERIFIED:
            raise RevisionAwareVerificationError(
                "only verified evidence can be preserved across a revision"
            )
        if (
            evidence_project_version == current_project_version
            and evidence_revision_id == current_revision_id
        ):
            status = RevisionVerificationStatus.VERIFIED_NEW_REVISION
            reason = "verification evidence already belongs to the current revision"
        else:
            status = RevisionVerificationStatus.PRESERVED_VALID
            reason = (
                "prior verified evidence is explicitly preserved by revision impact policy; "
                "it is not treated as current-revision evidence"
            )

        return RevisionVerificationRecord(
            project_id=target.project_id,
            target_kind=target.kind,
            target_reference=target.reference,
            source_project_version=evidence_project_version,
            source_revision_id=evidence_revision_id,
            status=status,
            verification=verification,
            reason=reason,
        )

    def invalidate(
        self,
        *,
        target: ProjectTarget,
        verification: VerificationResult,
        source_project_version: str,
        source_revision_id: str,
        reason: str = "target was invalidated by revision impact analysis",
    ) -> RevisionVerificationRecord:
        self._require_target_and_verification(target, verification)
        return RevisionVerificationRecord(
            project_id=target.project_id,
            target_kind=target.kind,
            target_reference=target.reference,
            source_project_version=_text(source_project_version, "source_project_version"),
            source_revision_id=_text(source_revision_id, "source_revision_id"),
            status=RevisionVerificationStatus.INVALIDATED,
            verification=verification,
            reason=reason,
        )

    def require_reverification(
        self,
        *,
        target: ProjectTarget,
        verification: VerificationResult,
        source_project_version: str,
        source_revision_id: str,
        reason: str = "verification evidence does not belong to the current revision",
    ) -> RevisionVerificationRecord:
        self._require_target_and_verification(target, verification)
        return RevisionVerificationRecord(
            project_id=target.project_id,
            target_kind=target.kind,
            target_reference=target.reference,
            source_project_version=_text(source_project_version, "source_project_version"),
            source_revision_id=_text(source_revision_id, "source_revision_id"),
            status=RevisionVerificationStatus.REVERIFY_REQUIRED,
            verification=verification,
            reason=reason,
        )

    @staticmethod
    def _require_target_and_verification(
        target: ProjectTarget,
        verification: VerificationResult,
    ) -> None:
        if not isinstance(target, ProjectTarget):
            raise RevisionAwareVerificationError("target must be ProjectTarget")
        if not isinstance(verification, VerificationResult):
            raise RevisionAwareVerificationError("verification must be VerificationResult")
        if verification.project_id != target.project_id:
            raise RevisionAwareVerificationError(
                "verification project identity does not match target project"
            )
