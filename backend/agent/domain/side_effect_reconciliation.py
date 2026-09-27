from __future__ import annotations

import json
import shlex
from dataclasses import dataclass
from enum import Enum
from typing import Callable

from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_precondition import DirectoryPrecondition, FilePrecondition, MovePrecondition
from agent.domain.operation_outcome import (
    OperationOutcome,
    OperationOutcomeError,
    OperationOutcomeStatus,
)
from agent.filesystem import FileSystemManager


MAX_REASON_LENGTH = 2048
MAX_EVIDENCE_LENGTH = 4096


class EffectClassification(str, Enum):
    EFFECT_PRESENT = "EFFECT_PRESENT"
    EFFECT_ABSENT = "EFFECT_ABSENT"
    EFFECT_UNKNOWN = "EFFECT_UNKNOWN"


class ReconciliationError(ValueError):
    """Raised when reconciliation input or operation identity is invalid."""


@dataclass(frozen=True, slots=True)
class OperationIdentity:
    project_id: str
    workspace_id: str
    task_id: str
    plan_id: str
    plan_revision_id: str
    execution_lineage_id: str
    operation_id: str
    action_name: str
    parameters_fingerprint: str
    attempt: int

    @classmethod
    def from_intent(cls, intent: OperationIntent) -> "OperationIdentity":
        if not isinstance(intent, OperationIntent):
            raise ReconciliationError("intent must be OperationIntent")
        return cls(
            project_id=intent.project_id,
            workspace_id=intent.workspace_id,
            task_id=intent.task_id,
            plan_id=intent.plan_id,
            plan_revision_id=intent.plan_revision_id,
            execution_lineage_id=intent.execution_lineage_id,
            operation_id=intent.operation_id,
            action_name=intent.action_name,
            parameters_fingerprint=intent.parameters_fingerprint,
            attempt=intent.attempt,
        )

    @classmethod
    def from_outcome(cls, outcome: OperationOutcome) -> "OperationIdentity":
        if not isinstance(outcome, OperationOutcome):
            raise ReconciliationError("outcome must be OperationOutcome")
        return cls(
            project_id=outcome.project_id,
            workspace_id=outcome.workspace_id,
            task_id=outcome.task_id,
            plan_id=outcome.plan_id,
            plan_revision_id=outcome.plan_revision_id,
            execution_lineage_id=outcome.execution_lineage_id,
            operation_id=outcome.operation_id,
            action_name=outcome.action_name,
            parameters_fingerprint=outcome.parameters_fingerprint,
            attempt=outcome.attempt,
        )


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    identity: OperationIdentity
    effect: EffectClassification
    reason: str
    evidence: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.identity, OperationIdentity):
            raise ReconciliationError("reconciliation identity is invalid")
        if not isinstance(self.effect, EffectClassification):
            raise ReconciliationError("reconciliation effect is invalid")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ReconciliationError("reconciliation reason is required")
        if len(self.reason) > MAX_REASON_LENGTH:
            raise ReconciliationError("reconciliation reason exceeds maximum length")
        if not isinstance(self.evidence, str) or len(self.evidence) > MAX_EVIDENCE_LENGTH:
            raise ReconciliationError("reconciliation evidence exceeds maximum length")


