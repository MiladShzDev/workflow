"""Independent Task-level verification of persisted ADR-080 postcondition evidence.

The verifier never consumes Provider claims. It reopens durable Backend-owned
evidence, binds every record to the immutable Task/Session manifest, checks
source identity and freshness, and emits a deterministic attestation candidate.
Persistence/finalization of that candidate is a separate lifecycle operation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
from typing import Any, Callable

from agent.computer_use.session_domain import validate_task_postcondition_manifest
from agent.computer_use.task_completion_evidence_store import (
    TaskCompletionEvidenceStore,
    TaskEvidenceConflict,
    TaskEvidenceNotFound,
)


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


@dataclass(frozen=True, slots=True)
class TaskCompletionVerificationResult:
    status: str
    reason: str
    request_id: str
    session_id: str
    manifest_sha256: str
    evidence_ids: tuple[str, ...]
    attestation_candidate: dict[str, Any] | None


class TaskPostconditionVerifier:
    """Verify all declared Task postconditions against fresh durable local evidence."""

    VERIFIER_ID = "macos.operation_state.v1"
    EVIDENCE_SOURCE = "macos.accessibility"
    SOURCE_ADAPTER_ID = "macos.accessibility"
    CAPABILITY_ID = "ui.accessibility"
    CAPABILITY_OPERATION = "verify_application_state"
    MAX_EVIDENCE_AGE = timedelta(seconds=30)
    MAX_FUTURE_SKEW = timedelta(seconds=2)

    def __init__(
        self,
        evidence_store: TaskCompletionEvidenceStore,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        if not isinstance(evidence_store, TaskCompletionEvidenceStore):
            raise TypeError("evidence_store must be a TaskCompletionEvidenceStore")
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._store = evidence_store
        self._clock = clock

    def verify(
        self,
        *,
        session: dict[str, Any],
        request_id: str,
        evidence_ids: dict[str, str],
    ) -> TaskCompletionVerificationResult:
        """Verify exact manifest coverage; fail closed on every missing/invalid fact."""
        def rejected(reason: str, manifest_sha256: str = ""):
            return TaskCompletionVerificationResult(
                "unverified", reason, request_id,
                session.get("session_id", "") if isinstance(session, dict) else "",
                manifest_sha256, (), None,
            )

        if not isinstance(session, dict) or not isinstance(evidence_ids, dict):
            return rejected("invalid_verification_input")
        manifest = session.get("task_postcondition_manifest")
        if not isinstance(manifest, dict):
            return rejected("task_postconditions_missing")
        task_sha256 = manifest.get("task_sha256")
        try:
            validate_task_postcondition_manifest(manifest, task_sha256)
        except (TypeError, ValueError):
            return rejected("task_postcondition_manifest_invalid")
        manifest_sha256 = manifest["manifest_sha256"]
        session_id = session.get("session_id")
        conversation_id = session.get("conversation_id")
        if (
            not isinstance(request_id, str) or not request_id
            or session.get("request_id") != request_id
            or not isinstance(session_id, str)
            or len(session_id) != 32
            or not isinstance(conversation_id, str) or not conversation_id
        ):
            return rejected("task_session_identity_mismatch", manifest_sha256)
        if manifest.get("verification_status") != "ready" or not manifest["postconditions"]:
            return rejected("task_postconditions_unverifiable", manifest_sha256)
        revision = session.get("revision")
        if type(revision) is not int or revision < 1:
            return rejected("task_session_revision_invalid", manifest_sha256)
        expected_keys = {
            f"{item['condition']}:{item['application_id']}"
            for item in manifest["postconditions"]
        }
        if set(evidence_ids) != expected_keys:
            return rejected("task_postcondition_evidence_coverage_mismatch", manifest_sha256)
        try:
            now = self._clock()
            if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
                return rejected("verifier_clock_invalid", manifest_sha256)
            now = now.astimezone(timezone.utc)
        except Exception:
            return rejected("verifier_clock_invalid", manifest_sha256)
        verified_records: list[dict[str, Any]] = []
        accepted_ids: list[str] = []

        for item in manifest["postconditions"]:
            key = f"{item['condition']}:{item['application_id']}"
            evidence_id = evidence_ids.get(key)
            try:
                metadata, content = self._store.read_observation(
                    evidence_id=evidence_id,
                    request_id=request_id,
                    session_id=session_id,
                    conversation_id=conversation_id,
                    task_sha256=task_sha256,
                    manifest_sha256=manifest_sha256,
                    application_id=item["application_id"],
                    condition=item["condition"],
                )
            except TaskEvidenceNotFound:
                return rejected("task_postcondition_evidence_missing", manifest_sha256)
            except (TaskEvidenceConflict, TypeError, ValueError):
                return rejected("task_postcondition_evidence_binding_invalid", manifest_sha256)

            try:
                observation = json.loads(content.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
                parsed_observed_at = datetime.fromisoformat(
                    metadata["observed_at"].replace("Z", "+00:00")
                )
                if (
                    parsed_observed_at.tzinfo is None
                    or parsed_observed_at.utcoffset() is None
                ):
                    return rejected("task_postcondition_evidence_malformed", manifest_sha256)
                observed_at = parsed_observed_at.astimezone(timezone.utc)
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                return rejected("task_postcondition_evidence_malformed", manifest_sha256)
            required = {
                "schema_version", "application_id", "condition", "observed", "pid", "process_instance_id",
                "observed_at", "source_adapter_id", "capability_id", "capability_operation",
            }
            if not isinstance(observation, dict) or set(observation) != required:
                return rejected("task_postcondition_evidence_schema_invalid", manifest_sha256)
            if (
                type(observation["schema_version"]) is not int
                or observation["schema_version"] != 1
                or observation["application_id"] != item["application_id"]
                or observation["condition"] != item["condition"]
                or observation["source_adapter_id"] != self.SOURCE_ADAPTER_ID
                or observation["capability_id"] != self.CAPABILITY_ID
                or observation["capability_operation"] != self.CAPABILITY_OPERATION
                or observation["observed_at"] != metadata["observed_at"]
                or type(observation["observed"]) is not bool
                or type(observation["pid"]) is not int
                or observation["pid"] <= 0
                or not isinstance(observation["process_instance_id"], str)
                or not observation["process_instance_id"].startswith(f"{observation['pid']}:")
                or not observation["process_instance_id"].split(":", 1)[1].isdigit()
                or len(observation["process_instance_id"]) > 64
            ):
                return rejected("task_postcondition_evidence_identity_invalid", manifest_sha256)
            age = now - observed_at
            if age < -self.MAX_FUTURE_SKEW or age > self.MAX_EVIDENCE_AGE:
                return rejected("task_postcondition_evidence_stale", manifest_sha256)
            if observation["observed"] is not True:
                return rejected("task_postcondition_not_satisfied", manifest_sha256)
            verified_records.append({
                "condition": item["condition"],
                "application_id": item["application_id"],
                "evidence_id": evidence_id,
                "content_sha256": metadata["content_sha256"],
                "observed_at": metadata["observed_at"],
            })
            accepted_ids.append(evidence_id)

        attestation_body = {
            "schema_version": 1,
            "request_id": request_id,
            "session_id": session_id,
            "session_revision": revision,
            "conversation_id": conversation_id,
            "task_sha256": task_sha256,
            "manifest_sha256": manifest_sha256,
            "verifier_id": self.VERIFIER_ID,
            "evidence_source": self.EVIDENCE_SOURCE,
            "verified_at": now.isoformat(),
            "postconditions": verified_records,
        }
        attestation = dict(attestation_body)
        attestation["attestation_sha256"] = hashlib.sha256(
            json.dumps(
                attestation_body, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        return TaskCompletionVerificationResult(
            "verified", "all_task_postconditions_satisfied",
            request_id, session_id, manifest_sha256,
            tuple(accepted_ids), attestation,
        )
