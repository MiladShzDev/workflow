"""Bounded natural-language project intent recognition for Phase 20 Batch 2 Slice 2.2.

This recognizer is deliberately allowlisted. It recognizes only the supported
Flutter + Android Studio project workflow vocabulary and returns a structured
workflow intent. It does not execute commands, call providers, or mutate the
Workspace.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProjectWorkflowIntent:
    project_name: str
    framework: str
    ide: str
    create_project: bool
    open_ide: bool
    run_app: bool


class DeterministicProjectWorkflowIntent:
    """Recognize one bounded project workflow without broad natural-language parsing."""

    _FLUTTER_MARKERS = ("flutter",)
    _PROJECT_MARKERS = ("project", "پروژه")
    _CREATE_MARKERS = (
        "create",
        "build",
        "make",
        "ساخت",
        "بساز",
        "ایجاد",
    )
    _IDE_MARKERS = ("android studio", "اندروید استودیو")
    _RUN_MARKERS = (
        "run",
        "launch",
        "execute",
        "اجرا",
        "راه اندازی",
        "راه‌اندازی",
    )
    _COUNTER_MARKERS = ("counter", "کانتر")

    @classmethod
    def recognize(cls, text: str) -> ProjectWorkflowIntent | None:
        if not isinstance(text, str):
            raise ValueError("project intent text must be a string")

        normalized = " ".join(text.casefold().split())
        if not normalized:
            return None

        if not cls._contains_any(normalized, cls._PROJECT_MARKERS):
            return None
        if not cls._contains_any(normalized, cls._FLUTTER_MARKERS):
            return None
        if not cls._contains_any(normalized, cls._CREATE_MARKERS):
            return None
        if not cls._contains_any(normalized, cls._IDE_MARKERS):
            return None
        if not cls._contains_any(normalized, cls._RUN_MARKERS):
            return None

        if not cls._contains_any(normalized, cls._COUNTER_MARKERS):
            return None

        return ProjectWorkflowIntent(
            project_name="counter",
            framework="flutter",
            ide="android_studio",
            create_project=True,
            open_ide=True,
            run_app=True,
        )

    @staticmethod
    def _contains_any(text: str, markers: tuple[str, ...]) -> bool:
        return any(marker in text for marker in markers)
