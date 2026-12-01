from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any


class IntentKind:
    CREATE_FILE = "create_file"
    CREATE_PROJECT = "create_project"
    AMBIGUOUS = "ambiguous"


class Phase25IntentKind:
    PROJECT = "PROJECT"
    TASK = "TASK"
    CHAT = "CHAT"
    QUESTION = "QUESTION"
    AMBIGUOUS = "AMBIGUOUS"

    ALL = frozenset({PROJECT, TASK, CHAT, QUESTION, AMBIGUOUS})


@dataclass(frozen=True, slots=True)
class NaturalLanguageIntent:
    kind: str
    language: str
    confidence: float
    parameters: dict[str, str]
    operations: tuple[dict[str, Any], ...] = ()
    goal: str = ""
    entities: dict[str, Any] | None = None
    requirements: tuple[Any, ...] = ()
    constraints: dict[str, Any] | None = None
    phase25_kind: str = Phase25IntentKind.AMBIGUOUS
    evidence: tuple[str, ...] = ()


class NaturalLanguageIntentResolver:
    """Canonical, non-executing language-to-intent boundary."""

    def __init__(self) -> None:
        """Create a local-only resolver.

        Cloud Providers are response generators, not request classifiers.
        """

    async def resolve_async(
        self,
        text: str,
        request_id: str,
    ) -> NaturalLanguageIntent:
        """Resolve explicit literal operations locally; never call a cloud Provider."""
        del request_id  # Kept for API compatibility with asynchronous analyzer callers.
        normalized = self._normalize(text)
        if not normalized:
            raise ValueError("intent text must not be empty")
        resolved = self.resolve(normalized)
        if resolved is not None:
            return resolved
        return NaturalLanguageIntent(
            kind=IntentKind.AMBIGUOUS,
            language="unknown",
            confidence=1.0,
            parameters={},
            goal=normalized,
            phase25_kind=Phase25IntentKind.AMBIGUOUS,
            evidence=("local_response_only_fallback",),
        )

    def resolve(self, text: str) -> NaturalLanguageIntent | None:
        """Legacy deterministic API retained for direct unit-level callers."""
        normalized = self._normalize(text)
        if not normalized:
            return None

        # Structured JSON is a protocol-shaped payload, not natural-language
        # intent. Leave it to the SemanticAnalyzer's dedicated structured/
        # computer-use parsing so arbitrary JSON cannot be promoted to execution
        # by the legacy filename/content heuristic.
        if normalized.startswith(("{", "```")):
            return None

        return self._resolve_legacy_literal_file(normalized)

    @staticmethod
    def _resolve_legacy_literal_file(text: str) -> NaturalLanguageIntent | None:
        path = NaturalLanguageIntentResolver._extract_filename(text)
        content = NaturalLanguageIntentResolver._extract_quoted_content(text)
        if not path or content is None:
            return None
        return NaturalLanguageIntent(
            kind=IntentKind.CREATE_FILE,
            language="unknown",
            confidence=1.0,
            parameters={"path": path, "content": content},
            operations=(
                {
                    "kind": IntentKind.CREATE_FILE,
                    "parameters": {"path": path, "content": content},
                },
            ),
        )

    @staticmethod
    def _extract_filename(text: str) -> str | None:
        for token in re.findall(r"[A-Za-z0-9_./-]+\.[A-Za-z0-9_-]+", text):
            if "/" not in token or token.startswith("./"):
                return token
        return None

    @staticmethod
    def _extract_quoted_content(text: str) -> str | None:
        matches = re.findall(r"""["«»”“']([^"«»”“']+)["«»”“']""", text)
        return matches[-1] if matches else None

    @staticmethod
    def _normalize(text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("intent text must be a string")
        text = unicodedata.normalize("NFKC", text)
        return " ".join(text.strip().split())
