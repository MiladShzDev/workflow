from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget
from agent.domain.project_revision_control import ConflictOutcome, RevisionHistoryEntry
from agent.domain.project_revision_history import (
    ConflictingRevisionError,
    DuplicateRevisionError,
    JsonlRevisionHistoryStore,
    RevisionHistoryCorruptionError,
)


def make_entry(revision_id: str = "revision-1", *, base: str = "v1", resulting: str = "v2"):
    return RevisionHistoryEntry(
        revision_id=revision_id,
        change_request_id=f"request-{revision_id}",
        actor_id="user-1",
        target=ProjectTarget(
            project_id="project-1",
            workspace_id="workspace-1",
            kind=ProjectRevisionTargetKind.PROJECT,
            reference="project-1",
            project_version=resulting,
        ),
        base_project_version=base,
        resulting_project_version=resulting,
        outcome=ConflictOutcome.ACCEPT_USER,
        created_at=datetime(2026, 9, 28, tzinfo=timezone.utc),
    )


class ProjectRevisionHistoryTests(unittest.TestCase):
    def test_append_and_reload_preserves_exact_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            first = make_entry()
            JsonlRevisionHistoryStore(path).append(first)
            store = JsonlRevisionHistoryStore(path)
            self.assertEqual(store.list(project_id="project-1", workspace_id="workspace-1"), (first,))
            self.assertEqual(
                store.get(project_id="project-1", workspace_id="workspace-1", revision_id="revision-1"),
                first,
            )

    def test_missing_revision_is_none(self):
        with tempfile.TemporaryDirectory() as directory:
            store = JsonlRevisionHistoryStore(Path(directory) / "history.jsonl")
            self.assertIsNone(
                store.get(project_id="project-1", workspace_id="workspace-1", revision_id="missing")
            )

    def test_duplicate_revision_is_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            entry = make_entry()
            store = JsonlRevisionHistoryStore(path)
            store.append(entry)
            with self.assertRaises(DuplicateRevisionError):
                store.append(entry)
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1)

    def test_reused_revision_id_with_different_data_is_conflict(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            store = JsonlRevisionHistoryStore(path)
            store.append(make_entry())
            with self.assertRaises(ConflictingRevisionError):
                store.append(make_entry(resulting="v3"))
            self.assertEqual(len(store.list(project_id="project-1", workspace_id="workspace-1")), 1)

    def test_append_requires_contiguous_version_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            store = JsonlRevisionHistoryStore(Path(directory) / "history.jsonl")
            store.append(make_entry())
            with self.assertRaises(ValueError):
                store.append(make_entry("revision-2", base="v9", resulting="v10"))

    def test_append_order_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            store = JsonlRevisionHistoryStore(Path(directory) / "history.jsonl")
            store.append(make_entry())
            store.append(make_entry("revision-2", base="v2", resulting="v3"))
            self.assertEqual(
                [x.revision_id for x in store.list(project_id="project-1", workspace_id="workspace-1")],
                ["revision-1", "revision-2"],
            )

    def test_corrupt_json_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            path.write_text("{not-json}\n", encoding="utf-8")
            with self.assertRaises(RevisionHistoryCorruptionError):
                JsonlRevisionHistoryStore(path).list(project_id="project-1", workspace_id="workspace-1")

    def test_duplicate_persisted_record_is_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            store = JsonlRevisionHistoryStore(path)
            store.append(make_entry())
            line = path.read_text(encoding="utf-8")
            path.write_text(line + line, encoding="utf-8")
            with self.assertRaises(RevisionHistoryCorruptionError):
                store.list(project_id="project-1", workspace_id="workspace-1")

    def test_identity_mixing_is_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            store = JsonlRevisionHistoryStore(path)
            store.append(make_entry())
            first = path.read_text(encoding="utf-8").strip()
            mixed = first.replace('"project_id":"project-1"', '"project_id":"project-2"', 1)
            path.write_text(first + "\n" + mixed + "\n", encoding="utf-8")
            with self.assertRaises(RevisionHistoryCorruptionError):
                store.list(project_id="project-1", workspace_id="workspace-1")


if __name__ == "__main__":
    unittest.main()
