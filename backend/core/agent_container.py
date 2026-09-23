from datetime import datetime, timezone
from pathlib import Path

from agent.actions.command import CommandAction
from agent.actions.computer_use import ComputerUseActionExecutor
from agent.actions.create_directory import CreateDirectoryAction
from agent.actions.create_file import CreateFileAction
from agent.actions.delete_file import DeleteFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.validator import ActionValidator
from agent.actions.git import GitAction
from agent.actions.ide import IdeAction
from agent.actions.list_files import ListFilesAction
from agent.actions.move_file import MoveFileAction
from agent.actions.process import ProcessAction
from agent.actions.read_file import ReadFileAction
from agent.actions.registry import ActionRegistry
from agent.actions.search_files import SearchFilesAction
from agent.actions.write_file import WriteFileAction
from agent.command_executor import CommandExecutor
from agent.domain.models import Project
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.provider_intelligence_assignment import (
    IntelligenceAssignmentBoundary,
    StructuredIntelligenceResultBoundary,
)
from agent.domain.task_scheduler import DeterministicTaskScheduler
from agent.domain.verification import VerificationEngine
from agent.domain.diagnosis import DiagnosisEngine
from agent.domain.recovery import RecoveryManager
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.verification_diagnosis_recovery_loop import VerificationDiagnosisRecoveryLoop
from agent.semantic.intelligence_action_execution import StructuredIntelligenceActionExecutionBoundary
from agent.domain.intelligence import IntelligenceBoundary, IntentIntakeBoundary
from agent.domain.intelligence_runtime import RuntimeIntelligenceAdapter
from agent.domain.intelligence_runtime import IntelligenceRuntimeBoundary
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.autonomous_product_e2e_acceptance import AutonomousProductE2EAcceptanceBoundary
from agent.domain.intent_understanding import (
    DeterministicIntentUnderstanding,
    IntentUnderstandingBoundary,
)
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.software_factory_action_execution import SoftwareFactoryActionExecutionBoundary
from agent.domain.software_factory_e2e_composition import SoftwareFactoryE2ECompositionBoundary
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_project_e2e_composition import SoftwareFactoryProjectE2ECompositionBoundary
from agent.domain.software_factory_project_lifecycle import SoftwareFactoryProjectLifecycleBoundary
from agent.domain.software_factory_taskgraph_e2e_composition import SoftwareFactoryTaskGraphE2ECompositionBoundary
from agent.domain.software_factory_mission_e2e_composition import SoftwareFactoryMissionE2ECompositionBoundary
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
)
from agent.domain.software_factory_mission_completion_finalization import (
    SoftwareFactoryMissionCompletionFinalizationBoundary,
)
from agent.domain.software_factory_project_completion_admission import SoftwareFactoryProjectCompletionAdmissionBoundary
from agent.domain.software_factory_project_completion_finalization import SoftwareFactoryProjectCompletionFinalizationBoundary
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationEntryPoint,
    SoftwareFactoryApplicationIntegrationBoundary,
)
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeBoundary
from agent.runtime.software_factory_application_caller import SoftwareFactoryApplicationCaller
from agent.runtime.software_factory_application_use_case import SoftwareFactoryApplicationUseCase
from agent.runtime.software_factory_application_invocation import SoftwareFactoryApplicationInvocationBoundary
from agent.runtime.software_factory_application_adapter import SoftwareFactoryApplicationInvocationAdapter
from agent.runtime.software_factory_application_preparation import SoftwareFactoryApplicationPreparationBoundary
from agent.runtime.software_factory_application_preparation_invocation import SoftwareFactoryApplicationPreparationInvocationBoundary
from agent.runtime.software_factory_application_submission import SoftwareFactoryApplicationSubmissionBoundary
from agent.runtime.software_factory_project_intent_execution import SoftwareFactoryProjectIntentExecutionBoundary
from agent.runtime.application_project_intent_execution import ApplicationProjectIntentExecutionBoundary
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationBoundary
from agent.runtime.software_factory_application_task_input_binding import SoftwareFactoryApplicationTaskInputBindingBoundary
from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy
from agent.context.context_event_listener import ContextEventListener
from agent.context.context_tracker import ContextTracker
from agent.context.project_context import ProjectContext
from agent.core.request_state import RequestStateManager
from agent.events.event_manager import event_manager
from agent.execution.execution_engine import ExecutionEngine
from agent.execution.provider_bridge import ProviderBridge, configure_provider_runtime
from agent.execution.request_worker import RequestWorker
from agent.filesystem import FileSystemManager
from agent.git_sandbox import GitSandbox
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.semantic.action_mapper import ActionMapper
from agent.process_manager import ProcessManager
from agent.provider_manager import ProviderManager
from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.native_secrets import NativeSecretStoreError, create_platform_secret_store
from agent.providers.persistence import ProviderStore
from agent.providers.perplexity_web import PerplexityWebProvider
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.router.provider_registry import init_registry
from agent.workspace import WorkspaceManager


