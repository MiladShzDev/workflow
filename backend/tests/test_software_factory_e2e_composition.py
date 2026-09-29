import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import SoftwareFactoryStage
from agent.domain.software_factory_action_execution import SoftwareFactoryActionExecutionBoundary
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_e2e_composition import SoftwareFactoryE2ECompositionBoundary
from agent.domain.software_factory_project_lifecycle import SoftwareFactoryProjectLifecycleBoundary
from agent.domain.software_factory_verification import SoftwareFactoryVerificationBoundary
from agent.domain.software_factory_diagnosis import SoftwareFactoryDiagnosisBoundary
from agent.domain.software_factory_recovery import SoftwareFactoryRecoveryBoundary
from agent.domain.diagnosis import DiagnosisEngine
from agent.domain.recovery import RecoveryManager
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.verification import VerificationEngine, VerificationEvidence
from agent.filesystem import FileSystemManager
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer, ProjectOperationResult
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.orchestration import ProviderOrchestrationPolicy
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.workspace import WorkspaceManager


class FakeBridge:
    async def execute(self, provider_name, prompt, request_id):
        return {"success": True, "actions": [{"action": "factory_action"}]}

    async def cancel(self, request_id):
        return True


class FakeAction(Action):
    name = "factory_action"

    def execute(self, request: ActionRequest) -> ActionResult:
        return ActionResult(success=True, message="action_ok")


class SoftwareFactoryE2ECompositionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _fixture(self):
        mission = Mission(
            "mission-1", "project-1", "Build", "Build a project", ("tests pass",)
        )
        project = Project("project-1", "Demo", "workspace-1")
        task = Task(
            "task-1",
            mission.id,
            project.id,
            "Implement",
            "Implement the feature",
            ("tests pass",),
            status=TaskStatus.READY,
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1", mission=mission, project=project, tasks=(task,)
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

        action_registry = ActionRegistry()
        action_registry.register(FakeAction())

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
        composer.execute = lambda state, operation, operation_id, timeout=120: ProjectOperationResult(
            operation=operation,
            operation_id=operation_id,
            state=ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            action_result=ActionResult(success=True, message="tests_passed"),
        )

        workspace = WorkspaceManager()
        root = Path(tempfile.mkdtemp())
        workspace.set_workspace(str(root))
        (root / "report.xml").write_text("report", encoding="utf-8")
        artifact_manager = ArtifactManager(
            ProjectLifecycleIdentity(project.id, project.workspace_id),
            FileSystemManager(workspace),
        )

        boundary = SoftwareFactoryE2ECompositionBoundary(
            action_execution=SoftwareFactoryActionExecutionBoundary(
                ActionExecutor(action_registry)
            ),
            project_lifecycle=SoftwareFactoryProjectLifecycleBoundary(composer),
            verification=SoftwareFactoryVerificationBoundary(VerificationEngine()),
            diagnosis=SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()),
            recovery=SoftwareFactoryRecoveryBoundary(
                RecoveryManager(), RecoveryIntegrationBoundary()
            ),
            artifact=SoftwareFactoryArtifactBoundary(artifact_manager),
        )
        return (
            boundary,
            mission,
            project,
            plan,
            task,
            requirements,
            registry,
            profiles,
            root,
        )

    async def test_success_traverses_existing_boundaries_once(self):
        (
            boundary,
            mission,
            project,
            plan,
            task,
            requirements,
            registry,
            profiles,
            _,
        ) = await self._fixture()

        result = await boundary.run_task(
            run_id="run-1",
            mission=mission,
            project=project,
            project_plan=plan,
            task=task,
            request_id="request-1",
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            prompt="Implement",
            bridge=FakeBridge(),
            lifecycle_state=ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            lifecycle_operation=ProjectLifecycleOperation.TEST,
            operation_id="operation-1",
            evidence=(),
            operation_criteria=("tests pass",),
            artifact_id="report-1",
            artifact_kind=ProjectArtifactKind.TEST_REPORT,
            artifact_relative_path="report.xml",
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=1, max_failover_transitions=0
            ),
            now=datetime(2026, 9, 20, tzinfo=timezone.utc),
        )

        self.assertEqual(
            tuple(stage.stage for stage in result.run.stages),
            (
                SoftwareFactoryStage.MISSION,
                SoftwareFactoryStage.PROJECT,
                SoftwareFactoryStage.TASK_GRAPH,
                SoftwareFactoryStage.ROUTING,
                SoftwareFactoryStage.PROVIDER_EXECUTION,
                SoftwareFactoryStage.ACTION_EXECUTION,
                SoftwareFactoryStage.PROJECT_LIFECYCLE,
                SoftwareFactoryStage.VERIFICATION,
                SoftwareFactoryStage.ARTIFACT,
                SoftwareFactoryStage.COMPLETION,
            ),
        )
        self.assertIsNotNone(result.completion)
        self.assertEqual(
            result.verification.verification.evidence[0].source,
            "project_lifecycle.test.result",
        )
        self.assertTrue(result.verification.verification.evidence[0].satisfied)
        self.assertIsNone(result.diagnosis)
        self.assertIsNone(result.recovery)
        self.assertEqual(result.run.terminal_status.value, "completed")

    async def test_recoverable_verification_stops_after_recovery_without_restart(self):
        (
            boundary,
            mission,
            project,
            plan,
            task,
            requirements,
            registry,
            profiles,
            _,
        ) = await self._fixture()

        result = await boundary.run_task(
            run_id="run-2",
            mission=mission,
            project=project,
            project_plan=plan,
            task=task,
            request_id="request-2",
            requirements=requirements,
            registry=registry,
            profiles=profiles,
            health=ProviderHealthTracker(),
            quota=ProviderQuotaTracker(),
            prompt="Implement",
            bridge=FakeBridge(),
            lifecycle_state=ProjectLifecycleState(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            lifecycle_operation=ProjectLifecycleOperation.TEST,
            operation_id="operation-2",
            evidence=(VerificationEvidence("tests pass", False, "test-run", "failed"),),
            artifact_id="report-2",
            artifact_kind=ProjectArtifactKind.TEST_REPORT,
            artifact_relative_path="report.xml",
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=1, max_failover_transitions=0
            ),
            now=datetime(2026, 9, 20, tzinfo=timezone.utc),
            next_attempt_index=1,
        )

        self.assertEqual(result.run.stages[-1].stage, SoftwareFactoryStage.RECOVERY)
        self.assertTrue(result.run.stages[-1].success)
        self.assertIsNotNone(result.diagnosis)
        self.assertIsNotNone(result.recovery)
        self.assertIsNone(result.artifact)
        self.assertIsNone(result.completion)
        self.assertEqual(
            tuple(stage.stage for stage in result.run.stages).count(
                SoftwareFactoryStage.PROVIDER_EXECUTION
            ),
            1,
        )
        self.assertEqual(
            tuple(stage.stage for stage in result.run.stages).count(
                SoftwareFactoryStage.VERIFICATION
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main()
