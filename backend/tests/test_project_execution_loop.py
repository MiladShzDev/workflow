from __future__ import annotations

import asyncio
import tempfile
from datetime import datetime, timezone
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.actions.write_file import WriteFileAction
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.recovery import RecoveryPolicy
from agent.domain.verification_diagnosis_recovery_loop import VerificationRecoveryLoopStatus
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskExecutor,
    ProjectTaskVerificationResult,
    ProjectTaskVerifier,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectTaskExecutionState,
    ProjectExecutionVerificationStatus,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind, ProjectTarget, TargetResolver
from agent.domain.project_revision_control import ConflictOutcome, ProjectVersionedState, ProjectVersioningBoundary, RevisionStateFingerprint
from agent.domain.project_revision_impact import ProjectRevisionScope
from agent.domain.project_revision_planning import ProjectRevisionPlanningComposition
from agent.domain.project_revision_admission import ProjectRevisionAdmissionComposition
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionOrchestrationBoundary
from agent.domain.project_revision_transaction import ProjectRevisionTransactionBoundary
from agent.domain.project_revision_transaction_stage import ProjectRevisionTransactionStage
from agent.domain.project_revision_workspace_mutation import ProjectRevisionWorkspaceMutationBoundary, ProjectRevisionWorkspaceMutationExecutionBoundary
from agent.domain.project_revision_verification import RevisionAwareVerificationBoundary, RevisionVerificationStatus
from agent.domain.verification import VerificationEngine, VerificationEvidence, VerificationInput
from agent.domain.task_graph import TaskGraph
from agent.domain.project_dependency_graph import ProjectDependencyGraph
from agent.domain.project_target_catalog import ProjectTargetCatalogRegistry
from agent.domain.task_scheduler import TaskScheduleStatus
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_revision_execution_activation import ProjectRevisionExecutionActivationPersistenceBoundary
from agent.storage.project_revision_store import ProjectRevisionStore
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class RecordingExecutor:
    def __init__(self, outcomes=None):
        self.calls = []
        self.outcomes = outcomes or {}

    async def execute(self, *, task, operation, routing):
        self.calls.append((task.id, operation.kind, routing.selected_provider_id))
        return self.outcomes.get(
            task.id,
            ProjectTaskExecutionResult(TaskStatus.COMPLETED),
        )


class RecordingVerifier:
    def __init__(self, outcomes=None):
        self.calls = []
        self.outcomes = outcomes or {}

    async def verify(self, *, task, operation, execution):
        self.calls.append(task.id)
        return self.outcomes.get(
            task.id,
            ProjectTaskVerificationResult(ProjectExecutionVerificationStatus.VERIFIED),
        )




class SequencedExecutor(RecordingExecutor):
    def __init__(self, outcomes):
        super().__init__()
        self.sequence = list(outcomes)

    async def execute(self, *, task, operation, routing):
        self.calls.append((task.id, operation.kind, routing.selected_provider_id))
        return self.sequence.pop(0)


class SequencedVerifier(RecordingVerifier):
    def __init__(self, outcomes):
        super().__init__()
        self.sequence = list(outcomes)

    async def verify(self, *, task, operation, execution):
        self.calls.append(task.id)
        return self.sequence.pop(0)


