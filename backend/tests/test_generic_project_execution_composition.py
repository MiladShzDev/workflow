from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from agent.domain.architecture_plan import ProjectArchitecturePlan, TechnologySelection
from agent.actions.create_file import CreateFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.filesystem import FileSystemManager
from agent.domain.models import Mission, MissionStatus, Project, TaskStatus
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_loop import (
    ProjectTaskExecutionResult,
    ProjectTaskVerificationResult,
)
from agent.domain.project_execution_state import (
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.provider_project_planning import ProjectDocumentationIntent, ValidatedProviderProjectPlan
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputContractBinding, TaskOutputMode
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.project.generic_project_execution_composition import (
    GenericProjectExecutionComposition,
    GenericProjectExecutionRequest,
)
from agent.project.project_control_plane_materializer import ProjectControlPlaneMaterializer
from agent.project.task_output_contract_executor import ProjectTaskContentProvider
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_manager import ProjectManager
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.workspace import WorkspaceManager


class RecordingExecutor:
    def __init__(self) -> None:
        self.calls = []

    async def execute(self, *, task, operation, routing):
        self.calls.append((task.id, operation.kind, routing.selected_provider_id))
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)


class FixedContentProvider:
    async def produce(self, *, task, routing, contract):
        return "contract-bound README content"


class InvalidJsonContentProvider:
    async def produce(self, *, task, routing, contract):
        return "{invalid json"


class RecordingVerifier:
    def __init__(self) -> None:
        self.calls = []

    async def verify(self, *, task, operation, execution):
        self.calls.append(task.id)
        return ProjectTaskVerificationResult(
            ProjectExecutionVerificationStatus.VERIFIED
        )


def build_validated_plan() -> ValidatedProviderProjectPlan:
    project = Project(
        id="project-25-5",
        name="Generic Executable Project",
        workspace_id="workspace-25-5",
    )
    mission = Mission(
        id="mission-25-5",
        project_id=project.id,
        title="Execute generic project",
        objective="Run a generic TaskGraph through the canonical execution loop.",
        acceptance_criteria=("Task execution is durable.",),
        status=MissionStatus.ACTIVE,
    )
    plan = ProjectPlanBuilder.build(
        plan_id="plan-25-5",
        request=ProjectPlanRequest(
            mission=mission,
            project=project,
            max_parallelism=1,
            max_tasks=4,
        ),
        tasks=(
            PlannedTaskSpec(
                id="task-25-5",
                title="Execute generic task",
                description="Exercise the canonical ProjectExecutionLoop.",
                acceptance_criteria=("Task reaches verified terminal state.",),
            ),
        ),
    )
    architecture_plan = ProjectArchitecturePlan(
        plan_id="plan-25-5",
        project_id=project.id,
        workspace_id=project.workspace_id,
        technology_selections=(TechnologySelection(category="language", name="Python", version="3.14"),),
        architecture_rules=("canonical actions",),
    )
    plan = replace(plan, architecture_plan=architecture_plan, architecture_rules=architecture_plan.architecture_rules)
    model = ProjectExecutionModel.from_project_plan(
        plan=plan,
        phases=(ProjectPhase("phase-25-5", 1, ("batch-25-5",)),),
        batches=(
            ProjectBatch(
                "batch-25-5",
                "phase-25-5",
                1,
                ("task-25-5",),
            ),
        ),
    )
    routing = ProjectTaskRoutingRequirements.from_model(
        model=model,
        workspace_id=project.workspace_id,
        requirements={
            "task-25-5": TaskRoutingRequirements(
                task_id="task-25-5",
                required_capabilities=("coding",),
                modality="text",
            )
        },
    )
    return ValidatedProviderProjectPlan(
        plan=plan,
        execution_model=model,
        routing_requirements=routing,
        project_intent="generic executable project",
        mission_objective=mission.objective,
        architecture_intent=("canonical execution loop",),
        architecture_plan=architecture_plan,
        documentation_intent=(ProjectDocumentationIntent(
            relative_path="README.md",
            purpose="Explain the generic project",
            phase_id="phase-25-5",
            batch_id="batch-25-5",
            task_id="task-25-5",
            content_responsibility="Describe project purpose and execution contract",
            verification_expectation="Confirm README exists and matches project intent",
        ),),
        execution_constraints=("max_parallelism=1",),
        verification_intent=("verify terminal task state",),
        schema_version="1",
        output_contracts=TaskOutputContractBinding(contracts=(TaskOutputContract(
            task_id="task-25-5",
            relative_path="README.md",
            mode=TaskOutputMode.CREATE_FILE,
        ),)),
    )


