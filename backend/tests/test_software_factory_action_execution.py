import unittest
from datetime import datetime, timezone

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_action_execution import (
    SoftwareFactoryActionExecutionBoundary,
)
from agent.domain.software_factory_routing import SoftwareFactoryRoutingBoundary
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.providers.runtime import ProviderOrchestrationPolicy
from agent.providers.software_factory_execution import (
    SoftwareFactoryProviderExecutionBoundary,
)


class FakeBridge:
    def __init__(self, response):
        self.response = response

    async def execute(self, provider_name, prompt, request_id):
        return self.response

    async def cancel(self, request_id):
        return True


class FakeAction(Action):
    def __init__(self, name, *, success=True):
        self.name = name
        self.success = success
        self.executions = []

    def execute(self, request: ActionRequest) -> ActionResult:
        self.executions.append(request)
        return ActionResult(
            success=self.success,
            message="action_ok" if self.success else "action_failed",
            data={"name": request.name},
        )


class SoftwareFactoryActionExecutionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _factory_fixture(self, response):
        mission = Mission(
            id="mission-1",
            project_id="project-1",
            title="Build",
            objective="Build a project",
            acceptance_criteria=("tests pass",),
        )
        project = Project(
            id="project-1",
            name="Demo",
            workspace_id="workspace-1",
        )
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
        registry.add(
            ProviderDefinition(
                id="provider-1",
                display_name="Provider One",
                provider_type=ProviderType.API,
                enabled=True,
            )
        )
        profiles = {
            "provider-1": CapabilityProfile(
                provider_id="provider-1",
                capabilities=("coding",),
                specialization_confidence={"coding": 1.0},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.99,
                latency_p50_ms=100.0,
                evidence_count=1,
            )
        }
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
        provider_execution = await self._run_provider(
            routing=routing,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            response=response,
        )
        return provider_execution

    async def _run_provider(
        self,
        *,
        routing,
        task,
        requirements,
        registry,
        profiles,
        response,
    ):
        return await SoftwareFactoryProviderExecutionBoundary().execute_task(
            routing=routing,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            prompt="Implement the feature",
            bridge=FakeBridge(response),
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=1,
                max_failover_transitions=0,
            ),
        )

    def _executor(self, actions):
        registry = ActionRegistry()
        for action in actions:
            registry.register(action)
        return ActionExecutor(registry), actions

    async def test_provider_response_actions_cross_canonical_executor(self):
        provider_execution = await self._factory_fixture(
            {
                "success": True,
                "actions": [
                    {"action": "first_action"},
                    {"action": "second_action"},
                ],
            }
        )
        first = FakeAction("first_action")
        second = FakeAction("second_action")
        executor, _ = self._executor([first, second])

        result = SoftwareFactoryActionExecutionBoundary(
            executor
        ).execute_task(provider_execution=provider_execution)

        self.assertTrue(result.run.stages[-1].success)
        self.assertEqual(
            result.run.stages[-1].stage,
            SoftwareFactoryStage.ACTION_EXECUTION,
        )
        self.assertEqual(result.run.stages[-1].reason, "actions_executed=2")
        self.assertEqual(len(result.actions), 2)
        self.assertEqual(len(first.executions), 1)
        self.assertEqual(len(second.executions), 1)
        self.assertEqual(
            provider_execution.execution.response,
            {
                "success": True,
                "actions": [
                    {"action": "first_action"},
                    {"action": "second_action"},
                ],
            },
        )

    async def test_failed_action_stops_remaining_actions_and_is_terminal(self):
        provider_execution = await self._factory_fixture(
            {
                "success": True,
                "actions": [
                    {"action": "first_action"},
                    {"action": "second_action"},
                ],
            }
        )
        first = FakeAction("first_action", success=False)
        second = FakeAction("second_action", success=True)
        executor, _ = self._executor([first, second])

        result = SoftwareFactoryActionExecutionBoundary(
            executor
        ).execute_task(provider_execution=provider_execution)

        self.assertFalse(result.run.stages[-1].success)
        self.assertEqual(
            result.run.terminal_status,
            SoftwareFactoryTerminalStatus.FAILED,
        )
        self.assertEqual(result.run.stages[-1].reason, "action_failed")
        self.assertEqual(len(result.actions), 1)
        self.assertEqual(len(second.executions), 0)

    async def test_missing_actions_fails_closed(self):
        provider_execution = await self._factory_fixture(
            {"success": True, "text": "No executable action payload."}
        )
        executor, _ = self._executor([])

        result = SoftwareFactoryActionExecutionBoundary(
            executor
        ).execute_task(provider_execution=provider_execution)

        self.assertFalse(result.run.stages[-1].success)
        self.assertEqual(
            result.run.terminal_status,
            SoftwareFactoryTerminalStatus.FAILED,
        )
        self.assertEqual(result.run.stages[-1].reason, "no_actions_extracted")
        self.assertEqual(result.actions, ())

    async def test_terminal_provider_execution_cannot_execute_actions(self):
        provider_execution = await self._factory_fixture(
            {"success": False}
        )
        with self.assertRaises(ValueError):
            SoftwareFactoryActionExecutionBoundary(
                ActionExecutor(ActionRegistry())
            ).execute_task(provider_execution=provider_execution)


if __name__ == "__main__":
    unittest.main()
