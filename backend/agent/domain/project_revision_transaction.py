from __future__ import annotations

import hashlib
from dataclasses import dataclass
from agent.domain.project_revision_transaction_stage import ProjectRevisionTransactionStage
from agent.domain.project_revision_control import (
    ProjectVersionedState,
    RevisionVersionCandidate,
)


class ProjectRevisionTransactionError(ValueError):
    """Raised when a revision transaction violates its durable state machine."""


class ProjectRevisionTransactionStage(StrEnum):
    STAGED = "staged"
    APPLIED = "applied"
    VERIFIED = "verified"
    COMMITTED = "committed"
    ABORTED = "aborted"


@dataclass(frozen=True, slots=True)
class ProjectRevisionTransaction:
    candidate: RevisionVersionCandidate
    state: ProjectVersionedState
    stage: ProjectRevisionTransactionStage

    def __post_init__(self) -> None:
        if not isinstance(self.candidate, RevisionVersionCandidate):
            raise ProjectRevisionTransactionError("candidate must be RevisionVersionCandidate")
        if not isinstance(self.state, ProjectVersionedState):
            raise ProjectRevisionTransactionError("state must be ProjectVersionedState")
        if not isinstance(self.stage, ProjectRevisionTransactionStage):
            raise ProjectRevisionTransactionError("stage must be ProjectRevisionTransactionStage")
        if self.state.revision_id != self.candidate.revision_id:
            raise ProjectRevisionTransactionError("transaction revision does not match state")
        if self.state.parent_project_version != self.candidate.parent_project_version:
            raise ProjectRevisionTransactionError("transaction parent version does not match candidate")
        if self.state.project_version != self.candidate.resulting_project_version:
            raise ProjectRevisionTransactionError("transaction resulting version does not match candidate")
        if self.state.change_request_id != self.candidate.change_request_id:
            raise ProjectRevisionTransactionError("transaction change request does not match candidate")

    @staticmethod
    def deterministic_project_version(candidate: RevisionVersionCandidate) -> str:
        if not isinstance(candidate, RevisionVersionCandidate):
            raise ProjectRevisionTransactionError("candidate must be RevisionVersionCandidate")
        digest = hashlib.sha256(
            f"{candidate.revision_id}|{candidate.resulting_project_version}".encode("utf-8")
        ).hexdigest()
        return "project-version-" + digest


class ProjectRevisionTransactionBoundary:
    """Durable-state-machine boundary; it does not mutate the workspace itself."""

    def stage(
        self,
        candidate: RevisionVersionCandidate,
        state: ProjectVersionedState,
    ) -> ProjectRevisionTransaction:
        transaction = ProjectRevisionTransaction(
            candidate=candidate,
            state=state,
            stage=ProjectRevisionTransactionStage.STAGED,
        )
        return transaction

    def apply(self, transaction: ProjectRevisionTransaction) -> ProjectRevisionTransaction:
        self._require(transaction, ProjectRevisionTransactionStage.STAGED)
        return ProjectRevisionTransaction(
            candidate=transaction.candidate,
            state=transaction.state,
            stage=ProjectRevisionTransactionStage.APPLIED,
        )

    def verify(self, transaction: ProjectRevisionTransaction) -> ProjectRevisionTransaction:
        self._require(transaction, ProjectRevisionTransactionStage.APPLIED)
        return ProjectRevisionTransaction(
            candidate=transaction.candidate,
            state=transaction.state,
            stage=ProjectRevisionTransactionStage.VERIFIED,
        )

    def commit(self, transaction: ProjectRevisionTransaction) -> ProjectRevisionTransaction:
        self._require(transaction, ProjectRevisionTransactionStage.VERIFIED)
        return ProjectRevisionTransaction(
            candidate=transaction.candidate,
            state=transaction.state,
            stage=ProjectRevisionTransactionStage.COMMITTED,
        )

    def abort(self, transaction: ProjectRevisionTransaction) -> ProjectRevisionTransaction:
        if not isinstance(transaction, ProjectRevisionTransaction):
            raise ProjectRevisionTransactionError("transaction must be ProjectRevisionTransaction")
        if transaction.stage is ProjectRevisionTransactionStage.COMMITTED:
            raise ProjectRevisionTransactionError("committed transaction cannot be aborted")
        if transaction.stage is ProjectRevisionTransactionStage.ABORTED:
            return transaction
        return ProjectRevisionTransaction(
            candidate=transaction.candidate,
            state=transaction.state,
            stage=ProjectRevisionTransactionStage.ABORTED,
        )

    @staticmethod
    def _require(
        transaction: ProjectRevisionTransaction,
        expected: ProjectRevisionTransactionStage,
    ) -> None:
        if not isinstance(transaction, ProjectRevisionTransaction):
            raise ProjectRevisionTransactionError("transaction must be ProjectRevisionTransaction")
        if transaction.stage is not expected:
            raise ProjectRevisionTransactionError(
                f"transaction must be {expected.value} before this transition"
            )
