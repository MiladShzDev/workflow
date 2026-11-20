"""Durable, bounded conversation transcript storage.

Conversation transcripts are deliberately separate from ProjectContext and agent memory.
This store provides persistence and context-window assembly; provider execution remains
owned by the existing task/provider path.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_CONVERSATION_ID = re.compile(r"^[0-9a-f]{32}$")
_ROLES = {"user", "assistant", "system"}
_MAX_TITLE_CHARS = 200
_MAX_MESSAGE_CHARS = 100_000
_DEFAULT_CONTEXT_CHARS = 24_000
_MAX_CONTEXT_CHARS = 100_000


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _clean_text(value: str, name: str, max_chars: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")  # noqa: TRY004 — preserves the store validation exception contract.
    value = value.strip()
    if not value:
        raise ValueError(f"{name} must not be empty")
    if len(value) > max_chars:
        raise ValueError(f"{name} exceeds maximum length")
    return value


class ConversationStore:
    """JSON-backed conversation store with atomic file replacement and bounded context."""

    def __init__(self, storage_path: str = "data/conversations") -> None:
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def create(self, title: str = "New Chat") -> dict[str, Any]:
        title = _clean_text(title, "title", _MAX_TITLE_CHARS)
        now = _now()
        record = {
            "conversation_id": uuid.uuid4().hex,
            "title": title,
            "created_at": now,
            "updated_at": now,
            "archived": False,
            "messages": [],
        }
        with self._lock:
            self._write(record)
        return self._public(record)

    def list(self, *, include_archived: bool = False, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        if not 1 <= limit <= 200 or offset < 0:
            raise ValueError("limit must be 1..200 and offset must be non-negative")
        records = []
        with self._lock:
            for path in self.base_path.glob("*.json"):
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_record(record, path.stem)
                except (OSError, json.JSONDecodeError, ValueError, TypeError):
                    # A malformed record must not prevent access to other conversations.
                    continue
                if record["messages"] and (include_archived or not record["archived"]):
                    records.append(record)
        records.sort(key=lambda item: item["updated_at"], reverse=True)
        return [self._public(item) for item in records[offset:offset + limit]]

    def get(self, conversation_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._read(conversation_id)
            return self._public(record) if record else None

    def get_transcript(self, conversation_id: str) -> dict[str, Any] | None:
        """Return the full transcript only for explicit conversation-open requests."""
        with self._lock:
            return self._read(conversation_id)

    def rename(self, conversation_id: str, title: str) -> dict[str, Any] | None:
        title = _clean_text(title, "title", _MAX_TITLE_CHARS)
        with self._lock:
            record = self._read(conversation_id)
            if record is None:
                return None
            record["title"] = title
            record["updated_at"] = _now()
            self._write(record)
            return self._public(record)

    def set_archived(self, conversation_id: str, archived: bool) -> dict[str, Any] | None:
        if not isinstance(archived, bool):
            raise ValueError("archived must be a boolean")  # noqa: TRY004 — preserves the store validation exception contract.
        with self._lock:
            record = self._read(conversation_id)
            if record is None:
                return None
            record["archived"] = archived
            record["updated_at"] = _now()
            self._write(record)
            return self._public(record)

    def delete(self, conversation_id: str) -> bool:
        path = self._path(conversation_id)
        with self._lock:
            if not path.exists():
                return False
            path.unlink()
            return True

    def append_message(self, conversation_id: str, role: str, content: str, *, status: str = "complete", request_id: str | None = None) -> dict[str, Any] | None:
        if role not in _ROLES:
            raise ValueError("role must be user, assistant, or system")
        content = _clean_text(content, "content", _MAX_MESSAGE_CHARS)
        if status not in {"pending", "complete", "failed", "cancelled", "partial"}:
            raise ValueError("invalid message status")
        if request_id is not None:
            request_id = _clean_text(request_id, "request_id", 256)
        with self._lock:
            record = self._read(conversation_id)
            if record is None:
                return None
            if request_id is not None:
                for existing in record["messages"]:
                    if existing.get("request_id") == request_id and existing.get("role") == role:
                        return {**self._public(record), "appended_message": existing, "duplicate": True}
            message = {
                "message_id": uuid.uuid4().hex,
                "role": role,
                "content": content,
                "status": status,
                "created_at": _now(),
            }
            if request_id is not None:
                message["request_id"] = request_id
            record["messages"].append(message)
            record["updated_at"] = message["created_at"]
            if record["title"] == "New Chat" and role == "user":
                record["title"] = content[:_MAX_TITLE_CHARS]
            self._write(record)
            return {**self._public(record), "appended_message": message}

    def truncate_from_user_message(self, conversation_id: str, message_id: str) -> dict[str, Any] | None:
        """Remove a user message and every later transcript entry atomically."""
        message_id = _clean_text(message_id, "message_id", 256)
        with self._lock:
            record = self._read(conversation_id)
            if record is None:
                return None
            target_index = next(
                (
                    index
                    for index, message in enumerate(record["messages"])
                    if message.get("message_id") == message_id
                    and message.get("role") == "user"
                ),
                None,
            )
            if target_index is None:
                raise ValueError("message_id must identify a user message in this conversation")
            record["messages"] = record["messages"][:target_index]
            record["updated_at"] = _now()
            if record["messages"]:
                first_user = next(
                    (message for message in record["messages"] if message.get("role") == "user"),
                    None,
                )
                if first_user is not None and record["title"] == "New Chat":
                    record["title"] = first_user["content"][:_MAX_TITLE_CHARS]
            self._write(record)
            return self._public(record) | {"messages": record["messages"]}

    def find_request_conversation(self, request_id: str) -> str | None:
        """Find the conversation owning a correlated user turn."""
        request_id = _clean_text(request_id, "request_id", 256)
        with self._lock:
            for path in self.base_path.glob("*.json"):
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_record(record, path.stem)
                except (OSError, json.JSONDecodeError, ValueError, TypeError):
                    continue
                if any(
                    message.get("request_id") == request_id and message.get("role") == "user"
                    for message in record["messages"]
                ):
                    return record["conversation_id"]
        return None

    def set_request_message_status(self, request_id: str, role: str, status: str) -> bool:
        """Update status of a correlated message without creating another turn."""
        request_id = _clean_text(request_id, "request_id", 256)
        if role not in _ROLES:
            raise ValueError("role must be user, assistant, or system")
        if status not in {"pending", "complete", "failed", "cancelled", "partial"}:
            raise ValueError("invalid message status")
        with self._lock:
            for path in self.base_path.glob("*.json"):
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_record(record, path.stem)
                except (OSError, json.JSONDecodeError, ValueError, TypeError):
                    continue
                for message in record["messages"]:
                    if message.get("request_id") == request_id and message.get("role") == role:
                        message["status"] = status
                        record["updated_at"] = _now()
                        self._write(record)
                        return True
        return False

    def context(self, conversation_id: str, *, max_chars: int = _DEFAULT_CONTEXT_CHARS) -> dict[str, Any] | None:
        if not 1 <= max_chars <= _MAX_CONTEXT_CHARS:
            raise ValueError(f"max_chars must be 1..{_MAX_CONTEXT_CHARS}")
        with self._lock:
            record = self._read(conversation_id)
            if record is None:
                return None
            selected = []
            remaining = max_chars
            for message in reversed(record["messages"]):
                # Failed turns remain in the transcript but should not be sent as context.
                if message["status"] not in {"complete", "partial"}:
                    continue
                cost = len(message["content"])
                if cost > remaining:
                    if not selected and remaining:
                        clipped = dict(message)
                        clipped["content"] = message["content"][-remaining:]
                        selected.append(clipped)
                    break
                selected.append(message)
                remaining -= cost
            selected.reverse()
            return {
                "conversation_id": conversation_id,
                "messages": selected,
                "context_chars": sum(len(item["content"]) for item in selected),
                "max_chars": max_chars,
            }

    def _path(self, conversation_id: str) -> Path:
        if not isinstance(conversation_id, str) or not _CONVERSATION_ID.fullmatch(conversation_id):
            raise ValueError("invalid conversation_id")
        return self.base_path / f"{conversation_id}.json"

    def _read(self, conversation_id: str) -> dict[str, Any] | None:
        path = self._path(conversation_id)
        if not path.exists():
            return None
        record = json.loads(path.read_text(encoding="utf-8"))
        self._validate_record(record, conversation_id)
        return record

    def _write(self, record: dict[str, Any]) -> None:
        self._validate_record(record, record["conversation_id"])
        path = self._path(record["conversation_id"])
        fd, temporary = tempfile.mkstemp(prefix=".conversation-", suffix=".tmp", dir=self.base_path)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @staticmethod
    def _validate_record(record: dict[str, Any], expected_id: str) -> None:
        if not isinstance(record, dict) or record.get("conversation_id") != expected_id:
            raise ValueError("conversation record identity mismatch")
        if not isinstance(record.get("messages"), list) or not isinstance(record.get("archived"), bool):
            raise ValueError("invalid conversation record")  # noqa: TRY004 — consumed by the malformed-record skip path.

    @staticmethod
    def _public(record: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in record.items() if key != "messages"} | {
            "message_count": len(record["messages"]),
            "last_message": record["messages"][-1] if record["messages"] else None,
        }
