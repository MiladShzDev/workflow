from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable

from agent.semantic.nlu import (
    IntentKind as SemanticIntentKind,
    NaturalLanguageIntent,
    NaturalLanguageIntentResolver,
)

MAX_REQUEST_ID_CHARS = 200
MAX_REQUEST_CHARS = 8000
MAX_EVIDENCE_ITEMS = 16
MAX_EVIDENCE_CHARS = 500
MAX_CLASSIFIER_ID_CHARS = 200
MAX_OBJECTIVE_CHARS = 4000
MAX_PROJECT_CANDIDATE_CHARS = 200
MIN_CONFIDENCE = 0.70


class GenericIntentKind(StrEnum):
    PROJECT = "PROJECT"
    TASK = "TASK"
    CHAT = "CHAT"
    QUESTION = "QUESTION"
    AMBIGUOUS = "AMBIGUOUS"


def _text(value: str, field_name: str, limit: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    normalized = " ".join(value.split())
    if not normalized:
        raise ValueError(f"{field_name} must not be empty")
    if len(normalized) > limit:
        raise ValueError(f"{field_name} exceeds {limit} characters")
    return normalized


def _optional_text(value: str | None, field_name: str, limit: int) -> str | None:
    if value is None:
        return None
    return _text(value, field_name, limit)


@dataclass(frozen=True, slots=True)
class GenericIntentRequest:
    request_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text(self.request_id, "request_id", MAX_REQUEST_ID_CHARS)
        _text(self.text, "text", MAX_REQUEST_CHARS)
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dict")
        object.__setattr__(self, "metadata", dict(self.metadata))


@dataclass(frozen=True, slots=True)
class GenericIntentResolution:
    request_id: str
    intent_kind: GenericIntentKind
    confidence: float
    evidence: tuple[str, ...]
    classifier_id: str
    normalized_objective: str
    project_candidate: str | None = None

    def __post_init__(self) -> None:
        _text(self.request_id, "request_id", MAX_REQUEST_ID_CHARS)
        if not isinstance(self.intent_kind, GenericIntentKind):
            raise ValueError("intent_kind must be GenericIntentKind")
        if not isinstance(self.confidence, (int, float)) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        evidence = tuple(
            _text(item, "evidence", MAX_EVIDENCE_CHARS)
            for item in self.evidence
        )
        if len(evidence) > MAX_EVIDENCE_ITEMS:
            raise ValueError("evidence exceeds the allowed count")
        if len(set(evidence)) != len(evidence):
            raise ValueError("evidence must not contain duplicates")
        object.__setattr__(self, "evidence", evidence)
        _text(self.classifier_id, "classifier_id", MAX_CLASSIFIER_ID_CHARS)
        _text(self.normalized_objective, "normalized_objective", MAX_OBJECTIVE_CHARS)
        project_candidate = _optional_text(
            self.project_candidate,
            "project_candidate",
            MAX_PROJECT_CANDIDATE_CHARS,
        )
        if self.intent_kind is GenericIntentKind.PROJECT:
            if self.confidence < MIN_CONFIDENCE:
                raise ValueError("PROJECT confidence is below the admission threshold")
            if not evidence:
                raise ValueError("PROJECT requires semantic evidence")
            if project_candidate is None:
                raise ValueError("PROJECT requires project_candidate")
        if self.intent_kind is GenericIntentKind.AMBIGUOUS and self.confidence != 0.0:
            raise ValueError("AMBIGUOUS confidence must be zero")
        object.__setattr__(self, "project_candidate", project_candidate)


@runtime_checkable
class GenericIntentClassifier(Protocol):
    async def classify(
        self,
        *,
        request: GenericIntentRequest,
    ) -> GenericIntentResolution:
        ...


class GenericIntentResolver:
    """Non-executing semantic admission boundary for generic requests."""

    def __init__(
        self,
        *,
        classifier: GenericIntentClassifier | None = None,
        semantic_resolver: NaturalLanguageIntentResolver | None = None,
    ) -> None:
        self._classifier = classifier
        self._semantic_resolver = semantic_resolver or NaturalLanguageIntentResolver()

    async def resolve(
        self,
        *,
        request: GenericIntentRequest,
    ) -> GenericIntentResolution:
        if not isinstance(request, GenericIntentRequest):
            raise ValueError("request must be a GenericIntentRequest")

        explicit = self._explicit_prefix(request)
        if explicit is not None:
            return explicit

        if self._classifier is not None:
            resolution = await self._classifier.classify(request=request)
            return self._validate_resolution(request, resolution)

        semantic = await self._semantic_resolver.resolve_async(
            request.text,
            request.request_id,
        )
        resolution = self._from_semantic(
            request=request,
            semantic=semantic,
        )
        resolution = self._upgrade_project_admission_from_request(
            request=request,
            semantic=semantic,
            resolution=resolution,
        )
        return self._validate_resolution(request, resolution)

    def _explicit_prefix(
        self,
        request: GenericIntentRequest,
    ) -> GenericIntentResolution | None:
        lowered = request.text.casefold()
        prefixes = (
            ("project:", GenericIntentKind.PROJECT),
            ("mission:", GenericIntentKind.PROJECT),
            ("task:", GenericIntentKind.TASK),
        )
        for prefix, kind in prefixes:
            if not lowered.startswith(prefix):
                continue
            objective = request.text[len(prefix):].strip()
            if not objective:
                raise ValueError("explicit intent prefix requires non-empty text")
            candidate = objective[:MAX_PROJECT_CANDIDATE_CHARS].strip()
            return GenericIntentResolution(
                request_id=request.request_id,
                intent_kind=kind,
                confidence=1.0,
                evidence=(f"explicit_prefix:{prefix[:-1]}",),
                classifier_id="explicit-prefix",
                normalized_objective=objective,
                project_candidate=candidate if kind is GenericIntentKind.PROJECT else None,
            )
        return None

    @staticmethod
    def _from_semantic(
        *,
        request: GenericIntentRequest,
        semantic: NaturalLanguageIntent,
    ) -> GenericIntentResolution:
        if not isinstance(semantic, NaturalLanguageIntent):
            raise ValueError("semantic resolver returned an invalid intent")

        raw_kind = getattr(semantic, "intent_kind", None) or getattr(semantic, "phase25_kind", None)
        confidence = float(semantic.confidence)
        objective = semantic.goal.strip() or request.text
        evidence = GenericIntentResolver._evidence(semantic)

        if raw_kind in GenericIntentKind.__members__:
            kind = GenericIntentKind[raw_kind]
        elif raw_kind in {item.value for item in GenericIntentKind}:
            kind = GenericIntentKind(raw_kind)
        elif semantic.kind == SemanticIntentKind.CREATE_PROJECT:
            kind = GenericIntentKind.PROJECT
        elif semantic.kind in {
            SemanticIntentKind.CREATE_FILE,
            "write_file",
            "delete_file",
            "move_file",
            "create_directory",
            "list_files",
            "search_files",
            "command",
            "computer_use",
        }:
            kind = GenericIntentKind.TASK
        else:
            kind = GenericIntentKind.AMBIGUOUS

        if kind in {GenericIntentKind.CHAT, GenericIntentKind.QUESTION}:
            project_candidate = None
        else:
            project_candidate = GenericIntentResolver._project_candidate(semantic)

        if confidence < MIN_CONFIDENCE and kind is not GenericIntentKind.AMBIGUOUS:
            kind = GenericIntentKind.AMBIGUOUS
            confidence = 0.0
            evidence = ("confidence_below_threshold",)

        if kind is GenericIntentKind.AMBIGUOUS:
            confidence = 0.0

        return GenericIntentResolution(
            request_id=request.request_id,
            intent_kind=kind,
            confidence=confidence,
            evidence=evidence,
            classifier_id="provider-nlu",
            normalized_objective=objective,
            project_candidate=project_candidate,
        )

    @staticmethod
    def _upgrade_project_admission_from_request(
        *,
        request: GenericIntentRequest,
        semantic: NaturalLanguageIntent,
        resolution: GenericIntentResolution,
    ) -> GenericIntentResolution:
        """Admit an unprefixed project request when the provider omits intent_kind.

        Some Desktop/provider integrations return the canonical operation graph
        but omit the optional intent_kind field. A project-shaped request must
        not fall through to the legacy TASK path merely because its planned
        work contains a concrete operation such as create_file.
        """
        if resolution.intent_kind is not GenericIntentKind.TASK:
            return resolution

        lowered = request.text.casefold()
        project_nouns = (
            "project",
            "software project",
            "application",
            "app",
            "product",
            "platform",
            "system",
            "service",
            "tool",
        )
        creation_verbs = (
            "create",
            "build",
            "make",
            "develop",
            "implement",
            "produce",
            "construct",
        )
        has_project_noun = any(noun in lowered for noun in project_nouns)
        has_creation_verb = any(verb in lowered for verb in creation_verbs)
        if not (has_project_noun and has_creation_verb):
            return resolution

        objective = semantic.goal.strip() or request.text
        candidate = GenericIntentResolver._project_candidate(semantic)
        if candidate is None:
            candidate = objective[:MAX_PROJECT_CANDIDATE_CHARS].strip()
        if not candidate:
            return resolution

        evidence = tuple(dict.fromkeys((*resolution.evidence, "request_project_signal")))
        return GenericIntentResolution(
            request_id=request.request_id,
            intent_kind=GenericIntentKind.PROJECT,
            confidence=resolution.confidence,
            evidence=evidence,
            classifier_id="provider-nlu+request-project-signal",
            normalized_objective=objective,
            project_candidate=candidate,
        )

    @staticmethod
    def _evidence(semantic: NaturalLanguageIntent) -> tuple[str, ...]:
        evidence: list[str] = []
        if semantic.goal.strip():
            evidence.append("goal")
        if semantic.requirements:
            evidence.append("requirements")
        if semantic.operations:
            evidence.append("operations")
        if semantic.entities:
            evidence.append("entities")
        if semantic.constraints:
            evidence.append("constraints")
        return tuple(evidence)

    @staticmethod
    def _project_candidate(semantic: NaturalLanguageIntent) -> str | None:
        keys = ("project_name", "project", "name")
        for source in (semantic.parameters, semantic.entities or {}):
            for key in keys:
                value = source.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return None

    @staticmethod
    def _validate_resolution(
        request: GenericIntentRequest,
        resolution: GenericIntentResolution,
    ) -> GenericIntentResolution:
        if not isinstance(resolution, GenericIntentResolution):
            raise ValueError("classifier must return GenericIntentResolution")
        if resolution.request_id != request.request_id:
            raise ValueError("intent resolution must preserve request_id")
        if resolution.intent_kind is GenericIntentKind.PROJECT:
            if resolution.confidence < MIN_CONFIDENCE:
                raise ValueError("PROJECT confidence is below the admission threshold")
            if not resolution.evidence or not resolution.project_candidate:
                raise ValueError("PROJECT requires evidence and project_candidate")
        if resolution.intent_kind is GenericIntentKind.AMBIGUOUS:
            if resolution.confidence != 0.0:
                raise ValueError("AMBIGUOUS confidence must be zero")
        return resolution