def build_operation_binding(plan: ValidatedProviderProjectPlan):
    return ProjectExecutableOperationBinding.from_model(
        model=plan.execution_model,
        workspace_id=plan.plan.project.workspace_id,
        operation_kinds={
            "task-25-5": ProjectExecutableOperationKind.ACTION_EXECUTION,
        },
    )


def build_providers():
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


class GenericProjectExecutionCompositionTests(unittest.IsolatedAsyncioTestCase):
    async def test_materialized_generic_project_enters_existing_execution_loop(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            plan = build_validated_plan()
            materializer.materialize(validated_plan=plan)
            restored = materializer.load(project_id=plan.plan.project.id)
            self.assertIsNotNone(restored)
            assert restored is not None
            self.assertEqual(restored.documentation_intent, plan.documentation_intent)
            self.assertEqual(restored.output_contracts, plan.output_contracts)
            self.assertEqual(restored.architecture_plan, plan.architecture_plan)
            self.assertEqual(restored.plan.architecture_rules, plan.plan.architecture_rules)

            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            executor = RecordingExecutor()
            verifier = RecordingVerifier()

            result = await GenericProjectExecutionComposition(
                materializer=materializer
            ).execute(
                request=GenericProjectExecutionRequest(
                    project_id=plan.plan.project.id,
                    workspace_id=plan.plan.project.workspace_id,
                    operation_binding=build_operation_binding(plan),
                    request_id_prefix="batch25-5",
                ),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
            )

            self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
            self.assertEqual(
                result.state.verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )
            self.assertEqual(executor.calls, [
                (
                    "task-25-5",
                    ProjectExecutableOperationKind.ACTION_EXECUTION,
                    "provider-coding",
                )
            ])
            self.assertEqual(verifier.calls, ["task-25-5"])

            persisted = state_store.load()
            self.assertIsNotNone(persisted)
            assert persisted is not None
            self.assertEqual(persisted.status, ProjectExecutionStatus.COMPLETED)
            self.assertEqual(persisted.task_state("task-25-5").status, TaskStatus.COMPLETED)

    async def test_contract_backed_execution_writes_only_the_admitted_output_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            plan = build_validated_plan()
            materializer.materialize(validated_plan=plan)
            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            action_registry = ActionRegistry()
            workspace_manager = WorkspaceManager(project_workspaces_root=root / "action-workspaces")
            workspace_manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(workspace_manager)
            action_registry.register(CreateFileAction(filesystem))
            action_executor = ActionExecutor(action_registry, workspace_manager)
            verifier = RecordingVerifier()

            result = await GenericProjectExecutionComposition(
                materializer=materializer
            ).execute(
                request=GenericProjectExecutionRequest(
                    project_id=plan.plan.project.id,
                    workspace_id=plan.plan.project.workspace_id,
                    operation_binding=build_operation_binding(plan),
                    request_id_prefix="batch25-7-contract",
                ),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                verifier=verifier,
                content_provider=FixedContentProvider(),
                action_executor=action_executor,
                filesystem_manager=filesystem,
            )

            self.assertEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
            self.assertEqual(
                (workspace.root_path / "README.md").read_text(encoding="utf-8"),
                "contract-bound README content",
            )
            self.assertFalse((workspace.root_path / "unexpected.txt").exists())
            self.assertEqual(verifier.calls, ["task-25-5"])

    async def test_invalid_registered_json_fails_before_workspace_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            original = build_validated_plan()
            plan = replace(
                original,
                output_contracts=TaskOutputContractBinding(
                    contracts=(
                        TaskOutputContract(
                            task_id="task-25-5",
                            relative_path="result.json",
                            mode=TaskOutputMode.CREATE_FILE,
                            format_id="json",
                        ),
                    )
                ),
                documentation_intent=(
                    replace(original.documentation_intent[0], relative_path="result.json"),
                ),
            )
            materializer.materialize(validated_plan=plan)
            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            action_registry = ActionRegistry()
            workspace_manager = WorkspaceManager(project_workspaces_root=root / "action-workspaces")
            workspace_manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(workspace_manager)
            action_registry.register(CreateFileAction(filesystem))
            action_executor = ActionExecutor(action_registry, workspace_manager)

            result = await GenericProjectExecutionComposition(
                materializer=materializer
            ).execute(
                request=GenericProjectExecutionRequest(
                    project_id=plan.plan.project.id,
                    workspace_id=plan.plan.project.workspace_id,
                    operation_binding=build_operation_binding(plan),
                    request_id_prefix="batch25-8-invalid-json",
                ),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                verifier=RecordingVerifier(),
                content_provider=InvalidJsonContentProvider(),
                action_executor=action_executor,
                filesystem_manager=filesystem,
            )

            self.assertNotEqual(result.state.status, ProjectExecutionStatus.COMPLETED)
            self.assertFalse((workspace.root_path / "result.json").exists())

    async def test_conflicting_prebound_output_path_blocks_before_provider_call(self):
        class CountingContentProvider:
            def __init__(self) -> None:
                self.calls = 0

            async def produce(self, *, task, routing, contract):
                self.calls += 1
                return "must not be requested"

        from agent.actions.models import ActionRequest

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            plan = build_validated_plan()
            materializer.materialize(validated_plan=plan)
            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            provider = CountingContentProvider()
            action_registry = ActionRegistry()
            action_workspace_manager = WorkspaceManager(
                project_workspaces_root=root / "action-workspaces"
            )
            action_workspace_manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(action_workspace_manager)
            action_registry.register(CreateFileAction(filesystem))
            action_executor = ActionExecutor(action_registry, action_workspace_manager)
            verifier = RecordingVerifier()
            operation_binding = ProjectExecutableOperationBinding.from_model(
                model=plan.execution_model,
                workspace_id=plan.plan.project.workspace_id,
                operation_kinds={
                    "task-25-5": ProjectExecutableOperationKind.ACTION_EXECUTION,
                },
                action_requests={
                    "task-25-5": ActionRequest(
                        name="create_file",
                        parameters={"path": "unexpected.txt", "content": "prebound"},
                    )
                },
            )

            result = await GenericProjectExecutionComposition(
                materializer=materializer
            ).execute(
                request=GenericProjectExecutionRequest(
                    project_id=plan.plan.project.id,
                    workspace_id=plan.plan.project.workspace_id,
                    operation_binding=operation_binding,
                    request_id_prefix="batch25-7-conflicting-path",
                ),
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                verifier=verifier,
                content_provider=provider,
                action_executor=action_executor,
                filesystem_manager=filesystem,
            )

            self.assertEqual(provider.calls, 0)
            self.assertFalse((workspace.root_path / "README.md").exists())
            self.assertFalse((workspace.root_path / "unexpected.txt").exists())
            self.assertEqual(verifier.calls, [])
            self.assertEqual(
                result.state.task_state("task-25-5").status,
                TaskStatus.BLOCKED,
            )

    async def test_terminal_project_cannot_be_executed_again_by_composition(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            plan = build_validated_plan()
            materializer.materialize(validated_plan=plan)
            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            executor = RecordingExecutor()
            verifier = RecordingVerifier()
            composition = GenericProjectExecutionComposition(materializer=materializer)
            request = GenericProjectExecutionRequest(
                project_id=plan.plan.project.id,
                workspace_id=plan.plan.project.workspace_id,
                operation_binding=build_operation_binding(plan),
                request_id_prefix="batch25-5-terminal",
            )

            await composition.execute(
                request=request,
                state_store=state_store,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
            )
            first_calls = len(executor.calls)

            with self.assertRaises(ValueError):
                await composition.execute(
                    request=request,
                    state_store=state_store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                )

            self.assertEqual(len(executor.calls), first_calls)

    async def test_identity_mismatch_fails_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            plan = build_validated_plan()
            materializer.materialize(validated_plan=plan)
            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            executor = RecordingExecutor()
            verifier = RecordingVerifier()
            binding = build_operation_binding(plan)

            with self.assertRaises(ValueError):
                await GenericProjectExecutionComposition(
                    materializer=materializer
                ).execute(
                    request=GenericProjectExecutionRequest(
                        project_id=plan.plan.project.id,
                        workspace_id="different-workspace",
                        operation_binding=binding,
                        request_id_prefix="batch25-5-identity",
                    ),
                    state_store=state_store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                )

            self.assertEqual(executor.calls, [])
            self.assertEqual(verifier.calls, [])

    async def test_missing_durable_project_fails_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(manager)
            plan = build_validated_plan()
            workspace = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            ).create_project_workspace(
                plan.plan.project.id,
                plan.plan.project.workspace_id,
            )
            state_store = ProjectExecutionStateStore(workspace)
            registry, profiles, health, quota = build_providers()
            executor = RecordingExecutor()
            verifier = RecordingVerifier()

            with self.assertRaises(ValueError):
                await GenericProjectExecutionComposition(
                    materializer=materializer
                ).execute(
                    request=GenericProjectExecutionRequest(
                        project_id=plan.plan.project.id,
                        workspace_id=plan.plan.project.workspace_id,
                        operation_binding=build_operation_binding(plan),
                        request_id_prefix="batch25-5-missing",
                    ),
                    state_store=state_store,
                    registry=registry,
                    profiles=profiles,
                    health=health,
                    quota=quota,
                    executor=executor,
                    verifier=verifier,
                )

            self.assertEqual(executor.calls, [])
            self.assertEqual(verifier.calls, [])


if __name__ == "__main__":
    unittest.main()
