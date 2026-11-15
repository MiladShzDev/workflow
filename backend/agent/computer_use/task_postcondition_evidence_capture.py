"""Capture immutable Task postcondition observations through the trusted local adapter."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import uuid
from typing import Any

from agent.computer_use.session_domain import validate_task_postcondition_manifest
from agent.computer_use.task_completion_evidence_store import TaskCompletionEvidenceStore


@dataclass(frozen=True, slots=True)
class TaskPostconditionEvidenceCaptureResult:
    status: str
    reason: str
    evidence_ids: dict[str, str]


class TaskPostconditionEvidenceCapture:
    """Capture every declared postcondition and persist exact Backend observations."""

    def __init__(self, *, adapter: Any, evidence_store: TaskCompletionEvidenceStore) -> None:
        if not callable(getattr(adapter, "capture_task_postcondition", None)):
            raise TypeError("adapter must expose capture_task_postcondition")
        if not isinstance(evidence_store, TaskCompletionEvidenceStore):
            raise TypeError("evidence_store must be a TaskCompletionEvidenceStore")
        self._adapter = adapter
        self._store = evidence_store

    def capture(
        self,
        *,
        session: dict[str, Any],
        request_id: str,
    ) -> TaskPostconditionEvidenceCaptureResult:
        if not isinstance(session, dict) or not isinstance(request_id, str) or not request_id:
            return TaskPostconditionEvidenceCaptureResult(
                "unverified", "invalid_task_capture_identity", {},
            )
        manifest = session.get("task_postcondition_manifest")
        if not isinstance(manifest, dict):
            return TaskPostconditionEvidenceCaptureResult(
                "unverified", "task_postconditions_missing", {},
            )
        try:
            validate_task_postcondition_manifest(manifest, manifest.get("task_sha256"))
        except (TypeError, ValueError):
            return TaskPostconditionEvidenceCaptureResult(
                "unverified", "task_postcondition_manifest_invalid", {},
            )
        if (
            session.get("request_id") != request_id
            or not isinstance(session.get("session_id"), str)
            or not isinstance(session.get("conversation_id"), str)
        ):
            return TaskPostconditionEvidenceCaptureResult(
                "unverified", "task_session_identity_mismatch", {},
            )
        if manifest.get("verification_status") != "ready" or not manifest.get("postconditions"):
            return TaskPostconditionEvidenceCaptureResult(
                "unverified", "task_postconditions_unverifiable", {},
            )

        captured: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for item in manifest["postconditions"]:
            try:
                observation = self._adapter.capture_task_postcondition(
                    request_id=request_id,
                    application_id=item["application_id"],
                    condition=item["condition"],
                )
            except Exception:
                # Adapter failures are an untrusted observation boundary: fail closed.
                observation = None
            required = {
                "schema_version", "application_id", "condition", "observed", "pid", "process_instance_id",
                "observed_at", "source_adapter_id", "capability_id", "capability_operation",
            }
            if (
                not isinstance(observation, dict)
                or set(observation) != required
                or type(observation.get("schema_version")) is not int
                or observation.get("schema_version") != 1
                or observation.get("application_id") != item["application_id"]
                or observation.get("condition") != item["condition"]
                or type(observation.get("observed")) is not bool
                or type(observation.get("pid")) is not int
                or observation["pid"] <= 0
                or not isinstance(observation.get("process_instance_id"), str)
                or not observation["process_instance_id"].startswith(f"{observation['pid']}:")
                or not observation["process_instance_id"].split(":", 1)[1].isdigit()
                or len(observation["process_instance_id"]) > 64
                or observation.get("source_adapter_id") != "macos.accessibility"
                or observation.get("capability_id") != "ui.accessibility"
                or observation.get("capability_operation") != "verify_application_state"
                or not isinstance(observation.get("observed_at"), str)
            ):
                return TaskPostconditionEvidenceCaptureResult(
                    "unverified", "task_postcondition_capture_unavailable", {},
                )
            try:
                timestamp = datetime.fromisoformat(
                    observation["observed_at"].replace("Z", "+00:00")
                )
            except (TypeError, ValueError):
                return TaskPostconditionEvidenceCaptureResult(
                    "unverified", "task_postcondition_capture_malformed", {},
                )
            if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                return TaskPostconditionEvidenceCaptureResult(
                    "unverified", "task_postcondition_capture_malformed", {},
                )
            captured.append((item, observation))

        capture_id = uuid.uuid4().hex
        batch: list[dict[str, Any]] = []
        for index, (item, observation) in enumerate(captured):
            content = json.dumps(
                observation,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
            batch.append({
                "request_id": request_id,
                "session_id": session["session_id"],
                "conversation_id": session["conversation_id"],
                "task_sha256": manifest["task_sha256"],
                "manifest_sha256": manifest["manifest_sha256"],
                "application_id": item["application_id"],
                "condition": item["condition"],
                "verifier_id": "macos.operation_state.v1",
                "evidence_source": "macos.accessibility",
                "source_evidence_ref": f"task-capture:{capture_id}:{index}",
                "observed_at": observation["observed_at"],
                "content": content,
                "idempotency_key": f"task-capture:{capture_id}:{index}",
            })
        try:
            records = self._store.store_observations(batch)
            evidence_ids = {
                f"{item['condition']}:{item['application_id']}": record["evidence_id"]
                for (item, _), record in zip(captured, records, strict=True)
            }
        except Exception:
            # Persistence failures must never escape as apparent completion progress.
            return TaskPostconditionEvidenceCaptureResult(
                "unverified", "task_postcondition_evidence_persistence_failed", {},
            )
        return TaskPostconditionEvidenceCaptureResult(
            "captured", "task_postcondition_evidence_captured", evidence_ids,
        )
