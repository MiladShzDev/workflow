import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_action_execution import (
    SoftwareFactoryActionExecutionBoundary,
)
from agent.domain.software_factory_project_lifecycle import (
    SoftwareFactoryProjectLifecycleBoundary,
)
from agent.domain.software_factory_routing import SoftwareFactoryRoutingBoundary
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.orchestration import ProviderOrchestrationPolicy
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.providers.software_factory_execution import (
    SoftwareFactoryProviderExecutionBoundary,
)
from agent.project.project_lifecycle_composer import (
    ProjectLifecycleComposer,
    ProjectOperationResult,
)
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.process_manager import ProcessManager


class FakeBridge:
    def __init__(self, response):
        self.response = response

    async def execute(self, provider_name, prompt, request_id):
        return self.response

    async def cancel(self, request_id):
        return True


class FakeAction(Action):
    name = "factory_action"

    def execute(self, request: ActionRequest) -> ActionResult:
        return ActionResult(success=True, message="action_ok")


class SoftwareFactoryProjectLifecycleBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _fixture(self):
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
                SoftwareFactoryStageResult(SoftwareFactoryStage.MISSION, mission.id, project.id, None, True),
                SoftwareFactoryStageResult(SoftwareFactoryStage.PROJECT, mission.id, project.id, None, True),
                SoftwareFactoryStageResult(SoftwareFactoryStage.TASK_GRAPH, mission.id, project.id, task.id, True),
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
        provider_execution = await SoftwareFactoryProviderExecutionBoundary().execute_task(
            routing=routing,
            task=task,
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            prompt="Implement",
            bridge=FakeBridge({"success": True, "actions": [{"action": "factory_action"}]}),
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=1,
                max_failover_transitions=0,
            ),
        )
        action_registry = ActionRegistry()
        action_registry.register(FakeAction())
        action_execution = SoftwareFactoryActionExecutionBoundary(
            ActionExecutor(action_registry)
        ).execute_task(provider_execution=provider_execution)
        return mission, project, task, action_execution

    def _boundary(self, *, success: bool):
        executor = ProjectLifecycleExecutor(ActionExecutor(ActionRegistry()), ProcessManager())
        composer = ProjectLifecycleComposer(
            executor,
            ProjectLifecycleCheckpointStore(Path(tempfile.mkdtemp()) / "checkpoints.json"),
            ProjectVerificationIntegrator(),
        )
        composer.execute = Mock(
            return_value=ProjectOperationResult(
                operation=ProjectLifecycleOperation.TEST,
                operation_id="task-1",
                state=ProjectLifecycleState(
                    ProjectLifecycleIdentity("project-1", "workspace-1"),
                    ProjectLifecycleStage.READY if success else ProjectLifecycleStage.FAILED,
                ),
                action_result=ActionResult(
                    success=success,
                    message="tests_passed" if success else "tests_failed",
                ),
            )
        )
        return SoftwareFactoryProjectLifecycleBoundary(composer)

    async def test_success_appends_project_lifecycle_stage(self):
        _, project, task, action_execution = await self._fixture()
        result = self._boundary(success=True).execute_operation(
            action_execution=action_execution,
            task=task,
            lifecycle_state=ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            operation=ProjectLifecycleOperation.TEST,
            operation_id=task.id,
        )
        self.assertTrue(result.run.stages[-1].success)
        self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.PROJECT_LIFECYCLE)
        self.assertEqual(result.run.stages[-1].reason, "tests_passed")

    async def test_failed_operation_is_terminal(self):
        _, project, task, action_execution = await self._fixture()
        result = self._boundary(success=False).execute_operation(
            action_execution=action_execution,
            task=task,
            lifecycle_state=ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            operation=ProjectLifecycleOperation.TEST,
            operation_id=task.id,
        )
        self.assertFalse(result.run.stages[-1].success)
        self.assertEqual(result.run.terminal_status, SoftwareFactoryTerminalStatus.FAILED)

    async def test_non_ready_lifecycle_is_rejected(self):
        _, project, task, action_execution = await self._fixture()
        with self.assertRaises(ValueError):
            self._boundary(success=True).execute_operation(
                action_execution=action_execution,
                task=task,
                lifecycle_state=ProjectLifecycleState(
                    ProjectLifecycleIdentity(project.id, project.workspace_id),
                    ProjectLifecycleStage.BUILDING,
                    operation=ProjectLifecycleOperation.BUILD,
                    operation_id=task.id,
                ),
                operation=ProjectLifecycleOperation.TEST,
                operation_id=task.id,
            )

    async def test_failed_action_execution_cannot_advance(self):
        _, project, task, action_execution = await self._fixture()
        failed_run = action_execution.run.append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.ACTION_EXECUTION,
                project.id,
                project.id,
                task.id,
                False,
                SoftwareFactoryTerminalStatus.FAILED,
                "action_failed",
            )
        )
        failed = type(action_execution)(
            run=failed_run,
            task=task,
            provider_execution=action_execution.provider_execution,
            actions=action_execution.actions,
        )
        with self.assertRaises(ValueError):
            self._boundary(success=True).execute_operation(
                action_execution=failed,
                task=task,
                lifecycle_state=ProjectLifecycleState(
                    ProjectLifecycleIdentity(project.id, project.workspace_id),
                    ProjectLifecycleStage.READY,
                ),
                operation=ProjectLifecycleOperation.TEST,
                operation_id=task.id,
            )


if __name__ == "__main__":
    unittest.main()
