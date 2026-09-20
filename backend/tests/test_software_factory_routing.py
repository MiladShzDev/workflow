from __future__ import annotations

import unittest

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


class SoftwareFactoryRoutingBoundaryTests(unittest.TestCase):
    def _fixture(self, *, with_provider: bool = True):
        mission = Mission(
            id="mission-1", project_id="project-1", title="Build",
            objective="Build a project", acceptance_criteria=("tests pass",),
        )
        project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        task = Task(
            id="task-1", mission_id=mission.id, project_id=project.id,
            title="Implement", description="Implement the feature",
            acceptance_criteria=("tests pass",), status=TaskStatus.READY,
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1", mission=mission, project=project, tasks=(task,),
        )
        run = SoftwareFactoryRun(
            run_id="run-1", mission=mission, project=project, project_plan=plan,
            stages=(
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.MISSION,
                    mission_id=mission.id, project_id=project.id, task_id=None, success=True,
                ),
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.PROJECT,
                    mission_id=mission.id, project_id=project.id, task_id=None, success=True,
                ),
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.TASK_GRAPH,
                    mission_id=mission.id, project_id=project.id, task_id=task.id, success=True,
                ),
            ),
        )
        registry = ProviderRegistry()
        profiles = {}
        if with_provider:
            provider = ProviderDefinition(
                id="provider-1", display_name="Provider One",
                provider_type=ProviderType.WEB, enabled=True,
            )
            registry.register(provider)
            profiles[provider.id] = CapabilityProfile(
                provider_id=provider.id, capabilities=("coding",),
                specialization_confidence={"coding": 1.0},
                modalities=("text",), context_capacity=10000,
                reliability=0.99, latency_p50_ms=100.0,
            )
        return run, task, registry, profiles, ProviderHealthTracker(), ProviderQuotaTracker()

    def _requirements(self, task_id="task-1"):
        return TaskRoutingRequirements(
            task_id=task_id, required_capabilities=("coding",), modality="text",
        )

    def test_real_routing_appends_successful_routing_stage(self):
        run, task, registry, profiles, health, quota = self._fixture()
        result = SoftwareFactoryRoutingBoundary().route_task(
            run=run, task=task, request_id="request-1",
            requirements=self._requirements(), registry=registry, profiles=profiles,
            health=health, quota=quota,
        )
        self.assertTrue(result.routable)
        self.assertEqual(result.selected_provider_id, "provider-1")
        self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.ROUTING)
        self.assertTrue(result.run.stages[-1].success)
        self.assertEqual(result.run.stages[-1].reason, "selected_provider=provider-1")

    def test_no_eligible_provider_is_terminal_blocked_routing(self):
        run, task, registry, profiles, health, quota = self._fixture(with_provider=False)
        result = SoftwareFactoryRoutingBoundary().route_task(
            run=run, task=task, request_id="request-1",
            requirements=self._requirements(), registry=registry, profiles=profiles,
            health=health, quota=quota,
        )
        self.assertFalse(result.routable)
        self.assertEqual(result.blocked_reason, "no_eligible_provider")
        self.assertEqual(result.run.terminal_status, SoftwareFactoryTerminalStatus.BLOCKED)

    def test_task_identity_mismatch_is_rejected(self):
        run, task, registry, profiles, health, quota = self._fixture()
        other = Task(
            id="task-2", mission_id=task.mission_id, project_id=task.project_id,
            title="Other", description="Other", acceptance_criteria=("tests pass",),
        )
        with self.assertRaises(ValueError):
            SoftwareFactoryRoutingBoundary().route_task(
                run=run, task=other, request_id="request-1",
                requirements=self._requirements("task-2"), registry=registry,
                profiles=profiles, health=health, quota=quota,
            )

    def test_requirements_identity_mismatch_is_rejected(self):
        run, task, registry, profiles, health, quota = self._fixture()
        with self.assertRaises(ValueError):
            SoftwareFactoryRoutingBoundary().route_task(
                run=run, task=task, request_id="request-1",
                requirements=self._requirements("other-task"), registry=registry,
                profiles=profiles, health=health, quota=quota,
            )

    def test_existing_routing_stage_cannot_be_repeated(self):
        run, task, registry, profiles, health, quota = self._fixture()
        boundary = SoftwareFactoryRoutingBoundary()
        first = boundary.route_task(
            run=run, task=task, request_id="request-1",
            requirements=self._requirements(), registry=registry, profiles=profiles,
            health=health, quota=quota,
        )
        with self.assertRaises(ValueError):
            boundary.route_task(
                run=first.run, task=task, request_id="request-1",
                requirements=self._requirements(), registry=registry, profiles=profiles,
                health=health, quota=quota,
            )

    def test_routing_outcome_identity_is_preserved(self):
        run, task, registry, profiles, health, quota = self._fixture()
        result = SoftwareFactoryRoutingBoundary().route_task(
            run=run, task=task, request_id="request-1",
            requirements=self._requirements(), registry=registry, profiles=profiles,
            health=health, quota=quota,
        )
        self.assertEqual(result.outcome.request_id, "request-1")
        self.assertEqual(result.outcome.task_id, task.id)
        self.assertEqual(result.outcome.session.provider_id, "provider-1")

    def test_terminal_blocked_run_rejects_followup_routing(self):
        run, task, registry, profiles, health, quota = self._fixture(with_provider=False)
        result = SoftwareFactoryRoutingBoundary().route_task(
            run=run, task=task, request_id="request-1",
            requirements=self._requirements(), registry=registry, profiles=profiles,
            health=health, quota=quota,
        )
        with self.assertRaises(ValueError):
            SoftwareFactoryRoutingBoundary().route_task(
                run=result.run, task=task, request_id="request-1",
                requirements=self._requirements(), registry=registry, profiles=profiles,
                health=health, quota=quota,
            )


if __name__ == "__main__":
    unittest.main()
