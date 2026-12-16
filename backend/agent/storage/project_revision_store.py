from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from agent.domain.project_revision_control import (
    ProjectVersionedState,
    RevisionHistoryEntry,
    RevisionVersionCandidate,
)
from agent.domain.project_revision_history import (
    DuplicateRevisionError,
    JsonlRevisionHistoryStore,
    RevisionHistoryStore,
)
from agent.domain.project_revision_transaction import (
    ProjectRevisionTransaction,
    ProjectRevisionTransactionStage,
)


class ProjectRevisionStoreError(ValueError):
    """Raised when durable project revision state cannot be admitted."""


class ProjectRevisionStore:
    """Filesystem-backed durable store for staged and committed project revisions.

    The active pointer is changed only by commit. Version snapshots are append-only
    and are never overwritten or deleted by this store.
    """

    def __init__(
        self,
        storage_path: str = "data/project-revisions",
        *,
        history_store: RevisionHistoryStore | None = None,
    ) -> None:
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self._history = history_store or JsonlRevisionHistoryStore(
            self.base_path / "history.jsonl"
        )

    def stage(self, transaction: ProjectRevisionTransaction) -> None:
        if transaction.stage is not ProjectRevisionTransactionStage.STAGED:
            raise ProjectRevisionStoreError("only staged transactions may be persisted")
        self._write_json(
            self._staged_path(transaction.state.project_id, transaction.state.revision_id),
            self._transaction_payload(transaction),
        )

    def apply(self, transaction: ProjectRevisionTransaction) -> None:
        if transaction.stage is not ProjectRevisionTransactionStage.APPLIED:
            raise ProjectRevisionStoreError("only applied transactions may be persisted")
        self._write_json(
            self._staged_path(transaction.state.project_id, transaction.state.revision_id),
            self._transaction_payload(transaction),
        )

    def verify(self, transaction: ProjectRevisionTransaction) -> None:
        if transaction.stage is not ProjectRevisionTransactionStage.VERIFIED:
            raise ProjectRevisionStoreError("only verified transactions may be persisted")
        self._write_json(
            self._staged_path(transaction.state.project_id, transaction.state.revision_id),
            self._transaction_payload(transaction),
        )

    def commit(
        self,
        transaction: ProjectRevisionTransaction,
        *,
        current_project_version: str,
        history_entry: RevisionHistoryEntry,
    ) -> ProjectRevisionTransaction:
        if transaction.stage is not ProjectRevisionTransactionStage.VERIFIED:
            raise ProjectRevisionStoreError("only verified transactions may be committed")
        self._validate_history_entry(transaction, history_entry)

        project_id = transaction.state.project_id
        version_path = self._version_path(
            project_id,
            transaction.state.project_version,
        )
        active_path = self._active_path(project_id)
        active = self.active_version(project_id)

        existing = self._read_json(version_path)
        if existing is not None:
            expected_state = json.loads(
                json.dumps(self._state_payload(transaction.state), sort_keys=True)
            )
            if existing != expected_state:
                raise ProjectRevisionStoreError(
                    "project version already exists with different state"
                )
            if active == current_project_version:
                self._append_history(history_entry)
                self._write_json(
                    active_path,
                    {"project_version": transaction.state.project_version},
                )
                self._remove_if_exists(
                    self._staged_path(project_id, transaction.state.revision_id)
                )
                return ProjectRevisionTransaction(
                    candidate=transaction.candidate,
                    state=transaction.state,
                    stage=ProjectRevisionTransactionStage.COMMITTED,
                )
            if active != transaction.state.project_version:
                raise ProjectRevisionStoreError("current project version is stale")
            self._append_history(history_entry)
            self._remove_if_exists(
                self._staged_path(project_id, transaction.state.revision_id)
            )
            return ProjectRevisionTransaction(
                candidate=transaction.candidate,
                state=transaction.state,
                stage=ProjectRevisionTransactionStage.COMMITTED,
            )

        if active is not None and active != current_project_version:
            raise ProjectRevisionStoreError("current project version is stale")
        if transaction.state.parent_project_version != current_project_version:
            raise ProjectRevisionStoreError("revision parent is stale")

        self._write_json(version_path, self._state_payload(transaction.state))
        self._append_history(history_entry)
        self._write_json(
            active_path,
            {"project_version": transaction.state.project_version},
        )
        self._remove_if_exists(
            self._staged_path(project_id, transaction.state.revision_id)
        )
        return ProjectRevisionTransaction(
            candidate=transaction.candidate,
            state=transaction.state,
            stage=ProjectRevisionTransactionStage.COMMITTED,
        )

    @staticmethod
    def _validate_history_entry(
        transaction: ProjectRevisionTransaction,
        entry: RevisionHistoryEntry,
    ) -> None:
        if not isinstance(entry, RevisionHistoryEntry):
            raise ProjectRevisionStoreError("history_entry must be RevisionHistoryEntry")
        state = transaction.state
        if (
            entry.revision_id != state.revision_id
            or entry.change_request_id != state.change_request_id
            or entry.target.project_id != state.project_id
            or entry.target.workspace_id != state.workspace_id
            or entry.base_project_version != state.parent_project_version
            or entry.resulting_project_version != state.project_version
        ):
            raise ProjectRevisionStoreError(
                "history entry does not match committed transaction"
            )

    def _append_history(self, entry: RevisionHistoryEntry) -> None:
        try:
            self._history.append(entry)
        except DuplicateRevisionError:
            existing = self._history.get(
                project_id=entry.target.project_id,
                workspace_id=entry.target.workspace_id,
                revision_id=entry.revision_id,
            )
            if existing != entry:
                raise ProjectRevisionStoreError(
                    "history revision conflicts with existing entry"
                )

    def load_staged(
        self,
        project_id: str,
        revision_id: str,
    ) -> ProjectRevisionTransaction | None:
        payload = self._read_json(self._staged_path(project_id, revision_id))
        if payload is None:
            return None
        try:
            stage = ProjectRevisionTransactionStage(payload["stage"])
            candidate_payload = payload["candidate"]
            state_payload = payload["state"]
            candidate = RevisionVersionCandidate(
                revision_id=candidate_payload["revision_id"],
                change_request_id=candidate_payload["change_request_id"],
                parent_project_version=candidate_payload["parent_project_version"],
                resulting_project_version=candidate_payload["resulting_project_version"],
                idempotency_key=candidate_payload["idempotency_key"],
            )
            state = ProjectVersionedState(
                project_id=state_payload["project_id"],
                workspace_id=state_payload["workspace_id"],
                project_version=state_payload["project_version"],
                parent_project_version=state_payload["parent_project_version"],
                revision_id=state_payload["revision_id"],
                change_request_id=state_payload["change_request_id"],
                created_at=datetime.fromisoformat(state_payload["created_at"]),
                state_snapshot=tuple(
                    tuple(item) for item in state_payload["state_snapshot"]
                ),
                active_execution_lineage_id=state_payload.get(
                    "active_execution_lineage_id"
                ),
            )
            if state.project_id != project_id or state.revision_id != revision_id:
                raise ProjectRevisionStoreError("staged revision identity mismatch")
            return ProjectRevisionTransaction(
                candidate=candidate,
                state=state,
                stage=stage,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ProjectRevisionStoreError(
                "staged revision record is malformed"
            ) from exc

    def load_committed(
        self,
        project_id: str,
        project_version: str,
    ) -> ProjectRevisionTransaction | None:
        payload = self.load_version(project_id, project_version)
        if payload is None:
            return None
        try:
            state = ProjectVersionedState(
                project_id=payload["project_id"],
                workspace_id=payload["workspace_id"],
                project_version=payload["project_version"],
                parent_project_version=payload.get("parent_project_version"),
                revision_id=payload["revision_id"],
                change_request_id=payload["change_request_id"],
                created_at=datetime.fromisoformat(payload["created_at"]),
                state_snapshot=tuple(tuple(item) for item in payload["state_snapshot"]),
                active_execution_lineage_id=payload.get("active_execution_lineage_id"),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ProjectRevisionStoreError(
                "committed revision record is malformed"
            ) from exc
        if state.project_id != project_id or state.project_version != project_version:
            raise ProjectRevisionStoreError("committed revision identity mismatch")
        snapshot = dict(state.state_snapshot)
        candidate = RevisionVersionCandidate(
            revision_id=state.revision_id,
            parent_project_version=state.parent_project_version or "",
            resulting_project_version=state.project_version,
            change_request_id=state.change_request_id,
            idempotency_key=snapshot.get("idempotency_key", state.change_request_id),
        )
        return ProjectRevisionTransaction(
            candidate=candidate,
            state=state,
            stage=ProjectRevisionTransactionStage.COMMITTED,
        )

    def load_version(
        self,
        project_id: str,
        project_version: str,
    ) -> dict[str, Any] | None:
        return self._read_json(self._version_path(project_id, project_version))

    def active_version(self, project_id: str) -> str | None:
        payload = self._read_json(self._active_path(project_id))
        if payload is None:
            return None
        version = payload.get("project_version")
        return version if isinstance(version, str) else None

    def _staged_path(self, project_id: str, revision_id: str) -> Path:
        return self.base_path / project_id / "staged" / f"{revision_id}.json"

    def _version_path(self, project_id: str, project_version: str) -> Path:
        return self.base_path / project_id / "versions" / f"{project_version}.json"

    def _active_path(self, project_id: str) -> Path:
        return self.base_path / project_id / "active.json"

    @staticmethod
    def _state_payload(state: ProjectVersionedState) -> dict[str, Any]:
        return {
            "project_id": state.project_id,
            "workspace_id": state.workspace_id,
            "project_version": state.project_version,
            "parent_project_version": state.parent_project_version,
            "revision_id": state.revision_id,
            "change_request_id": state.change_request_id,
            "created_at": state.created_at.isoformat(),
            "state_snapshot": list(state.state_snapshot),
            "active_execution_lineage_id": state.active_execution_lineage_id,
        }

    @classmethod
    def _transaction_payload(
        cls,
        transaction: ProjectRevisionTransaction,
    ) -> dict[str, Any]:
        return {
            "stage": transaction.stage.value,
            "candidate": {
                "revision_id": transaction.candidate.revision_id,
                "change_request_id": transaction.candidate.change_request_id,
                "parent_project_version": transaction.candidate.parent_project_version,
                "resulting_project_version": transaction.candidate.resulting_project_version,
                "idempotency_key": transaction.candidate.idempotency_key,
            },
            "state": cls._state_payload(transaction.state),
        }

    @staticmethod
    def _remove_if_exists(path: Path) -> None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def _write_json(path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True)
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as temporary:
            temporary.write(data)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
