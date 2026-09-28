from __future__ import annotations

from dataclasses import dataclass

from agent.domain.project_dependency_graph import ProjectDependencyGraph
from agent.domain.project_revision import (
    ProjectChangeRequest,
    TargetResolution,
    TargetResolutionStatus,
    TargetResolver,
)
from agent.domain.project_revision_impact import (
    ProjectImpactAnalysis,
    ProjectImpactAnalyzer,
    RevisionPlan,
    RevisionPlanBuilder,
    RevisionPreview,
    RevisionPreviewBuilder,
)


class ProjectRevisionPlanningError(ValueError):
    """Raised when an arbitrary-point revision cannot reach a valid pre-apply preview."""


@dataclass(frozen=True, slots=True)
class ProjectRevisionPlanningResult:
    """Immutable, mutation-free result of the canonical arbitrary-point planning path."""

    request: ProjectChangeRequest
    resolution: TargetResolution
    analysis: ProjectImpactAnalysis
    plan: RevisionPlan
    preview: RevisionPreview

    def __post_init__(self) -> None:
        if self.resolution.request_id != self.request.request_id:
            raise ProjectRevisionPlanningError("resolution request id does not match change request")
        if self.resolution.status is not TargetResolutionStatus.RESOLVED:
            raise ProjectRevisionPlanningError("planning result requires a resolved target")
        if self.analysis.request_id != self.request.request_id:
            raise ProjectRevisionPlanningError("analysis request id does not match change request")
        if self.plan.change_request_id != self.request.request_id:
            raise ProjectRevisionPlanningError("plan request id does not match change request")
        if self.preview.change_request_id != self.request.request_id:
            raise ProjectRevisionPlanningError("preview request id does not match change request")


class ProjectRevisionPlanningComposition:
    """Canonical read-only composition for arbitrary-point project revision planning."""

    def __init__(self, *, resolver: TargetResolver, graph: ProjectDependencyGraph) -> None:
        if not isinstance(resolver, TargetResolver):
            raise ValueError("resolver must be TargetResolver")
        if not isinstance(graph, ProjectDependencyGraph):
            raise ValueError("graph must be ProjectDependencyGraph")
        self._resolver = resolver
        self._graph = graph
        self._analyzer = ProjectImpactAnalyzer()
        self._plan_builder = RevisionPlanBuilder()
        self._preview_builder = RevisionPreviewBuilder()

    def prepare_preview(
        self,
        request: ProjectChangeRequest,
        *,
        workspace_id: str,
        current_project_version: str,
        resulting_project_version: str,
    ) -> ProjectRevisionPlanningResult:
        if not isinstance(request, ProjectChangeRequest):
            raise ProjectRevisionPlanningError("request must be ProjectChangeRequest")
        resolution = self._resolver.resolve(
            request,
            workspace_id=workspace_id,
            current_project_version=current_project_version,
        )
        if resolution.status is not TargetResolutionStatus.RESOLVED:
            raise ProjectRevisionPlanningError(
                f"revision target resolution failed: {resolution.status.value}"
            )
        try:
            analysis = self._analyzer.analyze(request, resolution, self._graph)
            plan = self._plan_builder.build(
                request,
                analysis,
                resulting_project_version=resulting_project_version,
            )
            preview = self._preview_builder.build(plan)
        except (ValueError, KeyError) as exc:
            raise ProjectRevisionPlanningError(f"revision planning failed: {exc}") from exc
        return ProjectRevisionPlanningResult(
            request=request,
            resolution=resolution,
            analysis=analysis,
            plan=plan,
            preview=preview,
        )
