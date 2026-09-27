from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable

MAX_PROJECT_DEPENDENCY_GRAPH_NODES = 2048
MAX_PROJECT_DEPENDENCY_GRAPH_EDGES = 4096

from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget


class ProjectDependencyRelationship(StrEnum):
    MISSION_CONTAINS_ARCHITECTURE = "mission_contains_architecture"
    ARCHITECTURE_GOVERNS_PHASE = "architecture_governs_phase"
    PHASE_CONTAINS_BATCH = "phase_contains_batch"
    BATCH_CONTAINS_TASK = "batch_contains_task"
    TASK_PRODUCES_ARTIFACT = "task_produces_artifact"
    ARTIFACT_MATERIALIZES_AS_FILE = "artifact_materializes_as_file"
    FILE_EVIDENCED_BY_VERIFICATION = "file_evidenced_by_verification"
    TASK_DEPENDS_ON_TASK = "task_depends_on_task"


_LEVEL_ORDER = {
    ProjectRevisionTargetKind.PROJECT: 0,
    ProjectRevisionTargetKind.MISSION: 1,
    ProjectRevisionTargetKind.ARCHITECTURE: 2,
    ProjectRevisionTargetKind.PHASE: 3,
    ProjectRevisionTargetKind.BATCH: 4,
    ProjectRevisionTargetKind.TASK: 5,
    ProjectRevisionTargetKind.ARTIFACT: 6,
    ProjectRevisionTargetKind.FILE: 7,
    ProjectRevisionTargetKind.VERIFICATION: 8,
}

_ALLOWED_RELATIONSHIPS = {
    ProjectDependencyRelationship.MISSION_CONTAINS_ARCHITECTURE: (
        ProjectRevisionTargetKind.MISSION,
        ProjectRevisionTargetKind.ARCHITECTURE,
    ),
    ProjectDependencyRelationship.ARCHITECTURE_GOVERNS_PHASE: (
        ProjectRevisionTargetKind.ARCHITECTURE,
        ProjectRevisionTargetKind.PHASE,
    ),
    ProjectDependencyRelationship.PHASE_CONTAINS_BATCH: (
        ProjectRevisionTargetKind.PHASE,
        ProjectRevisionTargetKind.BATCH,
    ),
    ProjectDependencyRelationship.BATCH_CONTAINS_TASK: (
        ProjectRevisionTargetKind.BATCH,
        ProjectRevisionTargetKind.TASK,
    ),
    ProjectDependencyRelationship.TASK_PRODUCES_ARTIFACT: (
        ProjectRevisionTargetKind.TASK,
        ProjectRevisionTargetKind.ARTIFACT,
    ),
    ProjectDependencyRelationship.ARTIFACT_MATERIALIZES_AS_FILE: (
        ProjectRevisionTargetKind.ARTIFACT,
        ProjectRevisionTargetKind.FILE,
    ),
    ProjectDependencyRelationship.FILE_EVIDENCED_BY_VERIFICATION: (
        ProjectRevisionTargetKind.FILE,
        ProjectRevisionTargetKind.VERIFICATION,
    ),
    ProjectDependencyRelationship.TASK_DEPENDS_ON_TASK: (
        ProjectRevisionTargetKind.TASK,
        ProjectRevisionTargetKind.TASK,
    ),
}


@dataclass(frozen=True, slots=True)
class ProjectDependencyEdge:
    source: ProjectTarget
    target: ProjectTarget
    relationship: ProjectDependencyRelationship

    def __post_init__(self) -> None:
        if not isinstance(self.source, ProjectTarget):
            raise ValueError("edge.source must be ProjectTarget")
        if not isinstance(self.target, ProjectTarget):
            raise ValueError("edge.target must be ProjectTarget")
        if not isinstance(self.relationship, ProjectDependencyRelationship):
            raise ValueError("edge.relationship must be ProjectDependencyRelationship")
        if self.source.project_id != self.target.project_id:
            raise ValueError("dependency edge cannot cross project boundaries")
        if self.source.workspace_id != self.target.workspace_id:
            raise ValueError("dependency edge cannot cross workspace boundaries")
        if self.source.project_version != self.target.project_version:
            raise ValueError("dependency edge endpoints must share a project version")
        expected = _ALLOWED_RELATIONSHIPS[self.relationship]
        actual = (self.source.kind, self.target.kind)
        if actual != expected:
            raise ValueError(
                f"relationship {self.relationship.value} requires "
                f"{expected[0].value}->{expected[1].value}, got "
                f"{actual[0].value}->{actual[1].value}"
            )


