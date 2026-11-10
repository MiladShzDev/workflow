"""Durable, immutable evidence records bound to Computer Use Operations.

Evidence bytes remain untrusted content. This store preserves provenance and
identity metadata so trusted verifiers can re-open and re-hash evidence after
process restart; it does not itself attest a postcondition.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.computer_use.outcome_verification import ActionOutcomeAttestation


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OPAQUE_ID = re.compile(r"^[0-9a-f]{32}$")
_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _timestamp(value: str) -> bool:
    if not isinstance(value, str) or not value or value != value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


class OperationEvidenceConflict(ValueError):
    """Evidence identity was reused or does not match the requested binding."""


class OperationEvidenceNotFound(LookupError):
    """No evidence record exists for the requested Operation binding."""


class OperationEvidenceStore:
    """Single-instance durable evidence store with immutable, atomic JSON records."""

    SCHEMA_VERSION = 1
    MAX_RECORDS_PER_OPERATION = 128
    MAX_TOTAL_RECORDS = 10_000
    MAX_TOTAL_BYTES = 268_435_456
    MAX_RECORD_BYTES = 1_500_000
    MAX_CONTENT_BYTES = 1_048_576

    def __init__(self, storage_path: str | Path):
        if not isinstance(storage_path, (str, Path)) or not str(storage_path).strip():
            raise ValueError("storage_path must be a non-empty path")
        self.base_path = Path(storage_path)
        self.base_path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.operations_path = self.base_path / "operations"
        self.operations_path.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.base_path.is_symlink() or self.operations_path.is_symlink():
            raise ValueError("Operation evidence storage roots cannot be symlinks")
        self._lock = threading.RLock()

    def store_action_evidence(
        self,
        *,
        operation_id: str,
        operation_digest: str,
        request_id: str,
        conversation_id: str,
        action_id: str,
        action_digest: str,
        attestation: ActionOutcomeAttestation,
        dispatched_at: str,
        content: bytes,
        content_type: str = "application/json",
    ) -> dict[str, Any]:
        if not isinstance(attestation, ActionOutcomeAttestation):
            raise TypeError("attestation must be a trusted ActionOutcomeAttestation")
        if not isinstance(content, bytes) or not content or len(content) > self.MAX_CONTENT_BYTES:
            raise ValueError("evidence content must be non-empty and at most 1 MiB")
        if (
            attestation.request_id != request_id
            or attestation.execution_id != action_id
            or attestation.completeness != "complete"
            or attestation.trust_class != "local_source_untrusted_content"
            or not isinstance(attestation.postcondition_id, str)
        ):
            raise OperationEvidenceConflict("Action evidence attestation binding is invalid")
        if hashlib.sha256(content).hexdigest() != attestation.evidence_sha256:
            raise OperationEvidenceConflict("Action evidence content digest mismatch")
        verifier_id = ".".join((
            attestation.source_adapter_id,
            attestation.capability_id,
            attestation.operation,
        ))
        return self._store(
            scope="action",
            operation_id=operation_id,
            operation_digest=operation_digest,
            request_id=request_id,
            conversation_id=conversation_id,
            action_id=action_id,
            action_digest=action_digest,
            action=attestation.action,
            parameters_sha256=attestation.parameters_sha256,
            postcondition_matched=attestation.postcondition_matched,
            dispatched_at=dispatched_at,
            verifier_id=verifier_id,
            source_adapter_id=attestation.source_adapter_id,
            capability_id=attestation.capability_id,
            capability_operation=attestation.operation,
            target_kind=attestation.target_kind,
            target_id=attestation.target_id,
            source_evidence_ref=attestation.evidence_ref,
            source_evidence_sha256=attestation.evidence_sha256,
            observed_at=attestation.observed_at,
            completeness=attestation.completeness,
            trust_class=attestation.trust_class,
            content_type=content_type,
            postcondition_id=attestation.postcondition_id,
            success_conditions=None,
            content=content,
        )

    def store_operation_evidence(
        self,
        *,
        operation_id: str,
        operation_digest: str,
        request_id: str,
        conversation_id: str,
        verifier_id: str,
        source_adapter_id: str,
        capability_id: str,
        capability_operation: str,
        target_kind: str,
        target_id: str,
        source_evidence_ref: str,
        observed_at: str,
        completeness: str,
        trust_class: str,
        content_type: str,
        success_conditions: list[str],
        content: bytes,
    ) -> dict[str, Any]:
        """Persist a future Operation-level verifier envelope without asserting success."""
        if not isinstance(content, bytes) or not content or len(content) > self.MAX_CONTENT_BYTES:
            raise ValueError("evidence content must be non-empty and at most 1 MiB")
        if (
            not isinstance(success_conditions, list)
            or not success_conditions
            or any(not isinstance(item, str) or not item.strip() or len(item) > 512 for item in success_conditions)
            or len(set(success_conditions)) != len(success_conditions)
        ):
            raise ValueError("success_conditions must be a non-empty unique bounded list")
        return self._store(
            scope="operation",
            operation_id=operation_id,
            operation_digest=operation_digest,
            request_id=request_id,
            conversation_id=conversation_id,
            action_id=None,
            action_digest=None,
            action=None,
            parameters_sha256=None,
            postcondition_matched=None,
            dispatched_at=None,
            verifier_id=verifier_id,
            source_adapter_id=source_adapter_id,
            capability_id=capability_id,
            capability_operation=capability_operation,
            target_kind=target_kind,
            target_id=target_id,
            source_evidence_ref=source_evidence_ref,
            source_evidence_sha256=hashlib.sha256(content).hexdigest(),
            observed_at=observed_at,
            completeness=completeness,
            trust_class=trust_class,
            content_type=content_type,
            postcondition_id=None,
            success_conditions=list(success_conditions),
            content=content,
        )

    def _store(
        self, *, scope: str, operation_id: str, operation_digest: str,
        request_id: str, conversation_id: str, action_id: str | None,
        action_digest: str | None, action: str | None,
        parameters_sha256: str | None, postcondition_matched: bool | None,
        dispatched_at: str | None, verifier_id: str, source_adapter_id: str,
        capability_id: str, capability_operation: str, target_kind: str,
        target_id: str, source_evidence_ref: str, source_evidence_sha256: str,
        observed_at: str, completeness: str, trust_class: str, content_type: str,
        postcondition_id: str | None, success_conditions: list[str] | None,
        content: bytes,
    ) -> dict[str, Any]:
        self._validate_id(operation_id, "operation_id")
        self._validate_digest(operation_digest, "operation_digest")
        for field, value, maximum in (
            ("request_id", request_id, 256),
            ("conversation_id", conversation_id, 256),
            ("verifier_id", verifier_id, 192),
            ("target_kind", target_kind, 64),
            ("target_id", target_id, 256),
            ("source_evidence_ref", source_evidence_ref, 256),
            ("content_type", content_type, 128),
        ):
            self._text(value, field, maximum)
        self._validate_identifier(source_adapter_id, "source_adapter_id")
        self._validate_identifier(capability_id, "capability_id")
        self._validate_identifier(capability_operation, "capability_operation")
        self._validate_digest(source_evidence_sha256, "source_evidence_sha256")
        if not _timestamp(observed_at):
            raise ValueError("observed_at must be timezone-aware ISO-8601")
        if completeness != "complete" or trust_class != "local_source_untrusted_content":
            raise ValueError("only complete, locally sourced evidence can be persisted")
        if not isinstance(content, bytes) or not content or len(content) > self.MAX_CONTENT_BYTES:
            raise ValueError("evidence content must be non-empty and at most 1 MiB")
        if hashlib.sha256(content).hexdigest() != source_evidence_sha256:
            raise OperationEvidenceConflict("source evidence digest mismatch")
        if scope == "action":
            self._validate_id(action_id, "action_id")
            self._validate_digest(action_digest, "action_digest")
            self._validate_identifier(action, "action")
            self._validate_digest(parameters_sha256, "parameters_sha256")
            self._text(postcondition_id, "postcondition_id", 128)
            if type(postcondition_matched) is not bool or not _timestamp(dispatched_at):
                raise ValueError("Action verification result and dispatch time are invalid")
            if datetime.fromisoformat(observed_at.replace("Z", "+00:00")) <= datetime.fromisoformat(dispatched_at.replace("Z", "+00:00")):
                raise ValueError("Action evidence must be observed after dispatch")
            if success_conditions is not None:
                raise ValueError("Action evidence cannot carry Operation success conditions")
        elif scope == "operation":
            if any(value is not None for value in (
                action_id, action_digest, action, parameters_sha256,
                postcondition_matched, dispatched_at, postcondition_id,
            )):
                raise ValueError("Operation evidence cannot be bound to one Action")
            if not isinstance(success_conditions, list) or not success_conditions:
                raise ValueError("Operation evidence requires success conditions")
        else:
            raise ValueError("evidence scope is invalid")

        evidence_id = uuid.uuid4().hex
        record = {
            "schema_version": self.SCHEMA_VERSION,
            "evidence_id": evidence_id,
            "scope": scope,
            "operation_id": operation_id,
            "operation_digest": operation_digest,
            "request_id": request_id,
            "conversation_id": conversation_id,
            "action_id": action_id,
            "action_digest": action_digest,
            "action": action,
            "parameters_sha256": parameters_sha256,
            "postcondition_matched": postcondition_matched,
            "dispatched_at": dispatched_at,
            "verifier_id": verifier_id,
            "source_adapter_id": source_adapter_id,
            "capability_id": capability_id,
            "capability_operation": capability_operation,
            "target_kind": target_kind,
            "target_id": target_id,
            "source_evidence_ref": source_evidence_ref,
            "source_evidence_sha256": source_evidence_sha256,
            "observed_at": observed_at,
            "completeness": completeness,
            "trust_class": trust_class,
            "content_type": content_type,
            "postcondition_id": postcondition_id,
            "success_conditions": success_conditions,
            "content_sha256": hashlib.sha256(content).hexdigest(),
            "content_base64": base64.b64encode(content).decode("ascii"),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._validate_record(record, operation_id, evidence_id)
        serialized = json.dumps(
            record, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
        ).encode("utf-8")
        if len(serialized) > self.MAX_RECORD_BYTES:
            raise ValueError("serialized evidence record exceeds its storage bound")
        directory = self.operations_path / operation_id
        with self._lock:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if directory.is_symlink():
                raise OperationEvidenceConflict("Operation evidence directory cannot be a symlink")
            operation_records = list(directory.glob("*.json"))
            if len(operation_records) >= self.MAX_RECORDS_PER_OPERATION:
                raise ValueError("Operation evidence capacity has been reached")
            all_records = list(self.operations_path.rglob("*.json"))
            if any(item.is_symlink() for item in all_records):
                raise OperationEvidenceConflict("evidence records cannot be symlinks")
            if len(all_records) >= self.MAX_TOTAL_RECORDS:
                raise ValueError("global Operation evidence record capacity has been reached")
            total_bytes = sum(item.stat().st_size for item in all_records)
            if total_bytes + len(serialized) > self.MAX_TOTAL_BYTES:
                raise ValueError("global Operation evidence byte capacity has been reached")
            target = directory / f"{evidence_id}.json"
            if target.exists() or target.is_symlink():
                raise OperationEvidenceConflict("evidence identifier collision")
            fd, temporary = tempfile.mkstemp(prefix=".evidence-", suffix=".tmp", dir=directory)
            try:
                with os.fdopen(fd, "wb") as stream:
                    if hasattr(os, "fchmod"):
                        os.fchmod(stream.fileno(), 0o600)
                    else:
                        os.chmod(temporary, 0o600)
                    stream.write(serialized)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, target)
                try:
                    directory_fd = os.open(directory, os.O_RDONLY)
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
                except OSError:
                    pass
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        return self._public(record)

    def read_action_evidence(
        self, *, operation_id: str, evidence_id: str, operation_digest: str,
        request_id: str, conversation_id: str, action_id: str, action_digest: str,
    ) -> bytes | None:
        record = self._read(operation_id, evidence_id)
        if record is None:
            return None
        expected = (
            "action", operation_digest, request_id, conversation_id, action_id, action_digest,
        )
        actual = (
            record["scope"], record["operation_digest"], record["request_id"],
            record["conversation_id"], record["action_id"], record["action_digest"],
        )
        if actual != expected:
            raise OperationEvidenceConflict("Action evidence does not match the requested binding")
        return self._content(record)

    def read_operation_evidence(
        self, *, operation_id: str, evidence_id: str, operation_digest: str,
        request_id: str, conversation_id: str, success_conditions: list[str],
    ) -> bytes | None:
        record = self._read(operation_id, evidence_id)
        if record is None:
            return None
        expected = (
            "operation", operation_digest, request_id, conversation_id, success_conditions,
        )
        actual = (
            record["scope"], record["operation_digest"], record["request_id"],
            record["conversation_id"], record["success_conditions"],
        )
        if actual != expected:
            raise OperationEvidenceConflict("Operation evidence does not match the requested binding")
        return self._content(record)

    def get_metadata(self, *, operation_id: str, evidence_id: str) -> dict[str, Any] | None:
        record = self._read(operation_id, evidence_id)
        return self._public(record) if record is not None else None

    def _read(self, operation_id: str, evidence_id: str) -> dict[str, Any] | None:
        self._validate_id(operation_id, "operation_id")
        self._validate_id(evidence_id, "evidence_id")
        operation_directory = self.operations_path / operation_id
        if operation_directory.is_symlink():
            raise OperationEvidenceConflict("Operation evidence directory cannot be a symlink")
        path = operation_directory / f"{evidence_id}.json"
        if not path.exists():
            return None
        if path.is_symlink() or path.stat().st_size > self.MAX_RECORD_BYTES:
            raise OperationEvidenceConflict("stored evidence path or size is invalid")
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            self._validate_record(record, operation_id, evidence_id)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            raise OperationEvidenceConflict("stored evidence record is corrupt") from exc
        return record

    @classmethod
    def _content(cls, record: dict[str, Any]) -> bytes:
        try:
            content = base64.b64decode(record["content_base64"], validate=True)
        except (KeyError, ValueError, TypeError) as exc:
            raise OperationEvidenceConflict("stored evidence content is invalid") from exc
        if (
            not content
            or len(content) > cls.MAX_CONTENT_BYTES
            or hashlib.sha256(content).hexdigest() != record["content_sha256"]
            or record["source_evidence_sha256"] != record["content_sha256"]
        ):
            raise OperationEvidenceConflict("stored evidence content digest mismatch")
        return content

    @classmethod
    def _validate_record(cls, record: dict[str, Any], operation_id: str, evidence_id: str) -> None:
        required = {
            "schema_version", "evidence_id", "scope", "operation_id", "operation_digest",
            "request_id", "conversation_id", "action_id", "action_digest", "action",
            "parameters_sha256", "postcondition_matched", "dispatched_at", "verifier_id",
            "source_adapter_id", "capability_id", "capability_operation", "target_kind",
            "target_id", "source_evidence_ref", "source_evidence_sha256", "observed_at",
            "completeness", "trust_class", "content_type", "postcondition_id",
            "success_conditions", "content_sha256", "content_base64", "created_at",
        }
        if not isinstance(record, dict) or set(record) != required:
            raise ValueError("evidence record fields are invalid")
        if record["schema_version"] != cls.SCHEMA_VERSION or record["operation_id"] != operation_id or record["evidence_id"] != evidence_id:
            raise ValueError("evidence record identity/schema mismatch")
        cls._validate_digest(record["operation_digest"], "operation_digest")
        cls._validate_digest(record["source_evidence_sha256"], "source_evidence_sha256")
        cls._validate_digest(record["content_sha256"], "content_sha256")
        cls._validate_id(operation_id, "operation_id")
        cls._validate_id(evidence_id, "evidence_id")
        for key, maximum in (
            ("request_id", 256), ("conversation_id", 256), ("verifier_id", 192),
            ("target_kind", 64), ("target_id", 256), ("source_evidence_ref", 256),
            ("content_type", 128), ("created_at", 64),
        ):
            cls._text(record[key], key, maximum)
        for key in ("source_adapter_id", "capability_id", "capability_operation"):
            cls._validate_identifier(record[key], key)
        if (
            not _timestamp(record["observed_at"])
            or not _timestamp(record["created_at"])
            or record["completeness"] != "complete"
            or record["trust_class"] != "local_source_untrusted_content"
            or record["source_evidence_sha256"] != record["content_sha256"]
        ):
            raise ValueError("evidence provenance or freshness metadata is invalid")
        if record["scope"] == "action":
            cls._validate_id(record["action_id"], "action_id")
            cls._validate_digest(record["action_digest"], "action_digest")
            cls._validate_identifier(record["action"], "action")
            cls._validate_digest(record["parameters_sha256"], "parameters_sha256")
            cls._text(record["postcondition_id"], "postcondition_id", 128)
            if (
                type(record["postcondition_matched"]) is not bool
                or not _timestamp(record["dispatched_at"])
                or datetime.fromisoformat(record["observed_at"].replace("Z", "+00:00"))
                    <= datetime.fromisoformat(record["dispatched_at"].replace("Z", "+00:00"))
            ):
                raise ValueError("Action verification result or dispatch time is invalid")
            if record["success_conditions"] is not None:
                raise ValueError("Action evidence contains Operation conditions")
        elif record["scope"] == "operation":
            if any(record[key] is not None for key in (
                "action_id", "action_digest", "action", "parameters_sha256",
                "postcondition_matched", "dispatched_at", "postcondition_id",
            )):
                raise ValueError("Operation evidence contains Action-only binding")
            conditions = record["success_conditions"]
            if (
                not isinstance(conditions, list) or not conditions or len(conditions) > 64
                or any(not isinstance(x, str) or not x.strip() or len(x) > 512 for x in conditions)
                or len(set(conditions)) != len(conditions)
            ):
                raise ValueError("Operation success condition binding is invalid")
        else:
            raise ValueError("evidence scope is invalid")
        encoded = record["content_base64"]
        if not isinstance(encoded, str) or len(encoded) > ((cls.MAX_CONTENT_BYTES + 2) // 3) * 4:
            raise ValueError("evidence content encoding is oversized")
        cls._content(record)

    @staticmethod
    def _public(record: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in record.items() if key != "content_base64"}

    @staticmethod
    def _validate_id(value: str | None, field: str) -> None:
        if not isinstance(value, str) or not _OPAQUE_ID.fullmatch(value):
            raise ValueError(f"{field} must be a 32-character lowercase hexadecimal ID")

    @staticmethod
    def _validate_digest(value: str, field: str) -> None:
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")

    @staticmethod
    def _validate_identifier(value: str, field: str) -> None:
        if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
            raise ValueError(f"{field} is invalid")

    @staticmethod
    def _text(value: str | None, field: str, maximum: int) -> None:
        if (
            not isinstance(value, str) or not value or value != value.strip()
            or len(value) > maximum
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"{field} must be normalized bounded text")
