from __future__ import annotations

from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskVerificationResult,
)
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_replan_composition import (
    ExistingOperationBindingComposer,
    ExistingRoutingRequirementsComposer,
    ProjectProductionReplanComposition,
)
from agent.domain.project_revised_execution_activation import ProjectRevisedExecutionModelComposer
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.recovery import RecoveryBudgetConsumption
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.semantic_planner import SemanticPlanner
from agent.domain.verification_diagnosis_recovery_loop import (
    VerificationRecoveryLoopStatus,
)
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)
from agent.storage.project_revision_store import ProjectRevisionStore
from agent.providers.registry import ProviderRegistry
from agent.providers.health import ProviderHealthTracker
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.intelligence import CapabilityProfile
from agent.workspace import WorkspaceManager
from agent.providers.routing import TaskRoutingRequirements


class _Planner(SemanticPlanner):
    def __init__(self, mission_id: str, project_id: str) -> None:
        self.calls = 0
        self.mission_id = mission_id
        self.project_id = project_id

    def plan(self, *, request):
        self.calls += 1
        return SemanticPlannerProposal(
            mission_id=self.mission_id,
            project_id=self.project_id,
            tasks=(
                PlannedTaskSpec(
                    id="task-a",
                    title="A",
                    description="A",
                    acceptance_criteria=("a works",),
                ),
                PlannedTaskSpec(
                    id="task-b",
                    title="B",
                    description="B",
                    acceptance_criteria=("b works",),
                    depends_on=("task-a",),
                ),
            ),
        )


class _Routable:
    routable = True


class _Router:
    def route_task(self, **kwargs):
        return _Routable()


class _Executor:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return ProjectTaskExecutionResult(TaskStatus.FAILED, "forced failure")
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)


class _Verifier:
    async def verify(self, **kwargs):
        return ProjectTaskVerificationResult(
            ProjectExecutionVerificationStatus.VERIFIED
        )


