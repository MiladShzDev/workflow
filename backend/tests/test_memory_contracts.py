from datetime import datetime, timedelta, timezone
import unittest

from agent.memory import (
    BoundedMemoryStore,
    MAX_MEMORY_SUMMARY_CHARS,
    MAX_QUERY_LIMIT,
    MemoryEntry,
    MemoryQuery,
    MemoryScope,
    MemorySource,
    MissionMemory,
    ProviderMemory,
    TaskMemory,
)


NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)


def entry(
    entry_id: str,
    *,
    scope: MemoryScope = MemoryScope.MISSION,
    scope_id: str = "m1",
    offset: int = 0,
    tags: tuple[str, ...] = (),
) -> MemoryEntry:
    return MemoryEntry(
        entry_id=entry_id,
        scope=scope,
        scope_id=scope_id,
        summary=f"fact {entry_id}",
        source=MemorySource.TASK_OUTCOME,
        created_at=NOW + timedelta(seconds=offset),
        tags=tags,
    )


class MemoryContractTests(unittest.TestCase):
    def test_entry_is_immutable_and_bounded(self) -> None:
        record = entry("e1")
        with self.assertRaises(AttributeError):
            record.summary = "changed"  # type: ignore[misc]

        with self.assertRaises(ValueError):
            MemoryEntry(
                entry_id="e2",
                scope=MemoryScope.MISSION,
                scope_id="m1",
                summary="x" * (MAX_MEMORY_SUMMARY_CHARS + 1),
                source=MemorySource.USER,
                created_at=NOW,
            )

    def test_query_limit_is_bounded(self) -> None:
        with self.assertRaises(ValueError):
            MemoryQuery(MemoryScope.MISSION, "m1", limit=0)
        with self.assertRaises(ValueError):
            MemoryQuery(MemoryScope.MISSION, "m1", limit=MAX_QUERY_LIMIT + 1)

    def test_scope_isolation_and_typed_wrappers(self) -> None:
        store = BoundedMemoryStore()
        mission = MissionMemory(store, "m1")
        task = TaskMemory(store, "t1")
        provider = ProviderMemory(store, "p1")

        mission.append(entry("m", scope_id="m1"))
        task.append(entry("t", scope=MemoryScope.TASK, scope_id="t1"))
        provider.append(entry("p", scope=MemoryScope.PROVIDER, scope_id="p1"))

        self.assertEqual([item.entry_id for item in mission.recent()], ["m"])
        self.assertEqual([item.entry_id for item in task.recent()], ["t"])
        self.assertEqual([item.entry_id for item in provider.recent()], ["p"])

        with self.assertRaises(ValueError):
            mission.append(entry("wrong", scope=MemoryScope.TASK, scope_id="t1"))

    def test_per_scope_bound_evicts_oldest_deterministically(self) -> None:
        store = BoundedMemoryStore(max_entries_per_scope=2, max_total_entries=10)
        for index in range(3):
            store.append(entry(f"e{index}", offset=index))

        self.assertEqual([item.entry_id for item in store.query(
            MemoryQuery(MemoryScope.MISSION, "m1", limit=10)
        )], ["e2", "e1"])
        self.assertIsNone(store.get("e0"))

    def test_total_bound_evicts_oldest_across_scopes(self) -> None:
        store = BoundedMemoryStore(max_entries_per_scope=10, max_total_entries=2)
        store.append(entry("m", scope=MemoryScope.MISSION, scope_id="m1", offset=0))
        store.append(entry("t", scope=MemoryScope.TASK, scope_id="t1", offset=1))
        store.append(entry("p", scope=MemoryScope.PROVIDER, scope_id="p1", offset=2))

        self.assertIsNone(store.get("m"))
        self.assertEqual(store.get("t").entry_id, "t")  # type: ignore[union-attr]
        self.assertEqual(store.get("p").entry_id, "p")  # type: ignore[union-attr]

    def test_duplicate_ids_are_rejected(self) -> None:
        store = BoundedMemoryStore()
        store.append(entry("same"))
        with self.assertRaises(ValueError):
            store.append(entry("same"))

    def test_query_is_deterministic_and_supports_tags(self) -> None:
        store = BoundedMemoryStore()
        store.append(entry("a", offset=1, tags=("alpha", "verified")))
        store.append(entry("b", offset=2, tags=("alpha",)))
        store.append(entry("c", offset=3, tags=("verified",)))

        result = store.query(
            MemoryQuery(MemoryScope.MISSION, "m1", tags=("alpha",))
        )
        self.assertEqual([item.entry_id for item in result], ["b", "a"])

    def test_utc_now_is_usable_for_timezone_aware_records(self) -> None:
        from agent.memory import utc_now

        self.assertIsNotNone(utc_now().tzinfo)


if __name__ == "__main__":
    unittest.main()
