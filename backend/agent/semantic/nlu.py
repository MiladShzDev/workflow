from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


class IntentKind(StrEnum):
    CREATE_FILE = "create_file"
    CREATE_PROJECT = "create_project"
    AMBIGUOUS = "ambiguous"


@dataclass(frozen=True, slots=True)
class NaturalLanguageIntent:
    kind: IntentKind
    language: str
    confidence: float
    parameters: dict[str, str]


class NaturalLanguageIntentResolver:
    """Language-adapter boundary for bounded, non-executing intent resolution.

    This component resolves semantic slots into canonical intents. It never
    executes actions, calls providers, or accesses the workspace. Language
    support is expressed as small lexical adapters rather than one regex per
    sentence variant.
    """

    _LANGUAGE_MARKERS = {
        "en": ("the", "create", "make", "build", "project", "file", "containing", "exactly", "text"),
        "fa": ("فایل", "بساز", "ایجاد", "متن", "دقیقاً"),
        "de": ("datei", "erstelle", "erstellen", "projekt", "text", "genau", "enthält"),
    }

    _CREATE_VERBS = {
        "en": ("create", "make", "write"),
        "fa": ("بساز", "ایجاد", "ساخت"),
        "de": ("erstelle", "erstellen", "erzeuge", "schreibe"),
    }

    _FILE_NOUNS = {
        "en": ("file",),
        "fa": ("فایل",),
        "de": ("datei",),
    }

    def resolve(self, text: str) -> NaturalLanguageIntent | None:
        if not isinstance(text, str):
            raise ValueError("intent text must be a string")

        normalized = self._normalize(text)
        if not normalized:
            return None

        language = self._detect_language(normalized)
        if language is None:
            return None

        literal = self._resolve_literal_file(normalized, language)
        if literal is not None:
            return literal

        return self._resolve_project(normalized, language)

    @classmethod
    def _resolve_literal_file(
        cls,
        text: str,
        language: str,
    ) -> NaturalLanguageIntent | None:
        if not cls._contains_any(text, cls._CREATE_VERBS[language]):
            return None
        if not cls._contains_any(text, cls._FILE_NOUNS[language]):
            return None

        path = cls._extract_filename(text)
        content = cls._extract_quoted_content(text)
        if not path or content is None:
            return None

        return NaturalLanguageIntent(
            kind=IntentKind.CREATE_FILE,
            language=language,
            confidence=0.99,
            parameters={"path": path, "content": content},
        )

    @staticmethod
    def _resolve_project(
        text: str,
        language: str,
    ) -> NaturalLanguageIntent | None:
        project_words = {
            "en": ("project", "application", "app"),
            "fa": ("پروژه", "برنامه", "اپ"),
            "de": ("projekt", "anwendung", "app"),
        }[language]
        frameworks = ("flutter", "react", "react native", "python")
        if not NaturalLanguageIntentResolver._contains_any(text, project_words):
            return None
        if not NaturalLanguageIntentResolver._contains_any(text, frameworks):
            return None
        if not NaturalLanguageIntentResolver._contains_any(
            text,
            NaturalLanguageIntentResolver._CREATE_VERBS[language],
        ):
            return None
        return NaturalLanguageIntent(
            kind=IntentKind.CREATE_PROJECT,
            language=language,
            confidence=0.90,
            parameters={},
        )

    @classmethod
    def _detect_language(cls, text: str) -> str | None:
        scores = {
            language: sum(
                1 for marker in markers if marker.casefold() in text.casefold()
            )
            for language, markers in cls._LANGUAGE_MARKERS.items()
        }
        language, score = max(scores.items(), key=lambda item: item[1])
        return language if score >= 2 else None

    @staticmethod
    def _extract_filename(text: str) -> str | None:
        for token in re.findall(r"[A-Za-z0-9_./-]+\.[A-Za-z0-9_-]+", text):
            if "/" not in token or token.startswith("./"):
                return token
        return None

    @staticmethod
    def _extract_quoted_content(text: str) -> str | None:
        matches = re.findall(r'["«»”“\']([^"«»”“\']+)["«»”“\']', text)
        if not matches:
            return None
        return matches[-1]

    @staticmethod
    def _contains_any(text: str, values: tuple[str, ...]) -> bool:
        lowered = text.casefold()
        return any(value.casefold() in lowered for value in values)

    @staticmethod
    def _normalize(text: str) -> str:
        text = unicodedata.normalize("NFKC", text)
        return " ".join(text.strip().split())