class FilesystemSideEffectReconciler:
    """Evidence-only reconciler for filesystem operations.

    It never invokes an Action, retries an operation, mutates the workspace,
    or changes durable OperationOutcome state.
    """

    def __init__(
        self,
        filesystem: FileSystemManager,
        *,
        observer: Callable[[str], dict | None] | None = None,
    ) -> None:
        if not isinstance(filesystem, FileSystemManager):
            raise ReconciliationError("filesystem must be FileSystemManager")
        if observer is not None and not callable(observer):
            raise ReconciliationError("observer must be callable")
        self._filesystem = filesystem
        self._observer = observer

    def reconcile(
        self,
        *,
        intent: OperationIntent,
        outcome: OperationOutcome,
        precondition: FilePrecondition | DirectoryPrecondition | MovePrecondition | None,
    ) -> ReconciliationResult:
        self._assert_unknown(intent, outcome)
        parameters = self._parameters(intent)
        action = intent.action_name
        if action in {"create_file", "write_file"}:
            if precondition is None:
                return self._unknown(intent, "missing_filesystem_precondition")
            if not isinstance(precondition, FilePrecondition):
                raise ReconciliationError("file precondition is required")
            path = parameters.get("path") or parameters.get("filename")
            content = parameters.get("content")
            if not isinstance(path, str) or not path.strip() or not isinstance(content, str):
                return self._unknown(intent, "malformed_filesystem_parameters")
            return self._reconcile_write(intent, path, content, precondition)
        if action == "delete_file":
            if precondition is None:
                return self._unknown(intent, "missing_filesystem_precondition")
            if not isinstance(precondition, FilePrecondition):
                raise ReconciliationError("file precondition is required")
            path = parameters.get("path")
            if not isinstance(path, str) or not path.strip():
                return self._unknown(intent, "malformed_filesystem_parameters")
            return self._reconcile_delete(intent, path, precondition)
        if action == "move_file":
            if precondition is None:
                return self._unknown(intent, "missing_filesystem_precondition")
            if not isinstance(precondition, MovePrecondition):
                raise ReconciliationError("move precondition is required")
            source = parameters.get("source")
            destination = parameters.get("destination")
            if not isinstance(source, str) or not source.strip() or not isinstance(destination, str) or not destination.strip():
                return self._unknown(intent, "malformed_filesystem_parameters")
            return self._reconcile_move(intent, source, destination, precondition)
        if action == "command":
            return self._reconcile_command(intent, parameters, precondition)
        raise ReconciliationError(f"unsupported filesystem action: {action}")

    def _reconcile_command(
        self,
        intent: OperationIntent,
        parameters: dict,
        precondition: FilePrecondition | DirectoryPrecondition | MovePrecondition | None,
    ) -> ReconciliationResult:
        command = parameters.get("command")
        if not isinstance(command, str) or not command.strip():
            return self._unknown(intent, "malformed_command_parameters")
        try:
            parts = shlex.split(command)
        except ValueError:
            return self._unknown(intent, "malformed_command_parameters")
        if len(parts) != 2 or parts[0] not in {"touch", "mkdir"}:
            return self._unknown(intent, "unsupported_command_effect")
        target = parts[1]
        if not target or target.startswith("-"):
            return self._unknown(intent, "unsupported_command_effect")
        if parts[0] == "touch":
            if not isinstance(precondition, FilePrecondition):
                return self._unknown(intent, "missing_command_filesystem_precondition")
            if precondition.existed:
                return self._unknown(intent, "touch_target_existed_before_operation")
            kind = self._filesystem.path_kind(target)
            if kind == "missing":
                return self._absent(intent, "touch_target_remains_absent")
            if kind != "file":
                return self._unknown(intent, "touch_target_exists_as_non_file", {"kind": kind})
            current = self._observe(target)
            if current is None:
                return self._unknown(intent, "touch_file_metadata_unavailable")
            return self._present(intent, "touch_target_exists_after_absent_precondition", current)
        if not isinstance(precondition, DirectoryPrecondition):
            return self._unknown(intent, "missing_command_directory_precondition")
        if precondition.existed:
            return self._unknown(intent, "mkdir_target_existed_before_operation")
        kind = self._filesystem.path_kind(target)
        if kind == "missing":
            return self._absent(intent, "mkdir_target_remains_absent")
        if kind == "directory":
            return self._present(intent, "mkdir_target_exists_after_absent_precondition")
        return self._unknown(intent, "mkdir_target_exists_as_non_directory", {"kind": kind})


    def _reconcile_write(
        self,
        intent: OperationIntent,
        path: str,
        content: str,
        precondition: FilePrecondition,
    ) -> ReconciliationResult:
        current = self._observe(path)
        expected_sha256 = _sha256_text(content)
        if current is None:
            if precondition.existed:
                return self._unknown(intent, "file_missing_after_existing_precondition")
            return self._absent(intent, "target_remains_absent")
        if not precondition.existed:
            if current["sha256"] == expected_sha256:
                return self._present(intent, "target_matches_expected_content", current)
            return self._unknown(intent, "target_present_but_content_is_ambiguous")
        if current["sha256"] == precondition.sha256 and current["size"] == precondition.size:
            return self._absent(intent, "target_matches_original_precondition", current)
        if current["sha256"] == expected_sha256 and current["size"] == len(content.encode("utf-8")):
            if expected_sha256 != precondition.sha256 or current["size"] != precondition.size:
                return self._present(intent, "target_changed_to_expected_content", current)
        return self._unknown(intent, "target_changed_without_matching_expected_state", current)

    def _reconcile_delete(
        self,
        intent: OperationIntent,
        path: str,
        precondition: FilePrecondition,
    ) -> ReconciliationResult:
        if not precondition.existed:
            return self._unknown(intent, "delete_requires_existing_precondition")
        current = self._observe(path)
        if current is None:
            return self._present(intent, "target_is_absent_after_existing_precondition")
        if current["sha256"] == precondition.sha256 and current["size"] == precondition.size:
            return self._absent(intent, "target_still_matches_original_precondition", current)
        return self._unknown(intent, "target_present_but_identity_changed", current)

    def _reconcile_move(
        self,
        intent: OperationIntent,
        source: str,
        destination: str,
        precondition: MovePrecondition,
    ) -> ReconciliationResult:
        if not precondition.source.existed:
            return self._unknown(intent, "move_requires_existing_source_precondition")
        source_current = self._observe(source)
        destination_current = self._observe(destination)
        destination_original = precondition.destination
        destination_changed_from_original = (
            not destination_original.existed
            or destination_current is None
            or destination_current["sha256"] != destination_original.sha256
            or destination_current["size"] != destination_original.size
        )
        if (
            source_current is None
            and destination_current is not None
            and destination_current["sha256"] == precondition.source.sha256
            and destination_current["size"] == precondition.source.size
            and destination_changed_from_original
        ):
            return self._present(intent, "source_absent_and_destination_changed_to_source_precondition", destination_current)
        destination_matches_original = (
            (destination_current is None and not destination_original.existed)
            or (
                destination_current is not None
                and destination_original.existed
                and destination_current["sha256"] == destination_original.sha256
                and destination_current["size"] == destination_original.size
            )
        )
        source_matches_original = (
            source_current is not None
            and source_current["sha256"] == precondition.source.sha256
            and source_current["size"] == precondition.source.size
        )
        if source_matches_original and destination_matches_original:
            return self._absent(intent, "source_and_destination_match_original_precondition")
        return self._unknown(intent, "move_state_is_ambiguous")

    def _observe(self, path: str) -> dict | None:
        try:
            return self._filesystem.file_metadata(path)
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            return None

    def _assert_unknown(self, intent: OperationIntent, outcome: OperationOutcome) -> None:
        if not isinstance(intent, OperationIntent) or not isinstance(outcome, OperationOutcome):
            raise ReconciliationError("intent and outcome are required")
        outcome.assert_matches_intent(intent)
        if outcome.status is not OperationOutcomeStatus.UNKNOWN:
            raise ReconciliationError("reconciliation requires UNKNOWN operation outcome")

    @staticmethod
    def _parameters(intent: OperationIntent) -> dict:
        try:
            parameters = json.loads(intent.parameters_json)
        except json.JSONDecodeError as exc:
            raise ReconciliationError("operation intent parameters are invalid JSON") from exc
        if not isinstance(parameters, dict):
            raise ReconciliationError("operation intent parameters must be an object")
        return parameters

    @staticmethod
    def _result(
        intent: OperationIntent,
        effect: EffectClassification,
        reason: str,
        evidence: dict | None = None,
    ) -> ReconciliationResult:
        return ReconciliationResult(
            identity=OperationIdentity.from_intent(intent),
            effect=effect,
            reason=reason,
            evidence="" if evidence is None else json.dumps(evidence, sort_keys=True, separators=(",", ":"))[:MAX_EVIDENCE_LENGTH],
        )

    @classmethod
    def _present(cls, intent: OperationIntent, reason: str, evidence: dict | None = None) -> ReconciliationResult:
        return cls._result(intent, EffectClassification.EFFECT_PRESENT, reason, evidence)

    @classmethod
    def _absent(cls, intent: OperationIntent, reason: str, evidence: dict | None = None) -> ReconciliationResult:
        return cls._result(intent, EffectClassification.EFFECT_ABSENT, reason, evidence)

    @classmethod
    def _unknown(cls, intent: OperationIntent, reason: str, evidence: dict | None = None) -> ReconciliationResult:
        return cls._result(intent, EffectClassification.EFFECT_UNKNOWN, reason, evidence)


