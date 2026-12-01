"""Deterministic output-format contracts for untrusted Provider responses.

The resolver is deliberately local and conservative: it recognizes only explicit
Python-source and JSON deliverable requests. All other requests retain the text
contract and are governed by the shared output-only Provider prompt.
"""
from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from typing import Literal


_JSON_ONLY_PATTERNS = (
    re.compile(r"\b(?:json\s+only|only\s+json|only\s+valid\s+json|valid\s+json\s+only)\b", re.IGNORECASE),
    re.compile(r"\b(?:return|output|respond|provide|produce)\b.{0,48}\b(?:valid\s+)?json\b", re.IGNORECASE | re.DOTALL),
    re.compile(r"\bjson\b.{0,24}\b(?:only|format)\b", re.IGNORECASE),
)
_PYTHON_SOURCE_PATTERNS = (
    re.compile(
        r"\b(?:write|create|implement|generate|provide|return|produce|show|give)\b"
        r".{0,96}\bpython\b.{0,48}\b(?:source\s+)?(?:code|function|script|class)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r"\b(?:write|create|implement|generate|provide|return|produce|show|give)\b"
        r".{0,72}\b(?:function|script|class|code)\b.{0,48}\bin\s+python\b",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(r"\b(?:python\s+code|python\s+function|python\s+script|python\s+class)\s+only\b", re.IGNORECASE),
)
def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_non_finite_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant: {value}")


_CODE_FENCE = re.compile(
    r"\A\s*```(?P<language>python|json)?[ \t]*\r?\n(?P<body>[\s\S]*?)\r?\n```\s*\Z",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ProviderOutputContract:
    """A local, immutable contract for the expected user-facing artifact."""

    format: Literal["text", "json", "python"] = "text"

    @property
    def prompt_instruction(self) -> str:
        if self.format == "json":
            return (
                "OUTPUT_FORMAT: JSON. Return one syntactically valid JSON value only. "
                "Do not use Markdown fences, comments, or surrounding prose."
            )
        if self.format == "python":
            return (
                "OUTPUT_FORMAT: PYTHON_SOURCE. Return only valid Python source code. "
                "Do not use Markdown fences, explanations, or surrounding prose."
            )
        return ""

    def normalize_and_validate(self, output: str) -> str | None:
        """Return normalized output, or None when a strict format is violated."""
        if not isinstance(output, str) or not output.strip():
            return None

        candidate = output.strip()
        fence = _CODE_FENCE.fullmatch(candidate)
        if fence is not None:
            language = fence.group("language")
            if language is not None and language.lower() != self.format:
                return None
            candidate = fence.group("body").strip()

        if self.format == "json":
            try:
                json.loads(
                    candidate,
                    object_pairs_hook=_unique_json_object,
                    parse_constant=_reject_non_finite_json_constant,
                )
            except (TypeError, ValueError):
                return None
            return candidate

        if self.format == "python":
            try:
                ast.parse(candidate, mode="exec")
            except (SyntaxError, TypeError, ValueError):
                return None
            return candidate

        return candidate


def resolve_provider_output_contract(prompt: str) -> ProviderOutputContract:
    """Resolve strict output formats from explicit user wording only.

    Ambiguous requests intentionally fall back to plain text instead of
    guessing a language or changing the requested deliverable.
    """
    if not isinstance(prompt, str) or not prompt.strip():
        return ProviderOutputContract()

    # A Python source request takes precedence over JSON mentioned as data that
    # the generated program may consume or emit.
    if any(pattern.search(prompt) for pattern in _PYTHON_SOURCE_PATTERNS):
        return ProviderOutputContract(format="python")
    if any(pattern.search(prompt) for pattern in _JSON_ONLY_PATTERNS):
        return ProviderOutputContract(format="json")
    return ProviderOutputContract()
