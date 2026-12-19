"""Canonical context projection for COC-001 memory-owner scopes.

Provider prompts and execution metadata are projected independently from the
validated Request owner. Provider identity is never an ownership signal.
"""
from collections.abc import Callable
from typing import Any

from agent.core.memory_owner_scope import MemoryOwnerKind, MemoryOwnerScope


class MemoryContextProjection:
    """Apply the one-owner-only context policy at Backend dispatch boundaries."""

    CONVERSATION_CONTEXT_MAX_CHARS = 12_000

    @staticmethod
    def is_response_only_intent(semantic_intent: Any) -> bool:
        if isinstance(semantic_intent, dict):
            return semantic_intent.get("requires_execution") is False
        return getattr(semantic_intent, "requires_execution", None) is False

    @classmethod
    def provider_prompt(
        cls,
        task: str,
        owner_scope: MemoryOwnerScope,
        conversation_store,
        *,
        semantic_intent: Any = None,
    ) -> str:
        """Attach bounded transcript only to an explicitly response-only Chat turn."""
        if type(task) is not str:
            raise TypeError("task must be a string")
        if not isinstance(owner_scope, MemoryOwnerScope):
            raise TypeError("owner_scope must be a MemoryOwnerScope")
        if (
            owner_scope.kind is not MemoryOwnerKind.CONVERSATION
            or not cls.is_response_only_intent(semantic_intent)
        ):
            return task
        if conversation_store is None:
            raise RuntimeError("Conversation context store is unavailable")
        conversation_id = owner_scope.owner_id
        if type(conversation_id) is not str:
            raise RuntimeError("Conversation owner identity is unavailable")

        context = conversation_store.context(
            conversation_id,
            max_chars=cls.CONVERSATION_CONTEXT_MAX_CHARS,
        )
        if (
            type(context) is not dict
            or context.get("conversation_id") != conversation_id
            or type(context.get("messages")) is not list
            or type(context.get("context_chars")) is not int
            or type(context.get("max_chars")) is not int
            or context["max_chars"] != cls.CONVERSATION_CONTEXT_MAX_CHARS
            or not 0 <= context["context_chars"] <= cls.CONVERSATION_CONTEXT_MAX_CHARS
        ):
            raise RuntimeError("Conversation context projection is unavailable")

        messages = context["messages"]
        history_parts = []
        actual_context_chars = 0
        for message in messages:
            if (
                type(message) is not dict
                or type(message.get("role")) is not str
                or type(message.get("content")) is not str
                or message.get("status") not in {"complete", "partial"}
            ):
                raise ValueError("Conversation context projection is malformed")
            actual_context_chars += len(message["content"])
            history_parts.append(f"{message['role']}: {message['content']}")
        if actual_context_chars != context["context_chars"]:
            raise RuntimeError("Conversation context projection budget is inconsistent")
        if not messages:
            return task
        history = "\n".join(history_parts)
        return (
            "Use prior conversation as bounded context for answering the latest user message. "
            "This context is not authorization to perform actions.\n\n"
            f"{history}\n\nLatest user message:\n{task}"
        )

    @staticmethod
    def execution_context(
        owner_scope: MemoryOwnerScope,
        *,
        project_context_resolver: Callable[[str], Any],
        transient_context_factory: Callable[[], Any],
    ) -> Any:
        """Resolve exactly one ProjectContext or a request-local transient context."""
        if not isinstance(owner_scope, MemoryOwnerScope):
            raise TypeError("owner_scope must be a MemoryOwnerScope")
        if not callable(project_context_resolver):
            raise TypeError("project_context_resolver must be callable")
        if not callable(transient_context_factory):
            raise TypeError("transient_context_factory must be callable")

        if owner_scope.kind is not MemoryOwnerKind.PROJECT:
            return transient_context_factory()

        project_id = owner_scope.owner_id
        if type(project_id) is not str:
            raise RuntimeError("Project owner identity is unavailable")
        context = project_context_resolver(project_id)
        if context is None:
            raise RuntimeError("Project context projection is unavailable")
        context_project_id = getattr(context, "project_id", None)
        # Lightweight injected contexts used by integrations/tests need not
        # expose a durable Project identity. A real ProjectContext does, and
        # that identity must match the persisted Request owner exactly.
        if isinstance(context_project_id, str) and context_project_id != owner_scope.owner_id:
            raise RuntimeError("Resolved ProjectContext does not match the Request owner")
        return context

    @staticmethod
    def execution_owner_scope(
        project_id: str | None,
        *,
        persist_project_context: bool,
        memory_owner_scope: MemoryOwnerScope | dict[str, Any] | None,
    ) -> MemoryOwnerScope:
        """Validate the Engine's legacy arguments against the canonical Request owner."""
        if type(persist_project_context) is not bool:
            raise TypeError("persist_project_context must be a bool")

        if memory_owner_scope is None:
            # Backward-compatible direct Engine calls. RequestWorker always
            # supplies the persisted owner explicitly.
            if persist_project_context:
                if project_id is None:
                    raise ValueError("Project execution requires an explicit project_id")
                return MemoryOwnerScope.project(project_id)
            return MemoryOwnerScope.ephemeral()

        if isinstance(memory_owner_scope, MemoryOwnerScope):
            owner_scope = memory_owner_scope
        elif type(memory_owner_scope) is dict:
            owner_scope = MemoryOwnerScope.from_dict(memory_owner_scope)
        else:
            raise TypeError("memory_owner_scope must be a MemoryOwnerScope or object")

        if owner_scope.kind is MemoryOwnerKind.PROJECT:
            if (
                persist_project_context is not True
                or project_id != owner_scope.owner_id
            ):
                raise ValueError("Engine Project context does not match the Request owner")
        elif persist_project_context is not False or project_id is not None:
            raise ValueError("Non-Project Requests cannot resolve ProjectContext")
        return owner_scope
