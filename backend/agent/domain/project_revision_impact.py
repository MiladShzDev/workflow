from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.project_dependency_graph import ProjectDependencyGraph
from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
    ProjectTarget,
    TargetResolution,
    TargetResolutionStatus,
)


class ProjectImpactStatus(StrEnum):
    PRESERVE = "preserve"
    MODIFY = "modify"
    INVALIDATE = "invalidate"
    REGENERATE = "regenerate"
    REVERIFY = "reverify"


class ProjectRevisionScope(StrEnum):
    LOCAL = "local"
    DOWNSTREAM = "downstream"
    PROJECT = "project"


class ProjectExecutionStateEffect(StrEnum):
    PRESERVE = "preserve"
    REPREPARE = "reprepare"
    PAUSE_FOR_REVISION = "pause_for_revision"


class ImpactAnalysisError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProjectImpact:
    target: ProjectTarget
    status: ProjectImpactStatus
    reason: str


@dataclass(frozen=True, slots=True)
class ProjectImpactAnalysis:
    request_id: str
    base_project_version: str
    root_target: ProjectTarget
    impacts: tuple[ProjectImpact, ...]
    scope: ProjectRevisionScope
    execution_state_effect: ProjectExecutionStateEffect
    preserved_targets: tuple[ProjectTarget, ...] = ()

    def __post_init__(self) -> None:
        if not self.impacts:
            raise ImpactAnalysisError("impact analysis must contain at least one impact")
        if self.root_target.project_version != self.base_project_version:
            raise ImpactAnalysisError("root target must match analysis base project version")
        if not any(item.target == self.root_target for item in self.impacts):
            raise ImpactAnalysisError("impact analysis must include root target")
        keys = [(item.target.kind, item.target.reference) for item in self.impacts]
        if len(keys) != len(set(keys)):
            raise ImpactAnalysisError("impact analysis target identity must be unique")
        ordered = tuple(
            sorted(
                self.impacts,
                key=lambda item: (
                    _LEVEL_ORDER[item.target.kind],
                    item.target.reference,
                    item.status.value,
                ),
            )
        )
        preserved = tuple(self.preserved_targets)
        if any(not isinstance(target, ProjectTarget) for target in preserved):
            raise ImpactAnalysisError("preserved_targets must contain ProjectTarget instances")
        preserved_keys = [(target.kind, target.reference) for target in preserved]
        if len(preserved_keys) != len(set(preserved_keys)):
            raise ImpactAnalysisError("preserved_targets must contain unique targets")
        impacted_keys = set(keys)
        if impacted_keys.intersection(preserved_keys):
            raise ImpactAnalysisError("preserved targets must not overlap impacted targets")
        if any(target.project_version != self.base_project_version for target in preserved):
            raise ImpactAnalysisError("preserved targets must match analysis base project version")
        object.__setattr__(self, "impacts", ordered)
        object.__setattr__(
            self,
            "preserved_targets",
            tuple(sorted(preserved, key=lambda target: (_LEVEL_ORDER[target.kind], target.reference))),
        )

    @property
    def affected_targets(self) -> tuple[ProjectTarget, ...]:
        return tuple(item.target for item in self.impacts)

    @property
    def preserved(self) -> tuple[ProjectTarget, ...]:
        explicit = self._targets_with(ProjectImpactStatus.PRESERVE)
        return tuple(sorted(
            (*self.preserved_targets, *explicit),
            key=lambda target: (_LEVEL_ORDER[target.kind], target.reference),
        ))

    @property
    def modified(self) -> tuple[ProjectTarget, ...]:
        return self._targets_with(ProjectImpactStatus.MODIFY)

    @property
    def invalidated(self) -> tuple[ProjectTarget, ...]:
        return self._targets_with(ProjectImpactStatus.INVALIDATE)

    @property
    def regenerated(self) -> tuple[ProjectTarget, ...]:
        return self._targets_with(ProjectImpactStatus.REGENERATE)

    @property
    def reverified(self) -> tuple[ProjectTarget, ...]:
        return self._targets_with(ProjectImpactStatus.REVERIFY)

    def _targets_with(self, status: ProjectImpactStatus) -> tuple[ProjectTarget, ...]:
        return tuple(item.target for item in self.impacts if item.status is status)


