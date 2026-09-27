from __future__ import annotations

import unittest

from agent.domain.project_dependency_graph import (
    MAX_PROJECT_DEPENDENCY_GRAPH_NODES,
    ProjectDependencyEdge,
    ProjectDependencyGraph,
    ProjectDependencyRelationship,
)
from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget


class TestProjectDependencyGraph(unittest.TestCase):
    def _graph(self) -> tuple[ProjectDependencyGraph, dict[ProjectRevisionTargetKind, ProjectTarget]]:
        kwargs = {"project_id": "project-1", "workspace_id": "workspace-1", "project_version": "v1"}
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

    def test_models_all_canonical_levels_and_relationships(self):
        graph, targets = self._graph()
        self.assertEqual(len(graph.nodes), 9)
        self.assertEqual(len(graph.edges), 7)
        self.assertEqual(
            [edge.relationship for edge in graph.edges],
            [
                ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE,
                ProjectDependencyRelationship.ARCHITECTURE_GOVERNS_PHASE,
                ProjectDependencyRelationship.PHASE_CONTAINS_BATCH,
                ProjectDependencyRelationship.BATCH_CONTAINS_TASK,
                ProjectDependencyRelationship.TASK_PRODUCES_ARTIFACT,
                ProjectDependencyRelationship.ARTIFACT_MATERIALIZES_AS_FILE,
                ProjectDependencyRelationship.FILE_EVIDENCED_BY_VERIFICATION,
            ],
        )

    def test_downstream_and_upstream_are_transitive_and_deterministic(self):
        graph, targets = self._graph()
        downstream = graph.downstream_of(targets[ProjectRevisionTargetKind.PHASE])
        self.assertEqual(
            tuple(target.kind for target in downstream),
            (
                ProjectRevisionTargetKind.BATCH,
                ProjectRevisionTargetKind.TASK,
                ProjectRevisionTargetKind.ARTIFACT,
                ProjectRevisionTargetKind.FILE,
                ProjectRevisionTargetKind.VERIFICATION,
            ),
        )
        upstream = graph.upstream_of(targets[ProjectRevisionTargetKind.FILE])
        self.assertEqual(
            tuple(target.kind for target in upstream),
            (
                ProjectRevisionTargetKind.MISSION,
                ProjectRevisionTargetKind.ARCHITECTURE,
                ProjectRevisionTargetKind.PHASE,
                ProjectRevisionTargetKind.BATCH,
                ProjectRevisionTargetKind.TASK,
                ProjectRevisionTargetKind.ARTIFACT,
            ),
        )

    def test_task_dependency_relationship_is_supported_without_owning_taskgraph(self):
        graph, targets = self._graph()
        dependency = ProjectDependencyEdge(
            targets[ProjectRevisionTargetKind.TASK],
            ProjectTarget(
                project_id="project-1",
                workspace_id="workspace-1",
                kind=ProjectRevisionTargetKind.TASK,
                reference="task-2",
                project_version="v1",
            ),
            ProjectDependencyRelationship.TASK_DEPENDS_ON_TASK,
        )
        graph = ProjectDependencyGraph.from_parts(
            nodes=(*graph.nodes, dependency.target),
            edges=(*graph.edges, dependency),
        )
        self.assertEqual(
            graph.relationships_to(dependency.target)[0].relationship,
            ProjectDependencyRelationship.TASK_DEPENDS_ON_TASK,
        )

    def test_rejects_cross_project_and_invalid_relationships(self):
        mission = ProjectTarget("project-1", "workspace-1", ProjectRevisionTargetKind.MISSION, "mission-1", "v1")
        architecture = ProjectTarget("project-2", "workspace-2", ProjectRevisionTargetKind.ARCHITECTURE, "architecture-2", "v1")
        with self.assertRaises(ValueError):
            ProjectDependencyEdge(
                mission,
                architecture,
                ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE,
            )
        with self.assertRaises(ValueError):
            ProjectDependencyEdge(
                mission,
                mission,
                ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE,
            )

    def test_rejects_duplicate_relationship_and_mixed_project_boundary(self):
        graph, targets = self._graph()
        duplicate = ProjectDependencyEdge(
            targets[ProjectRevisionTargetKind.MISSION],
            targets[ProjectRevisionTargetKind.ARCHITECTURE],
            ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE,
        )
        with self.assertRaises(ValueError):
            ProjectDependencyGraph.from_parts(
                nodes=graph.nodes,
                edges=(*graph.edges, duplicate),
            )

        foreign = ProjectTarget(
            project_id="project-2",
            workspace_id="workspace-2",
            kind=ProjectRevisionTargetKind.VERIFICATION,
            reference="verification-foreign",
            project_version="v1",
        )
        with self.assertRaises(ValueError):
            ProjectDependencyGraph.from_parts(
                nodes=(*graph.nodes, foreign),
                edges=graph.edges,
            )

    def test_rejects_graph_size_overflow(self):
        nodes = tuple(
            ProjectTarget(
                project_id="project-1",
                workspace_id="workspace-1",
                kind=ProjectRevisionTargetKind.FILE,
                reference=f"file-{index}",
                project_version="v1",
            )
            for index in range(MAX_PROJECT_DEPENDENCY_GRAPH_NODES + 1)
        )
        with self.assertRaises(ValueError):
            ProjectDependencyGraph.from_parts(nodes=nodes, edges=())

    def test_graph_is_immutable(self):
        graph, _ = self._graph()
        with self.assertRaises(AttributeError):
            graph.nodes = ()
        with self.assertRaises(AttributeError):
            graph.edges = ()


if __name__ == "__main__":
    unittest.main()
