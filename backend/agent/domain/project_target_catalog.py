from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Protocol, runtime_checkable

from agent.domain.architecture_plan import ProjectArchitecturePlan
from agent.domain.models import Mission, Project
from agent.domain.project_artifact import ArtifactManager
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.domain.project_revision import (
    ProjectRevisionTargetKind,
    ProjectTarget,
    ProjectTargetCatalog,
)
from agent.domain.verification import VerificationResult
from agent.filesystem import FileSystemManager


@dataclass(frozen=True, slots=True)
class CanonicalProjectTargetCatalog(ProjectTargetCatalog):
    """Read-only target catalog composed from canonical project lifecycle state.

    The catalog is a resolution boundary only. It does not mutate plans, task
    graphs, artifacts, files, or verification state.
    """

    project: Project
    mission: Mission
    architecture_plan: ProjectArchitecturePlan | None
    execution_model: ProjectExecutionModel
    lifecycle_identity: ProjectLifecycleIdentity
    project_version: str
    artifact_manager: ArtifactManager
    filesystem: FileSystemManager
    verification_by_reference: Mapping[str, VerificationResult]

    def __post_init__(self) -> None:
        if not isinstance(self.project, Project):
            raise ValueError("catalog.project must be Project")
        if not isinstance(self.mission, Mission):
            raise ValueError("catalog.mission must be Mission")
        if not isinstance(self.execution_model, ProjectExecutionModel):
            raise ValueError("catalog.execution_model must be ProjectExecutionModel")
        if not isinstance(self.lifecycle_identity, ProjectLifecycleIdentity):
            raise ValueError("catalog.lifecycle_identity must be ProjectLifecycleIdentity")
        if not isinstance(self.artifact_manager, ArtifactManager):
            raise ValueError("catalog.artifact_manager must be ArtifactManager")
        if not isinstance(self.filesystem, FileSystemManager):
            raise ValueError("catalog.filesystem must be FileSystemManager")
        if not isinstance(self.project_version, str) or not self.project_version.strip():
            raise ValueError("catalog.project_version must not be empty")
        if self.project.id != self.lifecycle_identity.project_id:
            raise ValueError("catalog project does not match lifecycle identity")
        if self.project.workspace_id != self.lifecycle_identity.workspace_id:
            raise ValueError("catalog workspace does not match lifecycle identity")
        if self.mission.project_id != self.project.id:
            raise ValueError("catalog mission does not match project")
        if self.execution_model.project_id != self.project.id:
            raise ValueError("catalog execution model does not match project")
        if self.architecture_plan is not None and not self.architecture_plan.matches_project(self.project):
            raise ValueError("catalog architecture plan does not match project")
        if self.artifact_manager.identity != self.lifecycle_identity:
            raise ValueError("catalog artifact manager does not match lifecycle identity")
        normalized = dict(self.verification_by_reference)
        if any(not isinstance(key, str) or not key.strip() for key in normalized):
            raise ValueError("catalog verification references must be non-empty strings")
        if any(not isinstance(value, VerificationResult) for value in normalized.values()):
            raise ValueError("catalog verification values must be VerificationResult")
        for reference, result in normalized.items():
            if result.project_id != self.project.id:
                raise ValueError(f"verification {reference} does not belong to project")
        object.__setattr__(self, "verification_by_reference", normalized)

    def lookup(
        self,
        *,
        project_id: str,
        kind: ProjectRevisionTargetKind,
        reference: str,
    ) -> tuple[ProjectTarget, ...]:
        if project_id != self.project.id:
            return ()
        if not isinstance(kind, ProjectRevisionTargetKind):
            return ()
        if not isinstance(reference, str) or not reference.strip():
            return ()

        if kind is ProjectRevisionTargetKind.PROJECT:
            return self._target(kind, self.project.id) if reference == self.project.id else ()
        if kind is ProjectRevisionTargetKind.MISSION:
            return self._target(kind, self.mission.id) if reference == self.mission.id else ()
        if kind is ProjectRevisionTargetKind.ARCHITECTURE:
            if self.architecture_plan is None:
                return ()
            return (
                self._target(kind, self.architecture_plan.plan_id)
                if reference == self.architecture_plan.plan_id
                else ()
            )
        if kind is ProjectRevisionTargetKind.PHASE:
            return tuple(
                self._target(kind, phase.id)
                for phase in self.execution_model.phases
                if phase.id == reference
            )
        if kind is ProjectRevisionTargetKind.BATCH:
            return tuple(
                self._target(kind, batch.id)
                for batch in self.execution_model.batches
                if batch.id == reference
            )
        if kind is ProjectRevisionTargetKind.TASK:
            return tuple(
                self._target(kind, task.id)
                for task in self.execution_model.task_graph.tasks
                if task.id == reference
            )
        if kind is ProjectRevisionTargetKind.FILE:
            try:
                path_kind = self.filesystem.path_kind(reference)
            except (OSError, ValueError):
                return ()
            return (
                self._target(kind, reference, relative_path=reference)
                if path_kind != "missing" and path_kind != "other"
                else ()
            )
        if kind is ProjectRevisionTargetKind.ARTIFACT:
            artifact = self.artifact_manager.get(reference)
            if artifact is None:
                return ()
            return self._target(kind, artifact.artifact_id, relative_path=artifact.relative_path)
        if kind is ProjectRevisionTargetKind.VERIFICATION:
            result = self.verification_by_reference.get(reference)
            if result is None:
                return ()
            return self._target(kind, reference)
        return ()

    def lookup_any_project(
        self,
        *,
        kind: ProjectRevisionTargetKind,
        reference: str,
    ) -> tuple[ProjectTarget, ...]:
        return self.lookup(project_id=self.project.id, kind=kind, reference=reference)

    def _target(
        self,
        kind: ProjectRevisionTargetKind,
        reference: str,
        *,
        relative_path: str | None = None,
    ) -> tuple[ProjectTarget, ...]:
        return (
            ProjectTarget(
                project_id=self.project.id,
                workspace_id=self.project.workspace_id,
                kind=kind,
                reference=reference,
                project_version=self.project_version,
                relative_path=relative_path,
            ),
        )


