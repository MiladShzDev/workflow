"""Legacy compatibility shim.

Project workflow recognition is provider-backed and domain-independent.
This module intentionally contains no vendor, framework, IDE, or project-type
allowlist. Production routing must use the autonomous project planner.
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
    """Deprecated compatibility API; deterministic project allowlists are disabled."""

    @classmethod
    def recognize(cls, text: str) -> ProjectWorkflowIntent | None:
        if not isinstance(text, str):
            raise ValueError("project intent text must be a string")
        return None
