from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.domain.models import Mission, MissionStatus, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.software_factory import SoftwareFactoryStage
from agent.domain.software_factory_action_execution import SoftwareFactoryActionExecutionBoundary
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_diagnosis import SoftwareFactoryDiagnosisBoundary
from agent.domain.software_factory_e2e_composition import SoftwareFactoryE2ECompositionBoundary
from agent.domain.software_factory_mission_e2e_composition import SoftwareFactoryMissionE2ECompositionBoundary
from agent.domain.software_factory_recovery import SoftwareFactoryRecoveryBoundary
from agent.domain.software_factory_taskgraph_e2e_composition import SoftwareFactoryTaskGraphE2ECompositionBoundary
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionBoundary,
)
from agent.domain.software_factory_project_lifecycle import SoftwareFactoryProjectLifecycleBoundary
from agent.domain.software_factory_verification import SoftwareFactoryVerificationBoundary
from agent.domain.diagnosis import DiagnosisEngine
from agent.domain.recovery import RecoveryManager
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.verification import VerificationEngine
from agent.filesystem import FileSystemManager
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_composer import (
    ProjectLifecycleComposer,
    ProjectOperationResult,
)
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
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationEntryPoint,
    SoftwareFactoryApplicationIntegrationBoundary,
)
from agent.runtime.software_factory_application_adapter import (
    SoftwareFactoryApplicationInvocationAdapter,
)
from agent.runtime.software_factory_application_caller import SoftwareFactoryApplicationCaller
from agent.runtime.software_factory_application_invocation import (
    SoftwareFactoryApplicationInvocationBoundary,
)
from agent.runtime.software_factory_application_preparation import (
    SoftwareFactoryApplicationPreparationBoundary,
)
from agent.runtime.software_factory_application_preparation_invocation import (
    SoftwareFactoryApplicationPreparationInvocationBoundary,
)
from agent.runtime.software_factory_application_submission import (
    SoftwareFactoryApplicationSubmissionBoundary,
)
from agent.runtime.software_factory_application_task_input_binding import (
    SoftwareFactoryApplicationTaskInputBindingBoundary,
)
from agent.runtime.software_factory_application_use_case import SoftwareFactoryApplicationUseCase
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeBoundary
from agent.workspace import WorkspaceManager


class _FakeBridge:
    async def execute(self, provider_name, prompt, request_id):
        return {"success": True, "actions": [{"action": "factory_action"}]}

    async def cancel(self, request_id):
        return True


class _FailingBridge:
    async def execute(self, provider_name, prompt, request_id):
        return {"success": False}

    async def cancel(self, request_id):
        return True


class _FakeAction(Action):
    name = "factory_action"

    def execute(self, request: ActionRequest) -> ActionResult:
        return ActionResult(success=True, message="action_ok")


