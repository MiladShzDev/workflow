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
from agent.domain.software_factory_verification import (
    SoftwareFactoryVerificationBoundary,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationEvidence,
    VerificationStatus,
)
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
    async def execute(self, provider_name, prompt, request_id):
        return {"success": True, "actions": [{"action": "factory_action"}]}

    async def cancel(self, request_id):
        return True


class FakeAction(Action):
    name = "factory_action"

    def execute(self, request: ActionRequest) -> ActionResult:
        return ActionResult(success=True, message="action_ok")


class RecordingVerificationEngine(VerificationEngine):
    def __init__(self):
        self.calls = []

    def verify(self, task, verification):
        self.calls.append((task, verification))
        return super().verify(task, verification)


class SoftwareFactoryVerificationBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _fixture(self, lifecycle_success=True):
        mission = Mission("mission-1", "project-1", "Build", "Build a project", ("tests pass",))
        project = Project("project-1", "Demo", "workspace-1")
        task = Task(
            "task-1", mission.id, project.id, "Implement", "Implement the feature",
            ("tests pass",), status=TaskStatus.READY
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1", mission=mission, project=project, tasks=(task,)
        )
        run = SoftwareFactoryRun(
            "run-1", mission, project, plan,
            (
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.MISSION, mission.id, project.id, None, True
                ),
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.PROJECT, mission.id, project.id, None, True
                ),
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.TASK_GRAPH, mission.id, project.id, task.id, True
                ),
            ),
        )
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                "provider-1", "Provider One", ProviderType.API, enabled=True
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
        requirements = TaskRoutingRequirements(task.id, ("coding",), "text")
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
            bridge=FakeBridge(),
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=1, max_failover_transitions=0
            ),
        )
        action_registry = ActionRegistry()
        action_registry.register(FakeAction())
        action_execution = SoftwareFactoryActionExecutionBoundary(
            ActionExecutor(action_registry)
        ).execute_task(provider_execution=provider_execution)

        executor = ProjectLifecycleExecutor(
            ActionExecutor(ActionRegistry()),
            ProcessManager(),
            ProjectLifecycleCheckpointStore(
                Path(tempfile.mkdtemp()) / "executor-checkpoints.json"
            ),
        )
        composer = ProjectLifecycleComposer(
            executor,
            ProjectLifecycleCheckpointStore(
                Path(tempfile.mkdtemp()) / "checkpoints.json"
            ),
            ProjectVerificationIntegrator(),
        )
        composer.execute = Mock(
            return_value=ProjectOperationResult(
                operation=ProjectLifecycleOperation.TEST,
                operation_id=task.id,
                state=ProjectLifecycleState(
                    ProjectLifecycleIdentity(project.id, project.workspace_id),
                    ProjectLifecycleStage.READY
                    if lifecycle_success
                    else ProjectLifecycleStage.FAILED,
                ),
                action_result=ActionResult(
                    success=lifecycle_success,
                    message="tests_passed" if lifecycle_success else "tests_failed",
                ),
            )
        )
        lifecycle = SoftwareFactoryProjectLifecycleBoundary(
            composer
        ).execute_operation(
            action_execution=action_execution,
            task=task,
            lifecycle_state=ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            operation=ProjectLifecycleOperation.TEST,
            operation_id=task.id,
        )
        return project, task, lifecycle

    async def test_verified_lifecycle_appends_verification_stage(self):
        project, task, lifecycle = await self._fixture()
        result = SoftwareFactoryVerificationBoundary(
            VerificationEngine()
        ).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=(
                VerificationEvidence("tests pass", True, "test-run", "passed"),
            ),
        )
        self.assertEqual(result.verification.status, VerificationStatus.VERIFIED)
        self.assertTrue(result.run.stages[-1].success)
        self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.VERIFICATION)
        self.assertIsNone(result.run.terminal_status)

    async def test_acceptance_criteria_and_identity_are_preserved(self):
        project, task, lifecycle = await self._fixture()
        evidence = (VerificationEvidence("tests pass", True, "test-run"),)
        result = SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
            lifecycle=lifecycle, task=task, evidence=evidence
        )
        self.assertEqual(result.verification.mission_id, task.mission_id)
        self.assertEqual(result.verification.project_id, project.id)
        self.assertEqual(result.verification.task_id, task.id)
        self.assertEqual(result.verification.acceptance_criteria, task.acceptance_criteria)
        self.assertEqual(result.verification.evidence, evidence)

    async def test_failed_criterion_is_terminal_failed(self):
        _, task, lifecycle = await self._fixture()
        result = SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=(VerificationEvidence("tests pass", False, "test-run", "failed"),),
        )
        self.assertEqual(result.verification.status, VerificationStatus.FAILED)
        self.assertFalse(result.run.stages[-1].success)
        self.assertTrue(result.run.stages[-1].recoverable)
        self.assertIsNone(result.run.stages[-1].terminal_status)
        self.assertIsNone(result.run.terminal_status)
        recovery_run = result.run.append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.RECOVERY,
                task.mission_id,
                task.project_id,
                task.id,
                True,
            )
        )
        self.assertEqual(recovery_run.stages[-1].stage, SoftwareFactoryStage.RECOVERY)

    async def test_incomplete_evidence_is_terminal_blocked(self):
        _, task, lifecycle = await self._fixture()
        blocked_task = Task(
            task.id, task.mission_id, task.project_id, task.title, task.description,
            ("tests pass", "lint passes"), status=task.status
        )
        mismatch_result = SoftwareFactoryVerificationBoundary(
            VerificationEngine()
        ).verify_task(
            lifecycle=lifecycle,
            task=blocked_task,
            evidence=(VerificationEvidence("tests pass", True, "test-run"),),
        )
        self.assertEqual(mismatch_result.verification.status, VerificationStatus.BLOCKED)
        self.assertFalse(mismatch_result.run.stages[-1].success)
        self.assertEqual(
            mismatch_result.run.terminal_status,
            SoftwareFactoryTerminalStatus.BLOCKED,
        )

        result = SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=(),
        )
        self.assertEqual(result.verification.status, VerificationStatus.BLOCKED)
        self.assertFalse(result.run.stages[-1].success)
        self.assertEqual(result.run.terminal_status, SoftwareFactoryTerminalStatus.BLOCKED)

    async def test_failed_verification_is_recoverable_but_blocked_verification_is_terminal(self):
        _, task, lifecycle = await self._fixture()
        failed = SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=(VerificationEvidence("tests pass", False, "test-run", "failed"),),
        )
        self.assertFalse(failed.run.is_terminal())
        self.assertTrue(failed.run.stages[-1].recoverable)
        blocked = SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=(),
        )
        self.assertTrue(blocked.run.is_terminal())
        self.assertFalse(blocked.run.stages[-1].recoverable)

    async def test_failed_lifecycle_cannot_advance(self):
        _, task, lifecycle = await self._fixture(lifecycle_success=False)
        with self.assertRaises(ValueError):
            SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
                lifecycle=lifecycle,
                task=task,
                evidence=(VerificationEvidence("tests pass", True, "test-run"),),
            )

    async def test_terminal_run_cannot_verify(self):
        _, task, lifecycle = await self._fixture()
        terminal_run = SoftwareFactoryRun(
            run_id=lifecycle.run.run_id,
            mission=lifecycle.run.mission,
            project=lifecycle.run.project,
            project_plan=lifecycle.run.project_plan,
            stages=lifecycle.run.stages[:-1] + (
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.PROJECT_LIFECYCLE,
                    task.mission_id,
                    task.project_id,
                    task.id,
                    False,
                    SoftwareFactoryTerminalStatus.FAILED,
                    "lifecycle_failed",
                ),
            ),
            artifacts=lifecycle.run.artifacts,
        )
        terminal_lifecycle = type(lifecycle)(
            run=terminal_run,
            task=task,
            action_execution=lifecycle.action_execution,
            operation=lifecycle.operation,
        )
        with self.assertRaises(ValueError):
            SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
                lifecycle=terminal_lifecycle,
                task=task,
                evidence=(VerificationEvidence("tests pass", True, "test-run"),),
            )

    async def test_engine_is_the_only_verification_authority(self):
        _, task, lifecycle = await self._fixture()
        engine = RecordingVerificationEngine()
        result = SoftwareFactoryVerificationBoundary(engine).verify_task(
            lifecycle=lifecycle,
            task=task,
            evidence=(VerificationEvidence("tests pass", True, "test-run"),),
        )
        self.assertEqual(len(engine.calls), 1)
        self.assertIs(engine.calls[0][0], task)
        self.assertEqual(result.verification.status, VerificationStatus.VERIFIED)

    async def test_identity_mismatch_is_rejected_before_engine(self):
        _, task, lifecycle = await self._fixture()
        other_task = Task(
            "other-task", task.mission_id, task.project_id, task.title,
            task.description, task.acceptance_criteria, status=task.status
        )
        engine = RecordingVerificationEngine()
        with self.assertRaises(ValueError):
            SoftwareFactoryVerificationBoundary(engine).verify_task(
                lifecycle=lifecycle,
                task=other_task,
                evidence=(VerificationEvidence("tests pass", True, "test-run"),),
            )
        self.assertEqual(engine.calls, [])

    async def test_malformed_evidence_is_rejected_fail_closed(self):
        _, task, lifecycle = await self._fixture()
        with self.assertRaises(ValueError):
            VerificationEvidence("tests pass", True, "", "malformed")
        with self.assertRaises(ValueError):
            SoftwareFactoryVerificationBoundary(VerificationEngine()).verify_task(
                lifecycle=lifecycle,
                task=task,
                evidence=(object(),),
            )


if __name__ == "__main__":
    unittest.main()
