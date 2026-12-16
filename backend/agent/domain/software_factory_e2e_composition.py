from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Mapping

from agent.domain.diagnosis import DiagnosisEngine
from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_artifact import ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleOperation,
    ProjectLifecycleState,
)
from agent.domain.recovery import (
    RecoveryBudgetConsumption,
    RecoveryManager,
    RecoveryPolicy,
)
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
)
from agent.domain.software_factory_action_execution import (
    SoftwareFactoryActionExecutionBoundary,
    SoftwareFactoryActionExecutionResult,
)
from agent.domain.software_factory_acceptance_evidence import (
    SoftwareFactoryAcceptanceEvidenceBoundary,
)
from agent.domain.software_factory_artifact import (
    SoftwareFactoryArtifactBoundary,
    SoftwareFactoryArtifactResult,
)
from agent.domain.software_factory_bootstrap import (
    SoftwareFactoryBootstrapBoundary,
    SoftwareFactoryBootstrapResult,
)
from agent.domain.software_factory_completion import (
    SoftwareFactoryCompletionBoundary,
    SoftwareFactoryCompletionResult,
)
from agent.domain.software_factory_diagnosis import (
    SoftwareFactoryDiagnosisBoundary,
    SoftwareFactoryDiagnosisResult,
)
from agent.domain.software_factory_project_lifecycle import (
    SoftwareFactoryProjectLifecycleBoundary,
    SoftwareFactoryProjectLifecycleResult,
)
from agent.domain.software_factory_recovery import (
    SoftwareFactoryRecoveryBoundary,
    SoftwareFactoryRecoveryResult,
)
from agent.domain.software_factory_routing import (
    SoftwareFactoryRoutingBoundary,
    SoftwareFactoryRoutingResult,
)
from agent.domain.software_factory_verification import (
    SoftwareFactoryVerificationBoundary,
    SoftwareFactoryVerificationResult,
)
from agent.domain.software_factory import SoftwareFactoryTerminalStatus
from agent.providers.software_factory_execution import (
    SoftwareFactoryProviderExecutionBoundary,
    SoftwareFactoryProviderExecutionResult,
)
from agent.domain.verification import VerificationEvidence, VerificationEngine
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import ProviderOrchestrationPolicy
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy, TaskRoutingRequirements
from agent.providers.runtime import ProviderExecutionBridge
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer


@dataclass(frozen=True, slots=True)
class SoftwareFactoryE2ECompositionResult:
    """Immutable evidence envelope for one bounded one-task E2E slice."""

    run: SoftwareFactoryRun
    task: Task
    routing: SoftwareFactoryRoutingResult | None = None
    provider_execution: SoftwareFactoryProviderExecutionResult | None = None
    action_execution: SoftwareFactoryActionExecutionResult | None = None
    lifecycle: SoftwareFactoryProjectLifecycleResult | None = None
    verification: SoftwareFactoryVerificationResult | None = None
    diagnosis: SoftwareFactoryDiagnosisResult | None = None
    recovery: SoftwareFactoryRecoveryResult | None = None
    artifact: SoftwareFactoryArtifactResult | None = None
    completion: SoftwareFactoryCompletionResult | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(self.task, Task):
            raise ValueError("task must be a Task")
        if self.task.mission_id != self.run.mission.id or self.task.project_id != self.run.project.id:
            raise ValueError("task identity must match run")

        results = (
            self.routing,
            self.provider_execution,
            self.action_execution,
            self.lifecycle,
            self.verification,
            self.diagnosis,
            self.recovery,
            self.artifact,
            self.completion,
        )
        for result in results:
            if result is None:
                continue
            result_run = getattr(result, "run", None)
            if not isinstance(result_run, SoftwareFactoryRun):
                raise ValueError("all composed results must carry a SoftwareFactoryRun")
            if self.run.stages[: len(result_run.stages)] != result_run.stages:
                raise ValueError("composed result runs must form a canonical stage prefix")
            result_task = getattr(result, "task", None)
            if result_task != self.task:
                raise ValueError("all composed results must reference the same task")

        if self.completion is not None:
            if self.run.terminal_status is not SoftwareFactoryTerminalStatus.COMPLETED:
                raise ValueError("completion result must be terminally completed")
        elif self.recovery is not None:
            if self.run.stages[-1].stage is not SoftwareFactoryStage.RECOVERY:
                raise ValueError("recovery result must end with RECOVERY")
        elif self.artifact is not None:
            if self.run.stages[-1].stage is not SoftwareFactoryStage.ARTIFACT:
                raise ValueError("artifact result must end with ARTIFACT")


