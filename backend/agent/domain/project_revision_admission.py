from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from agent.domain.project_revision import ProjectChangeRequest, ProjectTarget
from agent.domain.project_revision_control import (
    ConflictAnalysis,
    ConflictOutcome,
    ProjectConflictDetector,
    ProjectVersionedState,
    ProjectVersioningBoundary,
    RevisionStateFingerprint,
)
from agent.domain.project_revision_planning import ProjectRevisionPlanningResult
from agent.domain.project_revision_history import RevisionHistoryEntry
from agent.domain.project_revision_transaction import (
    ProjectRevisionTransaction,
    ProjectRevisionTransactionBoundary,
)
from agent.storage.project_revision_store import ProjectRevisionStore


class ProjectRevisionAdmissionError(ValueError):
    """Raised when a revision preview cannot safely enter transactional state."""


@dataclass(frozen=True, slots=True)
class ProjectRevisionAdmissionResult:
    planning: ProjectRevisionPlanningResult
    conflict: ConflictAnalysis
    transaction: ProjectRevisionTransaction


class ProjectRevisionAdmissionComposition:
    """Connects immutable revision preview to conflict/version admission and durable staging.

    This composition is an orchestration boundary only. It never mutates the workspace;
    workspace mutation remains outside the revision transaction store.
    """

    def __init__(
        self,
        *,
        versioning: ProjectVersioningBoundary | None = None,
        conflicts: ProjectConflictDetector | None = None,
        transactions: ProjectRevisionTransactionBoundary | None = None,
        store: ProjectRevisionStore | None = None,
    ) -> None:
        self._versioning = versioning or ProjectVersioningBoundary()
        self._conflicts = conflicts or ProjectConflictDetector()
        self._transactions = transactions or ProjectRevisionTransactionBoundary()
        self._store = store or ProjectRevisionStore()

    def admit_and_stage(
        self,
        planning: ProjectRevisionPlanningResult,
        *,
        current_project_version: str,
        revision_id: str,
        base_fingerprint: RevisionStateFingerprint,
        current_fingerprint: RevisionStateFingerprint,
        user_change: RevisionStateFingerprint | None = None,
        agent_change: RevisionStateFingerprint | None = None,
        existing_idempotency_keys: tuple[str, ...] = (),
        state_snapshot: Mapping[str, str] | tuple[tuple[str, str], ...] = (),
        active_execution_lineage_id: str | None = None,
    ) -> ProjectRevisionAdmissionResult:
        try:
            if not isinstance(planning, ProjectRevisionPlanningResult):
                raise ProjectRevisionAdmissionError(
                    "planning must be ProjectRevisionPlanningResult"
                )
            request = planning.request
            target = planning.resolution.target
            if target is None:
                raise ProjectRevisionAdmissionError(
                    "planning result must contain a resolved target"
                )
            if target != planning.analysis.root_target:
                raise ProjectRevisionAdmissionError(
                    "planning root target does not match resolution"
                )
            if planning.preview.resulting_project_version != planning.plan.resulting_project_version:
                raise ProjectRevisionAdmissionError(
                    "preview and plan resulting versions do not match"
                )
            if target.project_id != request.project_id:
                raise ProjectRevisionAdmissionError(
                    "resolved target belongs to another project"
                )
            for fingerprint in (
                base_fingerprint,
                current_fingerprint,
                user_change,
                agent_change,
            ):
                if fingerprint is not None and fingerprint.target != target:
                    raise ProjectRevisionAdmissionError(
                        "conflict fingerprints must target the resolved revision target"
                    )

            conflict = self._conflicts.compare(
                base=base_fingerprint,
                current=current_fingerprint,
                user_change=user_change,
                agent_change=agent_change,
            )
            if conflict.outcome is ConflictOutcome.REQUIRE_USER_DECISION:
                raise ProjectRevisionAdmissionError(
                    "revision conflict requires an explicit user decision"
                )
            if conflict.outcome is ConflictOutcome.ABORT:
                raise ProjectRevisionAdmissionError("revision admission was aborted")

            candidate = self._versioning.prepare(
                request,
                current_project_version=current_project_version,
                revision_id=revision_id,
                resulting_project_version=planning.preview.resulting_project_version,
                existing_idempotency_keys=existing_idempotency_keys,
            )
            if candidate.resulting_project_version != planning.preview.resulting_project_version:
                raise ProjectRevisionAdmissionError(
                    "version candidate does not match revision preview"
                )

            if isinstance(state_snapshot, Mapping):
                snapshot = tuple(state_snapshot.items())
            else:
                snapshot = tuple(state_snapshot)

            state = ProjectVersionedState(
                project_id=request.project_id,
                workspace_id=target.workspace_id,
                project_version=candidate.resulting_project_version,
                parent_project_version=candidate.parent_project_version,
                revision_id=candidate.revision_id,
                change_request_id=candidate.change_request_id,
                created_at=request.created_at,
                state_snapshot=snapshot,
                active_execution_lineage_id=active_execution_lineage_id,
            )
            transaction = self._transactions.stage(candidate, state)
            self._store.stage(transaction)
            return ProjectRevisionAdmissionResult(
                planning=planning,
                conflict=conflict,
                transaction=transaction,
            )
        except ProjectRevisionAdmissionError:
            raise
        except (TypeError, ValueError, OSError) as exc:
            raise ProjectRevisionAdmissionError(
                "revision admission could not be staged safely"
            ) from exc

    def apply(self, transaction: ProjectRevisionTransaction) -> ProjectRevisionTransaction:
        try:
            applied = self._transactions.apply(transaction)
            self._store.apply(applied)
            return applied
        except (TypeError, ValueError, OSError) as exc:
            raise ProjectRevisionAdmissionError(
                "revision apply admission failed"
            ) from exc

    def verify(self, transaction: ProjectRevisionTransaction) -> ProjectRevisionTransaction:
        try:
            verified = self._transactions.verify(transaction)
            self._store.verify(verified)
            return verified
        except (TypeError, ValueError, OSError) as exc:
            raise ProjectRevisionAdmissionError(
                "revision verification admission failed"
            ) from exc

    def commit(
        self,
        transaction: ProjectRevisionTransaction,
        *,
        current_project_version: str,
        target: ProjectTarget,
        outcome: ConflictOutcome,
        actor_id: str | None = None,
    ) -> ProjectRevisionTransaction:
        try:
            if not isinstance(target, ProjectTarget):
                raise ProjectRevisionAdmissionError("commit target must be ProjectTarget")
            history_entry = RevisionHistoryEntry(
                revision_id=transaction.state.revision_id,
                change_request_id=transaction.state.change_request_id,
                actor_id=actor_id,
                target=target,
                base_project_version=transaction.state.parent_project_version or "",
                resulting_project_version=transaction.state.project_version,
                outcome=outcome,
                created_at=transaction.state.created_at,
            )
            return self._store.commit(
                transaction,
                current_project_version=current_project_version,
                history_entry=history_entry,
            )
        except ProjectRevisionAdmissionError:
            raise
        except (TypeError, ValueError, OSError) as exc:
            raise ProjectRevisionAdmissionError(
                "revision commit admission failed"
            ) from exc
