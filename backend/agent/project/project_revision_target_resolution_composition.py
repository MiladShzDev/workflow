from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from agent.domain.architecture_plan import ProjectArchitecturePlan
from agent.domain.models import Mission, Project
from agent.domain.project_artifact import ArtifactManager
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.domain.project_revision import (
    ProjectChangeRequest,
    TargetResolution,
    TargetResolver,
)
from agent.domain.project_target_catalog import CanonicalProjectTargetCatalog
from agent.domain.verification import VerificationResult
from agent.filesystem import FileSystemManager


@dataclass(frozen=True, slots=True)
class ProjectRevisionTargetResolutionComposition:
    """Production composition seam for canonical, read-only revision target resolution."""

    resolver: TargetResolver

    @classmethod
    def from_canonical_state(
        cls,
        *,
        project: Project,
        mission: Mission,
        architecture_plan: ProjectArchitecturePlan | None,
        execution_model: ProjectExecutionModel,
        lifecycle_identity: ProjectLifecycleIdentity,
        project_version: str,
        artifact_manager: ArtifactManager,
        filesystem: FileSystemManager,
        verification_by_reference: Mapping[str, VerificationResult],
    ) -> "ProjectRevisionTargetResolutionComposition":
        catalog = CanonicalProjectTargetCatalog(
            project=project,
            mission=mission,
            architecture_plan=architecture_plan,
            execution_model=execution_model,
            lifecycle_identity=lifecycle_identity,
            project_version=project_version,
            artifact_manager=artifact_manager,
            filesystem=filesystem,
            verification_by_reference=verification_by_reference,
        )
        return cls(resolver=TargetResolver(catalog))

    def resolve(
        self,
        request: ProjectChangeRequest,
        *,
        workspace_id: str,
        current_project_version: str,
    ) -> TargetResolution:
        return self.resolver.resolve(
            request,
            workspace_id=workspace_id,
            current_project_version=current_project_version,
        )