class SoftwareFactoryE2ECompositionBoundary:
    """Compose existing Phase 18 boundaries for exactly one admitted Task."""

    def __init__(
        self,
        *,
        bootstrap: SoftwareFactoryBootstrapBoundary | None = None,
        routing: SoftwareFactoryRoutingBoundary | None = None,
        provider_execution: SoftwareFactoryProviderExecutionBoundary | None = None,
        action_execution: SoftwareFactoryActionExecutionBoundary,
        project_lifecycle: SoftwareFactoryProjectLifecycleBoundary,
        verification: SoftwareFactoryVerificationBoundary | None = None,
        diagnosis: SoftwareFactoryDiagnosisBoundary | None = None,
        recovery: SoftwareFactoryRecoveryBoundary | None = None,
        artifact: SoftwareFactoryArtifactBoundary,
        acceptance_evidence: SoftwareFactoryAcceptanceEvidenceBoundary | None = None,
        completion: SoftwareFactoryCompletionBoundary | None = None,
    ) -> None:
        self._bootstrap = bootstrap or SoftwareFactoryBootstrapBoundary()
        self._routing = routing or SoftwareFactoryRoutingBoundary()
        self._provider_execution = provider_execution or SoftwareFactoryProviderExecutionBoundary()
        self._action_execution = action_execution
        self._project_lifecycle = project_lifecycle
        self._verification = verification or SoftwareFactoryVerificationBoundary(VerificationEngine())
        self._diagnosis = diagnosis or SoftwareFactoryDiagnosisBoundary(DiagnosisEngine())
        self._recovery = recovery or SoftwareFactoryRecoveryBoundary(
            RecoveryManager(),
            RecoveryIntegrationBoundary(),
        )
        self._artifact = artifact
        self._acceptance_evidence = acceptance_evidence or SoftwareFactoryAcceptanceEvidenceBoundary()
        self._completion = completion or SoftwareFactoryCompletionBoundary()

    async def run_task(
        self,
        *,
        run_id: str,
        mission,
        project,
        project_plan: ProjectPlan,
        task: Task,
        request_id: str,
        requirements: TaskRoutingRequirements,
        registry: ProviderRegistry,
        profiles: Mapping[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        prompt: str,
        bridge: ProviderExecutionBridge,
        lifecycle_state: ProjectLifecycleState,
        lifecycle_operation: ProjectLifecycleOperation,
        operation_id: str,
        evidence: tuple[VerificationEvidence, ...],
        artifact_id: str,
        artifact_kind: ProjectArtifactKind,
        artifact_relative_path: str,
        operation_criteria: tuple[str, ...] = (),
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        now: datetime | None = None,
        excluded_provider_ids: frozenset[str] = frozenset(),
        attempt_index: int = 0,
        lifecycle_timeout: int = 120,
        recovery_budget: RecoveryBudgetConsumption | None = None,
        recovery_policy: RecoveryPolicy | None = None,
        next_attempt_index: int | None = None,
        replan_attempt: int | None = None,
        bootstrap: SoftwareFactoryBootstrapResult | None = None,
    ) -> SoftwareFactoryE2ECompositionResult:
        bootstrap = bootstrap or self._bootstrap.bootstrap(
            run_id=run_id,
            mission=mission,
            project=project,
            project_plan=project_plan,
        )
        if (
            bootstrap.run.mission != mission
            or bootstrap.run.project != project
            or bootstrap.run.project_plan != project_plan
        ):
            raise ValueError("bootstrap identity must match run inputs")
        if bootstrap.run.run_id != run_id:
            bootstrap = SoftwareFactoryBootstrapResult(
                run=SoftwareFactoryRun(
                    run_id=run_id,
                    mission=bootstrap.run.mission,
                    project=bootstrap.run.project,
                    project_plan=bootstrap.run.project_plan,
                    stages=bootstrap.run.stages,
                    artifacts=bootstrap.run.artifacts,
                )
            )
        graph_task = bootstrap.run.task_graph.get_task(task.id)
        if graph_task != task:
            raise ValueError("task must belong to the bootstrapped TaskGraph")

        routing = self._routing.route_task(
            run=bootstrap.run,
            task=task,
            request_id=request_id,
            requirements=requirements,
            registry=registry,
            profiles=dict(profiles),
            health=health,
            quota=quota,
            orchestration_policy=orchestration_policy,
            routing_policy=routing_policy,
            now=now,
            excluded_provider_ids=excluded_provider_ids,
            attempt_index=attempt_index,
        )
        if routing.run.is_terminal():
            return SoftwareFactoryE2ECompositionResult(
                run=routing.run,
                task=task,
                routing=routing,
            )

        provider_execution = await self._provider_execution.execute_task(
            routing=routing,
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
        if provider_execution.run.is_terminal():
            return SoftwareFactoryE2ECompositionResult(
                run=provider_execution.run,
                task=task,
                routing=routing,
                provider_execution=provider_execution,
            )

        action_execution = self._action_execution.execute_task(
            provider_execution=provider_execution,
        )
        if action_execution.run.is_terminal():
            return SoftwareFactoryE2ECompositionResult(
                run=action_execution.run,
                task=task,
                routing=routing,
                provider_execution=provider_execution,
                action_execution=action_execution,
            )

        lifecycle = self._project_lifecycle.execute_operation(
            action_execution=action_execution,
            task=task,
            lifecycle_state=lifecycle_state,
            operation=lifecycle_operation,
            operation_id=operation_id,
            timeout=lifecycle_timeout,
        )
        if lifecycle.run.is_terminal():
            return SoftwareFactoryE2ECompositionResult(
                run=lifecycle.run,
                task=task,
                routing=routing,
                provider_execution=provider_execution,
                action_execution=action_execution,
                lifecycle=lifecycle,
            )

        acceptance_evidence = self._acceptance_evidence.compose(
            task=task,
            lifecycle=lifecycle,
            operation_criteria=operation_criteria,
            external_evidence=evidence,
        )
        verification = self._verification.verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=acceptance_evidence.evidence,
        )
        if verification.run.is_terminal():
            return SoftwareFactoryE2ECompositionResult(
                run=verification.run,
                task=task,
                routing=routing,
                provider_execution=provider_execution,
                action_execution=action_execution,
                lifecycle=lifecycle,
                verification=verification,
            )

        if not verification.run.stages[-1].success:
            diagnosis = self._diagnosis.diagnose_task(
                verification=verification,
                task=task,
            )
            recovery = self._recovery.recover_task(
                diagnosis=diagnosis,
                task=task,
                budget_consumption=recovery_budget,
                policy=recovery_policy,
                next_attempt_index=next_attempt_index,
                replan_attempt=replan_attempt,
            )
            return SoftwareFactoryE2ECompositionResult(
                run=recovery.run,
                task=task,
                routing=routing,
                provider_execution=provider_execution,
                action_execution=action_execution,
                lifecycle=lifecycle,
                verification=verification,
                diagnosis=diagnosis,
                recovery=recovery,
            )

        artifact = self._artifact.register_artifact(
            verification=verification,
            task=task,
            artifact_id=artifact_id,
            kind=artifact_kind,
            relative_path=artifact_relative_path,
        )
        if artifact.run.is_terminal():
            return SoftwareFactoryE2ECompositionResult(
                run=artifact.run,
                task=task,
                routing=routing,
                provider_execution=provider_execution,
                action_execution=action_execution,
                lifecycle=lifecycle,
                verification=verification,
                artifact=artifact,
            )

        completion = self._completion.complete(
            artifact_result=artifact,
            task=task,
        )
        return SoftwareFactoryE2ECompositionResult(
            run=completion.run,
            task=task,
            routing=routing,
            provider_execution=provider_execution,
            action_execution=action_execution,
            lifecycle=lifecycle,
            verification=verification,
            artifact=artifact,
            completion=completion,
        )
