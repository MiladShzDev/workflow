from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from threading import RLock
from typing import Protocol, runtime_checkable

from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget
from agent.domain.project_revision_control import (
    MAX_REVISION_HISTORY_ENTRIES,
    RevisionHistoryEntry,
    ConflictOutcome,
)


class RevisionHistoryError(ValueError):
    """Base error for revision-history failures."""


class DuplicateRevisionError(RevisionHistoryError):
    pass


class ConflictingRevisionError(RevisionHistoryError):
    pass


class RevisionHistoryCorruptionError(RevisionHistoryError):
    pass


@runtime_checkable
class RevisionHistoryStore(Protocol):
    def append(self, entry: RevisionHistoryEntry) -> None:
        """Persist one immutable revision entry; never update or delete."""

    def list(self, *, project_id: str, workspace_id: str) -> tuple[RevisionHistoryEntry, ...]:
        """Return validated history in append order."""

    def get(
        self, *, project_id: str, workspace_id: str, revision_id: str
    ) -> RevisionHistoryEntry | None:
        """Return a revision, or None when it is absent."""


def _encode(entry: RevisionHistoryEntry) -> dict[str, object]:
    return {
        "revision_id": entry.revision_id,
        "change_request_id": entry.change_request_id,
        "actor_id": entry.actor_id,
        "target": {
            "project_id": entry.target.project_id,
            "workspace_id": entry.target.workspace_id,
            "kind": entry.target.kind.value,
            "reference": entry.target.reference,
            "project_version": entry.target.project_version,
            "relative_path": entry.target.relative_path,
        },
        "base_project_version": entry.base_project_version,
        "resulting_project_version": entry.resulting_project_version,
        "outcome": entry.outcome.value,
        "created_at": entry.created_at.isoformat(),
    }


def _decode(payload: object) -> RevisionHistoryEntry:
    if not isinstance(payload, dict):
        raise RevisionHistoryCorruptionError("history record must be an object")
    try:
        target_data = payload["target"]
        if not isinstance(target_data, dict):
            raise TypeError("target must be an object")
        target = ProjectTarget(
            project_id=target_data["project_id"],
            workspace_id=target_data["workspace_id"],
            kind=ProjectRevisionTargetKind(target_data["kind"]),
            reference=target_data["reference"],
            project_version=target_data["project_version"],
            relative_path=target_data.get("relative_path"),
        )
        return RevisionHistoryEntry(
            revision_id=payload["revision_id"],
            change_request_id=payload["change_request_id"],
            actor_id=payload.get("actor_id"),
            target=target,
            base_project_version=payload["base_project_version"],
            resulting_project_version=payload["resulting_project_version"],
            outcome=ConflictOutcome(payload["outcome"]),
            created_at=datetime.fromisoformat(payload["created_at"]),
        )
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise RevisionHistoryCorruptionError("persisted revision record is invalid") from exc


class JsonlRevisionHistoryStore:
    """Durable append-only JSONL store with fail-closed reload semantics."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = RLock()

    def append(self, entry: RevisionHistoryEntry) -> None:
        if not isinstance(entry, RevisionHistoryEntry):
            raise RevisionHistoryError("entry must be RevisionHistoryEntry")
        with self._lock:
            entries = self._read_all()
            existing = next((item for item in entries if item.revision_id == entry.revision_id), None)
            if existing is not None:
                if existing == entry:
                    raise DuplicateRevisionError("revision_id already exists")
                raise ConflictingRevisionError("revision_id conflicts with immutable history")
            if len(entries) >= MAX_REVISION_HISTORY_ENTRIES:
                raise RevisionHistoryError("revision history entry limit exceeded")
            if entries:
                previous = entries[-1]
                if previous.target.project_id != entry.target.project_id:
                    raise RevisionHistoryError("history cannot mix project identities")
                if previous.target.workspace_id != entry.target.workspace_id:
                    raise RevisionHistoryError("history cannot mix workspace identities")
                if previous.resulting_project_version != entry.base_project_version:
                    raise RevisionHistoryError("revision does not continue the version chain")
            self._path.parent.mkdir(parents=True, exist_ok=True)
            line = json.dumps(_encode(entry), sort_keys=True, separators=(",", ":")) + "\n"
            try:
                with self._path.open("a", encoding="utf-8") as handle:
                    handle.write(line)
                    handle.flush()
                    os.fsync(handle.fileno())
            except OSError as exc:
                raise RevisionHistoryError("revision history append failed") from exc

    def list(self, *, project_id: str, workspace_id: str) -> tuple[RevisionHistoryEntry, ...]:
        entries = self._read_all()
        result = tuple(
            entry for entry in entries
            if entry.target.project_id == project_id and entry.target.workspace_id == workspace_id
        )
        return result

    def get(
        self, *, project_id: str, workspace_id: str, revision_id: str
    ) -> RevisionHistoryEntry | None:
        return next(
            (
                entry for entry in self.list(project_id=project_id, workspace_id=workspace_id)
                if entry.revision_id == revision_id
            ),
            None,
        )

    def _read_all(self) -> tuple[RevisionHistoryEntry, ...]:
        if not self._path.exists():
            return ()
        try:
            lines = self._path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            raise RevisionHistoryCorruptionError("revision history cannot be read") from exc

        entries: list[RevisionHistoryEntry] = []
        seen: dict[str, RevisionHistoryEntry] = {}
        for index, line in enumerate(lines, start=1):
            if not line.strip():
                raise RevisionHistoryCorruptionError(f"empty history record at line {index}")
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RevisionHistoryCorruptionError(
                    f"invalid JSON at history line {index}"
                ) from exc
            entry = _decode(payload)
            previous = seen.get(entry.revision_id)
            if previous is not None:
                raise RevisionHistoryCorruptionError(
                    "persisted history contains duplicate revision identity"
                    if previous == entry
                    else "persisted history contains conflicting revision identity"
                )
            seen[entry.revision_id] = entry
            entries.append(entry)

        if len(entries) > MAX_REVISION_HISTORY_ENTRIES:
            raise RevisionHistoryCorruptionError("revision history entry limit exceeded")
        for previous, current in zip(entries, entries[1:]):
            if previous.target.project_id != current.target.project_id:
                raise RevisionHistoryCorruptionError("history mixes project identities")
            if previous.target.workspace_id != current.target.workspace_id:
                raise RevisionHistoryCorruptionError("history mixes workspace identities")
            if previous.resulting_project_version != current.base_project_version:
                raise RevisionHistoryCorruptionError("history version chain is corrupted")
        return tuple(entries)