@runtime_checkable
class CrossProjectTargetCatalog(Protocol):
    def lookup_any_project(
        self,
        *,
        kind: ProjectRevisionTargetKind,
        reference: str,
    ) -> tuple[ProjectTarget, ...]:
        """Return exact matches without pre-filtering by project identity."""


@dataclass(frozen=True, slots=True)
class ProjectTargetCatalogRegistry:
    """Read-only composition of canonical per-project target catalogs."""

    catalogs: tuple[ProjectTargetCatalog, ...]

    def __post_init__(self) -> None:
        catalogs = tuple(self.catalogs)
        if any(not isinstance(catalog, ProjectTargetCatalog) for catalog in catalogs):
            raise ValueError("registry.catalogs must contain ProjectTargetCatalog instances")
        object.__setattr__(self, "catalogs", catalogs)

    def lookup(
        self,
        *,
        project_id: str,
        kind: ProjectRevisionTargetKind,
        reference: str,
    ) -> tuple[ProjectTarget, ...]:
        matches: list[ProjectTarget] = []
        for catalog in self.catalogs:
            matches.extend(catalog.lookup(project_id=project_id, kind=kind, reference=reference))
        return tuple(matches)

    def lookup_any_project(
        self,
        *,
        kind: ProjectRevisionTargetKind,
        reference: str,
    ) -> tuple[ProjectTarget, ...]:
        matches: list[ProjectTarget] = []
        for catalog in self.catalogs:
            lookup_any_project = getattr(catalog, "lookup_any_project", None)
            if callable(lookup_any_project):
                matches.extend(lookup_any_project(kind=kind, reference=reference))
        return tuple(matches)