class PostconditionSideEffectReconciler:
    """Classifies a crashed process/command using only explicit postcondition evidence."""

    def reconcile(
        self,
        *,
        intent: OperationIntent,
        outcome: OperationOutcome,
        postcondition_present: bool | None,
    ) -> ReconciliationResult:
        if not isinstance(intent, OperationIntent) or not isinstance(outcome, OperationOutcome):
            raise ReconciliationError("intent and outcome are required")
        outcome.assert_matches_intent(intent)
        if outcome.status is not OperationOutcomeStatus.UNKNOWN:
            raise ReconciliationError("reconciliation requires UNKNOWN operation outcome")
        if not isinstance(postcondition_present, bool) and postcondition_present is not None:
            raise ReconciliationError("postcondition evidence must be boolean or None")
        if postcondition_present is True:
            return ReconciliationResult(
                identity=OperationIdentity.from_intent(intent),
                effect=EffectClassification.EFFECT_PRESENT,
                reason="explicit_postcondition_observed",
            )
        if postcondition_present is False:
            return ReconciliationResult(
                identity=OperationIdentity.from_intent(intent),
                effect=EffectClassification.EFFECT_ABSENT,
                reason="explicit_postcondition_absent",
            )
        return ReconciliationResult(
            identity=OperationIdentity.from_intent(intent),
            effect=EffectClassification.EFFECT_UNKNOWN,
            reason="no_authoritative_postcondition",
        )


def _sha256_text(content: str) -> str:
    import hashlib

    return hashlib.sha256(content.encode("utf-8")).hexdigest()
