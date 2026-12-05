from pathlib import Path
from typing import Any

from agent.actions.command import CommandAction
from agent.actions.computer_use import ComputerUseActionExecutor
from agent.actions.create_directory import CreateDirectoryAction
from agent.actions.create_file import CreateFileAction
from agent.actions.delete_file import DeleteFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.git import GitAction
from agent.actions.ide import IdeAction
from agent.actions.list_files import ListFilesAction
from agent.actions.move_file import MoveFileAction
from agent.actions.process import ProcessAction
from agent.actions.read_file import ReadFileAction
from agent.actions.registry import ActionRegistry
from agent.actions.search_files import SearchFilesAction
from agent.actions.validator import ActionValidator
from agent.actions.write_file import WriteFileAction
from agent.command_executor import CommandExecutor
from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ActionDescriptorCatalogue,
)
from agent.computer_use.disclosure_service import ComputerUseDisclosureService
from agent.computer_use.disclosure_store import ComputerUseDisclosureStore
from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
from agent.computer_use.execution_use_case import ComputerUseExecutionUseCase
from agent.computer_use.ide_integration_adapter import IDEIntegrationAdapter
from agent.computer_use.local_application_integration_adapter import (
    LocalApplicationIntegrationAdapter,
)
from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.macos_native_input import MacOSNativeInputAdapter
from agent.computer_use.macos_payload_transfer import MacOSPayloadTransfer
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy
from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.observation_target_authorization import (
    ObservationTargetAuthorizationResolver,
)
from agent.computer_use.observation_tool_handler import ObservationToolHandler
from agent.computer_use.observation_tool_result import ObservationToolResultAssembler
from agent.computer_use.operation_action_execution import (
    OperationActionExecutionUseCase,
)
from agent.computer_use.operation_approved_text import OperationApprovedTextResolver
from agent.computer_use.operation_coordinator import OperationCoordinator
from agent.computer_use.operation_evidence_store import OperationEvidenceStore
from agent.computer_use.operation_target_resolution import OperationTargetResolver
from agent.computer_use.operation_terminal_verification import (
    OperationTerminalVerificationUseCase,
)
from agent.computer_use.operation_text_staging import OperationTextStager
from agent.computer_use.outcome_verification import ActionOutcomeVerificationService
from agent.computer_use.payload_store import ComputerUsePayloadStore
from agent.computer_use.process_evidence_adapter import ProcessEvidenceAdapter
from agent.computer_use.provider_tool_adapter_bindings import (
    ProviderToolAdapterRegistry,
)
from agent.computer_use.provider_tool_admission import ProviderToolAdmissionService
from agent.computer_use.provider_tool_capability_negotiation import (
    ProviderToolCapabilityNegotiationService,
    ProviderToolDiscoveryAdapterRegistry,
)
from agent.computer_use.provider_tool_capability_profile_resolver import (
    ProviderToolCapabilityProfileResolver,
)
from agent.computer_use.provider_tool_definitions import (
    build_computer_use_tool_registry,
)
from agent.computer_use.provider_tool_discovery_adapters import (
    AnthropicMessagesToolDiscoveryAdapter,
    GeminiGenerateContentToolDiscoveryAdapter,
    OllamaChatToolDiscoveryAdapter,
    OpenAIChatCompletionsToolDiscoveryAdapter,
)
from agent.computer_use.provider_tool_interaction_lifecycle import (
    ProviderToolInteractionLifecycle,
)
from agent.computer_use.provider_tool_mediator_orchestrator import (
    ProviderToolMediatorOrchestrator,
    ProviderToolMediatorTurnContext,
)
from agent.computer_use.provider_tool_mediator_profile import (
    ProviderToolMediatorProfileResolver,
)
from agent.computer_use.provider_tool_request_admission import (
    ProviderToolRequestAdmissionService,
)
from agent.computer_use.provider_tool_response_adapter import (
    OpenAIStructuredOutputToolResponseAdapter,
    ProviderToolResponseContext,
)
from agent.computer_use.provider_tool_response_ingress import (
    ProviderToolResponseIngress,
)
from agent.computer_use.provider_tool_turn import ProviderToolTurnContext
from agent.computer_use.session_lifecycle import reconcile_terminal_request_session
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.task_completion_attestation_store import (
    TaskCompletionAttestationStore,
)
from agent.computer_use.task_completion_evidence_store import (
    TaskCompletionEvidenceStore,
)
from agent.computer_use.task_completion_finalizer import TaskCompletionFinalizer
from agent.computer_use.task_postcondition_evidence_capture import (
    TaskPostconditionEvidenceCapture,
)
from agent.computer_use.task_postcondition_verifier import TaskPostconditionVerifier
from agent.computer_use.trusted_tool_consumer import TrustedProviderToolConsumer
from agent.computer_use.visual_evidence_store import VisualEvidenceStore
from agent.computer_use.workspace_evidence_adapter import WorkspaceEvidenceAdapter
from agent.computer_use.workspace_operation_store import WorkspaceOperationStore
from agent.context.project_context import ProjectContext
from agent.core.request_state import RequestStateManager
from agent.domain.autonomous_product_e2e_acceptance import (
    AutonomousProductE2EAcceptanceBoundary,
)
from agent.domain.diagnosis import DiagnosisEngine
from agent.domain.intelligence import IntelligenceBoundary, IntentIntakeBoundary
from agent.domain.intelligence_local_runtime import (
    DeterministicLocalIntelligenceRuntime,
)
from agent.domain.intelligence_runtime import (
    IntelligenceRuntimeBoundary,
    RuntimeIntelligenceAdapter,
)
from agent.domain.intent_understanding import (
    DeterministicIntentUnderstanding,
    IntentUnderstandingBoundary,
)
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.models import Project
from agent.domain.project_artifact import ArtifactManager
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
)
from agent.domain.provider_intelligence_assignment import (
    IntelligenceAssignmentBoundary,
    StructuredIntelligenceResultBoundary,
)
from agent.domain.recovery import RecoveryManager
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.software_factory_action_execution import (
    SoftwareFactoryActionExecutionBoundary,
)
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactBoundary
from agent.domain.software_factory_e2e_composition import (
    SoftwareFactoryE2ECompositionBoundary,
)
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
)
from agent.domain.software_factory_mission_completion_finalization import (
    SoftwareFactoryMissionCompletionFinalizationBoundary,
)
from agent.domain.software_factory_mission_e2e_composition import (
    SoftwareFactoryMissionE2ECompositionBoundary,
)
from agent.domain.software_factory_project_completion_admission import (
    SoftwareFactoryProjectCompletionAdmissionBoundary,
)
from agent.domain.software_factory_project_completion_finalization import (
    SoftwareFactoryProjectCompletionFinalizationBoundary,
)
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionBoundary,
)
from agent.domain.software_factory_project_lifecycle import (
    SoftwareFactoryProjectLifecycleBoundary,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionBoundary,
)
from agent.domain.task_scheduler import DeterministicTaskScheduler
from agent.domain.verification import VerificationEngine
from agent.domain.verification_diagnosis_recovery_loop import (
    VerificationDiagnosisRecoveryLoop,
)
from agent.execution.execution_engine import ExecutionEngine
from agent.execution.provider_bridge import ProviderBridge, configure_provider_runtime
from agent.execution.request_worker import RequestWorker
from agent.execution.workspace_visibility_verifier import WorkspaceVisibilityVerifier
from agent.filesystem import FileSystemManager
from agent.git_sandbox import GitSandbox
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.process_manager import ProcessManager
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_control_plane_materializer import (
    ProjectControlPlaneMaterializer,
)
from agent.project.project_creation_admission import ProjectCreationAdmissionBoundary
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_manager import ProjectManager
from agent.project.project_mission_initialization import (
    ProjectMissionInitializationBoundary,
)
from agent.project.project_revision_target_resolution_composition import (
    ProjectRevisionTargetResolutionComposition,
)
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.provider_manager import ProviderManager
from agent.providers.capability_profile_service import (
    default_capability_profile_service,
)
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.native_secrets import (
    NativeSecretStoreError,
    create_platform_secret_store,
)
from agent.providers.persistence import ProviderStore
from agent.providers.registry import ProviderRegistry
from agent.router.provider_registry import init_registry
from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationBoundary,
)
from agent.runtime.project_execution_application import (
    ProjectExecutionApplicationBoundary,
)
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationEntryPoint,
    SoftwareFactoryApplicationIntegrationBoundary,
)
from agent.runtime.software_factory_application_adapter import (
    SoftwareFactoryApplicationInvocationAdapter,
)
from agent.runtime.software_factory_application_caller import (
    SoftwareFactoryApplicationCaller,
)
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
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCase,
)
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeBoundary
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.intelligence_action_execution import (
    StructuredIntelligenceActionExecutionBoundary,
)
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
        return self._records.pop((identity.project_id, identity.workspace_id), None) is not None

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
        self._operation_evidence_stores: dict[str, OperationEvidenceStore] = {}
        self._computer_use_approval_stores: dict[str, Any] = {}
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
        self.computer_use_payload_store = ComputerUsePayloadStore()
        self.computer_use_disclosure_store = ComputerUseDisclosureStore()
        self.computer_use_session_store = ComputerUseSessionStore()
        task_evidence_root = self.computer_use_session_store.base_path.parent
        self.computer_use_task_evidence_store = TaskCompletionEvidenceStore(
            task_evidence_root / "computer_use_task_evidence",
        )
        self.computer_use_task_attestation_store = TaskCompletionAttestationStore(
            task_evidence_root / "computer_use_task_attestations",
        )
        self.computer_use_task_postcondition_verifier = TaskPostconditionVerifier(
            self.computer_use_task_evidence_store,
        )
        self.computer_use_disclosure_service = ComputerUseDisclosureService(
            self.computer_use_disclosure_store, self.computer_use_payload_store,
        )
        self.computer_use_payload_transfer = MacOSPayloadTransfer(
            self.computer_use_payload_store,
            self.process_manager,
        )
        self.computer_use_observation_registry = ObservationSnapshotRegistry()
        self.computer_use_visual_evidence_store = VisualEvidenceStore()
        self.computer_use_operation_target_resolver = OperationTargetResolver(
            self.computer_use_observation_registry,
            self.computer_use_visual_evidence_store,
        )
        self.computer_use_native_input = MacOSNativeInputAdapter(
            target_resolver=self.computer_use_operation_target_resolver,
            process_manager=self.process_manager,
            approved_text_resolver=OperationApprovedTextResolver(self.computer_use_payload_store),
        )
        self._payload_resources_closed = False
        self.git_sandbox = GitSandbox(self.workspace_manager)
        self.project_context = ProjectContext("default")

        # Runtime providers are created exclusively from user-managed definitions.
        # A fresh installation therefore has no implicit vendor providers.
        self.provider_manager = ProviderManager()
        # Natural-language admission and runtime execution must observe the
        # same user-managed provider runtime registry.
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

        self.computer_use_adapter = MacOSComputerAdapter(
            process_manager=self.process_manager,
            workspace_manager=self.workspace_manager,
            payload_transfer=self.computer_use_payload_transfer,
            observation_registry=self.computer_use_observation_registry,
        )
        self.computer_use_task_postcondition_evidence_capture = TaskPostconditionEvidenceCapture(
            adapter=self.computer_use_adapter,
            evidence_store=self.computer_use_task_evidence_store,
            session_store=self.computer_use_session_store,
        )
        self.computer_use_task_completion_finalizer = TaskCompletionFinalizer(
            session_store=self.computer_use_session_store,
            verifier=self.computer_use_task_postcondition_verifier,
            attestation_store=self.computer_use_task_attestation_store,
            request_state_getter=lambda request_id: self.request_manager.get(request_id),
            request_completion_guard=lambda request_id, operation: (
                self.request_manager.run_if_computer_use_completion_active(request_id, operation)
            ),
            evidence_capture=self.computer_use_task_postcondition_evidence_capture,
        )
        # Bind the attestation ledger before replaying SessionCompleted events.
        # Session recovery must precede parent Request recovery/terminal callbacks.
        self.computer_use_session_store.recover_interrupted()
        self.computer_use_capability_registry = self.computer_use_adapter.capability_registry
        self.computer_use_workspace_evidence_adapter = WorkspaceEvidenceAdapter(
            self.workspace_manager,
            self.computer_use_capability_registry,
        )
        self.computer_use_capability_registry.register(
            self.computer_use_workspace_evidence_adapter
        )
        self.computer_use_process_evidence_adapter = ProcessEvidenceAdapter(
            self.process_manager,
            self.computer_use_capability_registry,
        )
        self.computer_use_capability_registry.register(
            self.computer_use_process_evidence_adapter
        )
        # Generic IDE facade is trusted-registered even when no extension is
        # installed; discovery then reports unavailable without guessing an IDE.
        self.computer_use_ide_integration_adapter = IDEIntegrationAdapter(
            self.computer_use_capability_registry
        )
        self.computer_use_capability_registry.register(
            self.computer_use_ide_integration_adapter
        )
        # App-specific bridges are injected only by trusted composition.
        # No application bridge is bundled or auto-discovered by default.
        self.computer_use_local_application_adapter = LocalApplicationIntegrationAdapter(
            self.computer_use_capability_registry
        )
        self.computer_use_capability_registry.register(
            self.computer_use_local_application_adapter
        )
        self.computer_use_engine = ComputerUseEngine(
            self.computer_use_adapter,
            ComputerUsePolicy(
                # Semantic and visual input Actions remain gated until the live
                # macOS/TCC acceptance criteria in ADR-079 pass.
                allowed_actions=frozenset({
                    ComputerUseAction.LAUNCH_APPLICATION,
                    ComputerUseAction.FOCUS_APPLICATION,
                    ComputerUseAction.OBSERVE_UI_TEXT,
                    ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS,
                    ComputerUseAction.IMPORT_PAYLOAD,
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
        self.action_registry.register(ComputerUseActionExecutor(
            self.computer_use_engine,
            native_input_getter=lambda: self.computer_use_native_input,
        ))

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
        self.capability_profile_service = default_capability_profile_service()
        self.workspace_visibility_verifier = WorkspaceVisibilityVerifier(timeout_seconds=25.0)
        self.execution_engine = ExecutionEngine(
            self.orchestrator,
            self.project_context,
            self.process_manager,
            provider_registry=self.provider_registry,
            capability_profile_service=self.capability_profile_service,
            workspace_visibility_verifier=self.workspace_visibility_verifier,
        )

        self.request_manager = RequestStateManager(
            on_terminal=self._on_request_terminal,
            before_complete=self._before_request_completion,
            prepare_complete=self._prepare_request_completion,
        )
        self.computer_use_observation_tool_result_assembler = ObservationToolResultAssembler(
            request_state_manager=self.request_manager,
            session_store=self.computer_use_session_store,
            observation_registry=self.computer_use_observation_registry,
            visual_evidence_store=self.computer_use_visual_evidence_store,
        )
        self.computer_use_observation_target_authorization = (
            ObservationTargetAuthorizationResolver(self.request_manager)
        )
        self.computer_use_observation_tool_handler = ObservationToolHandler(
            request_state_manager=self.request_manager,
            observer=MacOSAccessibilityObserver(self.process_manager),
            observation_registry=self.computer_use_observation_registry,
            target_authorization=self.computer_use_observation_target_authorization,
            result_assembler=self.computer_use_observation_tool_result_assembler,
        )
        self.request_manager.recover_interrupted_requests()
        self.request_manager.reconcile_terminal_requests()
        self.computer_use_provider_interaction_lifecycle = ProviderToolInteractionLifecycle(
            request_state_manager=self.request_manager,
            session_store=self.computer_use_session_store,
        )
        # The canonical Computer Use Task runtime exposes only the bounded
        # application observation and Operation proposal Tools. CU-F Workspace
        # Tools remain outside this Registry and cannot be advertised here.
        self.provider_tool_schema_registry = build_computer_use_tool_registry(
            include_workspace_tools=False,
            include_workspace_tests=False,
        )
        self.provider_tool_adapter_registry = ProviderToolAdapterRegistry()
        self.provider_tool_discovery_adapter_registry = ProviderToolDiscoveryAdapterRegistry(
            (
                OpenAIChatCompletionsToolDiscoveryAdapter(
                    provider_registry=self.provider_registry,
                    tool_registry=self.provider_tool_schema_registry,
                ),
                OllamaChatToolDiscoveryAdapter(
                    provider_registry=self.provider_registry,
                    tool_registry=self.provider_tool_schema_registry,
                ),
                AnthropicMessagesToolDiscoveryAdapter(
                    provider_registry=self.provider_registry,
                    tool_registry=self.provider_tool_schema_registry,
                ),
                GeminiGenerateContentToolDiscoveryAdapter(
                    provider_registry=self.provider_registry,
                    tool_registry=self.provider_tool_schema_registry,
                ),
            ),
            transport_registry=self.provider_tool_adapter_registry,
        )
        self.provider_tool_capability_profile_resolver = ProviderToolCapabilityProfileResolver(
            provider_registry=self.provider_registry,
            provider_manager=self.provider_manager,
            tool_registry=self.provider_tool_schema_registry,
            adapter_registry=self.provider_tool_adapter_registry,
        )
        self.provider_tool_capability_negotiation_service = ProviderToolCapabilityNegotiationService(
            session_store=self.computer_use_session_store,
            profile_resolver=self.provider_tool_capability_profile_resolver,
            adapter_registry=self.provider_tool_discovery_adapter_registry,
            tool_registry=self.provider_tool_schema_registry,
            request_state_manager=self.request_manager,
        )
        self.provider_tool_admission_service = ProviderToolAdmissionService(
            session_store=self.computer_use_session_store,
            registry=self.provider_tool_schema_registry,
        )
        self.provider_tool_request_admission_service = ProviderToolRequestAdmissionService(
            request_state_manager=self.request_manager,
            session_store=self.computer_use_session_store,
            admission_service=self.provider_tool_admission_service,
        )
        self.application_intent_integration = ApplicationIntentIntegrationBoundary(
            intelligence=self.local_intelligence,
            materialization=self.mission_project_plan_materialization,
        )
        self.request_worker = RequestWorker(
            self.execution_engine,
            prepare_computer_use_completion=self._prepare_request_completion,
            computer_use_interaction_lifecycle=self.computer_use_provider_interaction_lifecycle,
            prepare_computer_use_tool_turn=self._prepare_computer_use_provider_tool_turn,
        )

        checkpoint_store = ProjectLifecycleCheckpointStore(
            Path(__file__).resolve().parent.parent / "data" / "project_lifecycle_checkpoints.json"
        )
        bootstrap_lifecycle = ProjectLifecycleComposer(
            ProjectLifecycleExecutor(
                self.action_executor,
                self.process_manager,
                checkpoint_store,
            ),
            checkpoint_store,
            ProjectVerificationIntegrator(),
        )
        self.project_manager = ProjectManager()
        self.project_control_plane_materializer = ProjectControlPlaneMaterializer(
            self.project_manager,
            self.workspace_manager,
        )
        self.project_bootstrap_integrator = ProjectBootstrapIntegrator(
            self.workspace_manager,
            self.project_manager,
            bootstrap_lifecycle,
        )
        self.project_mission_initialization = ProjectMissionInitializationBoundary(
            self.project_bootstrap_integrator,
        )
        self.project_creation_admission = ProjectCreationAdmissionBoundary(
            project_manager=self.project_manager,
            workspace_manager=self.workspace_manager,
            mission_initialization=self.project_mission_initialization,
            materializer=self.project_control_plane_materializer,
        )
        self.provider_bridge = ProviderBridge(
            provider_manager=self.provider_manager,
            definition_registry=self.provider_registry,
            credential_resolver=self.provider_credential_resolver,
            capability_profile_service=self.capability_profile_service,
        )
        self.provider_tool_mediator_profile_resolver = ProviderToolMediatorProfileResolver(
            provider_registry=self.provider_registry,
            provider_manager=self.provider_manager,
            credential_resolver=self.provider_credential_resolver,
        )
        self.provider_tool_mediator_response_ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.provider_tool_request_admission_service,
        )
        self.provider_tool_mediator_orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=self.provider_tool_mediator_profile_resolver,
            request_state_manager=self.request_manager,
            session_store=self.computer_use_session_store,
            interaction_lifecycle=self.computer_use_provider_interaction_lifecycle,
            schema_registry=self.provider_tool_schema_registry,
            response_ingress=self.provider_tool_mediator_response_ingress,
            target_authorization=self.computer_use_observation_target_authorization,
            transport=self._send_provider_tool_mediator,
        )
        self.project_execution_application = ProjectExecutionApplicationBoundary(
            workspace_manager=self.workspace_manager,
            process_manager=self.process_manager,
            provider_registry=self.provider_registry,
            capability_profile_service=self.capability_profile_service,
            provider_bridge=self.provider_bridge,
        )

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

    def _build_software_factory_project_e2e(
        self,
        *,
        mission,
        project: Project,
        project_plan,
    ) -> SoftwareFactoryProjectE2ECompositionBoundary:
        if not isinstance(project, Project):
            raise TypeError("project must be a Project")

        checkpoint_store = _InMemoryCheckpointStore()
        lifecycle_executor = ProjectLifecycleExecutor(
            self.action_executor,
            self.process_manager,
            checkpoint_store,
        )
        lifecycle_composer = ProjectLifecycleComposer(
            lifecycle_executor,
            checkpoint_store,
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

    def build_project_revision_target_resolution(
        self,
        *,
        project,
        mission,
        architecture_plan,
        execution_model,
        lifecycle_identity,
        project_version,
        artifact_manager,
        verification_by_reference,
    ) -> ProjectRevisionTargetResolutionComposition:
        return ProjectRevisionTargetResolutionComposition.from_canonical_state(
            project=project,
            mission=mission,
            architecture_plan=architecture_plan,
            execution_model=execution_model,
            lifecycle_identity=lifecycle_identity,
            project_version=project_version,
            artifact_manager=artifact_manager,
            filesystem=self.filesystem,
            verification_by_reference=verification_by_reference,
        )

    def _register_computer_use_approval_store(self, approval_store) -> None:
        """Register the durable approval store for parent-Request terminal cleanup."""
        base_path = getattr(approval_store, "base_path", None)
        if not isinstance(base_path, Path):
            raise TypeError("approval_store must expose its trusted Path storage root")
        if not callable(getattr(approval_store, "cancel_unconsumed_for_request", None)) or not callable(
            getattr(approval_store, "cancel_unconsumed_operations_for_request", None)
        ):
            raise TypeError("approval_store must support Request-scoped approval cancellation")
        key = str(base_path.absolute())
        existing = self._computer_use_approval_stores.get(key)
        if existing is not None and existing is not approval_store:
            raise ValueError("A different approval store is already registered for this path")
        if existing is None:
            self._computer_use_approval_stores[key] = approval_store
            # AgentContainer's Request recovery runs before API modules compose
            # their durable approval store. Re-run terminal callbacks once the
            # store is known so stale pending approvals are invalidated on startup.
            request_manager = getattr(self, "request_manager", None)
            if request_manager is not None:
                request_manager.reconcile_terminal_requests()

    def _operation_evidence_store_for(self, approval_store) -> OperationEvidenceStore:
        """Share one evidence-store lock per approval-store path in this process."""
        self._register_computer_use_approval_store(approval_store)
        base_path = getattr(approval_store, "base_path", None)
        if not isinstance(base_path, Path):
            raise TypeError("approval_store must expose its trusted Path storage root")
        evidence_path = base_path / "operation_evidence"
        key = str(evidence_path.absolute())
        store = self._operation_evidence_stores.get(key)
        if store is None:
            store = OperationEvidenceStore(evidence_path)
            self._operation_evidence_stores[key] = store
        return store

    def build_computer_use_execution_use_case(
        self,
        *,
        approval_store,
        conversation_id_for_request,
    ) -> ComputerUseExecutionUseCase:
        """Compose the normal Computer Use execution path.

        The request manager's admission lock serializes approval consumption
        with cancellation. The API layer supplies conversation ownership.
        """
        self._register_computer_use_approval_store(approval_store)
        coordinator = ComputerUseExecutionCoordinator(
            max_concurrent=1,
            max_pending=0,
        )
        return ComputerUseExecutionUseCase(
            approval_store=approval_store,
            action_executor=self.action_executor,
            coordinator=coordinator,
            request_state_getter=self.request_manager.get,
            conversation_id_for_request=conversation_id_for_request,
            request_admission=self.request_manager.run_if_computer_use_active,
            request_admission_release=self.request_manager.release_computer_use_execution_admission,
            target_revalidator=lambda request_id, action, parameters, timeout: (
                self.computer_use_engine._adapter.revalidate_observation_target(
                    request_id, ComputerUseAction(action), parameters, timeout
                )
            ),
        )

    def build_computer_use_provider_tool_consumer(
        self,
        *,
        approval_store,
        policy_version_resolver,
        handlers=None,
        workspace_operation_store: WorkspaceOperationStore | None = None,
    ) -> TrustedProviderToolConsumer:
        """Compose the CU-D application Tool consumer; CU-F remains disabled.

        The canonical Computer Use Registry intentionally excludes Workspace
        Tools. The optional Workspace store parameter is accepted for API
        compatibility only and is not composed into this consumer.
        """
        if handlers:
            raise ValueError("Provider Tool handlers must be composed from trusted Backend dependencies")
        self._register_computer_use_approval_store(approval_store)
        operation_coordinator = OperationCoordinator(
            request_state_manager=self.request_manager,
            session_store=self.computer_use_session_store,
            approval_store=approval_store,
            policy_version_resolver=policy_version_resolver,
            allowed_action_types_resolver=lambda _session: (
                self.computer_use_engine.allowed_operation_action_types
            ),
            workspace_root_id_resolver=lambda _session: (
                self.workspace_manager.get_workspace_identity()
            ),
            proposal_stager=OperationTextStager(self.computer_use_payload_store),
        )
        consumer = TrustedProviderToolConsumer(
            request_state_manager=self.request_manager,
            session_store=self.computer_use_session_store,
            schema_registry=self.provider_tool_schema_registry,
            handlers={
                "observe_application": self.computer_use_observation_tool_handler,
            },
            operation_coordinator=operation_coordinator,
        )
        self.request_worker.configure_computer_use_tool_consumer(consumer)
        return consumer

    def build_operation_action_execution_use_case(
        self,
        *,
        approval_store,
        conversation_id_for_request,
        catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ) -> OperationActionExecutionUseCase:
        """Compose the internal Operation Action executor.

        Its postcondition verifier is the trusted, registered macOS adapter.
        """
        verifier = ActionOutcomeVerificationService(
            self.computer_use_adapter,
            self.computer_use_capability_registry,
        )
        return OperationActionExecutionUseCase(
            approval_store=approval_store,
            action_executor=self.action_executor,
            engine=self.computer_use_engine,
            coordinator=ComputerUseExecutionCoordinator(
                max_concurrent=1,
                max_pending=0,
            ),
            request_state_getter=self.request_manager.get,
            conversation_id_for_request=conversation_id_for_request,
            request_fence_release=self.request_manager.release_operation_action_admission,
            request_scope_release=self.request_manager.release_operation_scope,
            outcome_verification_service=verifier,
            operation_evidence_store=self._operation_evidence_store_for(approval_store),
            evidence_reader=self.computer_use_capability_registry.read_evidence,
            approved_text_resolver=OperationApprovedTextResolver(self.computer_use_payload_store),
            native_input=self.computer_use_native_input,
            catalogue=catalogue,
        )

    def build_operation_terminal_verification_use_case(
        self,
        *,
        approval_store,
        conversation_id_for_request,
    ) -> OperationTerminalVerificationUseCase:
        """Compose read-only Operation verification and durable finalization.

        The request's Operation scope is released only after a durable
        terminal record has been written.
        """
        return OperationTerminalVerificationUseCase(
            approval_store=approval_store,
            evidence_store=self._operation_evidence_store_for(approval_store),
            verifier=self.computer_use_adapter,
            capability_registry=self.computer_use_capability_registry,
            request_state_getter=self.request_manager.get,
            conversation_id_for_request=conversation_id_for_request,
            request_scope_release=self.request_manager.release_operation_scope,
            request_scope_guard=self.request_manager.run_if_operation_scope_active,
            request_reconciliation_guard=self.request_manager.run_if_operation_reconciliation_allowed,
            session_store=self.computer_use_session_store,
        )

    def start_computer_use_payload_resources(self) -> None:
        """Recreate temporary stores only after prior artifacts are safely closed."""
        if not getattr(self, "_payload_resources_closed", False):
            return
        transfer_closed = self.computer_use_payload_transfer.close()
        store_closed = self.computer_use_payload_store.close()
        if not transfer_closed or not store_closed:
            raise RuntimeError(
                "Computer Use temporary artifacts could not be safely closed; "
                "refusing to replace their ownership indexes"
            )
        self.computer_use_payload_store = ComputerUsePayloadStore()
        self.computer_use_payload_transfer = MacOSPayloadTransfer(
            self.computer_use_payload_store,
            self.process_manager,
        )
        self.computer_use_disclosure_service = ComputerUseDisclosureService(
            self.computer_use_disclosure_store, self.computer_use_payload_store,
        )
        self.computer_use_engine._adapter._payload_transfer = self.computer_use_payload_transfer
        self.computer_use_native_input = MacOSNativeInputAdapter(
            target_resolver=self.computer_use_operation_target_resolver,
            process_manager=self.process_manager,
            approved_text_resolver=OperationApprovedTextResolver(self.computer_use_payload_store),
        )
        self._payload_resources_closed = False

    async def _prepare_computer_use_provider_tool_turn(self, request_id, interaction):
        """Negotiate and disclose the exact route selected for one live interaction."""
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("Request identity is invalid")
        if interaction.request_id != request_id:
            raise ValueError("Provider interaction belongs to another Request")
        session = self.computer_use_session_store.get(interaction.session_id)
        if (not isinstance(session, dict) or session.get("request_id") != request_id
            or session.get("active_iteration_id") != interaction.iteration_id
            or session.get("active_provider_interaction_id") != interaction.provider_interaction_id):
            raise RuntimeError("Provider interaction is not bound to the current Session turn")
        primary_provider_id = session.get("provider_id")
        primary_model_id = session.get("model_id")
        def record(route, status, *, reason_code=None, protocol=None, mediator_provider_id=None, mediator_model_id=None):
            saved = self.request_manager.record_computer_use_tool_route(request_id,
                session_id=interaction.session_id, iteration_id=interaction.iteration_id,
                provider_interaction_id=interaction.provider_interaction_id, route=route, status=status,
                reason_code=reason_code, provider_id=primary_provider_id, model_id=primary_model_id,
                protocol=protocol, mediator_provider_id=mediator_provider_id, mediator_model_id=mediator_model_id)
            if not saved:
                raise RuntimeError("Request-bound Computer Use route disclosure could not be persisted")
        task_manifest = session.get("task_postcondition_manifest")
        task_prompt_sha256 = task_manifest.get("task_sha256") if isinstance(task_manifest, dict) else None
        if not isinstance(task_prompt_sha256, str) or len(task_prompt_sha256) != 64 or any(char not in "0123456789abcdef" for char in task_prompt_sha256):
            raise RuntimeError("Original Request task digest is unavailable")
        try:
            capabilities = await self.provider_tool_capability_negotiation_service.negotiate(interaction.session_id)
        except Exception as exc:
            record("unavailable", "unavailable", reason_code="capability_negotiation_failed")
            raise RuntimeError("Computer Use capability negotiation failed closed") from exc
        if not capabilities.negotiated.advertised_tool_names:
            current_session = self.computer_use_session_store.get(interaction.session_id)
            mediator_profile = self.provider_tool_mediator_profile_resolver.resolve(current_session)
            request_state = self.request_manager.get(request_id)
            if mediator_profile is None or not isinstance(request_state, dict) or request_state.get("request_id") != request_id or not isinstance(request_state.get("prompt"), str):
                record("unavailable", "unavailable", reason_code="no_compatible_route")
                raise RuntimeError("No compatible native Tools or explicitly configured mediator is available")
            record("mediator", "selected", protocol=mediator_profile.protocol, mediator_provider_id=mediator_profile.provider_id, mediator_model_id=mediator_profile.model_id)
            return ProviderToolMediatorTurnContext(orchestrator=self.provider_tool_mediator_orchestrator,
                handle=interaction, task_text=request_state["prompt"], primary_provider_id=current_session["provider_id"])
        try:
            binding = self.provider_tool_adapter_registry.resolve_for_capabilities(capabilities)
            response_adapter = (OpenAIStructuredOutputToolResponseAdapter(self.provider_tool_schema_registry,
                allowed_tool_names=capabilities.negotiated.advertised_tool_names)
                if capabilities.tool_call_mode == "structured_output" else binding.response_adapter)
            response_ingress = ProviderToolResponseIngress(adapter=response_adapter, request_admission=self.provider_tool_request_admission_service)
            response_context = ProviderToolResponseContext(session_id=interaction.session_id, iteration_id=interaction.iteration_id,
                provider_interaction_id=interaction.provider_interaction_id)
            turn = ProviderToolTurnContext(capabilities=capabilities, response_context=response_context,
                task_prompt_sha256=task_prompt_sha256, session_store=self.computer_use_session_store,
                adapter_registry=self.provider_tool_adapter_registry, schema_registry=self.provider_tool_schema_registry,
                response_ingress=response_ingress)
        except (TypeError, ValueError, RuntimeError) as exc:
            record("unavailable", "unavailable", reason_code="adapter_binding_unavailable")
            raise RuntimeError("Computer Use Provider Tool adapter binding failed closed") from exc
        route = "structured_output" if capabilities.tool_call_mode == "structured_output" else "native_provider"
        record(route, "selected", protocol=capabilities.adapter_id)
        return turn
    async def _send_provider_tool_mediator(
        self,
        profile,
        request_id: str,
        projection: bytes,
        timeout_seconds: float,
        max_output_tokens: int,
    ):
        """Send one mediator request through its exact configured DynamicHTTP runtime."""
        if not self.provider_manager.is_dynamic(profile.provider_id):
            raise RuntimeError("Mediator runtime is not dynamic HTTP")
        runtime = self.provider_manager.get(profile.provider_id)
        definition = self.provider_registry.get(profile.provider_id)
        if (
            runtime is None
            or definition is None
            or getattr(runtime, "definition", None) != definition
            or not callable(getattr(runtime, "send_mediator", None))
        ):
            raise RuntimeError("Mediator runtime no longer matches its trusted definition")
        return await runtime.send_mediator(
            profile=profile,
            request_id=request_id,
            projection=projection,
            timeout_seconds=timeout_seconds,
            max_output_tokens=max_output_tokens,
        )

    async def invoke_computer_use_mediator(self, request_id: str, interaction):
        """Invoke the explicitly configured mediator for one active interaction."""
        state = self.request_manager.get(request_id)
        if (
            not isinstance(state, dict)
            or state.get("request_id") != request_id
            or not isinstance(state.get("prompt"), str)
        ):
            raise RuntimeError("Exact Request task text is unavailable for mediator projection")
        return await self.provider_tool_mediator_orchestrator.invoke(
            handle=interaction,
            task_text=state["prompt"],
        )

    def _prepare_request_completion(self, request_id: str) -> bool:
        """Capture and persist Task completion evidence outside the Request lock."""
        state = self.request_manager.get(request_id)
        if not isinstance(state, dict) or state.get("computer_use_enabled") is not True:
            return True
        session = self.computer_use_session_store.find_by_request(request_id)
        if not isinstance(session, dict):
            return False
        result = self.computer_use_task_completion_finalizer.prepare(
            session_id=session["session_id"],
            request_id=request_id,
        )
        return result.status == "prepared"

    def _before_request_completion(self, request_id: str) -> bool:
        """Commit the prepared Session event under the Request cancellation lock."""
        state = self.request_manager.get(request_id)
        if not isinstance(state, dict) or state.get("computer_use_enabled") is not True:
            return True
        session = self.computer_use_session_store.find_by_request(request_id)
        if not isinstance(session, dict):
            return False
        result = self.computer_use_task_completion_finalizer.commit(
            session_id=session["session_id"],
            request_id=request_id,
        )
        return result.status == "completed"

    def _on_request_terminal(self, request_id: str) -> int:
        """Invalidate unconsumed approvals, reconcile Session, then clean scoped resources."""
        errors: list[Exception] = []
        state = self.request_manager.get(request_id)
        approval_cleanup_failed = False
        if isinstance(state, dict) and state.get("computer_use_enabled") is True:
            for approval_store in tuple(self._computer_use_approval_stores.values()):
                for method_name in (
                    "cancel_unconsumed_for_request",
                    "cancel_unconsumed_operations_for_request",
                ):
                    method = getattr(approval_store, method_name, None)
                    if not callable(method):
                        continue
                    try:
                        method(request_id)
                    except Exception as exc:  # noqa: BLE001 - cleanup must aggregate every ordinary failure.
                        errors.append(exc)
                        approval_cleanup_failed = True
            # Do not terminalize the Session while a pending/approved durable
            # Operation may still be awaiting a user decision. A failed cleanup
            # is retried by RequestStateManager's existing terminal-cleanup path.
            if not approval_cleanup_failed:
                try:
                    reconcile_terminal_request_session(self.computer_use_session_store, state)
                except Exception as exc:  # noqa: BLE001 - preserve fail-closed reconciliation on any ordinary error.
                    errors.append(exc)
        asset_manager = getattr(self, "chat_asset_manager", None)
        if asset_manager is not None:
            try:
                if isinstance(state, dict) and state.get("status") == "completed":
                    asset_manager.clear_request(request_id, purpose="input")
                else:
                    asset_manager.clear_request(request_id)
            except Exception as exc:  # noqa: BLE001 - cleanup failures must be aggregated, not skipped.
                errors.append(exc)
        cleaned = 0
        try:
            cleaned = self.cleanup_computer_use_payloads_for_request(request_id)
        except Exception as exc:  # noqa: BLE001 - retain all cleanup failures for terminal retry.
            errors.append(exc)
        if errors:
            raise RuntimeError("Computer Use terminal reconciliation or cleanup failed") from errors[0]
        return cleaned

    def cleanup_computer_use_payloads_for_request(self, request_id: str) -> int:
        """Remove source bytes; keep app-staged copies until their bounded TTL.

        The target application may read a dispatched file asynchronously after
        the managed `open -a` process exits. Without a verified consumption
        signal, request termination is not a safe point to delete that copy.
        """
        self.computer_use_disclosure_store.cancel_unconsumed_for_request(request_id)
        capability_registry = getattr(self, "computer_use_capability_registry", None)
        if capability_registry is not None:
            capability_registry.clear_request(request_id)
        observation_registry = getattr(self, "computer_use_observation_registry", None)
        if observation_registry is not None:
            observation_registry.clear_request(request_id)
        visual_evidence_store = getattr(self, "computer_use_visual_evidence_store", None)
        if visual_evidence_store is not None:
            visual_evidence_store.clear_request(request_id)
        self.process_manager.clear_terminal_results(request_id)
        return self.computer_use_payload_store.cleanup_request(request_id)

    def cleanup_expired_computer_use_payloads(self) -> tuple[int, int]:
        """Retry failed terminal cleanup, then purge expired payload artifacts."""
        self.request_manager.retry_terminal_cleanup()
        self.process_manager.cleanup_expired_terminal_results()
        return (
            self.computer_use_payload_store.cleanup(),
            self.computer_use_payload_transfer.cleanup_expired(),
        )

    def close(self) -> None:
        """Release request-scoped OS helpers and all temporary payload files."""
        asset_manager = getattr(self, "chat_asset_manager", None)
        if asset_manager is not None:
            asset_manager.close()
        if getattr(self, "_payload_resources_closed", False):
            return
        try:
            self.process_manager.cancel_all()
        finally:
            try:
                self.computer_use_payload_transfer.close()
            finally:
                try:
                    self.computer_use_payload_store.close()
                finally:
                    self._payload_resources_closed = True

    def sync_provider_runtime(self) -> None:
        self.provider_manager.sync_dynamic(
            self.provider_registry.list(),
            self.provider_credential_resolver,
        )


container = AgentContainer()
