from __future__ import annotations

from dataclasses import dataclass

from agent.domain.intake import ProjectBootstrapPlan
from agent.domain.models import Task
from agent.domain.project_artifact import ArtifactManager, ProjectArtifact, ProjectArtifactKind
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.verification import VerificationInput
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor, ProjectOperationResult
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_verification_integrator import (
    ProjectVerificationIntegrationResult,
    ProjectVerificationIntegrator,
)


@dataclass(frozen=True, slots=True)
class ProjectBootstrapCompositionResult:
    plan: ProjectBootstrapPlan
    lifecycle_state: ProjectLifecycleState


class ProjectLifecycleComposer:
    """Compose the Phase 16 lifecycle boundaries without owning their authorities."""

    def __init__(
        self,
        executor: ProjectLifecycleExecutor,
        checkpoint_store: ProjectLifecycleCheckpointStore,
        verification_integrator: ProjectVerificationIntegrator,
    ) -> None:
        if not isinstance(executor, ProjectLifecycleExecutor):
            raise TypeError("executor must be ProjectLifecycleExecutor")
        if not isinstance(checkpoint_store, ProjectLifecycleCheckpointStore):
            raise TypeError("checkpoint_store must be ProjectLifecycleCheckpointStore")
        if not isinstance(verification_integrator, ProjectVerificationIntegrator):
            raise TypeError("verification_integrator must be ProjectVerificationIntegrator")
        self._executor = executor
        self._checkpoint_store = checkpoint_store
        self._verification_integrator = verification_integrator

    @staticmethod
    def bootstrap(
        plan: ProjectBootstrapPlan,
        state: ProjectLifecycleState,
    ) -> ProjectBootstrapCompositionResult:
        if not isinstance(plan, ProjectBootstrapPlan):
            raise ValueError("plan must be ProjectBootstrapPlan")
        if not isinstance(state, ProjectLifecycleState):
            raise ValueError("state must be ProjectLifecycleState")
        identity = ProjectLifecycleIdentity(plan.project.project_id, plan.project.workspace_id)
        if state.identity != identity:
            raise ValueError("bootstrap identity does not match lifecycle identity")
        if state.stage is not ProjectLifecycleStage.PLANNED:
            raise ValueError("bootstrap requires PLANNED lifecycle state")
        return ProjectBootstrapCompositionResult(
            plan=plan,
            lifecycle_state=state.transition(ProjectLifecycleStage.BOOTSTRAPPING),
        )

    @staticmethod
    def complete_bootstrap(
        state: ProjectLifecycleState,
        *,
        succeeded: bool,
    ) -> ProjectLifecycleState:
        if not isinstance(state, ProjectLifecycleState):
            raise ValueError("state must be ProjectLifecycleState")
        if state.stage is not ProjectLifecycleStage.BOOTSTRAPPING:
            raise ValueError("bootstrap completion requires BOOTSTRAPPING lifecycle state")
        if not isinstance(succeeded, bool):
            raise ValueError("succeeded must be a bool")
        target = ProjectLifecycleStage.READY if succeeded else ProjectLifecycleStage.FAILED
        return state.transition(target)

    def execute(
        self,
        state: ProjectLifecycleState,
        operation: ProjectLifecycleOperation,
        operation_id: str,
        *,
        timeout: int = 120,
    ) -> ProjectOperationResult:
        return self._executor.execute(state, operation, operation_id, timeout=timeout)

    def resume(
        self,
        state: ProjectLifecycleState,
        operation_id: str,
        *,
        timeout: int = 120,
    ) -> ProjectOperationResult:
        return self._executor.resume(state, operation_id, timeout=timeout)

    def save_checkpoint(
        self,
        checkpoint: ProjectLifecycleCheckpoint,
        expected_identity: ProjectLifecycleIdentity,
    ) -> None:
        if not isinstance(checkpoint, ProjectLifecycleCheckpoint):
            raise ValueError("checkpoint must be ProjectLifecycleCheckpoint")
        self._require_identity(checkpoint.identity, expected_identity)
        self._checkpoint_store.save(checkpoint)

    def load_checkpoint(
        self,
        identity: ProjectLifecycleIdentity,
    ) -> ProjectLifecycleCheckpoint | None:
        self._validate_identity(identity)
        return self._checkpoint_store.load(identity)

    def delete_checkpoint(self, identity: ProjectLifecycleIdentity) -> bool:
        self._validate_identity(identity)
        return self._checkpoint_store.delete(identity)

    @staticmethod
    def register_artifact(
        artifact_manager: ArtifactManager,
        expected_identity: ProjectLifecycleIdentity,
        artifact_id: str,
        operation_id: str,
        kind: ProjectArtifactKind,
        relative_path: str,
    ) -> ProjectArtifact:
        if not isinstance(artifact_manager, ArtifactManager):
            raise ValueError("artifact_manager must be ArtifactManager")
        ProjectLifecycleComposer._require_identity(artifact_manager.identity, expected_identity)
        return artifact_manager.register(
            artifact_id=artifact_id,
            operation_id=operation_id,
            kind=kind,
            relative_path=relative_path,
        )

    def verify(
        self,
        state: ProjectLifecycleState,
        task: Task,
        verification: VerificationInput,
    ) -> ProjectVerificationIntegrationResult:
        return self._verification_integrator.verify(state, task, verification)

    @staticmethod
    def _validate_identity(identity: ProjectLifecycleIdentity) -> None:
        if not isinstance(identity, ProjectLifecycleIdentity):
            raise ValueError("identity must be ProjectLifecycleIdentity")

    @staticmethod
    def _require_identity(
        actual: ProjectLifecycleIdentity,
        expected: ProjectLifecycleIdentity,
    ) -> None:
        ProjectLifecycleComposer._validate_identity(actual)
        ProjectLifecycleComposer._validate_identity(expected)
        if actual != expected:
            raise ValueError("component identity does not match expected lifecycle identity")
