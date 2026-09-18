from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Protocol

MAX_MEMORY_ENTRIES = 256
MAX_QUERY_RESULTS = 64
MAX_SUMMARY_LENGTH = 4000
MAX_TAGS = 16
MAX_TAG_LENGTH = 64


class MemoryScope(str, Enum):
    MISSION = "mission"
    TASK = "task"
    PROVIDER = "provider"


def _text(value: str, field_name: str, *, max_length: int = MAX_SUMMARY_LENGTH) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


def _tags(values: tuple[str, ...]) -> tuple[str, ...]:
    normalized = tuple(_text(value, "memory.tag", max_length=MAX_TAG_LENGTH) for value in values)
    if len(normalized) > MAX_TAGS:
        raise ValueError("memory.tags exceeds maximum count")
    if len(set(normalized)) != len(normalized):
        raise ValueError("memory.tags must not contain duplicates")
    return normalized


@dataclass(frozen=True, slots=True)
class MemoryEntry:
    id: str
    scope: MemoryScope
    subject_id: str
    summary: str
    created_at: datetime
    tags: tuple[str, ...] = ()
    mission_id: str | None = None
    task_id: str | None = None
    provider_id: str | None = None

    def __post_init__(self) -> None:
        _text(self.id, "memory.id", max_length=128)
        if not isinstance(self.scope, MemoryScope):
            raise ValueError("memory.scope must be a MemoryScope")
        _text(self.subject_id, "memory.subject_id", max_length=128)
        _text(self.summary, "memory.summary")
        if self.created_at.tzinfo is None:
            raise ValueError("memory.created_at must be timezone-aware")
        object.__setattr__(self, "tags", _tags(tuple(self.tags)))
        for name, value in (
            ("mission_id", self.mission_id),
            ("task_id", self.task_id),
            ("provider_id", self.provider_id),
        ):
            if value is not None:
                _text(value, f"memory.{name}", max_length=128)
        expected = {
            MemoryScope.MISSION: self.mission_id,
            MemoryScope.TASK: self.task_id,
            MemoryScope.PROVIDER: self.provider_id,
        }[self.scope]
        if expected != self.subject_id:
            raise ValueError("memory.subject_id must match the scope identity")


@dataclass(frozen=True, slots=True)
class MemoryQuery:
    scope: MemoryScope
    subject_id: str
    limit: int = 20
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.scope, MemoryScope):
            raise ValueError("query.scope must be a MemoryScope")
        _text(self.subject_id, "query.subject_id", max_length=128)
        if not 1 <= self.limit <= MAX_QUERY_RESULTS:
            raise ValueError("query.limit must be between 1 and MAX_QUERY_RESULTS")
        object.__setattr__(self, "tags", _tags(tuple(self.tags)))


class MissionMemoryStore(Protocol):
    def append(self, entry: MemoryEntry) -> None: ...
    def query(self, query: MemoryQuery) -> tuple[MemoryEntry, ...]: ...
    def clear_subject(self, scope: MemoryScope, subject_id: str) -> int: ...


class BoundedMemoryStore:
    """Deterministic in-memory memory boundary with explicit resource limits."""

    def __init__(self, *, max_entries: int = MAX_MEMORY_ENTRIES, max_entries_per_subject: int = 32) -> None:
        if not 1 <= max_entries <= MAX_MEMORY_ENTRIES:
            raise ValueError("max_entries must be between 1 and MAX_MEMORY_ENTRIES")
        if not 1 <= max_entries_per_subject <= max_entries:
            raise ValueError("max_entries_per_subject must be bounded by max_entries")
        self._max_entries = max_entries
        self._max_entries_per_subject = max_entries_per_subject
        self._entries: list[MemoryEntry] = []

    @property
    def size(self) -> int:
        return len(self._entries)

    def append(self, entry: MemoryEntry) -> None:
        if not isinstance(entry, MemoryEntry):
            raise TypeError("entry must be a MemoryEntry")
        if any(existing.id == entry.id for existing in self._entries):
            raise ValueError("memory.id must be unique")
        subject_entries = [e for e in self._entries if e.scope is entry.scope and e.subject_id == entry.subject_id]
        if len(subject_entries) >= self._max_entries_per_subject:
            oldest = min(subject_entries, key=lambda item: (item.created_at, item.id))
            self._entries.remove(oldest)
        if len(self._entries) >= self._max_entries:
            oldest = min(self._entries, key=lambda item: (item.created_at, item.id))
            self._entries.remove(oldest)
        self._entries.append(entry)

    def query(self, query: MemoryQuery) -> tuple[MemoryEntry, ...]:
        if not isinstance(query, MemoryQuery):
            raise TypeError("query must be a MemoryQuery")
        matching = [
            entry for entry in self._entries
            if entry.scope is query.scope
            and entry.subject_id == query.subject_id
            and all(tag in entry.tags for tag in query.tags)
        ]
        matching.sort(key=lambda item: (item.created_at, item.id), reverse=True)
        return tuple(matching[:query.limit])

    def clear_subject(self, scope: MemoryScope, subject_id: str) -> int:
        if not isinstance(scope, MemoryScope):
            raise ValueError("scope must be a MemoryScope")
        _text(subject_id, "subject_id", max_length=128)
        before = len(self._entries)
        self._entries = [
            entry for entry in self._entries
            if not (entry.scope is scope and entry.subject_id == subject_id)
        ]
        return before - len(self._entries)

    def snapshot(self) -> tuple[MemoryEntry, ...]:
        return tuple(sorted(self._entries, key=lambda item: (item.created_at, item.id)))
