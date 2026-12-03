"""Canonical request memory-owner identity for COC-001.

The owner is resolved at admission and persisted with the Request. Provider
identity and the caller's current UI selection are never ownership signals.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Any


class MemoryOwnerKind(str, Enum):
    CONVERSATION = "conversation"
    PROJECT = "project"
    EPHEMERAL = "ephemeral"


@dataclass(frozen=True, slots=True)
class MemoryOwnerScope:
    kind: MemoryOwnerKind
    owner_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, MemoryOwnerKind):
            raise TypeError("memory owner kind must be a MemoryOwnerKind")
        if self.kind is MemoryOwnerKind.EPHEMERAL:
            if self.owner_id is not None:
                raise ValueError("ephemeral scope cannot have an owner_id")
            return
        if (
            type(self.owner_id) is not str
            or not self.owner_id.strip()
            or self.owner_id != self.owner_id.strip()
            or len(self.owner_id) > (128 if self.kind is MemoryOwnerKind.PROJECT else 256)
            or any(ord(character) < 32 for character in self.owner_id)
        ):
            raise ValueError("conversation/project scope requires a valid owner_id")
        if self.kind is MemoryOwnerKind.PROJECT and (
            self.owner_id in {".", ".."}
            or "/" in self.owner_id
            or "\\" in self.owner_id
        ):
            raise ValueError("project owner_id must be a single safe path component")

    @classmethod
    def ephemeral(cls) -> "MemoryOwnerScope":
        return cls(MemoryOwnerKind.EPHEMERAL)

    @classmethod
    def conversation(cls, conversation_id: str) -> "MemoryOwnerScope":
        return cls(MemoryOwnerKind.CONVERSATION, conversation_id)

    @classmethod
    def project(cls, project_id: str) -> "MemoryOwnerScope":
        return cls(MemoryOwnerKind.PROJECT, project_id)

    @classmethod
    def from_ids(
        cls,
        *,
        conversation_id: str | None = None,
        project_id: str | None = None,
    ) -> "MemoryOwnerScope":
        if conversation_id is not None and project_id is not None:
            raise ValueError("conversation_id and project_id are mutually exclusive")
        if conversation_id is not None:
            return cls.conversation(conversation_id)
        if project_id is not None:
            return cls.project(project_id)
        return cls.ephemeral()

    @classmethod
    def from_dict(cls, value: Any) -> "MemoryOwnerScope":
        if type(value) is not dict or set(value) != {"kind", "owner_id"}:
            raise ValueError("memory_owner_scope must contain exactly kind and owner_id")
        try:
            kind = MemoryOwnerKind(value["kind"])
        except (TypeError, ValueError) as exc:
            raise ValueError("memory_owner_scope kind is invalid") from exc
        return cls(kind, value["owner_id"])

    @classmethod
    def from_request_state(cls, state: dict[str, Any]) -> "MemoryOwnerScope":
        value = state.get("memory_owner_scope")
        conversation_id = state.get("conversation_id")
        project_id = state.get("project_id")
        if value is not None:
            scope = cls.from_dict(value)
            expected_conversation_id = (
                scope.owner_id if scope.kind is MemoryOwnerKind.CONVERSATION else None
            )
            expected_project_id = (
                scope.owner_id if scope.kind is MemoryOwnerKind.PROJECT else None
            )
            if (
                conversation_id not in (None, expected_conversation_id)
                or project_id not in (None, expected_project_id)
                or (
                    conversation_id is not None
                    and project_id is not None
                )
            ):
                raise ValueError("Request owner fields do not match memory_owner_scope")
            return scope
        # Backward compatibility for in-flight Requests created before COC-001/T2.
        return cls.from_ids(
            conversation_id=conversation_id,
            project_id=project_id,
        )

    def to_dict(self) -> dict[str, str | None]:
        return {"kind": self.kind.value, "owner_id": self.owner_id}
