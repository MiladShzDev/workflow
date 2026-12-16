from __future__ import annotations

from dataclasses import dataclass

from agent.semantic.nlu import NaturalLanguageIntent, Phase25IntentKind


MIN_CONFIDENCE = 0.60


@dataclass(frozen=True, slots=True)
class Phase25IntentResolution:
    """Legacy projection of an already-local intent object; not used for generic request admission."""

    kind: str
    confidence: float
    evidence: tuple[str, ...]
    intent: NaturalLanguageIntent

    def __post_init__(self) -> None:
        if self.kind not in Phase25IntentKind.ALL:
            raise ValueError("phase25 intent kind is invalid")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("phase25 intent confidence must be between 0 and 1")
        if not isinstance(self.intent, NaturalLanguageIntent):
            raise ValueError("phase25 intent must carry NaturalLanguageIntent")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence):
            raise ValueError("phase25 intent evidence must contain non-empty strings")


class Phase25IntentResolutionBoundary:
    """Legacy local-only projection; no cloud Provider classification is performed here."""

    @staticmethod
    def resolve(intent: NaturalLanguageIntent) -> Phase25IntentResolution:
        if not isinstance(intent, NaturalLanguageIntent):
            raise ValueError("intent must be NaturalLanguageIntent")

        kind = intent.phase25_kind
        confidence = intent.confidence
        evidence = tuple(intent.evidence)

        if confidence < MIN_CONFIDENCE:
            kind = Phase25IntentKind.AMBIGUOUS

        if kind != Phase25IntentKind.AMBIGUOUS and not evidence:
            kind = Phase25IntentKind.AMBIGUOUS

        if kind == Phase25IntentKind.AMBIGUOUS:
            return Phase25IntentResolution(
                kind=kind,
                confidence=confidence,
                evidence=evidence,
                intent=intent,
            )

        return Phase25IntentResolution(
            kind=kind,
            confidence=confidence,
            evidence=evidence,
            intent=intent,
        )
