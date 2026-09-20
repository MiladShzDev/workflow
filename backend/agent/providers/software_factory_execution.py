from __future__ import annotations

from datetime import datetime
from typing import Mapping

from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_routing import SoftwareFactoryRoutingResult
from agent.domain.models import Task
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import (
    ProviderOrchestrationPolicy,
    ProviderOrchestrationResult,
    ProviderOrchestrationStatus,
)
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy, TaskRoutingRequirements
from agent.providers.runtime import ProviderExecutionBridge, ProviderRuntimeCoordinator


class SoftwareFactoryProviderExecutionResult:
    """Immutable composition result for one routed provider execution."""

    __slots__ = ("run", "task", "routing", "execution")

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        routing: SoftwareFactoryRoutingResult,
        execution: ProviderOrchestrationResult,
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(routing, SoftwareFactoryRoutingResult):
            raise ValueError("routing must be a SoftwareFactoryRoutingResult")
        if not isinstance(execution, ProviderOrchestrationResult):
            raise ValueError("execution must be a ProviderOrchestrationResult")
        if routing.task.id != task.id:
            raise ValueError("routing task does not match task")
        if routing.run is not run:
            raise ValueError("routing result must be based on the supplied run")
        if execution.request_id != routing.request_id:
            raise ValueError("execution request_id does not match routing")
        if execution.task_id != task.id:
            raise ValueError("execution task_id does not match task")
        if run.terminal_status is not None:
            raise ValueError("cannot execute a terminal software factory run")
        self.run = run
        self.task = task
        self.routing = routing
        self.execution = execution


class SoftwareFactoryProviderExecutionBoundary:
    """Compose bounded provider runtime evidence into the factory run.

    This boundary does not route providers, execute Actions, mutate Workspace,
    alter TaskGraph/ProjectPlan, or introduce a second retry/execution authority.
    """

    def __init__(self, runtime: ProviderRuntimeCoordinator | None = None) -> None:
        self._runtime = runtime or ProviderRuntimeCoordinator()

    async def execute_task(
        self,
        *,
        routing: SoftwareFactoryRoutingResult,
        task: Task,
        requirements: TaskRoutingRequirements,
        registry: ProviderRegistry,
        profiles: Mapping[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        prompt: str,
        bridge: ProviderExecutionBridge,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        now: datetime | None = None,
    ) -> SoftwareFactoryProviderExecutionResult:
        if not isinstance(routing, SoftwareFactoryRoutingResult):
            raise ValueError("routing must be a SoftwareFactoryRoutingResult")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(requirements, TaskRoutingRequirements):
            raise ValueError("requirements must be TaskRoutingRequirements")
        if requirements.task_id != task.id:
            raise ValueError("routing requirements task_id must match task.id")

        run = routing.run
        if run.terminal_status is not None:
            raise ValueError("cannot execute a terminal software factory run")
        if routing.task.id != task.id:
            raise ValueError("routing task does not match task")
        if run.stages[-1].stage is not SoftwareFactoryStage.ROUTING:
            raise ValueError("provider execution requires a ROUTING stage")
        if not run.stages[-1].success:
            execution = ProviderOrchestrationResult(
                status=ProviderOrchestrationStatus.BLOCKED,
                request_id=routing.request_id,
                task_id=task.id,
                selected_provider_id=None,
                attempts=(),
                terminal_reason=(
                    routing.outcome.routing_decision.blocked_reason
                    or "routing_blocked"
                ),
                budget_consumption=routing.outcome.session_manager.policy.__class__().max_provider_attempts
                and __import__("agent.providers.orchestration", fromlist=["ProviderBudgetConsumption"]).ProviderBudgetConsumption(),
            )
            return SoftwareFactoryProviderExecutionResult(
                run=run,
                task=task,
                routing=routing,
                execution=execution,
            )

        execution = await self._runtime.execute_with_failover(
            outcome=routing.outcome,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=dict(profiles),
            health=health,
            quota=quota,
            prompt=prompt,
            bridge=bridge,
            orchestration_policy=orchestration_policy,
            routing_policy=routing_policy,
            now=now,
        )

        if execution.status is ProviderOrchestrationStatus.COMPLETED:
            stage = SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.PROVIDER_EXECUTION,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=True,
                reason=execution.terminal_reason,
            )
        else:
            terminal_status = {
                ProviderOrchestrationStatus.BLOCKED: SoftwareFactoryTerminalStatus.BLOCKED,
                ProviderOrchestrationStatus.FAILED: SoftwareFactoryTerminalStatus.FAILED,
                ProviderOrchestrationStatus.CANCELLED: SoftwareFactoryTerminalStatus.CANCELLED,
            }[execution.status]
            stage = SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.PROVIDER_EXECUTION,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=False,
                terminal_status=terminal_status,
                reason=execution.terminal_reason,
            )

        return SoftwareFactoryProviderExecutionResult(
            run=run.append_stage(stage),
            task=task,
            routing=routing,
            execution=execution,
        )
