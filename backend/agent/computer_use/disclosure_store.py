"""Durable, one-time approval boundary for Computer Use data ingress."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from agent.computer_use.data_envelope import validate_computer_use_text_mime_type


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _stamp(value: datetime) -> str:
    return value.isoformat()


class DisclosureConflict(ValueError):
    """The disclosure record is not in the required state or identity."""


class DisclosureNotFound(LookupError):
    """The disclosure record does not exist."""


class ComputerUseDisclosureStore:
    """Atomic JSON records for explicit, request-bound ingress disclosure.

    A release is claimed durably before payload bytes are read. Interrupted
    releases become unknown and are never replayed; this intentionally provides
    at-most-once disclosure rather than risking duplicate delivery.
    """

    SCHEMA_VERSION = 1
    MAX_TTL_SECONDS = 900
    MAX_RECORDS = 5000

    def __init__(self, storage_path: str = "data/computer_use_disclosures", *, ttl_seconds: int = 300):
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= self.MAX_TTL_SECONDS:
            raise ValueError("ttl_seconds must be between 1 and 900")
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        if self.base_path.is_symlink() or not self.base_path.is_dir():
            raise ValueError("disclosure storage root must be a real directory")
        try:
            self.base_path.chmod(0o700)
        except OSError:
            if os.name == "posix":
                raise
        self.ttl_seconds = ttl_seconds
        self._lock = threading.RLock()

    @staticmethod
    def digest_payload(
        *, request_id: str, conversation_id: str, provider_id: str, model_id: str,
        payload_ref: str, source: str, media_type: str, byte_length: int,
        sha256: str, sensitivity: str,
    ) -> str:
        return hashlib.sha256(_canonical({
            "schema_version": ComputerUseDisclosureStore.SCHEMA_VERSION,
            "request_id": request_id,
            "conversation_id": conversation_id,
            "provider_id": provider_id,
            "model_id": model_id,
            "payload_ref": payload_ref,
            "source": source,
            "media_type": media_type,
            "byte_length": byte_length,
            "sha256": sha256,
            "sensitivity": sensitivity,
        })).hexdigest()

    def create(
        self, *, request_id: str, conversation_id: str, provider_id: str,
        model_id: str, payload_ref: str, source: str, media_type: str,
        byte_length: int, sha256: str, sensitivity: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        identities = (
            request_id, conversation_id, provider_id, model_id, payload_ref,
            source, media_type, sensitivity, idempotency_key,
        )
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 256
            or any(ord(char) < 32 for char in value)
            for value in identities
        ):
            raise ValueError("disclosure identity and metadata fields must be bounded non-empty strings")
        validate_computer_use_text_mime_type(media_type)
        if type(byte_length) is not int or not 1 <= byte_length <= 100 * 1024 * 1024:
            raise ValueError("byte_length is outside the allowed range")
        if (
            not isinstance(sha256, str) or len(sha256) != 64
            or any(char not in "0123456789abcdef" for char in sha256)
        ):
            raise ValueError("sha256 must be a lowercase SHA-256 digest")
        digest = self.digest_payload(
            request_id=request_id, conversation_id=conversation_id,
            provider_id=provider_id, model_id=model_id, payload_ref=payload_ref,
            source=source, media_type=media_type, byte_length=byte_length,
            sha256=sha256, sensitivity=sensitivity,
        )
        with self._lock:
            records = self._load_all()
            for existing in records.values():
                if existing.get("request_id") == request_id and existing.get("idempotency_key") == idempotency_key:
                    if existing.get("digest") != digest:
                        raise DisclosureConflict("idempotency key was used for a different disclosure")
                    return self._public(existing)
            if len(records) >= self.MAX_RECORDS:
                raise ValueError("disclosure store capacity has been reached")
            now = _now()
            record = {
                "schema_version": self.SCHEMA_VERSION,
                "disclosure_id": uuid.uuid4().hex,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "provider_id": provider_id,
                "model_id": model_id,
                "payload_ref": payload_ref,
                "source": source,
                "media_type": media_type,
                "byte_length": byte_length,
                "sha256": sha256,
                "sensitivity": sensitivity,
                "digest": digest,
                "idempotency_key": idempotency_key,
                "status": "pending_approval",
                "created_at": _stamp(now),
                "expires_at": _stamp(now + timedelta(seconds=self.ttl_seconds)),
                "decision_at": None,
                "release_id": None,
            }
            self._write(record)
            return self._public(record)

    def get(self, disclosure_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._read(disclosure_id)
            if record is None:
                return None
            if self._expire(record):
                self._write(record)
            return self._public(record)

    def decide(self, disclosure_id: str, *, decision: str, expected_digest: str) -> dict[str, Any]:
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be approved or rejected")
        self._validate_digest(expected_digest)
        with self._lock:
            record = self._read(disclosure_id)
            if record is None:
                raise DisclosureNotFound(disclosure_id)
            if record.get("digest") != expected_digest:
                raise DisclosureConflict("disclosure digest mismatch")
            if self._expire(record):
                self._write(record)
                raise DisclosureConflict("disclosure has expired")
            current = record["status"]
            if current in {"approved", "rejected"}:
                if current == decision:
                    return self._public(record)
                raise DisclosureConflict("disclosure already has a conflicting decision")
            if current != "pending_approval":
                raise DisclosureConflict("disclosure is no longer pending approval")
            record["status"] = decision
            record["decision_at"] = _stamp(_now())
            self._write(record)
            return self._public(record)

    def claim_release(
        self, disclosure_id: str, *, expected_digest: str, request_id: str,
        conversation_id: str, provider_id: str, model_id: str,
    ) -> dict[str, Any]:
        identities = {
            "request_id": request_id, "conversation_id": conversation_id,
            "provider_id": provider_id, "model_id": model_id,
        }
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 256
            or any(ord(char) < 32 for char in value)
            for value in identities.values()
        ):
            raise ValueError("release identity fields must be bounded non-empty strings")
        self._validate_digest(expected_digest)
        with self._lock:
            record = self._read(disclosure_id)
            if record is None:
                raise DisclosureNotFound(disclosure_id)
            if record.get("digest") != expected_digest:
                raise DisclosureConflict("disclosure digest mismatch")
            if self._expire(record):
                self._write(record)
                raise DisclosureConflict("disclosure has expired")
            if any(record.get(key) != value for key, value in identities.items()):
                raise DisclosureConflict("disclosure release identity mismatch")
            if record.get("status") != "approved":
                raise DisclosureConflict("disclosure is not approved for release")
            record["status"] = "releasing"
            record["release_id"] = uuid.uuid4().hex
            record["release_started_at"] = _stamp(_now())
            self._write(record)
            return {**self._public(record), "release_id": record["release_id"]}

    def finish_release(
        self, disclosure_id: str, *, release_id: str, outcome: str,
        result_code: str | None = None,
    ) -> dict[str, Any]:
        if (
            not isinstance(release_id, str) or len(release_id) != 32
            or any(char not in "0123456789abcdef" for char in release_id)
        ):
            raise ValueError("invalid release_id")
        if outcome not in {"released", "failed", "unknown"}:
            raise ValueError("invalid release outcome")
        if result_code is not None and (
            not isinstance(result_code, str) or not result_code.strip()
            or len(result_code) > 128 or any(ord(char) < 32 for char in result_code)
        ):
            raise ValueError("invalid result_code")
        with self._lock:
            record = self._read(disclosure_id)
            if record is None:
                raise DisclosureNotFound(disclosure_id)
            if record.get("release_id") != release_id:
                raise DisclosureConflict("release claim mismatch")
            if record.get("status") in {"released", "failed", "unknown"}:
                if record["status"] == outcome and record.get("release_result_code") == result_code:
                    return self._public(record)
                raise DisclosureConflict("release already has a different terminal outcome")
            if record.get("status") != "releasing":
                raise DisclosureConflict("disclosure is not being released")
            record["status"] = outcome
            record["release_result_code"] = result_code
            record["release_finished_at"] = _stamp(_now())
            self._write(record)
            return self._public(record)

    def recover_interrupted_releases(self) -> int:
        recovered = 0
        with self._lock:
            for record in self._load_all().values():
                if record.get("status") != "releasing":
                    continue
                record["status"] = "unknown"
                record["release_result_code"] = "interrupted_by_restart"
                record["release_finished_at"] = _stamp(_now())
                self._write(record)
                recovered += 1
        return recovered

    def cancel_unconsumed_for_request(self, request_id: str) -> int:
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("request_id must be a non-empty bounded string")
        cancelled = 0
        with self._lock:
            for record in self._load_all().values():
                if record.get("request_id") != request_id or record.get("status") not in {"pending_approval", "approved"}:
                    continue
                if self._expire(record):
                    self._write(record)
                    continue
                record["status"] = "cancelled"
                record["decision_at"] = _stamp(_now())
                self._write(record)
                cancelled += 1
        return cancelled

    @staticmethod
    def _validate_digest(value: str) -> None:
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("expected_digest must be a SHA-256 digest")

    def _expire(self, record: dict[str, Any]) -> bool:
        if record.get("status") not in {"pending_approval", "approved"}:
            return False
        try:
            expired = datetime.fromisoformat(record["expires_at"]) <= _now()
        except (KeyError, TypeError, ValueError):
            expired = True
        if expired:
            record["status"] = "expired"
            record["decision_at"] = _stamp(_now())
            return True
        return False

    def _read(self, disclosure_id: str) -> dict[str, Any] | None:
        if not isinstance(disclosure_id, str) or len(disclosure_id) != 32 or any(c not in "0123456789abcdef" for c in disclosure_id):
            raise ValueError("invalid disclosure_id")
        path = self.base_path / f"{disclosure_id}.json"
        if not path.exists():
            return None
        record = json.loads(path.read_text(encoding="utf-8"))
        self._validate(record, disclosure_id)
        return record

    def _load_all(self) -> dict[str, dict[str, Any]]:
        records = {}
        for path in self.base_path.glob("*.json"):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                self._validate(record, path.stem)
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                continue
            records[path.stem] = record
        return records

    def _write(self, record: dict[str, Any]) -> None:
        self._validate(record, record["disclosure_id"])
        target = self.base_path / f"{record['disclosure_id']}.json"
        fd, temporary = tempfile.mkstemp(prefix=".disclosure-", suffix=".tmp", dir=self.base_path)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @staticmethod
    def _validate(record: dict[str, Any], expected_id: str) -> None:
        if not isinstance(record, dict) or record.get("schema_version") != 1 or record.get("disclosure_id") != expected_id:
            raise ValueError("disclosure record identity/schema mismatch")
        if record.get("status") not in {
            "pending_approval", "approved", "rejected", "expired", "cancelled",
            "releasing", "released", "failed", "unknown",
        }:
            raise ValueError("invalid disclosure status")
        if not isinstance(record.get("digest"), str) or len(record["digest"]) != 64:
            raise ValueError("invalid disclosure digest")
        if record.get("status") in {"releasing", "released", "failed", "unknown"}:
            release_id = record.get("release_id")
            if not isinstance(release_id, str) or len(release_id) != 32 or any(c not in "0123456789abcdef" for c in release_id):
                raise ValueError("invalid release claim identity")

    @staticmethod
    def _public(record: dict[str, Any]) -> dict[str, Any]:
        return {
            key: value for key, value in record.items()
            if key not in {"idempotency_key", "release_id"}
        }
