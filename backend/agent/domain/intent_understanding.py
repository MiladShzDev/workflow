"""Bounded intent-understanding contracts for Phase 19 Batch 2.

This module intentionally provides conservative deterministic understanding.
Natural-language ambiguity remains explicit and is not promoted into a mission
without sufficient evidence. No provider, model, Workspace, persistence, or
execution authority is exposed here.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent.domain.intake import (
    IntakeKind,
    MissionIntakeClassification,
    MissionIntakeRequest,
    MAX_ACCEPTANCE_CRITERIA,
    MAX_ACCEPTANCE_CRITERION_CHARS,
    MAX_OBJECTIVE_CHARS,
    MAX_TITLE_CHARS,
)


MAX_NORMALIZED_INTENT_CHARS = 8000
_KIND_PREFIXES = (
    ("mission:", IntakeKind.MISSION),
    ("project:", IntakeKind.PROJECT),
    ("task:", IntakeKind.TASK),
)


def _normalize_text(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("intent text must be a string")
    normalized = " ".join(value.split())
    if not normalized:
        raise ValueError("intent text must not be empty")
    if len(normalized) > MAX_NORMALIZED_INTENT_CHARS:
        raise ValueError(
            f"intent text exceeds {MAX_NORMALIZED_INTENT_CHARS} characters"
        )
    return normalized


def _extract_explicit_kind(text: str) -> tuple[IntakeKind, str] | None:
    lowered = text.casefold()
    for prefix, kind in _KIND_PREFIXES:
        if lowered.startswith(prefix):
            body = text[len(prefix):].strip()
            if not body:
                raise ValueError("explicit intent kind requires non-empty text")
            return kind, body
    return None


def _extract_acceptance_criteria(text: str) -> tuple[str, ...]:
    marker = " acceptance:"
    lowered = text.casefold()
    index = lowered.find(marker)
    if index < 0:
        return ()
    raw = text[index + len(marker):].strip()
    if not raw:
        return ()
    criteria = tuple(
        item.strip()
        for item in raw.split(";")
        if item.strip()
    )
    if len(criteria) > MAX_ACCEPTANCE_CRITERIA:
        raise ValueError("acceptance criteria exceed the allowed count")
    if any(len(item) > MAX_ACCEPTANCE_CRITERION_CHARS for item in criteria):
        raise ValueError("acceptance criterion exceeds the allowed length")
    if len(set(criteria)) != len(criteria):
        raise ValueError("acceptance criteria must not contain duplicates")
    return criteria


def _objective(text: str) -> str:
    marker = " acceptance:"
    index = text.casefold().find(marker)
    objective = text[:index].strip() if index >= 0 else text.strip()
    if not objective:
        raise ValueError("normalized objective must not be empty")
    if len(objective) > MAX_OBJECTIVE_CHARS:
        raise ValueError(
            f"normalized objective exceeds {MAX_OBJECTIVE_CHARS} characters"
        )
    return objective


@runtime_checkable
class IntentUnderstanding(Protocol):
    """Replaceable intent-understanding contract."""

    def understand(
        self,
        *,
        request: MissionIntakeRequest,
    ) -> MissionIntakeClassification:
        ...


class IntentUnderstandingBoundary:
    """Fail-closed admission boundary for intent understanding."""

    @staticmethod
    def understand(
        *,
        understanding: IntentUnderstanding,
        request: MissionIntakeRequest,
    ) -> MissionIntakeClassification:
        if not isinstance(request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")
        if not isinstance(understanding, IntentUnderstanding):
            raise ValueError("understanding must implement IntentUnderstanding")

        classification = understanding.understand(request=request)
        if not isinstance(classification, MissionIntakeClassification):
            raise ValueError(
                "intent understanding must return a MissionIntakeClassification"
            )
        if classification.request_id != request.request_id:
            raise ValueError("intent understanding must preserve request_id")
        return classification


class DeterministicIntentUnderstanding:
    """Conservative baseline using only explicit intent markers.

    Unmarked natural-language requests remain AMBIGUOUS instead of being
    over-classified. This implementation performs no external call.
    """

    def understand(
        self,
        *,
        request: MissionIntakeRequest,
    ) -> MissionIntakeClassification:
        if not isinstance(request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")

        normalized = _normalize_text(request.text)
        explicit = _extract_explicit_kind(normalized)
        criteria = _extract_acceptance_criteria(normalized)

        if explicit is None:
            kind = IntakeKind.AMBIGUOUS
            body = normalized
            confidence = 0.0
        else:
            kind, body = explicit
            confidence = 1.0

        objective = _objective(body)
        title = objective[:MAX_TITLE_CHARS].strip()
        if not title:
            raise ValueError("normalized title must not be empty")

        if kind in (IntakeKind.MISSION, IntakeKind.PROJECT) and not criteria:
            return MissionIntakeClassification(
                request_id=request.request_id,
                kind=IntakeKind.AMBIGUOUS,
                confidence=0.0,
                normalized_objective=objective,
                title=title,
            )

        return MissionIntakeClassification(
            request_id=request.request_id,
            kind=kind,
            confidence=confidence,
            normalized_objective=objective,
            title=title,
            acceptance_criteria=criteria,
        )
