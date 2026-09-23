from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.domain.intelligence import IntelligenceBoundary, IntelligenceDecisionKind, IntelligenceRequest
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.intake import MissionIntakeRequest
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.models import TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskExecutor,
    ProjectTaskVerificationResult,
    ProjectTaskVerifier,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.recovery import RecoveryPolicy
from agent.domain.verification import VerificationEngine, VerificationEvidence, VerificationInput
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager


class ConstructProductArtifactAction(Action):
    name = "construct_product_artifact"

    def __init__(self, workspace_root: Path) -> None:
        self._workspace_root = workspace_root

    def execute(self, request: ActionRequest) -> ActionResult:
        target = self._workspace_root / request.parameters["relative_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(request.parameters["content"], encoding="utf-8")
        return ActionResult(
            success=True,
            message="product_artifact_created",
            data={"relative_path": request.parameters["relative_path"]},
        )


class RealProductTaskExecutor:
    def __init__(self, action_executor: ActionExecutor) -> None:
        self._action_executor = action_executor
        self.calls: list[tuple[str, ProjectExecutableOperationKind, str | None]] = []

    async def execute(self, *, task, operation: ProjectExecutableOperation, routing) -> ProjectTaskExecutionResult:
        self.calls.append((task.id, operation.kind, routing.selected_provider_id))
        result = self._action_executor.execute(
            ActionRequest(
                name="construct_product_artifact",
                parameters={
                    "relative_path": "product/output.txt",
                    "content": "phase21-real-product",
                },
            )
        )
        if not result.success:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, result.message)
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)


class WorkspaceBackedVerifier:
    def __init__(self, workspace_root: Path) -> None:
        self._workspace_root = workspace_root
        self._engine = VerificationEngine()
        self.calls: list[str] = []

    async def verify(self, *, task, operation, execution) -> ProjectTaskVerificationResult:
        self.calls.append(task.id)
        artifact = self._workspace_root / "product/output.txt"
        evidence = VerificationEvidence(
            criterion=task.acceptance_criteria[0],
            satisfied=artifact.is_file() and artifact.read_text(encoding="utf-8") == "phase21-real-product",
            source="workspace.product.output",
            detail=str(artifact.relative_to(self._workspace_root)),
        )
        result = self._engine.verify(
            task,
            VerificationInput.from_task(task, (evidence,)),
        )
        if result.status.value == "verified":
            return ProjectTaskVerificationResult(
                ProjectExecutionVerificationStatus.VERIFIED,
                verification=result,
            )
        return ProjectTaskVerificationResult(
            ProjectExecutionVerificationStatus.FAILED,
            reason=result.terminal_reason,
            verification=result,
        )


class Phase21RealProductConstructionAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_product_construction_uses_phase21_execution_loop_end_to_end(self):
        request = MissionIntakeRequest(
            request_id="phase21-10-request",
            text="mission: Build a demo acceptance: tests pass",
            locale="en",
        )
        decision = IntelligenceBoundary.decide(
            intelligence=DeterministicLocalIntelligenceRuntime(),
            request=IntelligenceRequest(
                request_id=request.request_id,
                intent=request,
            ),
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.PROPOSE)

        plan = MissionProjectPlanMaterializationBoundary.materialize(
            proposal=decision.proposal,
        )
        self.assertEqual(plan.mission.project_id, plan.project.id)
        self.assertEqual(plan.task_graph.project_id, plan.project.id)
        self.assertTrue(plan.task_graph.tasks)

        task = plan.task_graph.tasks[0]
        execution_model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(
                ProjectPhase(
                    id="phase-21-10",
                    order=1,
                    batch_ids=("batch-21-10",),
                ),
            ),
            batches=(
                ProjectBatch(
                    id="batch-21-10",
                    phase_id="phase-21-10",
                    order=1,
                    task_ids=(task.id,),
                ),
            ),
        )

        with tempfile.TemporaryDirectory() as directory:
            project_workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            workspace_root = project_workspace.root_path

            operation_binding = ProjectExecutableOperationBinding.from_model(
                model=execution_model,
                workspace_id=plan.project.workspace_id,
                operation_kinds={
                    task.id: ProjectExecutableOperationKind.ACTION_EXECUTION,
                },
            )
            routing_requirements = ProjectTaskRoutingRequirements.from_model(
                model=execution_model,
                workspace_id=plan.project.workspace_id,
                requirements={
                    task.id: TaskRoutingRequirements(
                        task_id=task.id,
                        required_capabilities=("coding",),
                        modality="text",
                    ),
                },
            )

            registry = ProviderRegistry()
            registry.add(
                ProviderDefinition(
                    id="phase21-10-provider",
                    display_name="Phase 21.10 deterministic provider",
                    provider_type=ProviderType.WEB,
                    enabled=True,
                )
            )
            profiles = {
                "phase21-10-provider": CapabilityProfile(
                    provider_id="phase21-10-provider",
                    capabilities=("coding",),
                    specialization_confidence={"coding": 1.0},
                    modalities=("text",),
                    context_capacity=10000,
                    reliability=1.0,
                    latency_p50_ms=1.0,
                    evidence_count=1,
                )
            }

            action_registry = ActionRegistry()
            action_registry.register(ConstructProductArtifactAction(workspace_root))
            executor = RealProductTaskExecutor(ActionExecutor(action_registry))
            verifier = WorkspaceBackedVerifier(workspace_root)

            state_store = ProjectExecutionStateStore(project_workspace)
            result = await ProjectExecutionLoop().run(
                model=execution_model,
                workspace_id=plan.project.workspace_id,
                operation_binding=operation_binding,
                routing_requirements=routing_requirements,
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=ProviderHealthTracker(),
                quota=ProviderQuotaTracker(),
                executor=executor,
                verifier=verifier,
                request_id_prefix="phase21-10-run",
                recovery_policy=RecoveryPolicy(),
            )

            persisted = state_store.load()
            artifact = workspace_root / "product/output.txt"
            artifact_exists = artifact.is_file()
            artifact_content = artifact.read_text(encoding="utf-8") if artifact_exists else None

        self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
        self.assertEqual(
            result.state.verification_status,
            ProjectExecutionVerificationStatus.VERIFIED,
        )
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.status, ProjectExecutionStatus.COMPLETED)
        self.assertEqual(
            persisted.verification_status,
            ProjectExecutionVerificationStatus.VERIFIED,
        )
        self.assertTrue(artifact_exists)
        self.assertEqual(artifact_content, "phase21-real-product")
        self.assertEqual(
            executor.calls,
            [(task.id, ProjectExecutableOperationKind.ACTION_EXECUTION, "phase21-10-provider")],
        )
        self.assertEqual(verifier.calls, [task.id])
        self.assertEqual(result.state.project_id, plan.project.id)
        self.assertEqual(result.state.plan_id, plan.plan_id)
        self.assertEqual(result.state.workspace_id, plan.project.workspace_id)
        self.assertEqual(result.state.task_state(task.id).status, TaskStatus.COMPLETED)
        self.assertEqual(
            result.state.task_state(task.id).verification_status,
            ProjectExecutionVerificationStatus.VERIFIED,
        )
        self.assertEqual(result.recovery_events[-1].status.value, "completed")


if __name__ == "__main__":
    unittest.main()
