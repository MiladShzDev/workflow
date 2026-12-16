from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent.semantic.nlu import IntentKind, NaturalLanguageIntent


@dataclass(frozen=True, slots=True)
class CanonicalApplicationIntent:
    """Validated high-level application intent projected from canonical NLU."""

    intent: NaturalLanguageIntent
    project_name: str

    def __post_init__(self) -> None:
        if not isinstance(self.intent, NaturalLanguageIntent):
            raise ValueError("application intent must be NaturalLanguageIntent")
        if self.intent.kind != IntentKind.CREATE_PROJECT:
            raise ValueError("application intent must represent project creation")
        if not isinstance(self.project_name, str) or not self.project_name.strip():
            raise ValueError("application project_name must not be empty")

    @property
    def goal(self) -> str:
        return self.intent.goal.strip()

    @property
    def requirements(self) -> tuple[str, ...]:
        return tuple(
            value.strip()
            for value in self.intent.requirements
            if isinstance(value, str) and value.strip()
        )

    @property
    def constraints(self) -> dict[str, Any]:
        return dict(self.intent.constraints or {})

    @property
    def entities(self) -> dict[str, Any]:
        return dict(self.intent.entities or {})

    @property
    def operations(self) -> tuple[dict[str, Any], ...]:
        return tuple(self.intent.operations)


class CanonicalApplicationIntentAdapter:
    """Fail-closed adapter from validated NLU to application-level semantics."""

    _PROJECT_NAME_KEYS = ("project_name", "project", "name")
    _ALLOWED_PROJECT_OPERATIONS = {
        IntentKind.CREATE_PROJECT,
        "implement",
        "write_tests",
        "run_tests",
        "run_application",
        "analyze",
        "repair",
    }

    @classmethod
    def adapt(cls, intent: NaturalLanguageIntent) -> CanonicalApplicationIntent | None:
        if not isinstance(intent, NaturalLanguageIntent):
            raise ValueError("intent must be NaturalLanguageIntent")
        if intent.kind != IntentKind.CREATE_PROJECT:
            return None
        if not intent.goal.strip() or not intent.requirements:
            return None

        project_name = cls._project_name(intent)
        if project_name is None:
            # Conflicting explicit names are a semantic contradiction, not a
            # missing label. Do not silently override them from paths or goal.
            if cls._has_explicit_project_name(intent):
                return None
            project_name = cls._project_name_from_file_operations(intent)
        if project_name is None:
            # Project identity is operational metadata, not a required user
            # requirement. When the goal and requirements establish a Project
            # but no label was supplied, preserve the canonical goal as its
            # display name instead of rejecting an otherwise valid request.
            project_name = cls._project_name_from_goal(intent)
        if project_name is None:
            return None

        if not cls._is_unambiguous_project_semantics(intent, project_name):
            return None

        return CanonicalApplicationIntent(
            intent=intent,
            project_name=project_name,
        )

    @classmethod
    def _project_name(cls, intent: NaturalLanguageIntent) -> str | None:
        candidates: list[str] = []
        sources = [intent.parameters, intent.entities or {}]
        sources.extend(
            operation.get("parameters", {})
            for operation in intent.operations
            if isinstance(operation, dict)
            and operation.get("kind") == IntentKind.CREATE_PROJECT
            and isinstance(operation.get("parameters", {}), dict)
        )
        for source in sources:
            for key in cls._PROJECT_NAME_KEYS:
                value = source.get(key)
                if isinstance(value, str) and value.strip():
                    candidates.append(value.strip())

        normalized = {value.casefold() for value in candidates}
        if len(normalized) > 1:
            return None
        return candidates[0] if candidates else None

    @staticmethod
    def _project_name_from_file_operations(
        intent: NaturalLanguageIntent,
    ) -> str | None:
        """Derive a project identity only from consistent relative file paths."""
        candidates: list[str] = []
        for operation in intent.operations:
            if not isinstance(operation, dict):
                return None
            if operation.get("kind") not in {"create_file", "write_file"}:
                continue
            parameters = operation.get("parameters", {})
            if not isinstance(parameters, dict):
                return None
            path = parameters.get("path")
            if not isinstance(path, str):
                return None
            normalized = path.strip().replace("\\", "/")
            if not normalized or normalized.startswith("/") or "/" not in normalized:
                return None
            first_segment = normalized.split("/", 1)[0].strip()
            if not first_segment or first_segment in {".", ".."}:
                return None
            candidates.append(first_segment)

        if not candidates:
            return None
        normalized_candidates = {value.casefold() for value in candidates}
        if len(normalized_candidates) != 1:
            return None
        return candidates[0]

    @classmethod
    def _has_explicit_project_name(cls, intent: NaturalLanguageIntent) -> bool:
        sources = [intent.parameters, intent.entities or {}]
        sources.extend(
            operation.get("parameters", {})
            for operation in intent.operations
            if isinstance(operation, dict)
            and operation.get("kind") == IntentKind.CREATE_PROJECT
            and isinstance(operation.get("parameters", {}), dict)
        )
        return any(
            isinstance(source.get(key), str) and source[key].strip()
            for source in sources
            for key in cls._PROJECT_NAME_KEYS
        )

    @staticmethod
    def _project_name_from_goal(intent: NaturalLanguageIntent) -> str | None:
        goal = intent.goal.strip()
        return goal or None

    @staticmethod
    def _is_unambiguous_project_semantics(
        intent: NaturalLanguageIntent,
        project_name: str,
    ) -> bool:
        # PROJECT is the high-level admission decision. Concrete artifact
        # operations may be present as project requirements, but they are not
        # executed at this boundary; Project planning owns their decomposition.
        # These are semantic planning declarations, not executable actions
        # at this boundary. Keep command/computer-use/destructive operations
        # excluded so a mixed provider graph cannot gain Project admission.
        allowed_operations = CanonicalApplicationIntentAdapter._ALLOWED_PROJECT_OPERATIONS | {
            "create_file",
            "write_file",
            "create_directory",
            "list_files",
            "search_files",
            # These declarations describe validation and reporting work in the
            # proposed plan. They are not executed by this admission adapter;
            # execution remains behind the explicit Resume Build lifecycle.
            "read_file",
            "verify_file_content",
            "verify_workspace_ui_visibility",
            "report_operation_results",
        }
        if any(
            not isinstance(operation, dict)
            or operation.get("kind") not in allowed_operations
            for operation in intent.operations
        ):
            return False

        create_operations = [
            operation
            for operation in intent.operations
            if operation.get("kind") == IntentKind.CREATE_PROJECT
        ]

        for operation in create_operations:
            parameters = operation.get("parameters", {})
            if not isinstance(parameters, dict):
                return False
            for key in ("project_name", "project", "name"):
                value = parameters.get(key)
                if isinstance(value, str) and value.strip():
                    if value.strip().casefold() != project_name.casefold():
                        return False

        return True
