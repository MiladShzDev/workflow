from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone

from agent.domain.project_dependency_graph import ProjectDependencyGraph
from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
    ProjectTarget,
    TargetResolver,
)
from agent.domain.project_revision_control import (
    ConflictOutcome,
    RevisionStateFingerprint,
)
from agent.domain.project_revision_planning import ProjectRevisionPlanningComposition
from agent.domain.project_revision_admission import (
    ProjectRevisionAdmissionComposition,
    ProjectRevisionAdmissionError,
)
from agent.domain.project_revision_transaction_stage import ProjectRevisionTransactionStage
from agent.domain.project_target_catalog import ProjectTargetCatalogRegistry
from agent.domain.project_revision_impact import ProjectRevisionScope


class ProjectRevisionAdmissionCompositionTests(unittest.TestCase):
    def setUp(self):
        self.target = ProjectTarget(
            project_id="project-1",
            workspace_id="workspace-1",
            kind=ProjectRevisionTargetKind.FILE,
            reference="src/app.py",
            project_version="v1",
        )
        self.graph = ProjectDependencyGraph.from_parts(nodes=(self.target,), edges=())
        self.resolver = TargetResolver(
            ProjectTargetCatalogRegistry(catalogs=(_Catalog(self.target),))
        )
        self.planning = ProjectRevisionPlanningComposition(
            resolver=self.resolver,
            graph=self.graph,
        ).prepare_preview(
            self._request(),
            workspace_id="workspace-1",
            current_project_version="v1",
            resulting_project_version="v2",
        )

    def _request(self, *, request_id="request-1", idempotency_key="idem-1"):
        return ProjectChangeRequest(
            request_id=request_id,
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py",
            requested_change="change requested",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key=idempotency_key,
        )

    def _fingerprint(self, value):
        return RevisionStateFingerprint(self.target, value)

    def _composition(self, directory):
        from agent.storage.project_revision_store import ProjectRevisionStore

        return ProjectRevisionAdmissionComposition(
            store=ProjectRevisionStore(directory),
        )

    def _stage(self, composition, **kwargs):
        defaults = dict(
            planning=self.planning,
            current_project_version="v1",
            revision_id="revision-1",
            base_fingerprint=self._fingerprint("base"),
            current_fingerprint=self._fingerprint("base"),
            state_snapshot={"file:src/app.py": "new"},
        )
        defaults.update(kwargs)
        return composition.admit_and_stage(**defaults)

    def test_preview_is_admitted_into_staged_transaction(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self._stage(self._composition(directory))
            self.assertEqual(result.conflict.outcome, ConflictOutcome.ACCEPT_USER)
            self.assertEqual(result.transaction.stage, ProjectRevisionTransactionStage.STAGED)

    def test_full_transaction_path_reaches_committed_version(self):
        with tempfile.TemporaryDirectory() as directory:
            composition = self._composition(directory)
            staged = self._stage(composition).transaction
            applied = composition.apply(staged)
            verified = composition.verify(applied)
            committed = composition.commit(
                verified,
                current_project_version="v1",
                target=self.target,
                outcome=ConflictOutcome.ACCEPT_USER,
                actor_id="user-1",
            )
            self.assertEqual(committed.stage, ProjectRevisionTransactionStage.COMMITTED)
            from agent.storage.project_revision_store import ProjectRevisionStore
            store = ProjectRevisionStore(directory)
            self.assertEqual(store.active_version("project-1"), "v2")
            history = store._history.list(
                project_id="project-1",
                workspace_id="workspace-1",
            )
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0].revision_id, "revision-1")
            self.assertEqual(history[0].outcome, ConflictOutcome.ACCEPT_USER)
            self.assertEqual(history[0].actor_id, "user-1")

    def test_unresolved_conflict_fails_closed_before_staging(self):
        with tempfile.TemporaryDirectory() as directory:
            composition = self._composition(directory)
            with self.assertRaises(ProjectRevisionAdmissionError):
                self._stage(
                    composition,
                    current_fingerprint=self._fingerprint("current"),
                    user_change=self._fingerprint("user"),
                    agent_change=self._fingerprint("agent"),
                )

    def test_stale_current_version_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composition = self._composition(directory)
            with self.assertRaises(ProjectRevisionAdmissionError):
                self._stage(composition, current_project_version="old-v1")

    def test_idempotency_collision_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composition = self._composition(directory)
            with self.assertRaises(ProjectRevisionAdmissionError):
                self._stage(
                    composition,
                    existing_idempotency_keys=("idem-1",),
                )

    def test_commit_rechecks_current_version(self):
        with tempfile.TemporaryDirectory() as directory:
            composition = self._composition(directory)
            staged = self._stage(composition).transaction
            verified = composition.verify(composition.apply(staged))
            with self.assertRaises(ProjectRevisionAdmissionError):
                composition.commit(
                    verified,
                    current_project_version="v0",
                    target=self.target,
                    outcome=ConflictOutcome.ACCEPT_USER,
                )
            from agent.storage.project_revision_store import ProjectRevisionStore
            self.assertIsNone(
                ProjectRevisionStore(directory).active_version("project-1")
            )


class _Catalog:
    def __init__(self, target):
        self.target = target

    def lookup(self, *, project_id, kind, reference):
        if (
            project_id == self.target.project_id
            and kind is self.target.kind
            and reference == self.target.reference
        ):
            return (self.target,)
        return ()

    def lookup_any_project(self, *, kind, reference):
        return ()


if __name__ == "__main__":
    unittest.main()
