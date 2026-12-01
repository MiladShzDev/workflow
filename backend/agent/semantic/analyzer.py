import json
import re
from typing import Any

from agent.semantic.models import (
    ProviderIntent,
    Operation,
)
from agent.semantic.nlu import IntentKind, NaturalLanguageIntentResolver


class SemanticAnalyzer:

    def __init__(self, resolver: NaturalLanguageIntentResolver | None = None) -> None:
        self._resolver = resolver or NaturalLanguageIntentResolver()

    def analyze(
            self,
            response: Any,
    ) -> ProviderIntent:

        text = self._extract_text(
            response
        )

        if not text:
            return ProviderIntent(
                intent="empty",
                requires_execution=False,
            )

        # Structured JSON is parsed by the canonical structured-action
        # path below. It must not be reinterpreted by the natural-language
        # resolver (for example, write_file JSON must not become an implicit
        # executable intent before the structured contract is classified).
        computer_use = self._extract_computer_use_operation(text)
        if not computer_use:
            computer_use = self._extract_natural_language_computer_use_operation(text)

        if computer_use:
            return ProviderIntent(
                intent="computer_use",
                requires_execution=True,
                operations=[computer_use],
                explanation=text,
            )

        if self._is_structured_json_object(text):
            return ProviderIntent(
                intent="explanation_only",
                requires_execution=False,
                explanation=text,
            )

        resolved = NaturalLanguageIntentResolver().resolve(text)
        if resolved is not None and resolved.operations:
            operations = []
            for item in resolved.operations:
                kind = item.get("kind")
                parameters = item.get("parameters", {})
                if not isinstance(kind, str) or not isinstance(parameters, dict):
                    continue
                operation_type = (
                    "file_operation"
                    if kind in {"create_file", "write_file", "delete_file", "move_file", "create_directory", "list_files", "search_files"}
                    else kind
                )
                canonical_parameters = dict(parameters)
                if operation_type == "file_operation":
                    canonical_parameters["_canonical_action"] = kind
                operations.append(Operation(
                    type=operation_type,
                    parameters=canonical_parameters,
                ))

            if operations:
                return ProviderIntent(
                    intent=operations[0].type,
                    requires_execution=True,
                    operations=operations,
                    explanation=text,
                    metadata={
                        "language": resolved.language,
                        "intent_resolution": "local_llm" if resolved.confidence < 1.0 else "natural_language",
                        "intent_graph": resolved.operations,
                        "confidence": resolved.confidence,
                    },
                )

        operations = self._extract_file_operations(
            text
        )

        command = self._extract_command(
            text
        )

        if command:
            return ProviderIntent(
                intent="terminal_command",
                requires_execution=True,
                commands=[command],
                explanation=text,
                metadata={"intent_resolution": "natural_language"},
            )

        if operations:
            return ProviderIntent(
                intent="file_operation",
                requires_execution=True,
                operations=operations,
                explanation=text,
                metadata={"intent_resolution": "natural_language"},
            )

        return ProviderIntent(
            intent="explanation_only",
            requires_execution=False,
            explanation=text,
        )

    async def analyze_async(self, response: Any, request_id: str) -> ProviderIntent:
        text = self._extract_text(response)
        if not text:
            return ProviderIntent(intent="empty", requires_execution=False)

        resolved = await self._resolver.resolve_async(
            text,
            request_id,
        )
        operations = []
        for item in resolved.operations:
            kind = item.get("kind")
            parameters = item.get("parameters", {})
            if not isinstance(kind, str) or not isinstance(parameters, dict):
                continue
            operation_type = (
                "file_operation"
                if kind in {
                    "create_file",
                    "write_file",
                    "delete_file",
                    "move_file",
                    "create_directory",
                    "list_files",
                    "search_files",
                }
                else kind
            )
            canonical_parameters = dict(parameters)
            if operation_type == "file_operation":
                canonical_parameters["_canonical_action"] = kind
            operations.append(
                Operation(
                    type=operation_type,
                    parameters=canonical_parameters,
                )
            )

        if operations:
            return ProviderIntent(
                intent=operations[0].type,
                requires_execution=True,
                operations=operations,
                explanation=text,
                metadata={
                    "language": resolved.language,
                    "intent_resolution": "local_literal",
                    "intent_graph": resolved.operations,
                    "goal": resolved.goal,
                    "entities": resolved.entities or {},
                    "requirements": list(resolved.requirements),
                    "constraints": resolved.constraints or {},
                    "confidence": resolved.confidence,
                },
            )

        return ProviderIntent(
            intent="explanation_only",
            requires_execution=False,
            explanation=text,
            metadata={
                "language": resolved.language,
                "intent_resolution": "local_literal",
                "intent_graph": resolved.operations,
                "goal": resolved.goal,
                "entities": resolved.entities or {},
                "requirements": list(resolved.requirements),
                "constraints": resolved.constraints or {},
                "confidence": resolved.confidence,
            },
        )

    def _extract_text(
            self,
            response: Any,
    ) -> str:

        if isinstance(response, str):
            return response.strip()

        if isinstance(response, dict):

            for key in (
                    "result",
                    "response",
                    "text",
                    "content",
                    "message",
            ):
                value = response.get(key)

                if isinstance(value, str):
                    return value.strip()

        return ""

    def _is_structured_json_object(
            self,
            text: str,
    ) -> bool:
        payload = text.strip()

        if payload.startswith("```") and payload.endswith("```"):
            lines = payload.splitlines()
            if len(lines) >= 3:
                payload = "\n".join(lines[1:-1]).strip()

        try:
            parsed = json.loads(payload)
        except (TypeError, ValueError, json.JSONDecodeError):
            return False

        return isinstance(parsed, dict)

    def _extract_computer_use_operation(
            self,
            text: str,
    ) -> Operation | None:
        payload = text.strip()

        if payload.startswith("```") and payload.endswith("```"):
            lines = payload.splitlines()
            if len(lines) >= 3:
                payload = "\n".join(lines[1:-1]).strip()

        try:
            parsed = json.loads(payload)
        except (TypeError, ValueError, json.JSONDecodeError):
            return None

        if not isinstance(parsed, dict):
            return None

        action_name = parsed.get("action")
        if action_name not in ("computer", "computer_use"):
            return None

        parameters = parsed.get("parameters")
        if not isinstance(parameters, dict):
            return None

        return Operation(
            type="computer_use",
            parameters=parameters,
        )

    def _extract_natural_language_computer_use_operation(
            self,
            text: str,
    ) -> Operation | None:
        """Recognize only explicit, bounded application-launch requests.

        This intentionally does not infer arbitrary computer actions from
        general prose. More computer-use operations can be added here only
        with an explicit semantic contract and corresponding tests.
        """
        normalized = " ".join(text.strip().split())
        if not normalized:
            return None

        english_match = re.fullmatch(
            r"(?:open|launch|start)\s+(?:the\s+)?(.+?)(?:\s+app(?:lication)?)?",
            normalized,
            flags=re.IGNORECASE,
        )
        if english_match:
            application = self._normalize_application_name(
                english_match.group(1)
            )
            if application and not self._looks_like_file_request(application):
                return self._launch_application_operation(application)

        persian_match = re.fullmatch(
            r"(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن",
            normalized,
            flags=re.IGNORECASE,
        )
        if persian_match:
            application = self._normalize_application_name(
                persian_match.group(1)
            )
            if application and not self._looks_like_file_request(application):
                return self._launch_application_operation(application)

        return None

    @staticmethod
    def _normalize_application_name(value: str) -> str:
        application = value.strip().strip(".,،؛:!?؟\"'")
        if application.lower().endswith(".app"):
            application = application[:-4].strip()
        return application

    @staticmethod
    def _looks_like_file_request(application: str) -> bool:
        lower = application.lower()
        return (
            lower.startswith("file ")
            or lower.startswith("فایل ")
            or "/" in application
            or "\\" in application
        )

    @staticmethod
    def _launch_application_operation(application: str) -> Operation:
        return Operation(
            type="computer_use",
            parameters={
                "action": "launch_application",
                "parameters": {
                    "application": application,
                },
            },
        )

    def _extract_file_operations(
            self,
            text: str,
    ) -> list[Operation]:

        lines = text.splitlines()

        markers = (
            "فایل ",
            "file ",
        )

        starts = []

        for index, line in enumerate(lines):

            stripped = line.strip()
            lower = stripped.lower()

            if not stripped:
                continue

            if any(
                    lower.startswith(marker.lower())
                    for marker in markers
            ):
                if self._is_file_operation_marker(
                        stripped
                ):
                    starts.append(index)

        if not starts:
            operation = self._extract_file_operation(
                text
            )

            return (
                [operation]
                if operation
                else []
            )

        operations = []

        for position, start in enumerate(starts):

            end = (
                starts[position + 1]
                if position + 1 < len(starts)
                else len(lines)
            )

            block = "\n".join(
                lines[start:end]
            ).strip()

            operation = self._extract_file_operation(
                block
            )

            if operation:
                operations.append(
                    operation
                )

        return operations

    def _is_file_operation_marker(
            self,
            text: str,
    ) -> bool:

        lower = text.lower()

        keywords = (
            "بساز",
            "ایجاد کن",
            "را بساز",
            "را ایجاد کن",
            "create",
            "write",
        )

        return any(
            keyword in lower
            for keyword in keywords
        )

    def _extract_file_operation(
            self,
            text: str,
    ) -> Operation | None:

        lower = text.lower()

        keywords = [
            "create_file",
            "create file",
            "write_file",
            "write file",
            "ساخت فایل",
            "ایجاد فایل",
            "ایجاد کن",
            "بساز",
            "بساز و",
            "فایل بساز",
            "فایل ایجاد کن",
            "فایل زیر را بساز",
            "داخل فایل قرار بده",
            "کد زیر را داخل",
        ]

        if any(
                keyword in lower
                for keyword in keywords
        ):
            return Operation(
                type="file_operation",
                parameters={
                    "raw": text,
                },
            )

        return None

    def _extract_command(
            self,
            text: str,
    ) -> str | None:

        lower = text.lower()

        keywords = [
            "terminal",
            "run command",
            "execute command",
            "npm install",
            "pip install",
            "python ",
        ]

        if not any(
                keyword in lower
                for keyword in keywords
        ):
            return None

        command = text.strip()

        if command.startswith("$ "):
            command = command[2:].strip()

        return command or None
