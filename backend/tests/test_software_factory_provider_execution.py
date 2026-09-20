from __future__ import annotations

import unittest
from datetime import datetime, timezone

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_routing import SoftwareFactoryRoutingBoundary
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.providers.software_factory_execution import (
    SoftwareFactoryProviderExecutionBoundary,
)
from agent.providers.runtime import ProviderOrchestrationStatus
from agent.providers.orchestration import ProviderOrchestrationPolicy


class FakeBridge:
    def __init__(self, response):
        self.response = response
        self.executions = []

    async def execute(self, provider_name, prompt, request_id):
        self.executions.append((provider_name, prompt, request_id))
        return self.response

    async def cancel(self, request_id):
        return True


class SoftwareFactoryProviderExecutionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    def _fixture(self, *, provider_response=None, with_provider=True):
        mission = Mission(
            id="mission-1",
            project_id="project-1",
            title="Build",
            objective="Build a project",
            acceptance_criteria=("tests pass",),
        )
        project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        task = Task(
            id="task-1",
            mission_id=mission.id,
            project_id=project.id,
            title="Implement",
            description="Implement the feature",
            acceptance_criteria=("tests pass",),
            status=TaskStatus.READY,
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=mission,
            project=project,
            tasks=(task,),
        )
        run = SoftwareFactoryRun(
            run_id="run-1",
            mission=mission,
            project=project,
            project_plan=plan,
            stages=(
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.MISSION,
                    mission_id=mission.id,
                    project_id=project.id,
                    task_id=None,
                    success=True,
                ),
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.PROJECT,
                    mission_id=mission.id,
                    project_id=project.id,
                    task_id=None,
                    success=True,
                ),
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.TASK_GRAPH,
                    mission_id=mission.id,
                    project_id=project.id,
                    task_id=task.id,
                    success=True,
                ),
            ),
        )
        registry = ProviderRegistry()
        profiles = {}
        if with_provider:
            provider = ProviderDefinition(
                id="provider-1",
                display_name="Provider One",
                provider_type=ProviderType.API,
                enabled=True,
            )
            registry.add(provider)
            profiles[provider.id] = CapabilityProfile(
                provider_id=provider.id,
                capabilities=("coding",),
                specialization_confidence={"coding": 1.0},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.99,
                latency_p50_ms=100.0,
                evidence_count=1,
            )
        requirements = TaskRoutingRequirements(
            task_id=task.id,
            required_capabilities=("coding",),
            modality="text",
        )
        routing = SoftwareFactoryRoutingBoundary().route_task(
            run=run,
            task=task,
            request_id="request-1",
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            now=datetime(2026, 9, 20, tzinfo=timezone.utc),
        )
        return routing, task, requirements, registry, profiles, provider_response or {"success": True}

    async def test_success_composes_provider_execution_stage(self):
        routing, task, requirements, registry, profiles, response = self._fixture()
        bridge = FakeBridge(response)

        result = await SoftwareFactoryProviderExecutionBoundary().execute_task(
            routing=routing,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            prompt="Implement the feature",
            bridge=bridge,
            now=datetime(2026, 9, 20, tzinfo=timezone.utc),
        )

        self.assertEqual(result.execution.status, ProviderOrchestrationStatus.COMPLETED)
        self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.PROVIDER_EXECUTION)
        self.assertTrue(result.run.stages[-1].success)
        self.assertEqual(bridge.executions, [("provider-1", "Implement the feature", "request-1")])

    async def test_provider_failure_becomes_terminal_factory_failure(self):
        routing, task, requirements, registry, profiles, _ = self._fixture(
            provider_response={"success": False}
        )
        bridge = FakeBridge({"success": False})

        result = await SoftwareFactoryProviderExecutionBoundary().execute_task(
            routing=routing,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            prompt="Implement the feature",
            bridge=bridge,
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=1,
                max_failover_transitions=0,
            ),
        )

        self.assertEqual(result.execution.status, ProviderOrchestrationStatus.FAILED)
        self.assertEqual(result.run.terminal_status, SoftwareFactoryTerminalStatus.FAILED)
        self.assertFalse(result.run.stages[-1].success)

    async def test_blocked_routing_cannot_advance_to_provider_execution(self):
        routing, task, requirements, _, profiles, _ = self._fixture(with_provider=False)
        blocked = routing

        with self.assertRaises(ValueError):
            await SoftwareFactoryProviderExecutionBoundary().execute_task(
                routing=blocked,
                task=task,
                requirements=requirements,
                registry=ProviderRegistry(),
                profiles=profiles,
                health=ProviderHealthTracker(),
                quota=ProviderQuotaTracker(),
                prompt="Implement the feature",
                bridge=FakeBridge({"success": True}),
            )

    async def test_task_identity_mismatch_is_rejected(self):
        routing, _, requirements, registry, profiles, _ = self._fixture()
        other_task = Task(
            id="task-2",
            mission_id="mission-1",
            project_id="project-1",
            title="Other",
            description="Other",
            acceptance_criteria=("done",),
        )

        with self.assertRaises(ValueError):
            await SoftwareFactoryProviderExecutionBoundary().execute_task(
                routing=routing,
                task=other_task,
                requirements=requirements,
                registry=registry,
                profiles=profiles,
                health=ProviderHealthTracker(),
                quota=ProviderQuotaTracker(),
                prompt="Implement the feature",
                bridge=FakeBridge({"success": True}),
            )


if __name__ == "__main__":
    unittest.main()
