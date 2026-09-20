from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import (
    ProviderOrchestrationPolicy,
    ProviderRoutingCoordinator,
    ProviderRoutingOutcome,
)
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy, TaskRoutingRequirements


@dataclass(frozen=True, slots=True)
class SoftwareFactoryRoutingResult:
    """Immutable composition result for one real TaskRouter routing decision."""

    run: SoftwareFactoryRun
    task: Task
    request_id: str
    outcome: ProviderRoutingOutcome

    def __post_init__(self) -> None:
        if not isinstance(self.run, SoftwareFactoryRun):
            raise ValueError("result.run must be SoftwareFactoryRun")
        if not isinstance(self.task, Task):
            raise ValueError("result.task must be Task")
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("result.request_id must not be empty")
        if not isinstance(self.outcome, ProviderRoutingOutcome):
            raise ValueError("result.outcome must be ProviderRoutingOutcome")
        graph_task = self.run.task_graph.get_task(self.task.id)
        if graph_task != self.task:
            raise ValueError("result.task must belong to run.task_graph")
        if self.task.mission_id != self.run.mission.id or self.task.project_id != self.run.project.id:
            raise ValueError("result.task identity must match run")
        if self.outcome.request_id != self.request_id or self.outcome.task_id != self.task.id:
            raise ValueError("routing outcome identity mismatch")

    @property
    def selected_provider_id(self) -> str | None:
        return self.outcome.session.provider_id if self.outcome.session else None

    @property
    def routable(self) -> bool:
        return self.outcome.session is not None

    @property
    def blocked_reason(self) -> str | None:
        return self.outcome.routing_decision.blocked_reason


class SoftwareFactoryRoutingBoundary:
    """Cross the Phase 18 envelope into the existing TaskRouter boundary.

    This boundary composes one task only. It does not execute a provider,
    start a provider session, retry/fail over, schedule work, mutate the
    TaskGraph/ProjectPlan/Workspace, or persist state.
    """

    def __init__(self, *, routing_coordinator: ProviderRoutingCoordinator | None = None) -> None:
        self._routing = routing_coordinator or ProviderRoutingCoordinator()

    def route_task(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        request_id: str,
        requirements: TaskRoutingRequirements,
        registry: ProviderRegistry,
        profiles: dict[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        now=None,
        excluded_provider_ids: frozenset[str] = frozenset(),
        attempt_index: int = 0,
    ) -> SoftwareFactoryRoutingResult:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be Task")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must not be empty")
        if not isinstance(requirements, TaskRoutingRequirements):
            raise ValueError("requirements must be TaskRoutingRequirements")
        if run.is_terminal():
            raise ValueError("cannot route a terminal software factory run")
        graph_task = run.task_graph.get_task(task.id)
        if graph_task != task:
            raise ValueError("task must belong to run.task_graph")
        if requirements.task_id != task.id:
            raise ValueError("routing requirements task_id must match task.id")
        if any(stage.stage is SoftwareFactoryStage.ROUTING for stage in run.stages):
            raise ValueError("run already contains a routing stage")

        outcome = self._routing.route_and_create_session(
            request_id=request_id,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            orchestration_policy=orchestration_policy,
            routing_policy=routing_policy,
            now=now,
            excluded_provider_ids=excluded_provider_ids,
            attempt_index=attempt_index,
        )
        if outcome.session is None:
            stage = SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.ROUTING,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=False,
                terminal_status=SoftwareFactoryTerminalStatus.BLOCKED,
                reason=outcome.routing_decision.blocked_reason or "routing_blocked",
            )
        else:
            stage = SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.ROUTING,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=True,
                reason=f"selected_provider={outcome.session.provider_id}",
            )
        return SoftwareFactoryRoutingResult(
            run=run.append_stage(stage),
            task=task,
            request_id=request_id,
            outcome=outcome,
        )
