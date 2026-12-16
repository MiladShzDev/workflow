from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.recovery import RecoveryBudgetConsumption
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.verification_diagnosis_recovery_loop import VerificationRecoveryLoopStatus
from agent.domain.project_revised_execution_context_activation import ProjectRevisedExecutionActivation
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskVerificationResult,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.planner import ProjectPlan, ReplanPolicy
from agent.domain.project_revised_execution_activation import ProjectRevisedExecutionModelComposer
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager


class RecordingExecutor:
    def __init__(self):
        self.calls = []

    async def execute(self, *, task, operation, routing):
        self.calls.append(task.id)
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)


class RecordingVerifier:
    def __init__(self, outcomes=None):
        self.calls = []
        self.outcomes = list(outcomes or ())

    async def verify(self, *, task, operation, execution):
        self.calls.append(task.id)
        if self.outcomes:
            return self.outcomes.pop(0)
        return ProjectTaskVerificationResult(
            ProjectExecutionVerificationStatus.VERIFIED
        )


class ProjectRevisedExecutionLoopReentryTests(unittest.IsolatedAsyncioTestCase):
    def _context(self):
        project = Project("project-23-6-4-loop", "Loop Project", "workspace-23-6-4-loop")
        mission = Mission(
            "mission-23-6-4-loop",
            project.id,
            "Build",
            "Build revised loop",
            ("project works",),
        )
        policy = ReplanPolicy(max_attempts=2, max_task_additions=1)
        plan = ProjectPlan.from_tasks(
            plan_id="plan-revised-loop",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a",)),
                Task("task-b", mission.id, project.id, "B", "B", ("b",), depends_on=("task-a",)),
            ),
            max_parallelism=1,
            replan_policy=policy,
        )
        model = ProjectRevisedExecutionModelComposer.compose(
            plan=plan,
            project_id=project.id,
        )
        parent = ProjectPlanRevision.initial(
            project_id=project.id,
            mission_id=mission.id,
            workspace_id=project.workspace_id,
            execution_lineage_id="execution-lineage-23-6-4-loop",
            plan_id="plan-parent-loop",
        )
        revision = ProjectPlanRevision.replan(
            parent=parent,
            plan_id=plan.plan_id,
            triggering_task_id="task-a",
            triggering_request_id="request-loop",
            replan_attempt=1,
        )
        state = ProjectExecutionState(
            project_id=project.id,
            workspace_id=project.workspace_id,
            plan_id=plan.plan_id,
            status=ProjectExecutionStatus.READY,
            current_phase_id=model.phases[0].id,
            current_batch_id=model.batches[0].id,
            active_task_id=None,
            tasks=(
                ProjectTaskExecutionState(
                    "task-a",
                    TaskStatus.COMPLETED,
                    attempt_count=2,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                ),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            recovery_attempts=1,
            replan_attempts=1,
            plan_revision_id=revision.revision_id,
            execution_lineage_id=revision.execution_lineage_id,
            active_revision=revision,
        )
        return project, model, state

    def _bindings(self, model, workspace_id):
        operations = {
            task_id: ProjectExecutableOperationKind.ACTION_EXECUTION
            for task_id in model.task_graph.task_ids
        }
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=workspace_id,
            operation_kinds=operations,
        )
        requirements = {
            task_id: TaskRoutingRequirements(
                task_id=task_id,
                required_capabilities=("coding",),
                modality="text",
            )
            for task_id in model.task_graph.task_ids
        }
        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=workspace_id,
            requirements=requirements,
        )
        return binding, routing

    def _providers(self):
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                id="provider-coding",
                display_name="Coding Provider",
                provider_type=ProviderType.WEB,
                enabled=True,
            )
        )
        profiles = {
            "provider-coding": CapabilityProfile(
                provider_id="provider-coding",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.9},
                modalities=("text",),
                reliability=0.9,
                latency_p50_ms=100.0,
            )
        }
        return registry, profiles, ProviderHealthTracker(), ProviderQuotaTracker()

    async def test_ready_revised_state_reenters_canonical_loop_and_skips_preserved_evidence(self):
        project, model, state = self._context()
        binding, routing = self._bindings(model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                project.id,
                project.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id=project.workspace_id,
                operation_binding=binding,
                routing_requirements=routing,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-revised-loop",
                plan_revision_id=state.plan_revision_id,
            )

        self.assertEqual(executor.calls, ["task-b"])
        self.assertEqual(verifier.calls, ["task-b"])
        self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
        self.assertEqual(result.state.plan_id, model.plan_id)
        self.assertEqual(result.state.plan_revision_id, state.plan_revision_id)
        self.assertEqual(result.state.execution_lineage_id, state.execution_lineage_id)
        self.assertEqual(result.state.task_state("task-a").attempt_count, 2)

    async def test_replan_request_reenters_same_canonical_loop_with_revised_context(self):
        project = Project("project-23-6-4-replan", "Replan Project", "workspace-23-6-4-replan")
        mission = Mission(
            "mission-23-6-4-replan",
            project.id,
            "Build",
            "Build revised project",
            ("project works",),
        )
        policy = ReplanPolicy(max_attempts=2, max_task_additions=1)

        current_plan = ProjectPlan.from_tasks(
            plan_id="plan-replan-current",
            mission=mission,
            project=project,
            tasks=(Task("task-a", mission.id, project.id, "A", "A", ("a",)),),
            max_parallelism=1,
            replan_policy=policy,
        )
        current_model = ProjectRevisedExecutionModelComposer.compose(
            plan=current_plan,
            project_id=project.id,
        )

        parent_revision = ProjectPlanRevision.initial(
            project_id=project.id,
            mission_id=mission.id,
            workspace_id=project.workspace_id,
            execution_lineage_id="execution-lineage-replan",
            plan_id=current_plan.plan_id,
        )
        current_state = ProjectExecutionState.initial(
            current_model,
            workspace_id=project.workspace_id,
        )
        current_state = ProjectExecutionState(
            project_id=current_state.project_id,
            workspace_id=current_state.workspace_id,
            plan_id=current_state.plan_id,
            status=ProjectExecutionStatus.INITIALIZED,
            current_phase_id=current_state.current_phase_id,
            current_batch_id=current_state.current_batch_id,
            active_task_id=None,
            tasks=current_state.tasks,
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            recovery_attempts=0,
            replan_attempts=0,
            plan_revision_id=parent_revision.revision_id,
            execution_lineage_id=parent_revision.execution_lineage_id,
            active_revision=parent_revision,
        )

        revised_plan = ProjectPlan.from_tasks(
            plan_id="plan-replan-revised",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a",)),
                Task("task-b", mission.id, project.id, "B", "B", ("b",), depends_on=("task-a",)),
            ),
            max_parallelism=1,
            replan_policy=policy,
        )
        revised_model = ProjectRevisedExecutionModelComposer.compose(
            plan=revised_plan,
            project_id=project.id,
        )
        revision = ProjectPlanRevision.replan(
            parent=parent_revision,
            plan_id=revised_plan.plan_id,
            triggering_task_id="task-a",
            triggering_request_id="replan-request",
            replan_attempt=1,
        )
        revised_state = ProjectExecutionState(
            project_id=project.id,
            workspace_id=project.workspace_id,
            plan_id=revised_plan.plan_id,
            status=ProjectExecutionStatus.READY,
            current_phase_id=revised_model.phases[0].id,
            current_batch_id=revised_model.batches[0].id,
            active_task_id=None,
            tasks=(
                ProjectTaskExecutionState(
                    "task-a",
                    TaskStatus.COMPLETED,
                    attempt_count=1,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                ),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            recovery_attempts=1,
            replan_attempts=1,
            plan_revision_id=revision.revision_id,
            execution_lineage_id=parent_revision.execution_lineage_id,
            active_revision=revision,
        )
        binding, routing = self._bindings(revised_model, project.workspace_id)
        activation = ProjectRevisedExecutionActivation(
            revision=revision,
            model=revised_model,
            state=revised_state,
            preserved_task_ids=("task-a",),
            invalidated_task_ids=(),
            removed_task_ids=(),
        )
        from agent.domain.project_revised_execution_context_activation import ProjectRevisedExecutionContext
        revised_context = ProjectRevisedExecutionContext(
            activation=activation,
            operation_binding=binding,
            routing_requirements=routing,
        )

        class ReplanOnce:
            def __init__(self):
                self.calls = 0
                self.request = TaskReplanRequest(
                    request_id="replan-request",
                    mission_id=mission.id,
                    project_id=project.id,
                    task_id="task-a",
                    replan_attempt=1,
                    reason="verification_failure",
                )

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

        recovery = ReplanOnce()

        class ReplanHandler:
            def __init__(self):
                self.calls = 0
                self.requests = []

            async def replan(self, *, request, model, state):
                self.calls += 1
                self.requests.append(request)
                return revised_context

        handler = ReplanHandler()
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier(
            [
                ProjectTaskVerificationResult(
                    ProjectExecutionVerificationStatus.FAILED,
                    "verification failure triggers replan",
                ),
                ProjectTaskVerificationResult(
                    ProjectExecutionVerificationStatus.VERIFIED,
                ),
            ]
        )

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(current_state)

            result = await ProjectExecutionLoop(
                recovery_loop=recovery,
            ).run(
                model=current_model,
                workspace_id=project.workspace_id,
                operation_binding=self._bindings(current_model, project.workspace_id)[0],
                routing_requirements=self._bindings(current_model, project.workspace_id)[1],
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-replan-loop",
                replan_handler=handler,
            )

        self.assertEqual(handler.calls, 1)
        self.assertEqual(handler.requests[0].request_id, "replan-request")
        self.assertEqual(executor.calls, ["task-a", "task-b"])
        self.assertEqual(verifier.calls, ["task-a", "task-b"])
        self.assertEqual(recovery.calls, 2)
        self.assertEqual(result.state.plan_id, revised_plan.plan_id)
        self.assertEqual(result.state.plan_revision_id, revision.revision_id)
        self.assertEqual(result.state.execution_lineage_id, parent_revision.execution_lineage_id)
        self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)

    async def test_stale_revision_identity_fails_closed_before_execution(self):
        project, model, state = self._context()
        binding, routing = self._bindings(model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                project.id,
                project.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=model,
                    workspace_id=project.workspace_id,
                    operation_binding=binding,
                    routing_requirements=routing,
                    state_store=store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                    request_id_prefix="request-stale-revision",
                    plan_revision_id="stale-revision-id",
                )

        self.assertEqual(executor.calls, [])
        self.assertEqual(verifier.calls, [])


    async def test_recreated_loop_consumes_only_persisted_revised_state(self):
        project, model, state = self._context()
        binding, routing = self._bindings(model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            recreated_loop = ProjectExecutionLoop()
            result = await recreated_loop.run(
                model=model,
                workspace_id=project.workspace_id,
                operation_binding=binding,
                routing_requirements=routing,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-recreated",
                plan_revision_id=state.plan_revision_id,
            )

            reloaded = store.load()

        self.assertEqual(executor.calls, ["task-b"])
        self.assertEqual(verifier.calls, ["task-b"])
        self.assertEqual(reloaded, result.state)
        self.assertEqual(reloaded.plan_revision_id, state.plan_revision_id)
        self.assertEqual(reloaded.execution_lineage_id, state.execution_lineage_id)

    async def test_recreated_loop_rejects_stale_revision_before_execution(self):
        project, model, state = self._context()
        binding, routing = self._bindings(model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=model,
                    workspace_id=project.workspace_id,
                    operation_binding=binding,
                    routing_requirements=routing,
                    state_store=store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                    request_id_prefix="request-stale-revision",
                    plan_revision_id="stale-revision",
                )

            reloaded = store.load()

        self.assertEqual(executor.calls, [])
        self.assertEqual(verifier.calls, [])
        self.assertEqual(reloaded, state)

    async def test_recreated_loop_rejects_missing_revision_for_revised_state(self):
        project, model, state = self._context()
        binding, routing = self._bindings(model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=model,
                    workspace_id=project.workspace_id,
                    operation_binding=binding,
                    routing_requirements=routing,
                    state_store=store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                    request_id_prefix="request-missing-revision",
                )

            reloaded = store.load()

        self.assertEqual(executor.calls, [])
        self.assertEqual(verifier.calls, [])
        self.assertEqual(reloaded, state)

    async def test_recreated_loop_requires_exact_revision_for_paused_resume(self):
        project, model, state = self._context()
        paused = ProjectExecutionState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            plan_id=state.plan_id,
            status=ProjectExecutionStatus.PAUSED,
            current_phase_id=state.current_phase_id,
            current_batch_id=state.current_batch_id,
            active_task_id=None,
            tasks=(
                ProjectTaskExecutionState(
                    "task-a",
                    TaskStatus.COMPLETED,
                    attempt_count=2,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                ),
                ProjectTaskExecutionState("task-b", TaskStatus.READY),
            ),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            recovery_attempts=state.recovery_attempts,
            replan_attempts=state.replan_attempts,
            plan_revision_id=state.plan_revision_id,
            execution_lineage_id=state.execution_lineage_id,
            active_revision=state.active_revision,
        )
        binding, routing = self._bindings(model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(paused)

            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=model,
                    workspace_id=project.workspace_id,
                    operation_binding=binding,
                    routing_requirements=routing,
                    state_store=store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                    request_id_prefix="request-paused-missing-revision",
                    resume_task_id="task-b",
                )

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id=project.workspace_id,
                operation_binding=binding,
                routing_requirements=routing,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-paused-resume",
                resume_task_id="task-b",
                plan_revision_id=state.plan_revision_id,
            )

        self.assertEqual(executor.calls, ["task-b"])
        self.assertEqual(verifier.calls, ["task-b"])
        self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)

    async def test_recreated_loop_rejects_old_plan_before_execution(self):
        project, model, state = self._context()
        old_model = ProjectExecutionModel(
            plan_id="plan-old-revised-loop",
            project_id=model.project_id,
            task_graph=model.task_graph,
            phases=model.phases,
            batches=model.batches,
        )
        binding, routing = self._bindings(old_model, project.workspace_id)
        registry, profiles, health, quota = self._providers()
        executor = RecordingExecutor()
        verifier = RecordingVerifier()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            store.save(state)

            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=old_model,
                    workspace_id=project.workspace_id,
                    operation_binding=binding,
                    routing_requirements=routing,
                    state_store=store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                    request_id_prefix="request-old-plan",
                    plan_revision_id=state.plan_revision_id,
                )

            reloaded = store.load()

        self.assertEqual(executor.calls, [])
        self.assertEqual(verifier.calls, [])
        self.assertEqual(reloaded, state)


if __name__ == "__main__":
    unittest.main()
