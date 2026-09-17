import json
from typing import Any

from agent.semantic.models import (
    ProviderIntent,
    Operation,
)


class SemanticAnalyzer:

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

        computer_use = self._extract_computer_use_operation(
            text
        )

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
            )

        if operations:
            return ProviderIntent(
                intent="file_operation",
                requires_execution=True,
                operations=operations,
                explanation=text,
            )

        return ProviderIntent(
            intent="explanation_only",
            requires_execution=False,
            explanation=text,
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
