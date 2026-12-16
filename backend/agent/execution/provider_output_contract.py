"""Deterministic output-format contracts for untrusted Provider responses.

The resolver is deliberately local and conservative: it recognizes only explicit
Python-source, JSON, CSV, and XML deliverable requests. All other requests retain
the text contract and are governed by the shared output-only Provider prompt.
"""
from __future__ import annotations

import ast
import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Literal

CLOUD_WEBVIEW_PROVIDER_IDS = frozenset({
    "chatgpt", "chatgpt_web",
    "claude", "claude_web",
    "gemini", "gemini_web",
    "copilot", "copilot_web",
    "perplexity", "perplexity_web",
})

_JSON_ONLY_PATTERNS = (
    re.compile(r"\b(?:json\s+only|only\s+json|only\s+valid\s+json|valid\s+json\s+only)\b", re.IGNORECASE),
    re.compile(r"\b(?:return|output|respond|provide|produce)\b.{0,48}\b(?:valid\s+)?json\b", re.IGNORECASE | re.DOTALL),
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
    r"\A\s*```(?P<language>python|json|csv|xml)?[ \t]*\r?\n(?P<body>[\s\S]*?)\r?\n```\s*\Z",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ProviderOutputContract:
    """A local, immutable contract for the expected user-facing artifact."""

    format: Literal["text", "json", "python", "csv", "xml"] = "text"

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
        if self.format == "csv":
            return (
                "OUTPUT_FORMAT: CSV. Return only a valid rectangular CSV document. "
                "Use consistent column counts and quote fields according to CSV rules. "
                "Do not use Markdown fences or surrounding prose."
            )
        if self.format == "xml":
            return (
                "OUTPUT_FORMAT: XML. Return only one well-formed XML document. "
                "Do not include a DOCTYPE, entity declarations, Markdown fences, or prose."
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

        if self.format == "csv":
            normalized = candidate.lstrip("\ufeff")
            try:
                rows = list(csv.reader(io.StringIO(normalized, newline=""), strict=True))
            except (csv.Error, TypeError, ValueError):
                return None
            if not rows or not rows[0]:
                return None
            width = len(rows[0])
            if any(len(row) != width for row in rows):
                return None
            return normalized

        if self.format == "xml":
            if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", candidate, re.IGNORECASE):
                return None
            try:
                ET.fromstring(candidate)
            except (ET.ParseError, TypeError, ValueError):
                return None
            return candidate

        return candidate


def resolve_provider_output_contract(
    prompt: str,
    provider_name: str | None = None,
) -> ProviderOutputContract:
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

    # CPC-001's additional artifact formats are deliberately scoped to the
    # five bundled cloud WebView integrations. Other Provider paths retain
    # their pre-existing text/JSON/Python behavior.
    normalized_provider = provider_name.strip().lower() if isinstance(provider_name, str) else ""
    if normalized_provider not in CLOUD_WEBVIEW_PROVIDER_IDS:
        return ProviderOutputContract()

    explicit_format_patterns = (
        ("csv", r"\b(?:return|output|provide|generate|produce)\b.{0,48}\b(?:only\s+)?(?:valid\s+)?(?:csv|comma[- ]separated values)\b|\bcsv\s+only\b"),
        ("xml", r"\b(?:return|output|provide|generate|produce)\b.{0,48}\b(?:only\s+)?(?:valid\s+)?xml\b|\bxml\s+only\b"),
    )
    for output_format, pattern in explicit_format_patterns:
        if re.search(pattern, prompt, re.IGNORECASE | re.DOTALL):
            return ProviderOutputContract(format=output_format)
    return ProviderOutputContract()
