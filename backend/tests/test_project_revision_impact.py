from __future__ import annotations

import unittest
from dataclasses import replace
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
    TargetResolution,
    TargetResolutionStatus,
)
from agent.domain.project_revision_impact import (
    ProjectExecutionStateEffect,
    ProjectImpactAnalyzer,
    ProjectImpactStatus,
    ProjectRevisionScope,
    RevisionPlanBuilder,
    RevisionPreviewBuilder,
)


class TestProjectRevisionImpact(unittest.TestCase):
    def _request(self, kind=ProjectRevisionTargetKind.PHASE, reference="phase-1"):
        return ProjectChangeRequest(
            request_id="request-1",
            project_id="project-1",
            target_kind=kind,
            target_reference=reference,
            requested_change="change requested",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-1",
        )

    def _graph(self):
        kwargs = {
            "project_id": "project-1",
            "workspace_id": "workspace-1",
            "project_version": "v1",
        }
        targets = {
            kind: ProjectTarget(**kwargs, kind=kind, reference=f"{kind.value}-1")
            for kind in ProjectRevisionTargetKind
        }
        edges = (
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.MISSION], targets[ProjectRevisionTargetKind.ARCHITECTURE], ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE),
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.ARCHITECTURE], targets[ProjectRevisionTargetKind.PHASE], ProjectDependencyRelationship.ARCHITECTURE_GOVERNS_PHASE),
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.PHASE], targets[ProjectRevisionTargetKind.BATCH], ProjectDependencyRelationship.PHASE_CONTAINS_BATCH),
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.BATCH], targets[ProjectRevisionTargetKind.TASK], ProjectDependencyRelationship.BATCH_CONTAINS_TASK),
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.TASK], targets[ProjectRevisionTargetKind.ARTIFACT], ProjectDependencyRelationship.TASK_PRODUCES_ARTIFACT),
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.ARTIFACT], targets[ProjectRevisionTargetKind.FILE], ProjectDependencyRelationship.ARTIFACT_MATERIALIZES_AS_FILE),
            ProjectDependencyEdge(targets[ProjectRevisionTargetKind.FILE], targets[ProjectRevisionTargetKind.VERIFICATION], ProjectDependencyRelationship.FILE_EVIDENCED_BY_VERIFICATION),
        )
        return ProjectDependencyGraph.from_parts(nodes=targets.values(), edges=edges), targets

    def test_impact_is_deterministic_and_semantic(self):
        graph, targets = self._graph()
        request = self._request()
        resolution = TargetResolution(
            status=TargetResolutionStatus.RESOLVED,
            request_id=request.request_id,
            target=targets[ProjectRevisionTargetKind.PHASE],
        )
        analysis = ProjectImpactAnalyzer().analyze(request, resolution, graph)
        self.assertEqual(analysis.scope, ProjectRevisionScope.DOWNSTREAM)
        self.assertEqual(
            tuple(item.status for item in analysis.impacts),
            (
                ProjectImpactStatus.MODIFY,
                ProjectImpactStatus.MODIFY,
                ProjectImpactStatus.INVALIDATE,
                ProjectImpactStatus.REGENERATE,
                ProjectImpactStatus.REGENERATE,
                ProjectImpactStatus.REVERIFY,
            ),
        )
        self.assertEqual(
            tuple(item.target.kind for item in analysis.impacts),
            (
                ProjectRevisionTargetKind.PHASE,
                ProjectRevisionTargetKind.BATCH,
                ProjectRevisionTargetKind.TASK,
                ProjectRevisionTargetKind.ARTIFACT,
                ProjectRevisionTargetKind.FILE,
                ProjectRevisionTargetKind.VERIFICATION,
            ),
        )
        self.assertEqual(
            tuple(target.kind for target in analysis.preserved),
            (
                ProjectRevisionTargetKind.PROJECT,
                ProjectRevisionTargetKind.MISSION,
                ProjectRevisionTargetKind.ARCHITECTURE,
            ),
        )

    def test_project_target_has_project_scope(self):
        graph, targets = self._graph()
        request = self._request(ProjectRevisionTargetKind.PROJECT, "project-1")
        resolution = TargetResolution(
            status=TargetResolutionStatus.RESOLVED,
            request_id=request.request_id,
            target=targets[ProjectRevisionTargetKind.PROJECT],
        )
        analysis = ProjectImpactAnalyzer().analyze(request, resolution, graph)
        self.assertEqual(analysis.scope, ProjectRevisionScope.PROJECT)
        self.assertEqual(len(analysis.impacts), len(graph.nodes))
        self.assertEqual(
            analysis.execution_state_effect,
            ProjectExecutionStateEffect.PAUSE_FOR_REVISION,
        )

    def test_unresolved_target_cannot_be_analyzed(self):
        graph, _ = self._graph()
        request = self._request()
        resolution = TargetResolution(
            status=TargetResolutionStatus.NOT_FOUND,
            request_id=request.request_id,
            reason="missing",
        )
        with self.assertRaises(ValueError):
            ProjectImpactAnalyzer().analyze(request, resolution, graph)

    def test_plan_and_preview_are_immutable_pre_apply_candidates(self):
        graph, targets = self._graph()
        request = self._request()
        resolution = TargetResolution(
            status=TargetResolutionStatus.RESOLVED,
            request_id=request.request_id,
            target=targets[ProjectRevisionTargetKind.PHASE],
        )
        analysis = ProjectImpactAnalyzer().analyze(request, resolution, graph)
        plan = RevisionPlanBuilder().build(request, analysis, resulting_project_version="v2")
        preview = RevisionPreviewBuilder().build(plan)

        self.assertEqual(plan.resulting_project_version, "v2")
        self.assertEqual(preview.changed, analysis.modified)
        self.assertEqual(preview.regenerated, analysis.regenerated)
        self.assertEqual(preview.invalidated, analysis.invalidated)
        self.assertEqual(preview.preserved, analysis.preserved)
        self.assertEqual(
            preview.verification_requirements,
            tuple(
                f"reverify:{target.kind.value}:{target.reference}"
                for target in analysis.reverified
            ),
        )
        self.assertEqual(plan.target_set, analysis.affected_targets)
        self.assertEqual(plan.preserved, analysis.preserved)

        with self.assertRaises(AttributeError):
            plan.resulting_project_version = "v3"
        with self.assertRaises(AttributeError):
            preview.scope = ProjectRevisionScope.PROJECT

        with self.assertRaises(ValueError):
            replace(plan, preserved=plan.regenerated)
        with self.assertRaises(ValueError):
            replace(plan, target_set=())
        with self.assertRaises(ValueError):
            replace(plan, execution_state_effect=ProjectExecutionStateEffect.REPREPARE)

    def test_expected_scope_is_not_used_to_override_analysis(self):
        graph, targets = self._graph()
        request = ProjectChangeRequest(
            request_id="request-2",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.PHASE,
            target_reference="phase-1",
            requested_change="change requested",
            expected_scope="project",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-2",
        )
        resolution = TargetResolution(
            status=TargetResolutionStatus.RESOLVED,
            request_id=request.request_id,
            target=targets[ProjectRevisionTargetKind.PHASE],
        )
        analysis = ProjectImpactAnalyzer().analyze(request, resolution, graph)
        self.assertEqual(analysis.scope, ProjectRevisionScope.DOWNSTREAM)


if __name__ == "__main__":
    unittest.main()
