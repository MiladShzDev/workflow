from __future__ import annotations

import unittest
from datetime import datetime, timezone

from agent.domain.project_dependency_graph import (
    ProjectDependencyEdge,
    ProjectDependencyGraph,
    ProjectDependencyRelationship,
)
from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
    ProjectTarget,
    TargetResolver,
)
from agent.domain.project_revision_impact import ProjectRevisionScope
from agent.domain.project_revision_planning import (
    ProjectRevisionPlanningComposition,
    ProjectRevisionPlanningError,
)
from agent.domain.project_target_catalog import ProjectTargetCatalogRegistry


class ProjectRevisionPlanningCompositionTests(unittest.TestCase):
    def setUp(self):
        self.project_id = "project-1"
        self.workspace_id = "workspace-1"
        self.version = "v1"
        kwargs = {
            "project_id": self.project_id,
            "workspace_id": self.workspace_id,
            "project_version": self.version,
        }
        self.targets = {
            kind: ProjectTarget(**kwargs, kind=kind, reference=f"{kind.value}-1")
            for kind in ProjectRevisionTargetKind
        }
        edges = (
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.MISSION], self.targets[ProjectRevisionTargetKind.ARCHITECTURE], ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE),
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.ARCHITECTURE], self.targets[ProjectRevisionTargetKind.PHASE], ProjectDependencyRelationship.ARCHITECTURE_GOVERNS_PHASE),
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.PHASE], self.targets[ProjectRevisionTargetKind.BATCH], ProjectDependencyRelationship.PHASE_CONTAINS_BATCH),
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.BATCH], self.targets[ProjectRevisionTargetKind.TASK], ProjectDependencyRelationship.BATCH_CONTAINS_TASK),
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.TASK], self.targets[ProjectRevisionTargetKind.ARTIFACT], ProjectDependencyRelationship.TASK_PRODUCES_ARTIFACT),
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.ARTIFACT], self.targets[ProjectRevisionTargetKind.FILE], ProjectDependencyRelationship.ARTIFACT_MATERIALIZES_AS_FILE),
            ProjectDependencyEdge(self.targets[ProjectRevisionTargetKind.FILE], self.targets[ProjectRevisionTargetKind.VERIFICATION], ProjectDependencyRelationship.FILE_EVIDENCED_BY_VERIFICATION),
        )
        self.graph = ProjectDependencyGraph.from_parts(nodes=self.targets.values(), edges=edges)
        self.resolver = TargetResolver(
            ProjectTargetCatalogRegistry(catalogs=(_StubCatalog(self.targets),))
        )
        self.composition = ProjectRevisionPlanningComposition(
            resolver=self.resolver,
            graph=self.graph,
        )

    def _request(self, kind, reference=None, *, request_id="request-1", expected_scope=None):
        return ProjectChangeRequest(
            request_id=request_id,
            project_id=self.project_id,
            target_kind=kind,
            target_reference=reference or f"{kind.value}-1",
            requested_change="change requested",
            expected_scope=expected_scope,
            base_project_version=self.version,
            created_at=datetime.now(timezone.utc),
            idempotency_key=f"idem-{request_id}",
        )

    def test_all_canonical_target_kinds_reach_preview(self):
        for kind in ProjectRevisionTargetKind:
            with self.subTest(kind=kind):
                result = self.composition.prepare_preview(
                    self._request(kind),
                    workspace_id=self.workspace_id,
                    current_project_version=self.version,
                    resulting_project_version=f"v2-{kind.value}",
                )
                self.assertEqual(result.resolution.target, self.targets[kind])
                self.assertEqual(result.plan.change_request_id, result.request.request_id)
                self.assertEqual(result.preview.change_request_id, result.request.request_id)

    def test_project_target_produces_project_scope(self):
        result = self.composition.prepare_preview(
            self._request(ProjectRevisionTargetKind.PROJECT, "project-1"),
            workspace_id=self.workspace_id,
            current_project_version=self.version,
            resulting_project_version="v2",
        )
        self.assertEqual(result.analysis.scope, ProjectRevisionScope.PROJECT)
        self.assertEqual(result.preview.preserved, ())

    def test_stale_base_version_fails_closed_before_impact_analysis(self):
        request = self._request(ProjectRevisionTargetKind.PHASE)
        stale = ProjectChangeRequest(
            request_id=request.request_id,
            project_id=request.project_id,
            target_kind=request.target_kind,
            target_reference=request.target_reference,
            requested_change=request.requested_change,
            base_project_version="old-version",
            created_at=request.created_at,
            idempotency_key=request.idempotency_key,
        )
        with self.assertRaises(ProjectRevisionPlanningError):
            self.composition.prepare_preview(
                stale,
                workspace_id=self.workspace_id,
                current_project_version=self.version,
                resulting_project_version="v2",
            )

    def test_missing_target_fails_closed(self):
        with self.assertRaises(ProjectRevisionPlanningError):
            self.composition.prepare_preview(
                self._request(ProjectRevisionTargetKind.TASK, "missing-task"),
                workspace_id=self.workspace_id,
                current_project_version=self.version,
                resulting_project_version="v2",
            )

    def test_expected_scope_does_not_override_analysis(self):
        result = self.composition.prepare_preview(
            self._request(ProjectRevisionTargetKind.PHASE, expected_scope="project"),
            workspace_id=self.workspace_id,
            current_project_version=self.version,
            resulting_project_version="v2",
        )
        self.assertEqual(result.analysis.scope, ProjectRevisionScope.DOWNSTREAM)
        self.assertEqual(
            result.preview.execution_state_effect,
            result.analysis.execution_state_effect,
        )


class _StubCatalog:
    def __init__(self, targets):
        self._targets = targets

    def lookup(self, *, project_id, kind, reference):
        if project_id != "project-1":
            return ()
        target = self._targets.get(kind)
        return (target,) if target is not None and target.reference == reference else ()

    def lookup_any_project(self, *, kind, reference):
        target = self._targets.get(kind)
        return (target,) if target is not None and target.reference == reference else ()


if __name__ == "__main__":
    unittest.main()