class SoftwareFactoryApplicationE2EAcceptanceTests(unittest.IsolatedAsyncioTestCase):
    def _build_project_e2e(self, mission, project, project_plan):
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                "provider-1",
                "Provider One",
                ProviderType.API,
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
            project_plan.task_graph.task_ids[0],
            ("coding",),
            "text",
        )

        action_registry = ActionRegistry()
        action_registry.register(_FakeAction())

        checkpoint_store = ProjectLifecycleCheckpointStore(
            Path(tempfile.mkdtemp()) / "checkpoints.json"
        )
        executor = ProjectLifecycleExecutor(
            ActionExecutor(ActionRegistry()),
            ProcessManager(),
            checkpoint_store,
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

        task_execution = SoftwareFactoryE2ECompositionBoundary(
            action_execution=SoftwareFactoryActionExecutionBoundary(
                ActionExecutor(action_registry)
            ),
            project_lifecycle=SoftwareFactoryProjectLifecycleBoundary(composer),
            verification=SoftwareFactoryVerificationBoundary(VerificationEngine()),
            diagnosis=SoftwareFactoryDiagnosisBoundary(DiagnosisEngine()),
            recovery=SoftwareFactoryRecoveryBoundary(
                RecoveryManager(),
                RecoveryIntegrationBoundary(),
            ),
            artifact=SoftwareFactoryArtifactBoundary(artifact_manager),
        )
        task_graph = SoftwareFactoryTaskGraphE2ECompositionBoundary(
            task_execution=task_execution,
        )
        mission_e2e = SoftwareFactoryMissionE2ECompositionBoundary(
            task_graph_execution=task_graph,
        )
        project_e2e = SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=mission_e2e,
        )

        def task_inputs(task):
            return {
                "request_id": f"request:{task.id}",
                "requirements": TaskRoutingRequirements(
                    task.id,
                    requirements.required_capabilities,
                    requirements.modality,
                ),
                "registry": registry,
                "profiles": profiles,
                "health": ProviderHealthTracker(),
                "quota": ProviderQuotaTracker(),
                "prompt": task.description,
                "bridge": _FakeBridge(),
                "lifecycle_state": ProjectLifecycleState(
                    ProjectLifecycleIdentity(project.id, project.workspace_id),
                    ProjectLifecycleStage.READY,
                ),
                "lifecycle_operation": ProjectLifecycleOperation.TEST,
                "operation_id": f"operation:{task.id}",
                "evidence": (),
                "operation_criteria": ("tests pass",),
                "artifact_id": f"artifact:{task.id}",
                "artifact_kind": ProjectArtifactKind.TEST_REPORT,
                "artifact_relative_path": "report.xml",
                "orchestration_policy": ProviderOrchestrationPolicy(
                    max_provider_attempts=1,
                    max_failover_transitions=0,
                ),
                "now": datetime(2026, 9, 21, tzinfo=timezone.utc),
            }

        return project_e2e, task_inputs

    def _build_application(self, project_e2e):
        runtime = SoftwareFactoryRuntimeBoundary(project_e2e_factory=lambda **_: project_e2e)
        application = SoftwareFactoryApplicationIntegrationBoundary(runtime=runtime)
        entry_point = SoftwareFactoryApplicationEntryPoint(application=application)
        caller = SoftwareFactoryApplicationCaller(entry_point=entry_point)
        use_case = SoftwareFactoryApplicationUseCase(caller=caller)
        invocation = SoftwareFactoryApplicationInvocationBoundary(use_case=use_case)
        adapter = SoftwareFactoryApplicationInvocationAdapter(invocation=invocation)
        preparation = SoftwareFactoryApplicationPreparationBoundary()
        preparation_invocation = SoftwareFactoryApplicationPreparationInvocationBoundary(
            preparation=preparation,
            invocation_adapter=adapter,
        )
        return SoftwareFactoryApplicationSubmissionBoundary(
            preparation_invocation=preparation_invocation,
            task_input_binding=SoftwareFactoryApplicationTaskInputBindingBoundary(),
        )

    async def test_failed_provider_execution_never_reaches_completion(self):
        mission = Mission("mission-33-f", "project-33-f", "Build", "Build", ("tests pass",), status=MissionStatus.ACTIVE)
        project = Project("project-33-f", "Batch 33 failure", "workspace-33-f")
        task = Task("task-33-f", mission.id, project.id, "Run tests", "Run tests", ("tests pass",), status=TaskStatus.READY)
        plan = ProjectPlan.from_tasks(plan_id="plan-33-f", mission=mission, project=project, tasks=(task,))
        project_e2e, factory = self._build_project_e2e(mission, project, plan)

        def inputs(task):
            values = dict(factory(task))
            values["bridge"] = _FailingBridge()
            values["orchestration_policy"] = ProviderOrchestrationPolicy(
                max_provider_attempts=1, max_failover_transitions=0
            )
            return values

        result = await self._build_application(project_e2e).submit_project(
            run_id_prefix="batch33-f",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=inputs,
        )
        task_result = result.runtime.composition.mission_e2e.task_graph_result.task_results[0]
        self.assertEqual(task_result.run.terminal_status.value, "failed")
        self.assertEqual(task_result.run.stages[-1].stage, SoftwareFactoryStage.PROVIDER_EXECUTION)
        self.assertIsNone(task_result.completion)
        self.assertIsNone(task_result.artifact)

    async def test_blocked_routing_never_reaches_completion(self):
        mission = Mission("mission-33-b", "project-33-b", "Build", "Build", ("tests pass",), status=MissionStatus.ACTIVE)
        project = Project("project-33-b", "Batch 33 blocked", "workspace-33-b")
        task = Task("task-33-b", mission.id, project.id, "Run tests", "Run tests", ("tests pass",), status=TaskStatus.READY)
        plan = ProjectPlan.from_tasks(plan_id="plan-33-b", mission=mission, project=project, tasks=(task,))
        project_e2e, factory = self._build_project_e2e(mission, project, plan)

        def inputs(task):
            values = dict(factory(task))
            values["registry"] = ProviderRegistry()
            return values

        result = await self._build_application(project_e2e).submit_project(
            run_id_prefix="batch33-b",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=inputs,
        )
        task_result = result.runtime.composition.mission_e2e.task_graph_result.task_results[0]
        self.assertEqual(task_result.run.terminal_status.value, "blocked")
        self.assertEqual(task_result.run.stages[-1].stage, SoftwareFactoryStage.ROUTING)
        self.assertIsNone(task_result.completion)
        self.assertIsNone(task_result.artifact)

    async def test_recoverable_verification_does_not_false_complete(self):
        mission = Mission("mission-33-r", "project-33-r", "Build", "Build", ("tests pass",), status=MissionStatus.ACTIVE)
        project = Project("project-33-r", "Batch 33 recovery", "workspace-33-r")
        task = Task("task-33-r", mission.id, project.id, "Run tests", "Run tests", ("tests pass",), status=TaskStatus.READY)
        plan = ProjectPlan.from_tasks(plan_id="plan-33-r", mission=mission, project=project, tasks=(task,))
        project_e2e, factory = self._build_project_e2e(mission, project, plan)

        from agent.domain.verification import VerificationEvidence

        def recovery_inputs(task):
            values = dict(factory(task))
            values["evidence"] = (VerificationEvidence("tests pass", False, "external-test", "failed"),)
            values["operation_criteria"] = ()
            values["next_attempt_index"] = 1
            return values

        result = await self._build_application(project_e2e).submit_project(
            run_id_prefix="batch33-r",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=recovery_inputs,
        )
        task_result = result.runtime.composition.mission_e2e.task_graph_result.task_results[0]
        self.assertEqual(task_result.run.stages[-1].stage, SoftwareFactoryStage.RECOVERY)
        self.assertTrue(task_result.run.stages[-1].success)
        self.assertIsNotNone(task_result.diagnosis)
        self.assertIsNotNone(task_result.recovery)
        self.assertIsNone(task_result.artifact)
        self.assertIsNone(task_result.completion)

    async def test_submission_reaches_real_project_e2e_and_terminal_completion(self):
        mission = Mission(
            "mission-32",
            "project-32",
            "Build",
            "Build a project",
            ("tests pass",),
            status=MissionStatus.ACTIVE,
        )
        project = Project("project-32", "Batch 32", "workspace-32")
        task = Task(
            "task-32",
            mission.id,
            project.id,
            "Run tests",
            "Run the project tests",
            ("tests pass",),
            status=TaskStatus.READY,
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-32",
            mission=mission,
            project=project,
            tasks=(task,),
        )
        project_e2e, task_input_factory = self._build_project_e2e(
            mission,
            project,
            plan,
        )
        submission = self._build_application(project_e2e)

        result = await submission.submit_project(
            run_id_prefix="batch32",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=task_input_factory,
        )

        self.assertEqual(result.mission.id, mission.id)
        self.assertIs(result.mission, mission)
        self.assertIsNotNone(result.runtime.composition.mission_e2e.finalization)
        self.assertEqual(
            result.runtime.composition.mission_e2e.finalization.mission.status,
            MissionStatus.COMPLETED,
        )
        self.assertIs(result.runtime.composition.mission_e2e.task_graph_result.bootstrap.run.mission, mission)
        self.assertIs(result.project_plan, plan)
        self.assertEqual(result.task_ids, ("task-32",))
        self.assertEqual(
            tuple(stage.stage for stage in result.runtime.composition.mission_e2e.task_graph_result.task_results[0].run.stages),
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
        self.assertEqual(
            result.runtime.composition.mission_e2e.task_graph_result.task_results[0].run.terminal_status.value,
            "completed",
        )
        self.assertIsNotNone(
            result.runtime.composition.mission_e2e.task_graph_result.task_results[0].completion
        )


if __name__ == "__main__":
    unittest.main()