@dataclass(frozen=True, slots=True)
class RevisionPlan:
    change_request_id: str
    base_project_version: str
    root_target: ProjectTarget
    target_set: tuple[ProjectTarget, ...]
    impact_analysis: ProjectImpactAnalysis
    preserved: tuple[ProjectTarget, ...]
    invalidated: tuple[ProjectTarget, ...]
    regenerated: tuple[ProjectTarget, ...]
    reverified: tuple[ProjectTarget, ...]
    conflict_targets: tuple[ProjectTarget, ...]
    required_generation_work: tuple[str, ...]
    verification_requirements: tuple[str, ...]
    execution_state_effect: ProjectExecutionStateEffect
    resulting_project_version: str

    def __post_init__(self) -> None:
        if self.impact_analysis.request_id != self.change_request_id:
            raise ImpactAnalysisError("revision plan request id must match impact analysis")
        if self.impact_analysis.base_project_version != self.base_project_version:
            raise ImpactAnalysisError("revision plan base version must match impact analysis")
        if self.root_target != self.impact_analysis.root_target:
            raise ImpactAnalysisError("revision plan root target must match impact analysis")
        if self.target_set != self.impact_analysis.affected_targets:
            raise ImpactAnalysisError("revision plan target set must match impact analysis")
        expected_sets = {
            "preserved": self.impact_analysis.preserved,
            "invalidated": self.impact_analysis.invalidated,
            "regenerated": self.impact_analysis.regenerated,
            "reverified": self.impact_analysis.reverified,
        }
        for name, expected in expected_sets.items():
            if getattr(self, name) != expected:
                raise ImpactAnalysisError(f"revision plan {name} must match impact analysis")
        if self.execution_state_effect != self.impact_analysis.execution_state_effect:
            raise ImpactAnalysisError("revision plan execution-state effect must match impact analysis")
        if not self.resulting_project_version.strip():
            raise ImpactAnalysisError("resulting project version must not be empty")
        for name, values in (
            ("preserved", self.preserved),
            ("invalidated", self.invalidated),
            ("regenerated", self.regenerated),
            ("reverified", self.reverified),
            ("conflict_targets", self.conflict_targets),
        ):
            unique = {(target.kind, target.reference) for target in values}
            if len(unique) != len(values):
                raise ImpactAnalysisError(f"{name} must contain unique targets")
        object.__setattr__(self, "required_generation_work", tuple(sorted(set(self.required_generation_work))))
        object.__setattr__(self, "verification_requirements", tuple(sorted(set(self.verification_requirements))))


@dataclass(frozen=True, slots=True)
class RevisionPreview:
    change_request_id: str
    base_project_version: str
    resulting_project_version: str
    scope: ProjectRevisionScope
    changed: tuple[ProjectTarget, ...]
    invalidated: tuple[ProjectTarget, ...]
    regenerated: tuple[ProjectTarget, ...]
    preserved: tuple[ProjectTarget, ...]
    conflicts: tuple[ProjectTarget, ...]
    verification_requirements: tuple[str, ...]
    execution_state_effect: ProjectExecutionStateEffect

    def __post_init__(self) -> None:
        if not self.change_request_id.strip() or not self.base_project_version.strip():
            raise ImpactAnalysisError("preview identity fields must not be empty")
        object.__setattr__(self, "verification_requirements", tuple(sorted(set(self.verification_requirements))))


