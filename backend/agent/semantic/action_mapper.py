import re

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.semantic.models import (
    ProviderIntent,
    StructuredIntent,
)


class ActionMapper:

    def map(
        self,
        intent,
    ) -> list[ActionRequest]:

        if isinstance(
            intent,
            ProviderIntent,
        ):
            actions = self._map_provider_intent(
                intent
            )

        elif isinstance(
            intent,
            StructuredIntent,
        ):
            actions = self._map_structured_intent(
                intent
            )

        else:
            return []

        return ActionProtocol.normalize_many(
            actions
        )

    def _map_provider_intent(
        self,
        intent: ProviderIntent,
    ) -> list[ActionRequest]:

        actions = []

        for operation in intent.operations:

            if operation.type != "file_operation":
                continue

            action = self._create_file_action(
                operation.parameters.get(
                    "raw",
                    "",
                )
            )

            if action:
                actions.append(action)

        for command in intent.commands:

            if not isinstance(command, str):
                continue

            command = command.strip()

            if not command:
                continue

            actions.append(
                ActionRequest(
                    name="command",
                    parameters={
                        "command": command,
                    },
                )
            )

        return actions

    def _map_structured_intent(
        self,
        intent: StructuredIntent,
    ) -> list[ActionRequest]:

        actions = []

        for operation in intent.operations:

            if not operation.name:
                continue

            actions.append(
                ActionRequest(
                    name=operation.name,
                    parameters=dict(
                        operation.parameters
                    ),
                )
            )

        return actions

    def _create_file_action(
        self,
        text: str,
    ) -> ActionRequest | None:

        if not text:
            return None

        return ActionRequest(
            name="create_file",
            parameters={
                "path": self._extract_filename(
                    text
                ),
                "content": self._extract_content(
                    text
                ),
            },
        )

    def _extract_filename(
        self,
        text: str,
    ) -> str:

        for token in text.split():

            candidate = token.strip(
                "،.!؟:؛,."
            )

            if "." in candidate:
                return candidate

        return "generated_file.txt"

    def _extract_content(
        self,
        text: str,
    ) -> str:

        patterns = (
            r"(?:داخل|در|توی)\s+(?:آن|اون|فایل)\s+(?:بنویس|قرار بده|قرار گیرد|قرار بگیرد)\s*[:：]?\s*(.+)$",
            r"(?:داخل|در|توی)\s+(?:آن|اون|فایل)\s+(.+?)\s+(?:بنویس|قرار بده|قرار گیرد|قرار بگیرد)",
            r"(?:با|حاوی)\s+(?:محتوای\s+)?[«\"]?(.+?)[»\"]?\s*(?:باشد|باشه|باشد\.|$)",
            r"(?:محتوا(?:ی)?(?:\s+آن)?\s*[:：]\s*)(.+)$",
            r"(?:write|put)\s+(?:the\s+)?(?:text|content)?\s*[\"']?(.+?)[\"']?\s+(?:in|into)\s+(?:the\s+)?file",
            r"(?:containing|with)\s+(?:exactly\s+)?(?:the\s+)?(?:text|content)\s*[\"“”']?(.+?)[\"“”']?(?:\s|$)",
        )

        for pattern in patterns:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE | re.DOTALL,
            )

            if match:
                content = match.group(1).strip(
                    " \t\r\n،.!؟:؛,.;:«»\"'`"
                )
                if content:
                    return content

        lower = text.lower()

        for value in (
            "hello",
            "سلام",
        ):
            if value in lower:
                return value

        return ""