@dataclass(frozen=True, slots=True)
class ProjectDependencyGraph:
    """Immutable cross-layer project dependency graph.

    This graph is a control-plane view. It does not own TaskGraph scheduling or
    task dependency semantics; TASK_DEPENDS_ON_TASK only projects canonical
    task dependencies into this read-only graph.
    """

    nodes: tuple[ProjectTarget, ...]
    edges: tuple[ProjectDependencyEdge, ...]

    def __post_init__(self) -> None:
        nodes = tuple(self.nodes)
        edges = tuple(self.edges)
        if any(not isinstance(node, ProjectTarget) for node in nodes):
            raise ValueError("graph.nodes must contain ProjectTarget instances")
        if any(not isinstance(edge, ProjectDependencyEdge) for edge in edges):
            raise ValueError("graph.edges must contain ProjectDependencyEdge instances")
        if not nodes:
            raise ValueError("graph.nodes must not be empty")
        if len(nodes) > MAX_PROJECT_DEPENDENCY_GRAPH_NODES:
            raise ValueError("graph.nodes exceeds maximum size")
        if len(edges) > MAX_PROJECT_DEPENDENCY_GRAPH_EDGES:
            raise ValueError("graph.edges exceeds maximum size")

        node_by_key: dict[tuple[ProjectRevisionTargetKind, str], ProjectTarget] = {}
        for node in nodes:
            key = (node.kind, node.reference)
            if key in node_by_key:
                raise ValueError("graph node identity must be unique")
            node_by_key[key] = node

        project_identity = (nodes[0].project_id, nodes[0].workspace_id, nodes[0].project_version)
        if any(
            (node.project_id, node.workspace_id, node.project_version) != project_identity
            for node in nodes
        ):
            raise ValueError("all graph nodes must share one project/workspace/version boundary")

        edge_keys: set[tuple[tuple[ProjectRevisionTargetKind, str], ProjectDependencyRelationship, tuple[ProjectRevisionTargetKind, str]]] = set()
        for edge in edges:
            source_key = (edge.source.kind, edge.source.reference)
            target_key = (edge.target.kind, edge.target.reference)
            if source_key not in node_by_key or target_key not in node_by_key:
                raise ValueError("graph edge endpoints must be present in graph.nodes")
            if node_by_key[source_key] != edge.source or node_by_key[target_key] != edge.target:
                raise ValueError("graph edge endpoints must match canonical graph nodes")
            edge_key = (source_key, edge.relationship, target_key)
            if edge_key in edge_keys:
                raise ValueError("graph relationship identity must be unique")
            edge_keys.add(edge_key)

        if self._has_cycle(nodes, edges):
            raise ValueError("project dependency graph must be acyclic")

        object.__setattr__(
            self,
            "nodes",
            tuple(sorted(nodes, key=self._node_sort_key)),
        )
        object.__setattr__(
            self,
            "edges",
            tuple(sorted(edges, key=self._edge_sort_key)),
        )

    @classmethod
    def from_parts(
        cls,
        *,
        nodes: Iterable[ProjectTarget],
        edges: Iterable[ProjectDependencyEdge],
    ) -> "ProjectDependencyGraph":
        return cls(nodes=tuple(nodes), edges=tuple(edges))

    def downstream_of(
        self,
        target: ProjectTarget,
        *,
        include_start: bool = False,
    ) -> tuple[ProjectTarget, ...]:
        self._require_node(target)
        adjacency = self._adjacency()
        visited = {self._key(target)}
        frontier = [self._key(target)]
        while frontier:
            current = frontier.pop(0)
            for neighbor in adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    frontier.append(neighbor)
        if not include_start:
            visited.remove(self._key(target))
        return self._ordered_targets(visited)

    def upstream_of(
        self,
        target: ProjectTarget,
        *,
        include_start: bool = False,
    ) -> tuple[ProjectTarget, ...]:
        self._require_node(target)
        reverse = self._reverse_adjacency()
        visited = {self._key(target)}
        frontier = [self._key(target)]
        while frontier:
            current = frontier.pop(0)
            for neighbor in reverse[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    frontier.append(neighbor)
        if not include_start:
            visited.remove(self._key(target))
        return self._ordered_targets(visited)

    def relationships_from(self, target: ProjectTarget) -> tuple[ProjectDependencyEdge, ...]:
        self._require_node(target)
        key = self._key(target)
        return tuple(edge for edge in self.edges if self._key(edge.source) == key)

    def relationships_to(self, target: ProjectTarget) -> tuple[ProjectDependencyEdge, ...]:
        self._require_node(target)
        key = self._key(target)
        return tuple(edge for edge in self.edges if self._key(edge.target) == key)

    def _require_node(self, target: ProjectTarget) -> None:
        if not isinstance(target, ProjectTarget):
            raise TypeError("target must be ProjectTarget")
        key = self._key(target)
        if not any(self._key(node) == key and node == target for node in self.nodes):
            raise KeyError(f"target is not present in project dependency graph: {target.reference}")

    def _adjacency(self) -> dict[tuple[ProjectRevisionTargetKind, str], tuple[tuple[ProjectRevisionTargetKind, str], ...]]:
        adjacency: dict[tuple[ProjectRevisionTargetKind, str], list[tuple[ProjectRevisionTargetKind, str]]] = {
            self._key(node): [] for node in self.nodes
        }
        for edge in self.edges:
            adjacency[self._key(edge.source)].append(self._key(edge.target))
        return {
            key: tuple(sorted(values, key=self._key_sort))
            for key, values in adjacency.items()
        }

    def _reverse_adjacency(self) -> dict[tuple[ProjectRevisionTargetKind, str], tuple[tuple[ProjectRevisionTargetKind, str], ...]]:
        reverse: dict[tuple[ProjectRevisionTargetKind, str], list[tuple[ProjectRevisionTargetKind, str]]] = {
            self._key(node): [] for node in self.nodes
        }
        for edge in self.edges:
            reverse[self._key(edge.target)].append(self._key(edge.source))
        return {
            key: tuple(sorted(values, key=self._key_sort))
            for key, values in reverse.items()
        }

    def _ordered_targets(
        self,
        keys: set[tuple[ProjectRevisionTargetKind, str]],
    ) -> tuple[ProjectTarget, ...]:
        by_key = {self._key(node): node for node in self.nodes}
        return tuple(sorted((by_key[key] for key in keys), key=self._node_sort_key))

    @staticmethod
    def _key(target: ProjectTarget) -> tuple[ProjectRevisionTargetKind, str]:
        return target.kind, target.reference

    @staticmethod
    def _key_sort(key: tuple[ProjectRevisionTargetKind, str]) -> tuple[int, str]:
        return _LEVEL_ORDER[key[0]], key[1]

    @classmethod
    def _node_sort_key(cls, target: ProjectTarget) -> tuple[int, str]:
        return cls._key_sort(cls._key(target))

    @classmethod
    def _edge_sort_key(
        cls,
        edge: ProjectDependencyEdge,
    ) -> tuple[tuple[int, str], str, tuple[int, str]]:
        return (
            cls._node_sort_key(edge.source),
            edge.relationship.value,
            cls._node_sort_key(edge.target),
        )

    @classmethod
    def _has_cycle(
        cls,
        nodes: tuple[ProjectTarget, ...],
        edges: tuple[ProjectDependencyEdge, ...],
    ) -> bool:
        adjacency: dict[tuple[ProjectRevisionTargetKind, str], list[tuple[ProjectRevisionTargetKind, str]]] = {
            cls._key(node): [] for node in nodes
        }
        for edge in edges:
            adjacency[cls._key(edge.source)].append(cls._key(edge.target))

        visiting: set[tuple[ProjectRevisionTargetKind, str]] = set()
        visited: set[tuple[ProjectRevisionTargetKind, str]] = set()

        def visit(key: tuple[ProjectRevisionTargetKind, str]) -> bool:
            if key in visiting:
                return True
            if key in visited:
                return False
            visiting.add(key)
            for neighbor in adjacency[key]:
                if visit(neighbor):
                    return True
            visiting.remove(key)
            visited.add(key)
            return False

        return any(visit(key) for key in adjacency)
