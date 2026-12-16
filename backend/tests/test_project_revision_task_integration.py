from __future__ import annotations

import unittest
from datetime import datetime, timezone

from agent.domain.models import Mission, Project, Task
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
    ProjectImpactAnalyzer,
    RevisionPlanBuilder,
)
from agent.domain.project_revision_task_integration import (
    ProjectRevisionTaskIntegrationBoundary,
)
from agent.domain.task_graph import TaskGraph


class ProjectRevisionTaskIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.project = Project("project-1", "Demo", "workspace-1")
        self.mission = Mission(
            "mission-1",
            self.project.id,
            "Build",
            "Build a demo",
            ("works",),
        )

    def _task(self, task_id, *, title=None, depends_on=()):
        return Task(
            id=task_id,
            mission_id=self.mission.id,
            project_id=self.project.id,
            title=title or task_id,
            description=task_id,
            acceptance_criteria=("accepts",),
            depends_on=depends_on,
        )

    def _graph(self, graph_id, *, modified=False):
        return TaskGraph.from_tasks(
            graph_id=graph_id,
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=(
                self._task("task-1", title="changed" if modified else "task-1"),
                self._task("task-2"),
            ),
        )

    def _plan(self):
        kwargs = {
            "project_id": self.project.id,
            "workspace_id": self.project.workspace_id,
            "project_version": "v1",
        }
        task = ProjectTarget(
            **kwargs,
            kind=ProjectRevisionTargetKind.TASK,
            reference="task-1",
        )
        artifact = ProjectTarget(
            **kwargs,
            kind=ProjectRevisionTargetKind.ARTIFACT,
            reference="artifact-1",
        )
        file = ProjectTarget(
            **kwargs,
            kind=ProjectRevisionTargetKind.FILE,
            reference="file-1",
        )
        verification = ProjectTarget(
            **kwargs,
            kind=ProjectRevisionTargetKind.VERIFICATION,
            reference="verification-1",
        )
        preserved_task = ProjectTarget(
            **kwargs,
            kind=ProjectRevisionTargetKind.TASK,
            reference="task-2",
        )
        graph = ProjectDependencyGraph.from_parts(
            nodes=(task, preserved_task, artifact, file, verification),
            edges=(
                ProjectDependencyEdge(
                    task,
                    artifact,
                    ProjectDependencyRelationship.TASK_PRODUCES_ARTIFACT,
                ),
                ProjectDependencyEdge(
                    artifact,
                    file,
                    ProjectDependencyRelationship.ARTIFACT_MATERIALIZES_AS_FILE,
                ),
                ProjectDependencyEdge(
                    file,
                    verification,
                    ProjectDependencyRelationship.FILE_EVIDENCED_BY_VERIFICATION,
                ),
            ),
        )
        request = ProjectChangeRequest(
            request_id="request-1",
            project_id=self.project.id,
            target_kind=ProjectRevisionTargetKind.TASK,
            target_reference="task-1",
            requested_change="change task",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-1",
        )
        resolution = TargetResolution(
            status=TargetResolutionStatus.RESOLVED,
            request_id=request.request_id,
            target=task,
        )
        analysis = ProjectImpactAnalyzer().analyze(request, resolution, graph)
        return RevisionPlanBuilder().build(
            request,
            analysis,
            resulting_project_version="v2",
        )

    def test_revision_plan_drives_existing_task_reconciliation_selectively(self):
        plan = self._plan()
        result = ProjectRevisionTaskIntegrationBoundary().integrate(
            plan=plan,
            revision_id="revision-1",
            old_graph=self._graph("old"),
            new_graph=self._graph("new", modified=True),
        )

        self.assertEqual(result.invalidated_task_ids, ("task-1",))
        self.assertEqual(result.preserved_task_ids, ("task-2",))
        self.assertEqual(result.reconciliation.modified_task_ids, ("task-1",))
        self.assertEqual(result.reconciliation.evidence_preserved_task_ids, ("task-2",))
        self.assertEqual(
            tuple(target.reference for target in result.regenerated_targets),
            ("artifact-1", "file-1"),
        )
        self.assertEqual(
            tuple(target.reference for target in result.reverified_targets),
            ("verification-1",),
        )
        self.assertTrue(result.requires_replan)

    def test_integration_rejects_plan_when_task_invalidation_scope_diverges(self):
        plan = self._plan()
        old_graph = self._graph("old")
        new_graph = self._graph("new")
        with self.assertRaises(ValueError):
            ProjectRevisionTaskIntegrationBoundary().integrate(
                plan=plan,
                revision_id="revision-1",
                old_graph=old_graph,
                new_graph=new_graph,
            )

    def test_integration_does_not_mutate_graphs(self):
        plan = self._plan()
        old_graph = self._graph("old")
        new_graph = self._graph("new", modified=True)
        old_tasks = old_graph.tasks
        new_tasks = new_graph.tasks

        ProjectRevisionTaskIntegrationBoundary().integrate(
            plan=plan,
            revision_id="revision-1",
            old_graph=old_graph,
            new_graph=new_graph,
        )

        self.assertEqual(old_graph.tasks, old_tasks)
        self.assertEqual(new_graph.tasks, new_tasks)


if __name__ == "__main__":
    unittest.main()