class _InMemoryCheckpointStore(ProjectLifecycleCheckpointStore):
    """Non-persistent checkpoint dependency for composition-only factory wiring."""

    def __init__(self) -> None:
        self._records: dict[tuple[str, str], ProjectLifecycleCheckpoint] = {}

    def save(self, checkpoint: ProjectLifecycleCheckpoint) -> None:
        self._records[(checkpoint.identity.project_id, checkpoint.identity.workspace_id)] = checkpoint

    def load(self, identity: ProjectLifecycleIdentity) -> ProjectLifecycleCheckpoint | None:
        return self._records.get((identity.project_id, identity.workspace_id))

    def delete(self, identity: ProjectLifecycleIdentity) -> bool:
        return self._records.pop(
            (identity.project_id, identity.workspace_id),
            None,
        ) is not None

    def exists(self, identity: ProjectLifecycleIdentity) -> bool:
        return (identity.project_id, identity.workspace_id) in self._records


class _UnavailableSecretStore:
    def get(self, reference: str):
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def set(self, reference: str, value: str) -> None:
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def delete(self, reference: str) -> bool:
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def has(self, reference: str) -> bool:
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def references(self) -> tuple[str, ...]:
        return ()


class AgentContainer:

    def __init__(self):
        # Phase 19 contract slots. No concrete Intelligence/provider is selected here.
        self.intent_intake_boundary = IntentIntakeBoundary()
        self.intent_understanding_boundary = IntentUnderstandingBoundary()
        self.intent_understanding = DeterministicIntentUnderstanding()
        self.intelligence_boundary = IntelligenceBoundary()
        self.intelligence_runtime_boundary = IntelligenceRuntimeBoundary()
        self.local_intelligence_runtime = DeterministicLocalIntelligenceRuntime()
        self.local_intelligence = RuntimeIntelligenceAdapter(self.local_intelligence_runtime)
        self.mission_project_plan_materialization = MissionProjectPlanMaterializationBoundary()
        self.autonomous_product_e2e_acceptance = AutonomousProductE2EAcceptanceBoundary(
            mission_execution_factory=lambda mission, project, project_plan: self._build_software_factory_project_e2e(
                mission=mission,
                project=project,
                project_plan=project_plan,
            ).mission_e2e,
        )
        self.intelligence_assignment_boundary = IntelligenceAssignmentBoundary()
        self.structured_intelligence_result_boundary = StructuredIntelligenceResultBoundary()
        self.task_scheduler = DeterministicTaskScheduler()
        self.verification_diagnosis_recovery_loop = VerificationDiagnosisRecoveryLoop(
            verification_engine=VerificationEngine(),
            diagnosis_engine=DiagnosisEngine(),
            recovery_manager=RecoveryManager(),
            recovery_integration=RecoveryIntegrationBoundary(),
        )
        self.workspace_manager = WorkspaceManager()
        self.filesystem = FileSystemManager(self.workspace_manager)
        self.command_executor = CommandExecutor()
        self.process_manager = ProcessManager()
        self.git_sandbox = GitSandbox(self.workspace_manager)
        self.project_context = ProjectContext("default")
        self.context_tracker = ContextTracker(self.project_context)
        self.context_listener = ContextEventListener(self.context_tracker)
        event_manager.subscribe_global(self.context_listener)

        self.provider_manager = ProviderManager()
        self.providers = {
            "chatgpt_web": ChatGPTWebProvider(),
            "claude_web": ClaudeWebProvider(),
            "gemini_web": GeminiWebProvider(),
            "copilot_web": CopilotWebProvider(),
            "perplexity_web": PerplexityWebProvider(),
        }
        for provider in self.providers.values():
            self.provider_manager.register(provider)
        init_registry(self.provider_manager)

        provider_store = ProviderStore(Path(__file__).resolve().parent.parent / "data" / "providers.json")
        self.provider_registry = ProviderRegistry(provider_store)
        self.provider_registry.load()
        try:
            secret_store = create_platform_secret_store()
        except NativeSecretStoreError:
            secret_store = _UnavailableSecretStore()
        self.provider_credential_resolver = ProviderCredentialResolver(secret_store)
        self.provider_manager.sync_dynamic(
            self.provider_registry.list(),
            self.provider_credential_resolver,
        )
        configure_provider_runtime(
            self.provider_manager,
            self.provider_registry,
            self.provider_credential_resolver,
        )

        self.provider_health = ProviderHealthTracker()
        self.provider_quota = ProviderQuotaTracker()
        self.provider_bridge = ProviderBridge(
            self.provider_manager,
            self.provider_registry,
            self.provider_credential_resolver,
        )

        self.computer_use_engine = ComputerUseEngine(
            MacOSComputerAdapter(),
            ComputerUsePolicy(
                allowed_actions=frozenset({
                    ComputerUseAction.LAUNCH_APPLICATION,
                    ComputerUseAction.FOCUS_APPLICATION,
                    ComputerUseAction.CLOSE_APPLICATION,
                    ComputerUseAction.READ_SCREEN,
                    ComputerUseAction.CLICK,
                    ComputerUseAction.TYPE_TEXT,
                    ComputerUseAction.PRESS_KEY,
                }),
                allow_destructive=False,
                require_confirmation_for_destructive=True,
                max_timeout_seconds=120,
            ),
        )

        self.action_registry = ActionRegistry()
        self.action_registry.register(CreateFileAction(self.filesystem))
        self.action_registry.register(WriteFileAction(self.filesystem))
        self.action_registry.register(ReadFileAction(self.filesystem))
        self.action_registry.register(DeleteFileAction(self.filesystem))
        self.action_registry.register(MoveFileAction(self.filesystem))
        self.action_registry.register(CreateDirectoryAction(self.filesystem))
        self.action_registry.register(ListFilesAction(self.filesystem))
        self.action_registry.register(SearchFilesAction(self.filesystem))
        self.action_registry.register(CommandAction(self.command_executor, self.workspace_manager))
        self.action_registry.register(ProcessAction(self.process_manager, self.workspace_manager))
        self.action_registry.register(IdeAction(self.process_manager, self.workspace_manager))
        self.action_registry.register(GitAction(self.git_sandbox))
        self.action_registry.register(ComputerUseActionExecutor(self.computer_use_engine))

        self.action_executor = ActionExecutor(
            self.action_registry,
            self.workspace_manager,
            self.command_executor,
        )
        self.semantic_action_execution_boundary = StructuredIntelligenceActionExecutionBoundary(
            action_mapper=ActionMapper(),
            action_validator=ActionValidator(
                self.action_registry,
                self.workspace_manager,
                self.command_executor,
            ),
            action_executor=self.action_executor,
        )
        self.action_planner = ActionPlanner()
        self.orchestrator = Orchestrator(
            self.action_executor,
            self.action_planner,
            self.process_manager,
        )
        self.execution_engine = ExecutionEngine(
            self.orchestrator,
            self.project_context,
            self.process_manager,
        )

        self.request_manager = RequestStateManager()
        self.request_manager.recover_interrupted_requests()
        self.application_intent_integration = ApplicationIntentIntegrationBoundary(
            intelligence=self.local_intelligence,
            materialization=self.mission_project_plan_materialization,
        )
        self.request_worker = RequestWorker(self.execution_engine)

        self.software_factory_runtime = SoftwareFactoryRuntimeBoundary(
            project_e2e_factory=self._build_software_factory_project_e2e,
        )
        self.software_factory_application = SoftwareFactoryApplicationIntegrationBoundary(
            runtime=self.software_factory_runtime,
        )
        self.software_factory_entry_point = SoftwareFactoryApplicationEntryPoint(
            application=self.software_factory_application,
        )
        self.software_factory_application_caller = SoftwareFactoryApplicationCaller(
            entry_point=self.software_factory_entry_point,
        )
        self.software_factory_application_use_case = SoftwareFactoryApplicationUseCase(
            caller=self.software_factory_application_caller,
        )
        self.software_factory_application_invocation = SoftwareFactoryApplicationInvocationBoundary(
            use_case=self.software_factory_application_use_case,
        )
        self.software_factory_application_adapter = SoftwareFactoryApplicationInvocationAdapter(
            invocation=self.software_factory_application_invocation,
        )
        self.software_factory_application_preparation = SoftwareFactoryApplicationPreparationBoundary()
        self.software_factory_application_preparation_invocation = SoftwareFactoryApplicationPreparationInvocationBoundary(
            preparation=self.software_factory_application_preparation,
            invocation_adapter=self.software_factory_application_adapter,
        )
        self.software_factory_application_submission = SoftwareFactoryApplicationSubmissionBoundary(
            preparation_invocation=self.software_factory_application_preparation_invocation,
            task_input_binding=SoftwareFactoryApplicationTaskInputBindingBoundary(),
        )

        self.software_factory_project_intent_execution = SoftwareFactoryProjectIntentExecutionBoundary(
            submission=self.software_factory_application_submission,
            task_input_factory=self._build_project_task_inputs,
        )
        self.application_project_intent_execution = ApplicationProjectIntentExecutionBoundary(
            project_execution=self.software_factory_project_intent_execution,
        )

    def _build_project_task_inputs(self, task):
        definitions = tuple(
            provider
            for provider in self.provider_registry.list()
            if provider.enabled and "coding" in provider.capabilities
        )
        if not definitions:
            raise ValueError("No enabled provider declares the coding capability")

        profiles = {
            provider.id: CapabilityProfile(
                provider_id=provider.id,
                capabilities=provider.capabilities,
                specialization_confidence={
                    capability: 1.0 for capability in provider.capabilities
                },
                reliability=0.0,
                evidence_count=0,
            )
            for provider in definitions
        }
        operation = (
            ProjectLifecycleOperation.TEST
            if "verify" in f"{task.title} {task.description}".lower()
            else ProjectLifecycleOperation.BUILD
        )
        lifecycle = ProjectLifecycleState(
            ProjectLifecycleIdentity(task.project_id, self._project_workspace_id(task)),
            ProjectLifecycleStage.READY,
        )
        return {
            "request_id": task.id,
            "requirements": TaskRoutingRequirements(task.id, ("coding",)),
            "registry": self.provider_registry,
            "profiles": profiles,
            "health": self.provider_health,
            "quota": self.provider_quota,
            "prompt": task.description,
            "bridge": self.provider_bridge,
            "lifecycle_state": lifecycle,
            "lifecycle_operation": operation,
            "operation_id": f"intent:{task.id}:operation",
            "evidence": (),
            "artifact_id": f"intent:{task.id}:artifact",
            "artifact_kind": ProjectArtifactKind.TEST_REPORT,
            "artifact_relative_path": f"artifacts/{task.id}.txt",
            "operation_criteria": tuple(task.acceptance_criteria) or ("task completed",),
            "orchestration_policy": None,
            "routing_policy": None,
            "now": datetime.now(timezone.utc),
        }

    def _project_workspace_id(self, task: Task) -> str:
        if not isinstance(task.project_id, str) or not task.project_id.strip():
            raise ValueError("task.project_id must be a non-empty string")
        return next(
            (
                project.workspace_id
                for project in getattr(self, "_active_project_context", ())
                if project.id == task.project_id
            ),
        ) if False else f"workspace-{task.project_id}"

    def _build_software_factory_project_e2e(
        self,
        *,
        mission,
        project: Project,
        project_plan,
    ) -> SoftwareFactoryProjectE2ECompositionBoundary:
        if not isinstance(project, Project):
            raise ValueError("project must be a Project")

        lifecycle_executor = ProjectLifecycleExecutor(
            self.action_executor,
            self.process_manager,
        )
        lifecycle_composer = ProjectLifecycleComposer(
            lifecycle_executor,
            _InMemoryCheckpointStore(),
            ProjectVerificationIntegrator(),
        )
        lifecycle = SoftwareFactoryProjectLifecycleBoundary(lifecycle_composer)
        artifact_manager = ArtifactManager(
            ProjectLifecycleIdentity(project.id, project.workspace_id),
            self.filesystem,
        )
        artifact = SoftwareFactoryArtifactBoundary(artifact_manager)
        action = SoftwareFactoryActionExecutionBoundary(self.action_executor)
        task_execution = SoftwareFactoryE2ECompositionBoundary(
            action_execution=action,
            project_lifecycle=lifecycle,
            artifact=artifact,
        )
        task_graph = SoftwareFactoryTaskGraphE2ECompositionBoundary(
            task_execution=task_execution,
        )
        mission_e2e = SoftwareFactoryMissionE2ECompositionBoundary(
            task_graph_execution=task_graph,
            completion_admission=SoftwareFactoryMissionCompletionAdmissionBoundary(),
            completion_finalization=SoftwareFactoryMissionCompletionFinalizationBoundary(),
        )
        return SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=mission_e2e,
            completion_admission=SoftwareFactoryProjectCompletionAdmissionBoundary(),
            completion_finalization=SoftwareFactoryProjectCompletionFinalizationBoundary(),
        )

    def sync_provider_runtime(self) -> None:
        self.provider_manager.sync_dynamic(
            self.provider_registry.list(),
            self.provider_credential_resolver,
        )


container = AgentContainer()
