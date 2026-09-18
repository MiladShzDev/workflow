from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Iterable, Protocol


class MemoryScope(StrEnum):
    MISSION = "mission"
    TASK = "task"
    PROVIDER = "provider"


class MemorySource(StrEnum):
    USER = "user"
    PLANNER = "planner"
    TASK_OUTCOME = "task_outcome"
    VERIFICATION = "verification"
    PROVIDER_OBSERVATION = "provider_observation"


MAX_MEMORY_SUMMARY_CHARS = 4000
MAX_MEMORY_TAGS = 16
MAX_MEMORY_TAG_CHARS = 64
MAX_QUERY_LIMIT = 64


def _text(value: str, field_name: str, *, max_chars: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty")
    if max_chars is not None and len(normalized) > max_chars:
        raise ValueError(f"{field_name} exceeds maximum length")
    return normalized


def _tags(values: Iterable[str]) -> tuple[str, ...]:
    normalized = tuple(
        _text(value, "memory.tag", max_chars=MAX_MEMORY_TAG_CHARS)
        for value in values
    )
    if len(normalized) > MAX_MEMORY_TAGS:
        raise ValueError("memory.tags exceeds maximum count")
    if len(normalized) != len(set(normalized)):
        raise ValueError("memory.tags must be unique")
    return normalized


@dataclass(frozen=True, slots=True)
class MemoryEntry:
    """Small, immutable, non-secret memory fact."""

    entry_id: str
    scope: MemoryScope
    scope_id: str
    summary: str
    source: MemorySource
    created_at: datetime
    tags: tuple[str, ...] = field(default_factory=tuple)
    confidence: float = 1.0

    def __post_init__(self) -> None:
        _text(self.entry_id, "memory.entry_id")
        _text(self.scope_id, "memory.scope_id")
        _text(self.summary, "memory.summary", max_chars=MAX_MEMORY_SUMMARY_CHARS)
        if not isinstance(self.scope, MemoryScope):
            raise ValueError("memory.scope must be a MemoryScope")
        if not isinstance(self.source, MemorySource):
            raise ValueError("memory.source must be a MemorySource")
        if self.created_at.tzinfo is None:
            raise ValueError("memory.created_at must be timezone-aware")
        _tags(self.tags)
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("memory.confidence must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class MemoryQuery:
    scope: MemoryScope
    scope_id: str
    limit: int = 20
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.scope, MemoryScope):
            raise ValueError("query.scope must be a MemoryScope")
        _text(self.scope_id, "query.scope_id")
        if not 1 <= self.limit <= MAX_QUERY_LIMIT:
            raise ValueError("query.limit is out of bounds")
        _tags(self.tags)


class MemoryStore(Protocol):
    def append(self, entry: MemoryEntry) -> None: ...

    def get(self, entry_id: str) -> MemoryEntry | None: ...

    def query(self, request: MemoryQuery) -> tuple[MemoryEntry, ...]: ...

    def count(self, scope: MemoryScope, scope_id: str) -> int: ...


class BoundedMemoryStore:
    """Deterministic bounded in-memory store for non-secret memory facts."""

    def __init__(
        self,
        *,
        max_entries_per_scope: int = 256,
        max_total_entries: int = 4096,
    ) -> None:
        if max_entries_per_scope < 1:
            raise ValueError("max_entries_per_scope must be positive")
        if max_total_entries < max_entries_per_scope:
            raise ValueError(
                "max_total_entries must be at least max_entries_per_scope"
            )
        self._per_scope_limit = max_entries_per_scope
        self._total_limit = max_total_entries
        self._entries: dict[str, MemoryEntry] = {}
        self._scope_entries: dict[tuple[MemoryScope, str], list[str]] = {}

    def append(self, entry: MemoryEntry) -> None:
        if entry.entry_id in self._entries:
            raise ValueError("duplicate memory entry_id")

        key = (entry.scope, entry.scope_id)
        ids = self._scope_entries.setdefault(key, [])
        ids.append(entry.entry_id)
        self._entries[entry.entry_id] = entry

        while len(ids) > self._per_scope_limit:
            self._evict_entry(ids[0])

        while len(self._entries) > self._total_limit:
            oldest = min(
                self._entries.values(),
                key=lambda item: (item.created_at, item.entry_id),
            )
            self._evict_entry(oldest.entry_id)

    def get(self, entry_id: str) -> MemoryEntry | None:
        return self._entries.get(entry_id)

    def query(self, request: MemoryQuery) -> tuple[MemoryEntry, ...]:
        key = (request.scope, request.scope_id)
        tag_filter = set(request.tags)
        matches = [
            self._entries[entry_id]
            for entry_id in self._scope_entries.get(key, ())
            if not tag_filter
            or tag_filter.issubset(set(self._entries[entry_id].tags))
        ]
        matches.sort(key=lambda item: (item.created_at, item.entry_id), reverse=True)
        return tuple(matches[: request.limit])

    def count(self, scope: MemoryScope, scope_id: str) -> int:
        _text(scope_id, "scope_id")
        return len(self._scope_entries.get((scope, scope_id), ()))

    def _evict_entry(self, entry_id: str) -> None:
        entry = self._entries.pop(entry_id)
        key = (entry.scope, entry.scope_id)
        ids = self._scope_entries.get(key)
        if ids is not None:
            ids.remove(entry_id)
            if not ids:
                self._scope_entries.pop(key, None)


class _ScopedMemory:
    def __init__(self, store: MemoryStore, scope: MemoryScope, scope_id: str) -> None:
        _text(scope_id, "scope_id")
        self._store = store
        self._scope = scope
        self._scope_id = scope_id

    def append(self, entry: MemoryEntry) -> None:
        if entry.scope != self._scope or entry.scope_id != self._scope_id:
            raise ValueError("memory entry does not match scoped memory")
        self._store.append(entry)

    def recent(
        self,
        *,
        limit: int = 20,
        tags: tuple[str, ...] = (),
    ) -> tuple[MemoryEntry, ...]:
        return self._store.query(
            MemoryQuery(
                scope=self._scope,
                scope_id=self._scope_id,
                limit=limit,
                tags=tags,
            )
        )


class MissionMemory(_ScopedMemory):
    def __init__(self, store: MemoryStore, mission_id: str) -> None:
        super().__init__(store, MemoryScope.MISSION, mission_id)


class TaskMemory(_ScopedMemory):
    def __init__(self, store: MemoryStore, task_id: str) -> None:
        super().__init__(store, MemoryScope.TASK, task_id)


class ProviderMemory(_ScopedMemory):
    def __init__(self, store: MemoryStore, provider_id: str) -> None:
        super().__init__(store, MemoryScope.PROVIDER, provider_id)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