class _Recovery:
    def __init__(self, request: TaskReplanRequest) -> None:
        self.request = request
        self.calls = 0

    def evaluate(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return type(
                "RecoveryResult",
                (),
                {
                    "status": VerificationRecoveryLoopStatus.REPLAN,
                    "integration": type("Integration", (), {"replan": self.request})(),
                    "recovery": type(
                        "Recovery",
                        (),
                        {
                            "budget_consumption": RecoveryBudgetConsumption(
                                recovery_attempts=1,
                                replan_attempts=1,
                            )
                        },
                    )(),
                },
            )()
        return type(
            "RecoveryResult",
            (),
            {
                "status": VerificationRecoveryLoopStatus.COMPLETED,
                "integration": type("Integration", (), {"replan": None})(),
            },
        )()


class _FailingRevisionStore(ProjectRevisionStore):
    def verify(self, transaction):
        raise ValueError("forced revision verification failure")


class _FailingActivationStateStore(ProjectExecutionStateStore):
    def activate_pending_revision(self, *, expected_project_version, expected_project_revision_id):
        raise ValueError("forced activation interruption")


class ProjectProductionReplanCompositionTests(unittest.IsolatedAsyncioTestCase):
    def _fixture(self):
        project = Project("project-23-6-8", "Replan Project", "workspace-23-6-8")
        mission = Mission(
            "mission-23-6-8",
            project.id,
            "Build",
            "Build a revised project",
            ("project works",),
        )
        policy = ReplanPolicy(max_attempts=2, max_task_additions=1)
        plan = ProjectPlan.from_tasks(
            plan_id="plan-23-6-8",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a works",)),
                Task(
                    "task-b",
                    mission.id,
                    project.id,
                    "B",
                    "B",
                    ("b works",),
                    depends_on=("task-a",),
                ),
            ),
            max_parallelism=1,
            replan_policy=policy,
        )
        model = ProjectRevisedExecutionModelComposer.compose(
            plan=plan,
            project_id=project.id,
        )
        return project, mission, plan, model

    def _seed_paused_checkpoint(self, directory, project, request_id, execution_lineage_id):
        checkpoint_store = ProjectLifecycleCheckpointStore(
            directory + "/lifecycle-checkpoints.json"
        )
        checkpoint_store.save(
            ProjectLifecycleCheckpoint(
                identity=ProjectLifecycleIdentity(project.id, project.workspace_id),
                operation=ProjectLifecycleOperation.BUILD,
                operation_id=request_id,
                stage=ProjectLifecycleStage.PAUSED,
                step_index=0,
                total_steps=1,
                resume_token=f"resume-{execution_lineage_id}-{request_id}",
            )
        )
        return checkpoint_store

    def _bindings(self, model, workspace_id):
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=workspace_id,
            operation_kinds={
                task.id: ProjectExecutableOperationKind.ACTION_EXECUTION
                for task in model.task_graph.tasks
            },
        )
        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=workspace_id,
            requirements={
                task.id: TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=("coding",),
                    modality="text",
                )
                for task in model.task_graph.tasks
            },
        )
        return binding, routing

    async def test_production_handler_admits_once_persists_and_rejects_stale_request(self):
        project, mission, plan, model = self._fixture()
        binding, routing = self._bindings(model, project.workspace_id)
        request = TaskReplanRequest(
            request_id="replan-23-6-8",
            mission_id=mission.id,
            project_id=project.id,
            task_id="task-a",
            replan_attempt=1,
            reason="verification_failure",
        )
        planner = _Planner(mission.id, project.id)

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            initial = ProjectExecutionState.initial(model, workspace_id=project.workspace_id)
            state = ProjectExecutionState(
                project_id=project.id,
                workspace_id=project.workspace_id,
                plan_id=plan.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id=model.phases[0].id,
                current_batch_id=model.batches[0].id,
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState(
                        "task-a",
                        TaskStatus.FAILED,
                        attempt_count=1,
                        verification_status=ProjectExecutionVerificationStatus.FAILED,
                        verification_reason="verification_failure",
                    ),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                verification_status=ProjectExecutionVerificationStatus.FAILED,
                recovery_attempts=1,
                replan_attempts=0,
                plan_revision_id=initial.plan_revision_id,
                execution_lineage_id=initial.execution_lineage_id,
                active_revision=initial.active_revision,
                project_version="project-version-initial",
                project_revision_id="project-revision-initial",
            )
            store.save(state)
            revision_store = ProjectRevisionStore(directory + "/revisions")
            revision_store._write_json(revision_store._active_path(project.id), {"project_version": state.project_version})
            self._seed_paused_checkpoint(directory, project, request.request_id, state.execution_lineage_id)
            handler = ProjectProductionReplanComposition(
                planner=planner,
                state_store=store,
                operation_binding_composer=ExistingOperationBindingComposer(binding),
                routing_requirements_composer=ExistingRoutingRequirementsComposer(routing),
                current_plan=plan,
                revision_store=revision_store,
                checkpoint_store=ProjectLifecycleCheckpointStore(directory + "/lifecycle-checkpoints.json"),
            )

            context = await handler.replan(request=request, model=model, state=state)

            self.assertEqual(planner.calls, 1)
            self.assertEqual(context.state.replan_attempts, 1)
            self.assertEqual(context.state.active_revision, context.activation.revision)
            self.assertEqual(store.load(), context.state)
            self.assertEqual(context.state.execution_lineage_id, state.execution_lineage_id)

            with self.assertRaises(ValueError):
                await handler.replan(
                    request=request,
                    model=context.model,
                    state=context.state,
                )
            self.assertEqual(planner.calls, 1)

    async def test_revision_verification_failure_does_not_activate_new_execution_state(self):
        project, mission, plan, model = self._fixture()
        binding, routing = self._bindings(model, project.workspace_id)
        request = TaskReplanRequest(
            request_id="replan-fail-23-6-8",
            mission_id=mission.id,
            project_id=project.id,
            task_id="task-a",
            replan_attempt=1,
            reason="verification_failure",
        )
        planner = _Planner(mission.id, project.id)

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            initial = ProjectExecutionState.initial(model, workspace_id=project.workspace_id)
            state = replace(
                initial,
                status=ProjectExecutionStatus.PAUSED,
                project_version="project-version-initial",
                project_revision_id="project-revision-initial",
            )
            store.save(state, model=model, operation_binding=binding)
            revision_store = _FailingRevisionStore(directory + "/revisions")
            revision_store._write_json(
                revision_store._active_path(project.id),
                {"project_version": state.project_version},
            )
            self._seed_paused_checkpoint(directory, project, request.request_id, state.execution_lineage_id)
            handler = ProjectProductionReplanComposition(
                planner=planner,
                state_store=store,
                operation_binding_composer=ExistingOperationBindingComposer(binding),
                routing_requirements_composer=ExistingRoutingRequirementsComposer(routing),
                current_plan=plan,
                revision_store=revision_store,
                checkpoint_store=ProjectLifecycleCheckpointStore(directory + "/lifecycle-checkpoints.json"),
            )

            with self.assertRaises(ValueError):
                await handler.replan(request=request, model=model, state=state)

            self.assertEqual(store.load(), state)
            self.assertEqual(revision_store.active_version(project.id), state.project_version)


    async def test_committed_revision_is_recoverable_after_activation_interruption(self):
        project, mission, plan, model = self._fixture()
        binding, routing = self._bindings(model, project.workspace_id)
        request = TaskReplanRequest(
            request_id="replan-crash-23-6-8",
            mission_id=mission.id,
            project_id=project.id,
            task_id="task-a",
            replan_attempt=1,
            reason="execution_failure",
        )
        planner = _Planner(mission.id, project.id)

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = _FailingActivationStateStore(workspace)
            initial = ProjectExecutionState.initial(model, workspace_id=project.workspace_id)
            state = replace(
                initial,
                status=ProjectExecutionStatus.PAUSED,
                tasks=(
                    ProjectTaskExecutionState(
                        "task-a",
                        TaskStatus.FAILED,
                        attempt_count=1,
                        verification_status=ProjectExecutionVerificationStatus.FAILED,
                        verification_reason="execution_failure",
                    ),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                verification_status=ProjectExecutionVerificationStatus.FAILED,
                recovery_attempts=1,
                active_revision=initial.active_revision,
                project_version="project-version-initial",
                project_revision_id="project-revision-initial",
            )
            store.save(state, model=model, operation_binding=binding)
            revision_store = ProjectRevisionStore(directory + "/revisions")
            revision_store._write_json(
                revision_store._active_path(project.id),
                {"project_version": state.project_version},
            )
            checkpoint_store = self._seed_paused_checkpoint(
                directory,
                project,
                request.request_id,
                state.execution_lineage_id,
            )
            handler = ProjectProductionReplanComposition(
                planner=planner,
                state_store=store,
                operation_binding_composer=ExistingOperationBindingComposer(binding),
                routing_requirements_composer=ExistingRoutingRequirementsComposer(routing),
                current_plan=plan,
                revision_store=revision_store,
                checkpoint_store=checkpoint_store,
            )

            with self.assertRaises(ValueError) as error:
                await handler.replan(request=request, model=model, state=state)
            self.assertEqual(str(error.exception), "forced activation interruption")

            pending = store.load_pending_revision_activation()
            self.assertIsNotNone(pending)
            checkpoint = ProjectLifecycleCheckpointStore(
                directory + "/lifecycle-checkpoints.json"
            ).load(
                ProjectLifecycleIdentity(project.id, project.workspace_id)
            )
            self.assertIsNotNone(checkpoint)
            self.assertEqual(checkpoint.stage.value, "paused")
            self.assertEqual(checkpoint.revision_id, pending.state.project_revision_id)
            self.assertEqual(
                revision_store.active_version(project.id),
                pending.state.project_version,
            )

            # A later active-state checkpoint must not erase the committed-but-unactivated marker.
            recovery_store = ProjectExecutionStateStore(workspace)
            recovery_store.save(state, model=model, operation_binding=binding)
            self.assertEqual(
                recovery_store.load_pending_revision_activation(),
                pending,
            )

            recovery_handler = ProjectProductionReplanComposition(
                planner=planner,
                state_store=recovery_store,
                operation_binding_composer=ExistingOperationBindingComposer(binding),
                routing_requirements_composer=ExistingRoutingRequirementsComposer(routing),
                current_plan=plan,
                revision_store=revision_store,
                checkpoint_store=ProjectLifecycleCheckpointStore(directory + "/lifecycle-checkpoints.json"),
            )
            recovered = await recovery_handler.recover_pending_revision(state=state)

            self.assertIsNotNone(recovered)
            self.assertEqual(recovered.state.project_version, pending.state.project_version)
            self.assertEqual(recovered.state.project_revision_id, pending.state.project_revision_id)
            self.assertEqual(recovery_store.load(), recovered.state)
            self.assertIsNone(recovery_store.load_pending_revision_activation())
            self.assertIsNone(
                ProjectLifecycleCheckpointStore(
                    directory + "/lifecycle-checkpoints.json"
                ).load(ProjectLifecycleIdentity(project.id, project.workspace_id))
            )
            self.assertEqual(revision_store.active_version(project.id), recovered.state.project_version)


    async def test_canonical_execution_loop_uses_production_replan_handler(self):
        project, mission, plan, model = self._fixture()
        binding, routing = self._bindings(model, project.workspace_id)
        request = TaskReplanRequest(
            request_id="replan-loop-23-6-8",
            mission_id=mission.id,
            project_id=project.id,
            task_id="task-a",
            replan_attempt=1,
            reason="execution_failure",
        )
        planner = _Planner(mission.id, project.id)

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            revision_store = ProjectRevisionStore(directory + "/revisions")
            revision_store._write_json(revision_store._active_path(project.id), {"project_version": "project-version-initial"})
            initial = ProjectExecutionState.initial(model, workspace_id=project.workspace_id)
            self._seed_paused_checkpoint(directory, project, request.request_id, initial.execution_lineage_id)
            store.save(
                replace(
                    initial,
                    project_version="project-version-initial",
                    project_revision_id="project-revision-initial",
                ),
                model=model,
                operation_binding=binding,
            )
            handler = ProjectProductionReplanComposition(
                planner=planner,
                state_store=store,
                operation_binding_composer=ExistingOperationBindingComposer(binding),
                routing_requirements_composer=ExistingRoutingRequirementsComposer(routing),
                current_plan=plan,
                revision_store=revision_store,
                checkpoint_store=ProjectLifecycleCheckpointStore(directory + "/lifecycle-checkpoints.json"),
            )
            executor = _Executor()
            result = await ProjectExecutionLoop(
                router=_Router(),
                recovery_loop=_Recovery(request),
            ).run(
                model=model,
                workspace_id=project.workspace_id,
                operation_binding=binding,
                routing_requirements=routing,
                state_store=store,
                registry=ProviderRegistry(),
                profiles={},
                health=ProviderHealthTracker(),
                quota=ProviderQuotaTracker(),
                executor=executor,
                verifier=_Verifier(),
                request_id_prefix="production-replan",
                replan_handler=handler,
            )

            self.assertEqual(planner.calls, 1)
            self.assertGreaterEqual(executor.calls, 2)
            self.assertEqual(result.state.replan_attempts, 1)
            self.assertEqual(result.state.execution_lineage_id, store.load().execution_lineage_id)
            self.assertEqual(result.state.plan_revision_id, store.load().plan_revision_id)
            self.assertEqual(result.scheduling.status.value, "completed")


if __name__ == "__main__":
    unittest.main()