class ProjectImpactAnalyzer:
    """Pure deterministic impact classifier; it performs no mutation or persistence."""

    def analyze(
        self,
        request: ProjectChangeRequest,
        resolution: TargetResolution,
        graph: ProjectDependencyGraph,
    ) -> ProjectImpactAnalysis:
        if not isinstance(request, ProjectChangeRequest):
            raise ImpactAnalysisError("request must be ProjectChangeRequest")
        if resolution.status is not TargetResolutionStatus.RESOLVED or resolution.target is None:
            raise ImpactAnalysisError("impact analysis requires a resolved target")
        if resolution.request_id != request.request_id:
            raise ImpactAnalysisError("resolution request id does not match change request")
        target = resolution.target
        if target.project_id != request.project_id:
            raise ImpactAnalysisError("resolved target belongs to another project")
        if target.project_version != request.base_project_version:
            raise ImpactAnalysisError("resolved target does not match request base version")

        affected = (
            graph.nodes
            if target.kind is ProjectRevisionTargetKind.PROJECT
            else (target,) + graph.downstream_of(target)
        )
        affected_keys = {(node.kind, node.reference) for node in affected}
        impacts = tuple(
            ProjectImpact(
                target=node,
                status=self._classify(target, node, graph),
                reason=self._reason(target, node, graph),
            )
            for node in affected
        )
        preserved_targets = tuple(
            node for node in graph.nodes
            if (node.kind, node.reference) not in affected_keys
        )
        scope = (
            ProjectRevisionScope.PROJECT
            if target.kind is ProjectRevisionTargetKind.PROJECT
            else (
                ProjectRevisionScope.DOWNSTREAM
                if len(impacts) > 1
                else ProjectRevisionScope.LOCAL
            )
        )
        execution_effect = (
            ProjectExecutionStateEffect.PAUSE_FOR_REVISION
            if scope is not ProjectRevisionScope.LOCAL
            else ProjectExecutionStateEffect.REPREPARE
        )
        return ProjectImpactAnalysis(
            request_id=request.request_id,
            base_project_version=request.base_project_version,
            root_target=target,
            impacts=impacts,
            preserved_targets=preserved_targets,
            scope=scope,
            execution_state_effect=execution_effect,
        )

    def _classify(
        self,
        root: ProjectTarget,
        node: ProjectTarget,
        graph: ProjectDependencyGraph,
    ) -> ProjectImpactStatus:
        if node == root:
            return ProjectImpactStatus.MODIFY
        if node.kind is ProjectRevisionTargetKind.VERIFICATION:
            return ProjectImpactStatus.REVERIFY
        if node.kind in (
            ProjectRevisionTargetKind.ARTIFACT,
            ProjectRevisionTargetKind.FILE,
        ):
            return ProjectImpactStatus.REGENERATE
        if node.kind is ProjectRevisionTargetKind.TASK:
            return ProjectImpactStatus.INVALIDATE
        return ProjectImpactStatus.MODIFY

    def _reason(
        self,
        root: ProjectTarget,
        node: ProjectTarget,
        graph: ProjectDependencyGraph,
    ) -> str:
        if node == root:
            return "requested target is directly modified"
        relationships = graph.relationships_to(node)
        if relationships:
            return f"downstream dependency of {root.reference} requires {self._classify(root, node, graph).value}"
        return f"transitively affected by {root.reference}"


class RevisionPlanBuilder:
    """Builds an immutable candidate plan without applying any mutation."""

    def build(
        self,
        request: ProjectChangeRequest,
        analysis: ProjectImpactAnalysis,
        *,
        resulting_project_version: str,
    ) -> RevisionPlan:
        if analysis.request_id != request.request_id:
            raise ImpactAnalysisError("analysis request id does not match change request")
        if analysis.base_project_version != request.base_project_version:
            raise ImpactAnalysisError("analysis base version does not match request")
        return RevisionPlan(
            change_request_id=request.request_id,
            base_project_version=request.base_project_version,
            root_target=analysis.root_target,
            target_set=analysis.affected_targets,
            impact_analysis=analysis,
            preserved=analysis.preserved,
            invalidated=analysis.invalidated,
            regenerated=analysis.regenerated,
            reverified=analysis.reverified,
            conflict_targets=(),
            required_generation_work=tuple(
                f"regenerate:{target.kind.value}:{target.reference}"
                for target in analysis.regenerated
            ),
            verification_requirements=tuple(
                f"reverify:{target.kind.value}:{target.reference}"
                for target in analysis.reverified
            ),
            execution_state_effect=analysis.execution_state_effect,
            resulting_project_version=resulting_project_version,
        )


class RevisionPreviewBuilder:
    """Creates a pre-apply preview; it never mutates project state."""

    def build(self, plan: RevisionPlan) -> RevisionPreview:
        return RevisionPreview(
            change_request_id=plan.change_request_id,
            base_project_version=plan.base_project_version,
            resulting_project_version=plan.resulting_project_version,
            scope=plan.impact_analysis.scope,
            changed=plan.impact_analysis.modified,
            invalidated=plan.invalidated,
            regenerated=plan.regenerated,
            preserved=plan.preserved,
            conflicts=plan.conflict_targets,
            verification_requirements=plan.verification_requirements,
            execution_state_effect=plan.execution_state_effect,
        )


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
