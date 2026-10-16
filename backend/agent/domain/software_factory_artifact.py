from __future__ import annotations

from dataclasses import dataclass
import hashlib

from agent.domain.models import Task
from agent.domain.artifact_capability import (
    ArtifactContentKind,
    ArtifactRequirement,
    default_text_artifact_registry,
)
from agent.domain.project_artifact import (
    ArtifactManager,
    ProjectArtifact,
    ProjectArtifactKind,
)
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_verification import (
    SoftwareFactoryVerificationResult,
)
from agent.domain.verification import VerificationStatus


@dataclass(frozen=True, slots=True)
class SoftwareFactoryArtifactResult:
    """Immutable composition result for one explicitly admitted project artifact."""

    run: SoftwareFactoryRun
    task: Task
    verification: SoftwareFactoryVerificationResult
    artifact: ProjectArtifact | None

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        verification: SoftwareFactoryVerificationResult,
        artifact: ProjectArtifact | None,
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(verification, SoftwareFactoryVerificationResult):
            raise ValueError(
                "verification must be a SoftwareFactoryVerificationResult"
            )
        if verification.task.id != task.id:
            raise ValueError("verification task does not match task")
        if verification.run.stages != run.stages[:-1]:
            raise ValueError("artifact run must extend verification run")
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.ARTIFACT:
            raise ValueError("artifact run must end with ARTIFACT")
        if artifact is not None and artifact not in run.artifacts:
            raise ValueError("artifact must be present in run artifacts")
        if artifact is not None:
            if artifact.identity.project_id != task.project_id:
                raise ValueError("artifact project does not match task")
            if artifact.operation_id != verification.lifecycle.operation.operation_id:
                raise ValueError("artifact operation does not match lifecycle operation")

        object.__setattr__(self, "run", run)
        object.__setattr__(self, "task", task)
        object.__setattr__(self, "verification", verification)
        object.__setattr__(self, "artifact", artifact)


class SoftwareFactoryArtifactBoundary:
    """Compose successful verification into bounded artifact evidence."""

    def __init__(self, artifact_manager: ArtifactManager) -> None:
        if not isinstance(artifact_manager, ArtifactManager):
            raise ValueError("artifact_manager must be an ArtifactManager")
        self._artifact_manager = artifact_manager
        self._artifact_registry = default_text_artifact_registry()

    def register_artifact(
        self,
        *,
        verification: SoftwareFactoryVerificationResult,
        task: Task,
        artifact_id: str,
        kind: ProjectArtifactKind,
        relative_path: str,
    ) -> SoftwareFactoryArtifactResult:
        if not isinstance(verification, SoftwareFactoryVerificationResult):
            raise ValueError(
                "verification must be a SoftwareFactoryVerificationResult"
            )
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if verification.task.id != task.id:
            raise ValueError("verification task does not match task")

        run = verification.run
        if run.terminal_status is not None:
            raise ValueError(
                "artifact registration cannot follow a terminal software factory run"
            )
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.VERIFICATION:
            raise ValueError("artifact registration requires a VERIFICATION stage")
        if not run.stages[-1].success:
            raise ValueError("artifact registration requires successful verification")
        if verification.verification.status is not VerificationStatus.VERIFIED:
            raise ValueError("artifact registration requires VERIFIED evidence")

        lifecycle = verification.lifecycle
        identity = lifecycle.operation.state.identity
        if identity.project_id != task.project_id:
            raise ValueError("lifecycle project does not match task")
        if identity.project_id != run.project.id:
            raise ValueError("lifecycle project does not match run project")
        if identity.workspace_id != run.project.workspace_id:
            raise ValueError("lifecycle workspace does not match project")
        if self._artifact_manager.identity != identity:
            raise ValueError("artifact manager identity does not match lifecycle identity")

        operation_id = lifecycle.operation.operation_id
        try:
            # Keep artifact metadata under ArtifactManager authority, while
            # validating registered text formats against the actual Workspace file.
            format_id = self._artifact_registry.infer_format(relative_path)
            expected_metadata = None
            if format_id is not None:
                capability = self._artifact_registry.resolve(format_id, relative_path)
                if capability.content_kind is not ArtifactContentKind.TEXT:
                    raise ValueError(
                        "binary artifact read-back is not supported by the current filesystem text boundary"
                    )
                filesystem = self._artifact_manager.filesystem
                observed = filesystem.read_file(relative_path)
                expected_metadata = filesystem.file_metadata(relative_path)
                content = observed.get("content")
                validation = self._artifact_registry.validate(
                    ArtifactRequirement(
                        task_id=task.id,
                        artifact_id=artifact_id,
                        relative_path=relative_path,
                        format_id=format_id,
                    ),
                    content,
                )
                expected_sha256 = hashlib.sha256(content.encode("utf-8")).hexdigest()
                if expected_metadata.get("size") != validation.size_bytes:
                    raise ValueError("artifact byte size changed during Workspace read-back")
                if expected_metadata.get("sha256") != expected_sha256:
                    raise ValueError("artifact SHA-256 does not match Workspace read-back content")
            prior_artifact = self._artifact_manager.get(artifact_id)
            artifact = self._artifact_manager.register(
                artifact_id,
                operation_id,
                kind,
                relative_path,
            )
            if expected_metadata is not None and (
                artifact.byte_size != expected_metadata["size"]
                or artifact.sha256 != expected_metadata["sha256"]
            ):
                # Never remove a record that existed before this registration attempt.
                if prior_artifact is None and self._artifact_manager.get(artifact_id) == artifact:
                    self._artifact_manager.remove(artifact_id)
                raise ValueError("artifact metadata changed during registration")
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            reason = f"artifact_registration_failed:{exc}"
            if len(reason) > 256:
                reason = reason[:256]
            stage = SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.ARTIFACT,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=False,
                terminal_status=SoftwareFactoryTerminalStatus.FAILED,
                reason=reason,
            )
            failed_run = run.append_stage(stage)
            return SoftwareFactoryArtifactResult(
                run=failed_run,
                task=task,
                verification=verification,
                artifact=None,
            )

        if artifact.operation_id != operation_id:
            raise ValueError("registered artifact operation does not match lifecycle operation")
        if artifact.identity != identity:
            raise ValueError("registered artifact identity does not match lifecycle identity")

        enriched_run = run.with_artifacts(run.artifacts + (artifact,))
        stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.ARTIFACT,
            mission_id=run.mission.id,
            project_id=run.project.id,
            task_id=task.id,
            success=True,
            reason=f"artifact_registered={artifact.artifact_id}",
        )
        return SoftwareFactoryArtifactResult(
            run=enriched_run.append_stage(stage),
            task=task,
            verification=verification,
            artifact=artifact,
        )
