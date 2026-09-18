import unittest
from datetime import datetime, timedelta, timezone

from agent.memory import BoundedMemoryStore, MemoryEntry, MemoryQuery, MemoryScope


class BoundedMemoryContractTests(unittest.TestCase):
    NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)

    def entry(self, entry_id, scope, subject_id, offset=0, *, tags=()):
        kwargs = {
            "mission_id": subject_id if scope is MemoryScope.MISSION else None,
            "task_id": subject_id if scope is MemoryScope.TASK else None,
            "provider_id": subject_id if scope is MemoryScope.PROVIDER else None,
        }
        return MemoryEntry(
            id=entry_id,
            scope=scope,
            subject_id=subject_id,
            summary=f"summary-{entry_id}",
            created_at=self.NOW + timedelta(seconds=offset),
            tags=tags,
            **kwargs,
        )

    def test_memory_is_scoped_and_deterministically_ordered(self):
        store = BoundedMemoryStore()
        store.append(self.entry("m1", MemoryScope.MISSION, "mission-1", 1))
        store.append(self.entry("m2", MemoryScope.MISSION, "mission-1", 2))
        store.append(self.entry("other", MemoryScope.MISSION, "mission-2", 3))
        result = store.query(MemoryQuery(MemoryScope.MISSION, "mission-1"))
        self.assertEqual(tuple(item.id for item in result), ("m2", "m1"))

    def test_per_subject_and_global_bounds_evict_oldest(self):
        store = BoundedMemoryStore(max_entries=3, max_entries_per_subject=2)
        store.append(self.entry("a1", MemoryScope.TASK, "task-1", 1))
        store.append(self.entry("a2", MemoryScope.TASK, "task-1", 2))
        store.append(self.entry("a3", MemoryScope.TASK, "task-1", 3))
        self.assertEqual(tuple(item.id for item in store.snapshot()), ("a2", "a3"))
        store.append(self.entry("b1", MemoryScope.TASK, "task-2", 4))
        store.append(self.entry("b2", MemoryScope.TASK, "task-2", 5))
        self.assertEqual(store.size, 3)
        self.assertEqual(tuple(item.id for item in store.snapshot()), ("a3", "b1", "b2"))

    def test_duplicate_ids_are_rejected(self):
        store = BoundedMemoryStore()
        item = self.entry("same", MemoryScope.PROVIDER, "provider-1")
        store.append(item)
        with self.assertRaises(ValueError):
            store.append(item)

    def test_query_limits_and_tag_filter_are_bounded(self):
        store = BoundedMemoryStore()
        store.append(self.entry("one", MemoryScope.TASK, "task-1", 1, tags=("verified",)))
        store.append(self.entry("two", MemoryScope.TASK, "task-1", 2, tags=("failed",)))
        result = store.query(MemoryQuery(MemoryScope.TASK, "task-1", limit=1, tags=("verified",)))
        self.assertEqual(tuple(item.id for item in result), ("one",))
        with self.assertRaises(ValueError):
            MemoryQuery(MemoryScope.TASK, "task-1", limit=65)

    def test_secret_like_fields_have_no_storage_contract(self):
        entry = self.entry("safe", MemoryScope.PROVIDER, "provider-1")
        self.assertFalse(hasattr(entry, "token"))
        self.assertFalse(hasattr(entry, "cookie"))
        self.assertFalse(hasattr(entry, "credential"))

    def test_clear_subject_is_scoped(self):
        store = BoundedMemoryStore()
        store.append(self.entry("m1", MemoryScope.MISSION, "mission-1"))
        store.append(self.entry("t1", MemoryScope.TASK, "task-1"))
        self.assertEqual(store.clear_subject(MemoryScope.MISSION, "mission-1"), 1)
        self.assertEqual(store.size, 1)


if __name__ == "__main__":
    unittest.main()
