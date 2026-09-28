"""Pure autonomous mission domain contracts for Phase 12/13. No Workspace, Provider, or execution side effects are permitted here."""

from agent.domain.autonomous_lifecycle import (
    MAX_LIFECYCLE_REASON_LENGTH,
    MAX_LIFECYCLE_REQUEST_ID_LENGTH,
    AutonomousExecutionLifecycle,
    AutonomousLifecycleInput,
    AutonomousLifecycleResult,
)
from agent.domain.diagnosis import (
    MAX_DIAGNOSIS_REASON_LENGTH,
    DiagnosisCategory,
    DiagnosisEngine,
    DiagnosisExecutionStatus,
    DiagnosisInput,
    DiagnosisResult,
)
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.intelligence_runtime import (
    IntelligenceRuntime,
    IntelligenceRuntimeBoundary,
    RuntimeIntelligenceAdapter,
    validate_runtime_intelligence_adapter,
)
from agent.domain.provider_intelligence_assignment import (
    IntelligenceAssignment,
    IntelligenceAssignmentBoundary,
    StructuredIntelligenceResult,
    StructuredIntelligenceResultBoundary,
)
from agent.domain.intelligence import (
    MAX_INTELLIGENCE_REASON_LENGTH,
    MAX_INTELLIGENCE_REQUEST_ID_LENGTH,
    MAX_PLAN_ID_LENGTH,
    Intelligence,
    IntelligenceBoundary,
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceProposal,
    IntelligenceRequest,
    IntentIntake,
    IntentIntakeBoundary,
)
from agent.domain.intent_understanding import (
    DeterministicIntentUnderstanding,
    IntentUnderstanding,
    IntentUnderstandingBoundary,
)
from agent.domain.intake import (
    IntakeKind,
    MissionIntakeClassification,
    MissionIntakeRequest,
    ProjectBootstrapPlan,
    ProjectBootstrapRequest,
)
from agent.domain.planner import ProjectPlan, ProjectPlanRequest, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.planner_proposal import SemanticPlannerProposal, SemanticPlannerProposalValidator
from agent.domain.planner_replan import BoundedReplanValidator, ReplanProposal
from agent.domain.semantic_planner import SemanticPlanner, SemanticPlannerBoundary
from agent.domain.semantic_planner_materializer import SemanticPlannerMaterializer
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_task_routing import (
    ProjectTaskCapabilityRoutingBoundary,
    ProjectTaskRoutingRequirements,
    ProjectTaskRoutingResult,
)
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_execution_loop import (
    ProjectExecutionLoop,
    ProjectExecutionLoopResult,
    ProjectTaskExecutionResult,
    ProjectTaskExecutor,
    ProjectTaskVerificationResult,
    ProjectTaskVerifier,
)
from agent.domain.task_scheduler import (
    DeterministicTaskScheduler,
    TaskDispatcher,
    TaskExecutionOutcome,
    TaskScheduleStatus,
    TaskScheduleWave,
    TaskScheduler,
    TaskSchedulingResult,
)
from agent.domain.recovery_integration import (
    MAX_INTEGRATION_ATTEMPT_INDEX,
    ProviderRetryRequest,
    RecoveryIntegrationBoundary,
    RecoveryIntegrationDecision,
    RecoveryIntegrationStrategy,
    TaskReplanRequest,
)
from agent.domain.recovery import (
    MAX_MISSION_RECOVERY_ATTEMPTS,
    MAX_RECOVERY_ATTEMPTS,
    MAX_RECOVERY_REASON_LENGTH,
    MAX_REPLAN_ATTEMPTS,
    MAX_RETRY_ATTEMPTS,
    RecoveryBudgetConsumption,
    RecoveryDecision,
    RecoveryInput,
    RecoveryManager,
    RecoveryPolicy,
    RecoveryStrategy,
)
from agent.domain.verification_diagnosis_recovery_loop import (
    VerificationDiagnosisRecoveryLoop,
    VerificationRecoveryLoopStatus,
    VerificationRecoveryLoopResult,
)
from agent.domain.project_revision_verification import (
    MAX_REVISION_VERIFICATION_REASON_LENGTH,
    RevisionAwareVerificationBoundary,
    RevisionAwareVerificationError,
    RevisionVerificationRecord,
    RevisionVerificationStatus,
)
from agent.domain.verification import (
    MAX_EVIDENCE_DETAIL_LENGTH,
    MAX_EVIDENCE_SOURCE_LENGTH,
    MAX_VERIFICATION_EVIDENCE,
    VerificationEngine,
    VerificationEvidence,
    VerificationInput,
    VerificationResult,
    VerificationStatus,
)
from agent.domain.project_dependency_graph import (
    ProjectDependencyEdge,
    ProjectDependencyGraph,
    ProjectDependencyRelationship,
)
from agent.domain.project_revision_impact import (
    ProjectExecutionStateEffect,
    ProjectImpact,
    ProjectImpactAnalysis,
    ProjectImpactAnalyzer,
    ProjectImpactStatus,
    ProjectRevisionScope,
    RevisionPlan,
    RevisionPlanBuilder,
    RevisionPreview,
    RevisionPreviewBuilder,
)
from agent.domain.project_target_catalog import (
    CanonicalProjectTargetCatalog,
    CrossProjectTargetCatalog,
    ProjectTargetCatalogRegistry,
)
from agent.domain.project_artifact import (
    MAX_ARTIFACT_ID_LENGTH,
    MAX_ARTIFACT_PATH_LENGTH,
    MAX_ARTIFACTS_PER_MANAGER,
    ArtifactManager,
    ProjectArtifact,
    ProjectArtifactKind,
    ArtifactOwnership,
    ArtifactOrigin,
    ArtifactOwnershipMetadata,
)
from agent.domain.project_revision_history import (
    ConflictingRevisionError,
    DuplicateRevisionError,
    JsonlRevisionHistoryStore,
    RevisionHistoryCorruptionError,
    RevisionHistoryError,
    RevisionHistoryStore,
)
from agent.domain.project_revision_planning import (
    ProjectRevisionPlanningComposition,
    ProjectRevisionPlanningError,
    ProjectRevisionPlanningResult,
)
from agent.domain.project_revision_execution_orchestration import (
    ProjectRevisionExecutionActivation,
    ProjectRevisionExecutionOrchestrationBoundary,
    ProjectRevisionExecutionOrchestrationError,
)
from agent.domain.project_revision_admission import (
    ProjectRevisionAdmissionComposition,
    ProjectRevisionAdmissionError,
    ProjectRevisionAdmissionResult,
)
from agent.domain.project_revision_control import (
    ArtifactMutationDecision,
    ConflictAnalysis,
    ConflictOutcome,
    ConflictResolutionPolicy,
    ProjectConflictDetector,
    ProjectVersionedState,
    ProjectVersioningBoundary,
    RevisionConflict,
    RevisionHistoryEntry,
    RevisionStateFingerprint,
    RevisionVersionCandidate,
    UserOwnedArtifactPolicy,
)
from agent.domain.project_lifecycle import (
    MAX_OPERATION_ID_LENGTH,
    MAX_PROJECT_ID_LENGTH,
    MAX_RESUME_TOKEN_LENGTH,
    MAX_TOTAL_STEPS,
    MAX_WORKSPACE_ID_LENGTH,
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.planner_specification import MissionPlanSpecification, MissionPlanSpecificationCompiler

__all__ = [
    "MAX_LIFECYCLE_REASON_LENGTH", "MAX_LIFECYCLE_REQUEST_ID_LENGTH", "AutonomousExecutionLifecycle", "AutonomousLifecycleInput", "AutonomousLifecycleResult",
    "MAX_DIAGNOSIS_REASON_LENGTH", "DiagnosisCategory", "DiagnosisEngine", "DiagnosisExecutionStatus", "DiagnosisInput", "DiagnosisResult",
    "MAX_INTELLIGENCE_REASON_LENGTH", "MAX_INTELLIGENCE_REQUEST_ID_LENGTH", "MAX_PLAN_ID_LENGTH",
    "IntelligenceRuntime", "IntelligenceRuntimeBoundary", "RuntimeIntelligenceAdapter", "validate_runtime_intelligence_adapter", "DeterministicLocalIntelligenceRuntime",
    "IntelligenceAssignment", "IntelligenceAssignmentBoundary", "StructuredIntelligenceResult", "StructuredIntelligenceResultBoundary",
    "Intelligence", "IntelligenceBoundary", "IntelligenceDecision", "IntelligenceDecisionKind", "IntelligenceProposal", "IntelligenceRequest", "IntentIntake", "IntentIntakeBoundary", "MissionProjectPlanMaterializationBoundary",
    "DeterministicIntentUnderstanding", "IntentUnderstanding", "IntentUnderstandingBoundary",
    "IntakeKind", "MissionIntakeClassification", "MissionIntakeRequest", "ProjectBootstrapPlan", "ProjectBootstrapRequest",
    "ProjectPlan", "ProjectPlanRequest", "ReplanPolicy", "ProjectExecutionLoop", "ProjectExecutionLoopResult", "ProjectTaskExecutionResult", "ProjectTaskExecutor", "ProjectTaskVerificationResult", "ProjectTaskVerifier", "ProjectPhase", "ProjectTaskCapabilityRoutingBoundary", "ProjectTaskRoutingRequirements", "ProjectTaskRoutingResult", "ProjectBatch", "ProjectExecutionModel", "ProjectExecutableOperation", "ProjectExecutableOperationBinding", "ProjectExecutableOperationKind", "ProjectExecutionState", "ProjectExecutionStatus", "ProjectExecutionVerificationStatus", "ProjectTaskExecutionState", "DeterministicTaskScheduler", "TaskDispatcher", "TaskExecutionOutcome", "TaskScheduleStatus", "TaskScheduleWave", "TaskScheduler", "TaskSchedulingResult",
    "PlannedTaskSpec", "ProjectPlanBuilder", "SemanticPlannerProposal", "SemanticPlannerProposalValidator", "ReplanProposal", "BoundedReplanValidator", "MissionPlanSpecification", "MissionPlanSpecificationCompiler", "SemanticPlannerMaterializer",
    "VerificationDiagnosisRecoveryLoop", "VerificationRecoveryLoopStatus", "VerificationRecoveryLoopResult",
    "MAX_EVIDENCE_DETAIL_LENGTH", "MAX_EVIDENCE_SOURCE_LENGTH", "MAX_VERIFICATION_EVIDENCE", "MAX_REVISION_VERIFICATION_REASON_LENGTH", "RevisionAwareVerificationBoundary", "RevisionAwareVerificationError", "RevisionVerificationRecord", "RevisionVerificationStatus", "VerificationEngine", "VerificationEvidence", "VerificationInput", "VerificationResult", "VerificationStatus",
    "MAX_MISSION_RECOVERY_ATTEMPTS", "MAX_RECOVERY_ATTEMPTS", "MAX_RECOVERY_REASON_LENGTH", "MAX_REPLAN_ATTEMPTS", "MAX_RETRY_ATTEMPTS", "RecoveryBudgetConsumption", "RecoveryDecision", "RecoveryInput", "RecoveryManager", "RecoveryPolicy", "RecoveryStrategy",
    "MAX_INTEGRATION_ATTEMPT_INDEX", "ProviderRetryRequest", "RecoveryIntegrationBoundary", "RecoveryIntegrationDecision", "RecoveryIntegrationStrategy", "TaskReplanRequest",
    "MAX_ARTIFACT_ID_LENGTH", "MAX_ARTIFACT_PATH_LENGTH", "MAX_ARTIFACTS_PER_MANAGER", "ArtifactManager", "ProjectArtifact", "ProjectArtifactKind", "ArtifactOwnership", "ArtifactOrigin", "ArtifactOwnershipMetadata",
    "CanonicalProjectTargetCatalog", "CrossProjectTargetCatalog", "ProjectTargetCatalogRegistry", "ProjectDependencyEdge", "ProjectDependencyGraph", "ProjectDependencyRelationship",
    "RevisionHistoryError", "DuplicateRevisionError", "ConflictingRevisionError", "RevisionHistoryCorruptionError", "RevisionHistoryStore", "JsonlRevisionHistoryStore", "ProjectExecutionStateEffect", "ProjectImpact", "ProjectImpactAnalysis", "ProjectImpactAnalyzer", "ProjectImpactStatus", "ProjectRevisionScope", "RevisionPlan", "RevisionPlanBuilder", "RevisionPreview", "RevisionPreviewBuilder", "ProjectVersionedState", "RevisionVersionCandidate", "ProjectVersioningBoundary", "ArtifactMutationDecision", "UserOwnedArtifactPolicy", "ConflictOutcome", "RevisionStateFingerprint", "RevisionConflict", "ConflictAnalysis", "ProjectConflictDetector", "ConflictResolutionPolicy", "RevisionHistoryEntry", "ProjectRevisionPlanningComposition", "ProjectRevisionPlanningError", "ProjectRevisionPlanningResult", "ProjectRevisionExecutionActivation", "ProjectRevisionExecutionOrchestrationBoundary", "ProjectRevisionExecutionOrchestrationError", "ProjectRevisionWorkspaceMutationExecutionBoundary", "ProjectRevisionWorkspaceMutationExecutionResult",
    "MAX_OPERATION_ID_LENGTH", "MAX_PROJECT_ID_LENGTH", "MAX_RESUME_TOKEN_LENGTH", "MAX_TOTAL_STEPS", "MAX_WORKSPACE_ID_LENGTH", "ProjectLifecycleCheckpoint", "ProjectLifecycleIdentity", "ProjectLifecycleOperation", "ProjectLifecycleStage", "ProjectLifecycleState",
]


# Keep the legacy package-level export lazy. The autonomous E2E acceptance
# composition imports software-factory boundaries that depend on project
# lifecycle composition; eagerly importing it here creates a package cycle.
def __getattr__(name: str):
    if name == "AutonomousProductE2EAcceptanceBoundary":
        from agent.domain.autonomous_product_e2e_acceptance import (
            AutonomousProductE2EAcceptanceBoundary,
        )
        return AutonomousProductE2EAcceptanceBoundary
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

from agent.domain.project_revision_workspace_mutation import (
    ProjectRevisionWorkspaceMutationBoundary,
    ProjectRevisionWorkspaceMutationError,
    ProjectRevisionWorkspaceMutationPlan,
    ProjectRevisionWorkspaceMutationExecutionBoundary,
    ProjectRevisionWorkspaceMutationExecutionResult,
)
