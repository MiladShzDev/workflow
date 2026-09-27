from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest
from agent.domain.durable_operation_execution import DurableOperationExecutionBoundary
from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.operation_outcome import OperationOutcomeStatus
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
from agent.domain.task_graph import TaskGraph
from agent.domain.project_execution_loop import ProjectTaskExecutionResult
from agent.domain.task_scheduler import TaskExecutionOutcome
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager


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

    def _routing(self, model: ProjectExecutionModel) -> ProjectTaskRoutingRequirements:
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-durable",
            requirements={
                "task-durable": __import__(
                    "agent.providers.routing",
                    fromlist=["TaskRoutingRequirements"],
                ).TaskRoutingRequirements(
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
            routing = self._routing(model)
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
            self.assertEqual(
                outcome_store.load(
                    next(iter(outcome_store._read_records())).split(":")[0],
                    1,
                ).status,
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


if __name__ == "__main__":
    unittest.main()
