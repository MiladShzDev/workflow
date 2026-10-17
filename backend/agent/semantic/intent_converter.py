import re

from agent.semantic.models import (
    ProviderIntent,
    StructuredIntent,
    SemanticOperation,
)


class IntentConverter:

    def convert(
        self,
        intent: ProviderIntent,
    ) -> StructuredIntent:

        if not isinstance(
            intent,
            ProviderIntent,
        ):
            return StructuredIntent(
                intent="empty",
                requires_execution=False,
            )

        operations = []

        for operation in intent.operations:

            converted = self._convert_operation(
                operation,
                intent.explanation,
            )

            if converted:
                operations.append(
                    converted
                )

        for command in intent.commands:

            if not isinstance(command, str):
                continue

            command = command.strip()

            if not command:
                continue

            operations.append(
                SemanticOperation(
                    name="command",
                    parameters={
                        "command": command,
                    },
                )
            )

        return StructuredIntent(
            intent=intent.intent,
            requires_execution=intent.requires_execution,
            operations=operations,
            explanation=intent.explanation,
            metadata=intent.metadata,
        )

    def _convert_operation(
        self,
        operation,
        explanation: str,
    ):

        if operation.type == "computer_use":
            parameters = operation.parameters
            if not isinstance(parameters, dict):
                return None
            return SemanticOperation(
                name="computer_use",
                parameters=dict(parameters),
            )

        if operation.type != "file_operation":
            if operation.type in {
                "create_file",
                "write_file",
                "delete_file",
                "move_file",
                "create_directory",
                "list_files",
                "search_files",
                "command",
                "computer_use",
            }:
                parameters = operation.parameters
                if not isinstance(parameters, dict):
                    return None
                return SemanticOperation(
                    name=operation.type,
                    parameters=dict(parameters),
                )
            return None

        parameters = self._extract_parameters(
            operation.parameters,
            explanation,
        )

        if not parameters.get("path"):
            return None

        action = parameters.pop("_canonical_action", None)
        if action not in {"create_file", "write_file", "delete_file", "move_file", "create_directory", "list_files", "search_files"}:
            action = "create_file"
            if (
                "write" in explanation.lower()
                or "داخل فایل" in explanation
                or "قرار بده" in explanation
            ):
                action = "write_file"

        return SemanticOperation(
            name=action,
            parameters=parameters,
        )

    def _extract_parameters(
        self,
        parameters: dict,
        text: str,
    ):

        result = {}

        if isinstance(parameters.get("path"), str) and parameters["path"].strip():
            result["path"] = parameters["path"].strip()
        if isinstance(parameters.get("content"), str):
            result["content"] = parameters["content"]

        raw = parameters.get(
            "raw",
            text,
        )

        words = raw.replace(
            "\n",
            " ",
        ).split()

        if not result.get("path"):
            for word in words:
                candidate = word.strip(".,:؛،")
                if "." in candidate:
                    result["path"] = candidate
                    break

        # Explicit canonical content is authoritative, including the empty
        # string. Text heuristics are only a fallback for legacy raw intents.
        if "content" not in result:
            content = self._extract_content(raw)
            if content:
                result["content"] = content

        return result

    def _extract_content(
        self,
        text: str,
    ) -> str:

        if not isinstance(text, str):
            return ""

        patterns = (
            r"(?:داخل|در|توی)\s+(?:آن|اون|فایل)\s+(?:بنویس|قرار بده|قرار گیرد|قرار بگیرد)\s*[:：]?\s*(.+)$",
            r"(?:داخل|در|توی)\s+(?:آن|اون|فایل)\s+(.+?)\s+(?:بنویس|قرار بده|قرار گیرد|قرار بگیرد)",
            r"(?:با|حاوی)\s+(?:محتوای\s+)?[«\"]?(.+?)[»\"]?\s*(?:باشد|باشه|باشد\.|$)",
            r"(?:محتوا(?:ی)?(?:\s+آن)?\s*[:：]\s*)(.+)$",
            r"(?:متن(?:\s+آن)?\s*[:：]\s*)(.+)$",
            r"(?:write|put)\s+(?:the\s+)?(?:text|content)?\s*[\"']?(.+?)[\"']?\s+(?:in|into)\s+(?:the\s+)?file",
            r"(?:containing|with)\s+(?:exactly\s+)?(?:the\s+)?(?:text|content)\s*[\"“”']?(.+?)[\"“”']?(?:\s|$)",
        )

        for pattern in patterns:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE | re.DOTALL,
            )

            if not match:
                continue

            content = match.group(1).strip(
                " \t\r\n،.!؟:؛,.;:«»\"'`"
            )

            if content:
                return content

        lines = text.splitlines()

        content_markers = (
            "content:",
            "content：",
            "محتوا:",
            "محتوا：",
            "متن:",
            "متن：",
        )

        for index, line in enumerate(lines):

            stripped = line.strip()
            lower = stripped.lower()

            marker = None

            for candidate in content_markers:
                if lower.startswith(candidate.lower()):
                    marker = candidate
                    break

            if marker is None:
                continue

            inline_content = stripped[
                len(marker):
            ].strip()

            content_lines = []

            if inline_content:
                content_lines.append(
                    inline_content
                )

            content_lines.extend(
                lines[index + 1:]
            )

            while (
                content_lines
                and not content_lines[-1].strip()
            ):
                content_lines.pop()

            return "\n".join(
                content_lines
            ).strip()

        return ""
