from datetime import datetime, timezone
import tempfile
import unittest

from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind
from agent.domain.project_revision_control import (
    ConflictOutcome,
    ProjectVersionedState,
    ProjectVersioningBoundary,
    RevisionHistoryEntry,
)
from agent.domain.project_revision_transaction import ProjectRevisionTransactionBoundary
from agent.domain.project_revision import ProjectTarget
from agent.storage.project_revision_store import ProjectRevisionStore, ProjectRevisionStoreError


class ProjectRevisionStoreTests(unittest.TestCase):
    def _transaction(self):
        request = ProjectChangeRequest(
            request_id="request-1",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py",
            requested_change="change",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-1",
        )
        candidate = ProjectVersioningBoundary().prepare(
            request,
            current_project_version="v1",
            revision_id="revision-1",
            resulting_project_version="v2",
        )
        state = ProjectVersionedState(
            project_id="project-1",
            workspace_id="workspace-1",
            project_version="v2",
            parent_project_version="v1",
            revision_id="revision-1",
            change_request_id="request-1",
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("file:src/app.py", "new"),),
        )
        boundary = ProjectRevisionTransactionBoundary()
        staged = boundary.stage(candidate, state)
        applied = boundary.apply(staged)
        verified = boundary.verify(applied)
        history_entry = RevisionHistoryEntry(
            revision_id=state.revision_id,
            change_request_id=state.change_request_id,
            actor_id=None,
            target=ProjectTarget(
                project_id=state.project_id,
                workspace_id=state.workspace_id,
                kind=ProjectRevisionTargetKind.PROJECT,
                reference=state.project_id,
                project_version=state.project_version,
            ),
            base_project_version=state.parent_project_version or "",
            resulting_project_version=state.project_version,
            outcome=ConflictOutcome.ACCEPT_AGENT,
            created_at=state.created_at,
        )
        return boundary, verified, history_entry

    def _seed_active_v1(self, store):
        store._write_json(
            store._version_path("project-1", "v1"),
            {
                "project_id": "project-1",
                "workspace_id": "workspace-1",
                "project_version": "v1",
                "parent_project_version": None,
                "revision_id": "initial",
                "change_request_id": "initial",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "state_snapshot": [["file:src/app.py", "old"]],
                "active_execution_lineage_id": None,
            },
        )
        store._write_json(store._active_path("project-1"), {"project_version": "v1"})

    def test_failed_precommit_keeps_old_active_version_and_state(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectRevisionStore(directory)
            boundary, verified, history_entry = self._transaction()
            self._seed_active_v1(store)
            store.stage(boundary.stage(verified.candidate, verified.state))

            with self.assertRaises(ProjectRevisionStoreError):
                store.commit(verified, current_project_version="stale", history_entry=history_entry)

            self.assertEqual(store.active_version("project-1"), "v1")
            self.assertEqual(
                store.load_version("project-1", "v1")["state_snapshot"],
                [["file:src/app.py", "old"]],
            )
            self.assertIsNone(store.load_version("project-1", "v2"))

    def test_commit_preserves_parent_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectRevisionStore(directory)
            boundary, verified, history_entry = self._transaction()
            self._seed_active_v1(store)
            store.stage(boundary.stage(verified.candidate, verified.state))

            committed = store.commit(verified, current_project_version="v1", history_entry=history_entry)
            repeated = store.commit(verified, current_project_version="v1", history_entry=history_entry)

            self.assertEqual(committed.stage.value, "committed")
            self.assertEqual(repeated.stage.value, "committed")
            self.assertEqual(store.active_version("project-1"), "v2")
            self.assertEqual(
                store.load_version("project-1", "v2")["parent_project_version"], "v1"
            )
            self.assertIsNotNone(store.load_version("project-1", "v1"))

    def test_existing_version_with_different_state_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectRevisionStore(directory)
            boundary, verified, history_entry = self._transaction()
            self._seed_active_v1(store)
            store._write_json(
                store._version_path("project-1", "v2"),
                {"project_id": "project-1", "project_version": "v2", "different": True},
            )
            with self.assertRaises(ProjectRevisionStoreError):
                store.commit(verified, current_project_version="v1", history_entry=history_entry)


if __name__ == "__main__":
    unittest.main()