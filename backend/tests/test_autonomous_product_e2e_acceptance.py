from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.domain.autonomous_product_e2e_acceptance import AutonomousProductE2EAcceptanceBoundary
from agent.domain.intake import MissionIntakeRequest
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.software_factory_action_execution import SoftwareFactoryActionExecutionBoundary
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_e2e_composition import SoftwareFactoryE2ECompositionBoundary
from agent.domain.software_factory_project_lifecycle import SoftwareFactoryProjectLifecycleBoundary
from agent.domain.software_factory_mission_e2e_composition import SoftwareFactoryMissionE2ECompositionBoundary
from agent.domain.software_factory_taskgraph_e2e_composition import SoftwareFactoryTaskGraphE2ECompositionBoundary
from agent.domain.software_factory_verification import SoftwareFactoryVerificationBoundary
from agent.domain.software_factory_diagnosis import SoftwareFactoryDiagnosisBoundary
from agent.domain.software_factory_recovery import SoftwareFactoryRecoveryBoundary
from agent.domain.diagnosis import DiagnosisEngine
from agent.domain.recovery import RecoveryManager
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.verification import VerificationEngine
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
from agent.providers.runtime import ProviderExecutionBridge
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


class AutonomousProductE2EAcceptanceBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def _boundary(self):
        registry = ProviderRegistry()
        registry.add(ProviderDefinition("provider-1", "Provider One", ProviderType.API, enabled=True))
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
        action_registry = ActionRegistry()
        action_registry.register(FakeAction())
        action_execution = SoftwareFactoryActionExecutionBoundary(ActionExecutor(action_registry))

        workspace = WorkspaceManager()
        root = Path(tempfile.mkdtemp())
        workspace.set_workspace(str(root))
        (root / "report.xml").write_text("report", encoding="utf-8")
        composer = ProjectLifecycleComposer(
            ProjectLifecycleExecutor(
                ActionExecutor(ActionRegistry()),
                ProcessManager(),
                ProjectLifecycleCheckpointStore(Path(workspace_path) / "checkpoints.json"),
            ),
            ProjectLifecycleCheckpointStore(Path(tempfile.mkdtemp()) / "checkpoints.json"),
            ProjectVerificationIntegrator(),
        )
        composer.execute = lambda state, operation, operation_id, timeout=120: ProjectOperationResult(
            operation=operation,
            operation_id=operation_id,
            state=ProjectLifecycleState(
                ProjectLifecycleIdentity(state.identity.project_id, state.identity.workspace_id),
                ProjectLifecycleStage.READY,
            ),
            action_result=ActionResult(success=True, message="tests_passed"),
        )

        def mission_execution_factory(mission, project, project_plan):
            artifact_manager = ArtifactManager(
                ProjectLifecycleIdentity(project.id, project.workspace_id),
                workspace_filesystem,
            )
            task_execution = SoftwareFactoryE2ECompositionBoundary(
                action_execution=action_execution,
                project_lifecycle=SoftwareFactoryProjectLifecycleBoundary(composer),
                verification=SoftwareFactoryVerificationBoundary(VerificationEngine()),
                diagnosis=SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()),
                recovery=SoftwareFactoryRecoveryBoundary(RecoveryManager(), RecoveryIntegrationBoundary()),
                artifact=SoftwareFactoryArtifactBoundary(artifact_manager),
            )
            return SoftwareFactoryMissionE2ECompositionBoundary(
                task_graph_execution=SoftwareFactoryTaskGraphE2ECompositionBoundary(task_execution=task_execution)
            )

        workspace_filesystem = FileSystemManager(workspace)
        boundary = AutonomousProductE2EAcceptanceBoundary(
            mission_execution_factory=mission_execution_factory
        )

        def task_input(task):
            return {
                "request_id": "request-e2e",
                "requirements": TaskRoutingRequirements(task.id, ("coding",), "text"),
                "registry": registry,
                "profiles": profiles,
                "health": ProviderHealthTracker(),
                "quota": ProviderQuotaTracker(),
                "prompt": task.description,
                "bridge": FakeBridge(),
                "lifecycle_state": ProjectLifecycleState(
                    ProjectLifecycleIdentity(task.project_id, task.project_id.replace("project-local-", "workspace-local-")),
                    ProjectLifecycleStage.READY,
                ),
                "lifecycle_operation": ProjectLifecycleOperation.TEST,
                "operation_id": f"operation-{task.id}",
                "evidence": (),
                "operation_criteria": task.acceptance_criteria,
                "artifact_id": f"artifact-{task.id}",
                "artifact_kind": ProjectArtifactKind.TEST_REPORT,
                "artifact_relative_path": "report.xml",
                "orchestration_policy": ProviderOrchestrationPolicy(
                    max_provider_attempts=1, max_failover_transitions=0
                ),
                "now": __import__("datetime").datetime(2026, 9, 22),
            }

        return boundary, task_input

    async def test_representative_user_intent_reaches_terminal_acceptance(self):
        boundary, task_input = await self._boundary()
        result = await boundary.accept(
            request=MissionIntakeRequest(
                request_id="request-e2e",
                text="mission: Build a demo acceptance: tests pass",
                locale="en",
            ),
            task_input_factory=task_input,
            run_id_prefix="acceptance",
        )
        self.assertIsNotNone(result.execution.finalization)
        self.assertEqual(result.execution.task_ids, ("task-local-079df6b7d2ce6230",))
        self.assertEqual(
            result.execution.finalization.mission.id,
            result.execution.task_graph_result.bootstrap.run.mission.id,
        )

    async def test_ambiguous_intent_is_not_accepted(self):
        boundary, task_input = await self._boundary()
        with self.assertRaises(ValueError):
            await boundary.accept(
                request=MissionIntakeRequest(
                    request_id="request-ambiguous",
                    text="Build a demo",
                    locale="en",
                ),
                task_input_factory=task_input,
                run_id_prefix="acceptance",
            )


if __name__ == "__main__":
    unittest.main()
