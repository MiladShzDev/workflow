from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.durable_operation_execution import DurableOperationExecutionBoundary
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.operation_outcome import OperationOutcomeStatus
from agent.domain.operation_precondition import FilePrecondition
from agent.domain.side_effect_reconciliation import EffectClassification, ReconciliationResult, OperationIdentity
from agent.filesystem import FileSystemManager
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationKind,
    ProjectExecutableOperationBinding,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.domain.task_graph import TaskGraph
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectTaskExecutionResult,
    ProjectTaskVerificationResult,
)
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager


class _CrashAfterFileMutationExecutor:
    def __init__(self, filesystem: FileSystemManager) -> None:
        self.filesystem = filesystem
        self.calls = 0

    async def execute(self, *, task, operation, routing):
        self.calls += 1
        self.filesystem.write_text("durable.txt", "hello")
        raise RuntimeError("simulated crash after filesystem mutation")


class _RecordingExecutor:
    def __init__(self, *, raises: bool = False) -> None:
        self.calls = 0
        self.raises = raises

    async def execute(self, *, task, operation, routing):
        self.calls += 1
        if self.raises:
            raise RuntimeError("simulated process crash")
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)


class DurableOperationExecutionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    def _model(self) -> ProjectExecutionModel:
        project = Project("project-durable", "Durable Project", "workspace-durable")
        mission = Mission(
            "mission-durable",
            project.id,
            "Durable execution",
            "Exercise crash-safe operation outcomes",
            ("operation completes",),
        )
        task = Task(
            "task-durable",
            mission.id,
            project.id,
            "Write file",
            "Write a durable test file",
            ("file exists",),
        )
        graph = TaskGraph.from_tasks(
            graph_id="graph-durable",
            mission_id=mission.id,
            project_id=project.id,
            tasks=(task,),
            max_parallelism=1,
        )
        return ProjectExecutionModel(
            plan_id="plan-durable",
            project_id=project.id,
            task_graph=graph,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-durable",)),),
        )

    def _routing_requirements(self, model: ProjectExecutionModel):
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-durable",
            requirements={
                "task-durable": TaskRoutingRequirements(
                    task_id="task-durable",
                    required_capabilities=("coding",),
                    modality="text",
                )
            },
        )

    def _providers(self):
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                id="provider-durable",
                display_name="Durable Provider",
                provider_type=ProviderType.WEB,
                enabled=True,
            )
        )
        profiles = {
            "provider-durable": CapabilityProfile(
                provider_id="provider-durable",
                capabilities=("coding",),
                specialization_confidence={"coding": 1.0},
                modalities=("text",),
                reliability=1.0,
                latency_p50_ms=1.0,
            )
        }
        return registry, profiles, ProviderHealthTracker(), ProviderQuotaTracker()

    def _operation_binding(self, model: ProjectExecutionModel):
        request = ActionRequest(
            "write_file",
            {"path": "durable.txt", "content": "hello"},
        )
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-durable",
            operation_kinds={"task-durable": ProjectExecutableOperationKind.ACTION_EXECUTION},
            action_requests={"task-durable": request},
        )


    def _running_state(
        self,
        model: ProjectExecutionModel,
    ) -> ProjectExecutionState:
        initial = ProjectExecutionState.initial(
            model,
            workspace_id="workspace-durable",
        )
        return ProjectExecutionState(
            project_id=initial.project_id,
            workspace_id=initial.workspace_id,
            plan_id=initial.plan_id,
            status=ProjectExecutionStatus.RUNNING,
            current_phase_id="phase-1",
            current_batch_id="batch-1",
            active_task_id="task-durable",
            tasks=(
                ProjectTaskExecutionState(
                    task_id="task-durable",
                    status=TaskStatus.RUNNING,
                    attempt_count=1,
                    verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                ),
            ),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            recovery_attempts=0,
            replan_attempts=0,
            plan_revision_id=initial.plan_revision_id,
            execution_lineage_id=initial.execution_lineage_id,
        )

    async def test_provider_execution_bypasses_action_request_durability_boundary(self):
        model = self._model()
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-durable",
            operation_kinds={
                "task-durable": ProjectExecutableOperationKind.PROVIDER_EXECUTION,
            },
        )
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace(
                "project-durable",
                "workspace-durable",
            )
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(
                self._running_state(model),
                model=model,
                operation_binding=binding,
            )
            intent_store = OperationIntentStore(
                workspace.state_path / "operation-intents.json"
            )
            outcome_store = OperationOutcomeStore(
                workspace.state_path / "operation-outcomes.json"
            )
            executor = _RecordingExecutor()
            boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=executor,
                request_resolver=lambda *_: (_ for _ in ()).throw(
                    AssertionError("provider execution must not require an ActionRequest")
                ),
            )

            result = await boundary.execute(
                task=task,
                operation=operation,
                routing=type("Routing", (), {"routable": True})(),
            )

            self.assertEqual(result.status, TaskStatus.COMPLETED)
            self.assertEqual(executor.calls, 1)
            self.assertEqual(intent_store._read_records(), set())
            self.assertEqual(outcome_store._read_records(), {})


    async def test_crash_after_in_progress_becomes_unknown_and_never_reexecutes(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace(
                "project-durable",
                "workspace-durable",
            )
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(
                self._running_state(model),
                model=model,
                operation_binding=binding,
            )
            intent_store = OperationIntentStore(
                workspace.state_path / "operation-intents.json"
            )
            outcome_store = OperationOutcomeStore(
                workspace.state_path / "operation-outcomes.json"
            )
            first = _RecordingExecutor(raises=True)
            boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=first,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            result = await boundary.execute(
                task=task,
                operation=operation,
                routing=type(
                    "Routing",
                    (),
                    {"routable": True},
                )(),
            )
            self.assertEqual(result.status, TaskStatus.BLOCKED)
            intent = intent_store.load(next(iter(intent_store._read_records())))
            self.assertIsNotNone(intent)
            self.assertEqual(
                outcome_store.load(intent.operation_id, intent.attempt).status,
                OperationOutcomeStatus.UNKNOWN,
            )
            recreated = _RecordingExecutor()
            recreated_boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=recreated,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            replay = await recreated_boundary.execute(
                task=task,
                operation=operation,
                routing=type("Routing", (), {"routable": True})(),
            )
            self.assertEqual(replay.status, TaskStatus.BLOCKED)
            self.assertEqual(recreated.calls, 0)

    async def test_project_execution_loop_rehydrates_running_state_and_fails_closed(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace(
                "project-durable",
                "workspace-durable",
            )
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(
                self._running_state(model),
                model=model,
                operation_binding=binding,
            )
            intent_store = OperationIntentStore(
                workspace.state_path / "operation-intents.json"
            )
            outcome_store = OperationOutcomeStore(
                workspace.state_path / "operation-outcomes.json"
            )
            underlying = _RecordingExecutor(raises=True)
            durable = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=underlying,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            registry, profiles, health, quota = self._providers()

            class Verifier:
                async def verify(self, *, task, operation, execution):
                    return ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED
                    )

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-durable",
                operation_binding=binding,
                routing_requirements=self._routing_requirements(model),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=durable,
                verifier=Verifier(),
                request_id_prefix="durable-crash-recovery",
            )

            self.assertEqual(result.scheduling.status.value, "blocked")
            self.assertEqual(result.scheduling.stopped_task_id, "task-durable")
            self.assertEqual(underlying.calls, 1)
            self.assertEqual(result.state.status, ProjectExecutionStatus.BLOCKED)
            intent = intent_store.load(next(iter(intent_store._read_records())))
            self.assertIsNotNone(intent)
            self.assertEqual(
                outcome_store.load(intent.operation_id, intent.attempt).status,
                OperationOutcomeStatus.UNKNOWN,
            )

    async def test_filesystem_precondition_is_snapshotted_once_and_reused_after_crash(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace("project-durable", "workspace-durable")
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(self._running_state(model), model=model, operation_binding=binding)
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")
            filesystem_manager = WorkspaceManager(project_workspaces_root=workspace.root_path.parent)
            filesystem_manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(filesystem_manager)

            first_executor = _CrashAfterFileMutationExecutor(filesystem)
            first = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=first_executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
                filesystem_precondition_resolver=lambda intent: FilePrecondition(existed=False),
            )
            routing = type("Routing", (), {"routable": True})()
            crashed = await first.execute(task=task, operation=operation, routing=routing)
            self.assertEqual(crashed.status, TaskStatus.BLOCKED)
            records = intent_store._read_records()
            self.assertEqual(len(records), 1)
            intent = intent_store.load(next(iter(records)))
            self.assertFalse(intent.filesystem_precondition.existed)
            original_operation_id = intent.operation_id
            original_attempt = intent.attempt
            self.assertEqual(
                outcome_store.load(intent.operation_id, intent.attempt).status,
                OperationOutcomeStatus.UNKNOWN,
            )

            def must_not_resnapshot(_intent):
                raise AssertionError("restart must reuse the durable precondition")

            second = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=_RecordingExecutor(),
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
                filesystem_precondition_resolver=must_not_resnapshot,
            )
            resumed = await second.execute(task=task, operation=operation, routing=routing)
            self.assertEqual(resumed.status, TaskStatus.BLOCKED)
            resumed_intent = intent_store.load(original_operation_id)
            self.assertIsNotNone(resumed_intent)
            self.assertEqual(resumed_intent.operation_id, original_operation_id)
            self.assertEqual(resumed_intent.attempt, original_attempt)
            self.assertTrue((workspace.root_path / "durable.txt").is_file())

    async def test_canonical_loop_consumes_present_reconciliation_without_duplicate_execution(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace("project-durable", "workspace-durable")
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(self._running_state(model), model=model, operation_binding=binding)
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")

            first = _RecordingExecutor(raises=True)
            initial_boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=first,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            routing = type("Routing", (), {"routable": True})()
            crashed = await initial_boundary.execute(
                task=task,
                operation=operation,
                routing=routing,
            )
            self.assertEqual(crashed.status, TaskStatus.BLOCKED)

            reconciliation_calls = 0

            def reconcile(intent, outcome):
                nonlocal reconciliation_calls
                reconciliation_calls += 1
                return ReconciliationResult(
                    identity=OperationIdentity.from_intent(intent),
                    effect=EffectClassification.EFFECT_PRESENT,
                    reason="durable filesystem evidence proves the effect",
                )

            recreated = _RecordingExecutor(raises=True)
            durable = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=recreated,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
                reconciliation_handler=reconcile,
            )
            registry, profiles, health, quota = self._providers()

            class Verifier:
                async def verify(self, *, task, operation, execution):
                    return ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED
                    )

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-durable",
                operation_binding=binding,
                routing_requirements=self._routing_requirements(model),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=durable,
                verifier=Verifier(),
                request_id_prefix="canonical-reconcile",
            )
            self.assertEqual(result.scheduling.status.value, "completed")
            self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
            self.assertEqual(result.state.task_state(task.id).attempt_count, 1)
            self.assertEqual(recreated.calls, 0)
            self.assertEqual(reconciliation_calls, 1)

    async def test_succeeded_outcome_prevents_duplicate_execution(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace(
                "project-durable",
                "workspace-durable",
            )
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(
                self._running_state(model),
                model=model,
                operation_binding=binding,
            )
            intent_store = OperationIntentStore(
                workspace.state_path / "operation-intents.json"
            )
            outcome_store = OperationOutcomeStore(
                workspace.state_path / "operation-outcomes.json"
            )
            executor = _RecordingExecutor()
            boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            routing = type("Routing", (), {"routable": True})()
            first = await boundary.execute(task=task, operation=operation, routing=routing)
            second = await boundary.execute(task=task, operation=operation, routing=routing)
            self.assertEqual(first.status, TaskStatus.COMPLETED)
            self.assertEqual(second.status, TaskStatus.COMPLETED)
            self.assertEqual(executor.calls, 1)


    async def test_unresolved_discovery_does_not_require_handler_when_no_candidate_exists(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace("project-durable", "workspace-durable")
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(self._running_state(model), model=model, operation_binding=binding)
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")
            executor = _RecordingExecutor()
            boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )

            result = await boundary.reconcile_unresolved(
                task=task,
                operation=operation,
            )

            self.assertIsNone(result)
            self.assertEqual(executor.calls, 0)


    async def test_canonical_loop_retries_after_absent_reconciliation(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace("project-durable", "workspace-durable")
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(self._running_state(model), model=model, operation_binding=binding)
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")

            crashed_executor = _RecordingExecutor(raises=True)
            crashed_boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=crashed_executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            routing = type("Routing", (), {"routable": True})()
            crashed = await crashed_boundary.execute(task=task, operation=operation, routing=routing)
            self.assertEqual(crashed.status, TaskStatus.BLOCKED)

            def reconcile(intent, outcome):
                return ReconciliationResult(
                    identity=OperationIdentity.from_intent(intent),
                    effect=EffectClassification.EFFECT_ABSENT,
                    reason="bounded evidence proves the side effect is absent",
                )

            retry_executor = _RecordingExecutor()
            durable = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=retry_executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
                reconciliation_handler=reconcile,
            )
            registry, profiles, health, quota = self._providers()

            class Verifier:
                async def verify(self, *, task, operation, execution):
                    return ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED
                    )

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-durable",
                operation_binding=binding,
                routing_requirements=self._routing_requirements(model),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=durable,
                verifier=Verifier(),
                request_id_prefix="canonical-reconcile-absent",
            )
            self.assertEqual(result.scheduling.status.value, "completed")
            self.assertEqual(retry_executor.calls, 1)

    async def test_canonical_loop_keeps_unknown_reconciliation_fail_closed(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace("project-durable", "workspace-durable")
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(self._running_state(model), model=model, operation_binding=binding)
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")

            crashed_executor = _RecordingExecutor(raises=True)
            crashed_boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=crashed_executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            routing = type("Routing", (), {"routable": True})()
            crashed = await crashed_boundary.execute(task=task, operation=operation, routing=routing)
            self.assertEqual(crashed.status, TaskStatus.BLOCKED)

            def reconcile(intent, outcome):
                return ReconciliationResult(
                    identity=OperationIdentity.from_intent(intent),
                    effect=EffectClassification.EFFECT_UNKNOWN,
                    reason="bounded evidence is inconclusive",
                )

            recreated = _RecordingExecutor()
            durable = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=recreated,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
                reconciliation_handler=reconcile,
            )
            registry, profiles, health, quota = self._providers()

            class Verifier:
                async def verify(self, *, task, operation, execution):
                    return ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED
                    )

            result = await ProjectExecutionLoop().run(
                model=model,
                workspace_id="workspace-durable",
                operation_binding=binding,
                routing_requirements=self._routing_requirements(model),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=durable,
                verifier=Verifier(),
                request_id_prefix="canonical-reconcile-unknown",
            )
            self.assertEqual(result.scheduling.status.value, "blocked")
            self.assertEqual(result.state.status, ProjectExecutionStatus.BLOCKED)
            self.assertEqual(recreated.calls, 0)

    async def test_canonical_loop_rejects_reconciliation_identity_mismatch(self):
        model = self._model()
        binding = self._operation_binding(model)
        task = model.task_graph.get_task("task-durable")
        operation = binding.resolve(task)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory),
            ).create_project_workspace("project-durable", "workspace-durable")
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(self._running_state(model), model=model, operation_binding=binding)
            intent_store = OperationIntentStore(workspace.state_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.state_path / "operation-outcomes.json")

            crashed_executor = _RecordingExecutor(raises=True)
            crashed_boundary = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=crashed_executor,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
            )
            routing = type("Routing", (), {"routable": True})()
            crashed = await crashed_boundary.execute(task=task, operation=operation, routing=routing)
            self.assertEqual(crashed.status, TaskStatus.BLOCKED)

            def reconcile(intent, outcome):
                identity = OperationIdentity.from_intent(intent)
                return ReconciliationResult(
                    identity=OperationIdentity(
                        project_id=identity.project_id,
                        workspace_id=identity.workspace_id,
                        task_id="stale-task",
                        plan_id=identity.plan_id,
                        plan_revision_id=identity.plan_revision_id,
                        execution_lineage_id=identity.execution_lineage_id,
                        operation_id=identity.operation_id,
                        action_name=identity.action_name,
                        parameters_fingerprint=identity.parameters_fingerprint,
                        attempt=identity.attempt,
                    ),
                    effect=EffectClassification.EFFECT_PRESENT,
                    reason="stale identity must fail closed",
                )

            recreated = _RecordingExecutor()
            durable = DurableOperationExecutionBoundary(
                model=model,
                workspace_id="workspace-durable",
                state_store=state_store,
                intent_store=intent_store,
                outcome_store=outcome_store,
                executor=recreated,
                request_resolver=lambda current_task, current_operation: current_operation.action_request,
                reconciliation_handler=reconcile,
            )
            registry, profiles, health, quota = self._providers()

            class Verifier:
                async def verify(self, *, task, operation, execution):
                    return ProjectTaskVerificationResult(
                        ProjectExecutionVerificationStatus.VERIFIED
                    )

            with self.assertRaises(ValueError):
                await ProjectExecutionLoop().run(
                    model=model,
                    workspace_id="workspace-durable",
                    operation_binding=binding,
                    routing_requirements=self._routing_requirements(model),
                    state_store=state_store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=durable,
                    verifier=Verifier(),
                    request_id_prefix="canonical-reconcile-stale",
                )
            self.assertEqual(recreated.calls, 0)


if __name__ == "__main__":
    unittest.main()