class ProjectExecutionLoopTests(unittest.IsolatedAsyncioTestCase):
    def _model(self, *, max_parallelism=1):
        project = Project("project-21-8", "Loop Project", "workspace-21-8")
        mission = Mission(
            "mission-21-8",
            project.id,
            "Build",
            "Build a project",
            ("project works",),
        )
        task_a = Task(
            "task-a",
            mission.id,
            project.id,
            "Implement",
            "Implement the feature",
            ("feature works",),
        )
        task_b = Task(
            "task-b",
            mission.id,
            project.id,
            "Verify",
            "Verify the feature",
            ("verification passes",),
            depends_on=("task-a",),
        )
        graph = TaskGraph.from_tasks(
            graph_id="graph-21-8",
            mission_id=mission.id,
            project_id=project.id,
            tasks=(task_a, task_b),
            max_parallelism=max_parallelism,
        )
        return ProjectExecutionModel(
            plan_id="plan-21-8",
            project_id=project.id,
            task_graph=graph,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),),
        )

    def _binding(self, model):
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-21-8",
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
                "task-b": ProjectExecutableOperationKind.TEST_VERIFICATION,
            },
        )

    def _requirements(self, model):
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-21-8",
            requirements={
                "task-a": TaskRoutingRequirements(
                    task_id="task-a",
                    required_capabilities=("coding",),
                    modality="text",
                ),
                "task-b": TaskRoutingRequirements(
                    task_id="task-b",
                    required_capabilities=("coding",),
                    modality="text",
                ),
            },
        )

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

    async def _run(self, *, model, executor=None, verifier=None, recovery_policy=None):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                "project-21-8",
                "workspace-21-8",
            )
            registry, profiles, health, quota = self._providers()
            executor = executor or RecordingExecutor()
            verifier = verifier or RecordingVerifier()
            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-21-8",
                operation_binding=self._binding(model),
                routing_requirements=self._requirements(model),
                state_store=ProjectExecutionStateStore(workspace),
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-21-8",
                recovery_policy=recovery_policy,
            )
            return result, executor, verifier

    async def test_full_revision_lifecycle_acceptance(self):
        model = self._model()
        binding = self._binding(model)
        requirements = self._requirements(model)
        # The revision request is based on v1, so target resolution must also
        # resolve the canonical target at v1. The resulting revision is v2.
        target = ProjectTarget(
            project_id=model.project_id,
            workspace_id="workspace-21-8",
            kind=ProjectRevisionTargetKind.FILE,
            reference="src/app.py",
            project_version="v1",
            relative_path="src/app.py",
        )

        class Catalog:
            def lookup(self, *, project_id, kind, reference):
                if project_id == model.project_id and kind is target.kind and reference == target.reference:
                    return (target,)
                return ()

            def lookup_any_project(self, *, kind, reference):
                return ()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                model.project_id,
                "workspace-21-8",
            )
            store = ProjectExecutionStateStore(workspace)
            paused = ProjectExecutionState(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState("task-a", TaskStatus.READY),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                project_version="v1",
                project_revision_id="revision-v1",
            )
            store.save(paused, model=model, operation_binding=binding)

            request = ProjectChangeRequest(
                request_id="request-full-lifecycle",
                project_id=model.project_id,
                target_kind=ProjectRevisionTargetKind.FILE,
                target_reference="src/app.py",
                requested_change="change requested",
                base_project_version="v1",
                created_at=datetime.now(timezone.utc),
                idempotency_key="idem-full-lifecycle",
            )
            graph = ProjectDependencyGraph.from_parts(nodes=(target,), edges=())
            planning = ProjectRevisionPlanningComposition(
                resolver=TargetResolver(ProjectTargetCatalogRegistry(catalogs=(Catalog(),))),
                graph=graph,
            ).prepare_preview(
                request,
                workspace_id="workspace-21-8",
                current_project_version="v1",
                resulting_project_version="v2",
            )
            self.assertEqual(planning.analysis.scope, ProjectRevisionScope.LOCAL)

            revision_state = ProjectVersionedState(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
                project_version="v2",
                parent_project_version="v1",
                revision_id="revision-v2",
                change_request_id=request.request_id,
                created_at=datetime.now(timezone.utc),
                state_snapshot=(("file:src/app.py", "revision-v2"),),
                active_execution_lineage_id=paused.execution_lineage_id,
            )
            admission = ProjectRevisionAdmissionComposition(
                store=ProjectRevisionStore(directory),
            )
            staged = admission.admit_and_stage(
                planning=planning,
                current_project_version="v1",
                revision_id="revision-v2",
                base_fingerprint=RevisionStateFingerprint(target, "base"),
                current_fingerprint=RevisionStateFingerprint(target, "base"),
                state_snapshot={"file:src/app.py": "revision-v2"},
            ).transaction
            applied = admission.apply(staged)
            verified = admission.verify(applied)
            committed = admission.commit(
                verified,
                current_project_version="v1",
                target=target,
                outcome=ConflictOutcome.ACCEPT_USER,
                actor_id="user-1",
            )
            self.assertEqual(committed.stage, ProjectRevisionTransactionStage.COMMITTED)
            revision_store = ProjectRevisionStore(directory)
            self.assertEqual(revision_store.active_version(model.project_id), "v2")
            history = revision_store._history.list(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
            )
            self.assertEqual(tuple(entry.revision_id for entry in history), ("revision-v2",))

            # Planning resolves the canonical v1 target. Once the revision is
            # committed, workspace mutation must bind to the resulting v2 target.
            committed_target = ProjectTarget(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
                kind=ProjectRevisionTargetKind.FILE,
                reference="src/app.py",
                project_version="v2",
                relative_path="src/app.py",
            )

            activation = ProjectRevisionExecutionOrchestrationBoundary().prepare(
                committed=committed,
                execution_state=paused,
                execution_model=model,
            )
            ProjectRevisionExecutionActivationPersistenceBoundary().activate(
                activation=activation,
                state_store=store,
                operation_binding=binding,
            )

            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            action_registry = ActionRegistry()
            action_registry.register(WriteFileAction(filesystem))
            action_executor = ActionExecutor(action_registry, manager)
            mutation_plan = ProjectRevisionWorkspaceMutationBoundary().prepare(
                committed=committed,
                activation=activation,
                target=committed_target,
                actions=(
                    ActionRequest(
                        "write_file",
                        {"path": "src/app.py", "content": "revision-v2"},
                    ),
                ),
            )
            mutation = ProjectRevisionWorkspaceMutationExecutionBoundary().execute(
                plan=mutation_plan,
                activation=activation,
                state_store=store,
                action_executor=action_executor,
            )
            self.assertTrue(mutation.success)
            self.assertEqual(filesystem.read_file("src/app.py")["content"], "revision-v2")

            class RevisionVerifier(RecordingVerifier):
                def __init__(self):
                    super().__init__()
                    self.results = {}

                async def verify(self, *, task, operation, execution):
                    result = ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED,
                        verification=VerificationEngine().verify(
                            task,
                            VerificationInput(
                                mission_id=task.mission_id,
                                project_id=task.project_id,
                                task_id=task.id,
                                acceptance_criteria=task.acceptance_criteria,
                                evidence=tuple(
                                    VerificationEvidence(
                                        criterion,
                                        True,
                                        "full-revision-lifecycle",
                                    )
                                    for criterion in task.acceptance_criteria
                                ),
                            ),
                        ),
                    )
                    self.results[task.id] = result
                    return result

            registry, profiles, health, quota = self._providers()
            verifier = RevisionVerifier()
            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-21-8",
                operation_binding=binding,
                routing_requirements=requirements,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=RecordingExecutor(),
                verifier=verifier,
                request_id_prefix="request-full-lifecycle-loop",
                # Project revision identity and plan-revision identity are separate
                # contracts; the loop's plan_revision_id must remain the durable
                # execution-plan revision carried by the activated state.
                plan_revision_id=activation.execution_state.plan_revision_id,
                revision_activation=activation,
                resume_task_id="task-a",
            )
            self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
            self.assertEqual(result.state.project_version, "v2")
            self.assertEqual(result.state.project_revision_id, "revision-v2")
            self.assertEqual(set(verifier.results), {"task-a", "task-b"})

            revision_verification = RevisionAwareVerificationBoundary()
            for task in model.task_graph.tasks:
                verification = verifier.results[task.id].verification
                record = revision_verification.admit_new_revision(
                    target=ProjectTarget(
                        project_id=model.project_id,
                        workspace_id="workspace-21-8",
                        kind=ProjectRevisionTargetKind.TASK,
                        reference=task.id,
                        project_version="v2",
                    ),
                    verification=verification,
                    project_version="v2",
                    revision_id="revision-v2",
                )
                self.assertIs(record.status, RevisionVerificationStatus.VERIFIED_NEW_REVISION)

    async def test_committed_revision_activation_is_durable_and_consumed_by_loop(self):
        model = self._model()
        binding = self._binding(model)
        requirements = self._requirements(model)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                "project-21-8",
                "workspace-21-8",
            )
            store = ProjectExecutionStateStore(workspace)
            paused = ProjectExecutionState(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState("task-a", TaskStatus.READY),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                project_version="v1",
                project_revision_id="revision-v1",
            )
            store.save(paused, model=model, operation_binding=binding)
            request = ProjectChangeRequest(
                request_id="request-activation-loop",
                project_id=model.project_id,
                target_kind=ProjectRevisionTargetKind.FILE,
                target_reference="src/app.py",
                requested_change="change",
                base_project_version="v1",
                created_at=datetime.now(timezone.utc),
                idempotency_key="idem-activation-loop",
            )
            candidate = ProjectVersioningBoundary().prepare(
                request,
                current_project_version="v1",
                revision_id="revision-v2",
                resulting_project_version="v2",
            )
            revision_state = ProjectVersionedState(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
                project_version="v2",
                parent_project_version="v1",
                revision_id="revision-v2",
                change_request_id=request.request_id,
                created_at=datetime.now(timezone.utc),
                state_snapshot=(("file:src/app.py", "new"),),
                active_execution_lineage_id=paused.execution_lineage_id,
            )
            tx_boundary = ProjectRevisionTransactionBoundary()
            committed = tx_boundary.commit(
                tx_boundary.verify(tx_boundary.apply(tx_boundary.stage(candidate, revision_state)))
            )
            activation = ProjectRevisionExecutionOrchestrationBoundary().prepare(
                committed=committed,
                execution_state=paused,
                execution_model=model,
            )
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            action_registry = ActionRegistry()
            action_registry.register(WriteFileAction(filesystem))
            action_executor = ActionExecutor(action_registry, manager)
            ProjectRevisionExecutionActivationPersistenceBoundary().activate(
                activation=activation,
                state_store=store,
                operation_binding=binding,
            )
            mutation_plan = ProjectRevisionWorkspaceMutationBoundary().prepare(
                committed=committed,
                activation=activation,
                target=ProjectTarget(
                    project_id=model.project_id,
                    workspace_id="workspace-21-8",
                    kind=ProjectRevisionTargetKind.FILE,
                    reference="src/app.py",
                    project_version="v2",
                    relative_path="src/app.py",
                ),
                actions=(ActionRequest("write_file", {"path": "src/app.py", "content": "revision-v2"}),),
            )
            mutation_result = ProjectRevisionWorkspaceMutationExecutionBoundary().execute(
                plan=mutation_plan,
                activation=activation,
                state_store=store,
                action_executor=action_executor,
            )
            self.assertTrue(mutation_result.success)
            self.assertEqual(filesystem.read_file("src/app.py")["content"], "revision-v2")

            class WorkspaceObservingExecutor(RecordingExecutor):
                async def execute(self, *, task, operation, routing):
                    content = filesystem.read_file("src/app.py")["content"]
                    if content != "revision-v2":
                        raise AssertionError("revision workspace mutation was not visible to execution loop")
                    return await super().execute(task=task, operation=operation, routing=routing)

            registry, profiles, health, quota = self._providers()
            executor = WorkspaceObservingExecutor()
            verification_engine = VerificationEngine()

            class RevisionBoundVerifier(RecordingVerifier):
                async def verify(self, *, task, operation, execution):
                    self.calls.append(task.id)
                    verification = verification_engine.verify(
                        task,
                        VerificationInput(
                            mission_id=task.mission_id,
                            project_id=task.project_id,
                            task_id=task.id,
                            acceptance_criteria=task.acceptance_criteria,
                            evidence=tuple(
                                VerificationEvidence(
                                    criterion,
                                    True,
                                    "revision-execution-loop",
                                )
                                for criterion in task.acceptance_criteria
                            ),
                        ),
                    )
                    result = ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED,
                        verification=verification,
                    )
                    self.results[task.id] = result
                    return result

                def __init__(self):
                    super().__init__()
                    self.results = {}

            verifier = RevisionBoundVerifier()
            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-21-8",
                operation_binding=binding,
                routing_requirements=requirements,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-activation-loop",
                revision_activation=activation,
                resume_task_id="task-a",
            )

            self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
            self.assertEqual(result.state.project_version, "v2")
            self.assertEqual(result.state.project_revision_id, "revision-v2")
            self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
            self.assertIsNone(store.load_pending_revision_activation())
            self.assertEqual(store.load().project_version, "v2")
            self.assertEqual(executor.calls[0][0], "task-a")
            self.assertEqual(verifier.calls, ["task-a", "task-b"])

            verification_boundary = RevisionAwareVerificationBoundary()
            for task in model.task_graph.tasks:
                verification = verifier.results[task.id].verification
                self.assertIsNotNone(verification)
                record = verification_boundary.admit_new_revision(
                    target=ProjectTarget(
                        project_id=model.project_id,
                        workspace_id="workspace-21-8",
                        kind=ProjectRevisionTargetKind.TASK,
                        reference=task.id,
                        project_version="v2",
                    ),
                    verification=verification,
                    project_version="v2",
                    revision_id="revision-v2",
                )
                self.assertIs(record.status, RevisionVerificationStatus.VERIFIED_NEW_REVISION)
                self.assertEqual(record.source_project_version, "v2")
                self.assertEqual(record.source_revision_id, "revision-v2")

    async def test_runs_dependency_order_and_persists_verified_completion(self):
        result, executor, verifier = await self._run(model=self._model())

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
        self.assertEqual(result.scheduling.waves[0].task_ids, ("task-a",))
        self.assertEqual(result.scheduling.waves[1].task_ids, ("task-b",))
        self.assertEqual(
            executor.calls,
            [
                ("task-a", ProjectExecutableOperationKind.ACTION_EXECUTION, "provider-coding"),
                ("task-b", ProjectExecutableOperationKind.TEST_VERIFICATION, "provider-coding"),
            ],
        )
        self.assertEqual(verifier.calls, ["task-a", "task-b"])
        self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
        self.assertEqual(
            result.state.verification_status,
            ProjectExecutionVerificationStatus.VERIFIED,
        )
        self.assertTrue(
            all(
                task.verification_status
                is ProjectExecutionVerificationStatus.VERIFIED
                for task in result.state.tasks
            )
        )

    async def test_execution_failure_retries_and_then_completes(self):
        executor = SequencedExecutor([
            ProjectTaskExecutionResult(TaskStatus.FAILED, "transient execution failure"),
            ProjectTaskExecutionResult(TaskStatus.COMPLETED),
            ProjectTaskExecutionResult(TaskStatus.COMPLETED),
        ])
        result, executor, verifier = await self._run(model=self._model(), executor=executor)

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
        self.assertEqual(executor.calls[0][0], "task-a")
        self.assertEqual(executor.calls[1][0], "task-a")
        self.assertEqual(executor.calls[2][0], "task-b")
        self.assertEqual(result.state.recovery_attempts, 1)
        self.assertEqual(result.state.task_state("task-a").attempt_count, 2)
        self.assertEqual(
            [event.status for event in result.recovery_events],
            [VerificationRecoveryLoopStatus.RETRY, VerificationRecoveryLoopStatus.COMPLETED, VerificationRecoveryLoopStatus.COMPLETED],
        )

    async def test_verification_failure_retries_and_then_completes(self):
        verifier = SequencedVerifier([
            ProjectTaskVerificationResult(ProjectExecutionVerificationStatus.FAILED, "transient verification failure"),
            ProjectTaskVerificationResult(ProjectExecutionVerificationStatus.VERIFIED),
            ProjectTaskVerificationResult(ProjectExecutionVerificationStatus.VERIFIED),
        ])
        result, executor, verifier = await self._run(model=self._model(), verifier=verifier)

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
        self.assertEqual(verifier.calls, ["task-a", "task-a", "task-b"])
        self.assertEqual(result.state.recovery_attempts, 1)
        self.assertEqual(result.state.task_state("task-a").attempt_count, 2)

    async def test_recovery_budget_exhaustion_emits_replan_and_pauses_for_replan(self):
        executor = SequencedExecutor([
            ProjectTaskExecutionResult(TaskStatus.FAILED, "failure-1"),
            ProjectTaskExecutionResult(TaskStatus.FAILED, "failure-2"),
            ProjectTaskExecutionResult(TaskStatus.FAILED, "failure-3"),
        ])
        result, executor, verifier = await self._run(model=self._model(), executor=executor)

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.FAILED)
        self.assertEqual(result.state.status, ProjectExecutionStatus.PAUSED)
        self.assertEqual(result.state.recovery_attempts, 3)
        self.assertEqual(result.state.replan_attempts, 0)
        self.assertEqual(result.state.task_state("task-a").attempt_count, 3)
        self.assertEqual(result.recovery_events[-1].status, VerificationRecoveryLoopStatus.REPLAN)
        self.assertIsNotNone(result.recovery_events[-1].integration.replan)
        self.assertEqual(result.recovery_events[-1].integration.replan.replan_attempt, 1)
        self.assertEqual(result.state.task_state("task-b").status, TaskStatus.PENDING)

    async def test_execution_failure_exhausts_recovery_and_pauses_for_replan(self):
        executor = RecordingExecutor(
            {
                "task-a": ProjectTaskExecutionResult(
                    TaskStatus.FAILED,
                    "action execution failed",
                )
            }
        )
        result, executor, verifier = await self._run(
            model=self._model(),
            executor=executor,
        )

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.FAILED)
        self.assertEqual(result.state.status, ProjectExecutionStatus.PAUSED)
        self.assertEqual(result.state.task_state("task-a").status, TaskStatus.FAILED)
        self.assertEqual(result.state.task_state("task-b").status, TaskStatus.PENDING)
        self.assertEqual(result.state.recovery_attempts, 3)
        self.assertEqual(result.state.replan_attempts, 0)
        self.assertEqual(verifier.calls, [])
        self.assertEqual(len(executor.calls), 3)
        self.assertEqual(result.recovery_events[-1].status, VerificationRecoveryLoopStatus.REPLAN)

    async def test_verification_failure_exhausts_recovery_and_pauses_for_replan(self):
        verifier = RecordingVerifier(
            {
                "task-a": ProjectTaskVerificationResult(
                    ProjectExecutionVerificationStatus.FAILED,
                    "acceptance failed",
                )
            }
        )
        result, executor, verifier = await self._run(
            model=self._model(),
            verifier=verifier,
        )

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.FAILED)
        self.assertEqual(result.state.status, ProjectExecutionStatus.PAUSED)
        self.assertEqual(
            result.state.task_state("task-a").verification_status,
            ProjectExecutionVerificationStatus.FAILED,
        )
        self.assertEqual(result.state.task_state("task-b").status, TaskStatus.PENDING)
        self.assertEqual(result.state.recovery_attempts, 3)
        self.assertEqual(result.state.replan_attempts, 0)
        self.assertEqual(len(verifier.calls), 3)
        self.assertEqual(result.recovery_events[-1].status, VerificationRecoveryLoopStatus.REPLAN)

    async def test_routing_block_is_fail_closed_before_execution(self):
        model = self._model()
        requirements = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-21-8",
            requirements={
                "task-a": TaskRoutingRequirements(
                    task_id="task-a",
                    required_capabilities=("coding",),
                    modality="image",
                ),
                "task-b": TaskRoutingRequirements(
                    task_id="task-b",
                    required_capabilities=("coding",),
                    modality="image",
                ),
            },
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-21-8", "workspace-21-8")
            registry, profiles, health, quota = self._providers()
            executor = RecordingExecutor()
            verifier = RecordingVerifier()
            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-21-8",
                operation_binding=self._binding(model),
                routing_requirements=requirements,
                state_store=ProjectExecutionStateStore(workspace),
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                request_id_prefix="request-21-8",
            )

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.BLOCKED)
        self.assertEqual(result.state.status, ProjectExecutionStatus.BLOCKED)
        self.assertEqual(executor.calls, [])
        self.assertEqual(verifier.calls, [])

    async def test_loop_rejects_parallel_state_that_cannot_represent_multiple_active_tasks(self):
        with self.assertRaises(ValueError):
            await self._run(model=self._model(max_parallelism=2))

    async def test_loop_requires_exact_binding_and_routing_identity(self):
        model = self._model()
        other_model = ProjectExecutionModel(
            plan_id="different-plan-21-8",
            project_id=model.project_id,
            task_graph=model.task_graph,
            phases=model.phases,
            batches=model.batches,
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-21-8", "workspace-21-8")
            registry, profiles, health, quota = self._providers()
            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=other_model,
                    workspace_id="workspace-21-8",
                    operation_binding=self._binding(model),
                    routing_requirements=self._requirements(model),
                    state_store=ProjectExecutionStateStore(workspace),
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=RecordingExecutor(),
                    verifier=RecordingVerifier(),
                    request_id_prefix="request-21-8",
                )

    def test_protocols_are_runtime_checkable(self):
        self.assertTrue(isinstance(RecordingExecutor(), ProjectTaskExecutor))
        self.assertTrue(isinstance(RecordingVerifier(), ProjectTaskVerifier))


    async def test_unknown_operation_outcome_is_blocked_without_recovery_retry(self):
        unknown = ProjectTaskExecutionResult(
            TaskStatus.BLOCKED,
            "operation_outcome_unknown_requires_reconciliation",
        )
        result, executor, _ = await self._run(
            model=self._model(),
            executor=RecordingExecutor(outcomes={"task-a": unknown}),
        )

        self.assertEqual(result.scheduling.status, TaskScheduleStatus.BLOCKED)
        self.assertEqual(result.scheduling.stopped_task_id, "task-a")
        self.assertEqual(executor.calls, [
            ("task-a", ProjectExecutableOperationKind.ACTION_EXECUTION, "provider-coding"),
        ])
        self.assertEqual(result.state.status, ProjectExecutionStatus.BLOCKED)
        self.assertEqual(
            result.state.task_state("task-a").status,
            TaskStatus.BLOCKED,
        )
        self.assertEqual(result.recovery_events, ())

    async def test_paused_resume_persists_running_state_before_executor(self):
        model = self._model()
        binding = self._binding(model)

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                "project-21-8",
                "workspace-21-8",
            )
            store = ProjectExecutionStateStore(workspace)
            paused = ProjectExecutionState(
                project_id=model.project_id,
                workspace_id="workspace-21-8",
                plan_id=model.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=(
                    ProjectTaskExecutionState("task-a", TaskStatus.READY),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            )
            store.save(paused, model=model, operation_binding=binding)

            observed = []

            class ObservingExecutor:
                async def execute(self, *, task, operation, routing):
                    persisted = store.load()
                    observed.append(
                        (
                            persisted.status,
                            persisted.active_task_id,
                            persisted.task_state(task.id).status,
                        )
                    )
                    return ProjectTaskExecutionResult(TaskStatus.COMPLETED)

            registry, profiles, health, quota = self._providers()
            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-21-8",
                operation_binding=binding,
                routing_requirements=self._requirements(model),
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=ObservingExecutor(),
                verifier=RecordingVerifier(),
                request_id_prefix="paused-resume-running-state",
                resume_task_id="task-a",
            )

            self.assertEqual(result.scheduling.status, TaskScheduleStatus.COMPLETED)
            self.assertGreaterEqual(len(observed), 1)
            self.assertEqual(
                observed[0],
                (
                    ProjectExecutionStatus.RUNNING,
                    "task-a",
                    TaskStatus.RUNNING,
                ),
            )


    async def test_batch_checkpoint_stops_and_resume_advances_exactly_one_batch(self):
        project = Project("project-batch", "Batch Project", "workspace-batch")
        mission = Mission(
            "mission-batch",
            project.id,
            "Build",
            "Build in bounded batches",
            ("all tasks complete",),
        )
        task_a = Task(
            "task-a",
            mission.id,
            project.id,
            "Batch one",
            "Complete batch one",
            ("batch one complete",),
        )
        task_b = Task(
            "task-b",
            mission.id,
            project.id,
            "Batch two",
            "Complete batch two",
            ("batch two complete",),
            depends_on=("task-a",),
        )
        graph = TaskGraph.from_tasks(
            graph_id="graph-batch",
            mission_id=mission.id,
            project_id=project.id,
            tasks=(task_a, task_b),
            max_parallelism=1,
        )
        model = ProjectExecutionModel(
            plan_id="plan-batch",
            project_id=project.id,
            task_graph=graph,
            phases=(
                ProjectPhase("phase-1", 1, ("batch-1", "batch-2")),
            ),
            batches=(
                ProjectBatch("batch-1", "phase-1", 1, ("task-a",)),
                ProjectBatch("batch-2", "phase-1", 2, ("task-b",)),
            ),
        )
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=project.workspace_id,
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
                "task-b": ProjectExecutableOperationKind.TEST_VERIFICATION,
            },
        )
        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=project.workspace_id,
            requirements={
                task.id: TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=("coding",),
                    modality="text",
                )
                for task in (task_a, task_b)
            },
        )

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(project.id, project.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = self._providers()
            first_executor = RecordingExecutor()
            first = await ProjectExecutionLoop().run(
                model=model,
                workspace_id=project.workspace_id,
                operation_binding=binding,
                routing_requirements=routing,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=first_executor,
                verifier=RecordingVerifier(),
                request_id_prefix="batch-checkpoint-first",
                stop_at_batch_checkpoint=True,
            )

            self.assertEqual(first.scheduling.status, TaskScheduleStatus.CHECKPOINTED)
            self.assertEqual(first.state.status, ProjectExecutionStatus.PAUSED_AT_BATCH_CHECKPOINT)
            self.assertEqual(first.state.current_batch_id, "batch-1")
            self.assertEqual(first_executor.calls, [
                ("task-a", ProjectExecutableOperationKind.ACTION_EXECUTION, "provider-coding"),
            ])
            self.assertEqual(first.state.task_state("task-a").verification_status, ProjectExecutionVerificationStatus.VERIFIED)
            self.assertEqual(first.state.task_state("task-b").status, TaskStatus.PENDING)

            second_executor = RecordingExecutor()
            second = await ProjectExecutionLoop().run(
                model=model,
                workspace_id=project.workspace_id,
                operation_binding=binding,
                routing_requirements=routing,
                state_store=store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=second_executor,
                verifier=RecordingVerifier(),
                request_id_prefix="batch-checkpoint-second",
                stop_at_batch_checkpoint=True,
            )

            self.assertEqual(second.scheduling.status, TaskScheduleStatus.COMPLETED)
            self.assertEqual(second.state.status, ProjectExecutionStatus.COMPLETED)
            self.assertEqual(second_executor.calls, [
                ("task-b", ProjectExecutableOperationKind.TEST_VERIFICATION, "provider-coding"),
            ])


if __name__ == "__main__":
    unittest.main()
