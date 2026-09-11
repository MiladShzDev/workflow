import re

from agent.response.json_repair import JsonRepair
from agent.response.models import (
    StructuredProviderResponse,
    CodeBlock,
    FileOperation,
    ProviderAction,
)


class ResponseParser:

    def parse(
        self,
        raw_response,
    ) -> StructuredProviderResponse:

        text = self._extract_text(
            raw_response
        )

        return StructuredProviderResponse(
            explanation=text,

            code_blocks=self._extract_code_blocks(
                text
            ),

            commands=self._extract_commands(
                text
            ),

            file_operations=self._extract_file_operations(
                text
            ),

            actions=self._extract_actions(
                raw_response,
                text,
            ),

            metadata=self._extract_metadata(
                raw_response
            ),

            raw=raw_response,
        )

    def _extract_text(
        self,
        response,
    ) -> str:

        if response is None:
            return ""

        if isinstance(
            response,
            dict,
        ):

            for key in (
                "response",
                "result",
                "text",
                "content",
                "message",
            ):

                value = response.get(
                    key
                )

                if isinstance(
                    value,
                    str,
                ):
                    return value.strip()

        return str(
            response
        ).strip()

    def _extract_metadata(
        self,
        response,
    ) -> dict:

        if not isinstance(
            response,
            dict,
        ):
            return {}

        metadata = response.get(
            "metadata"
        )

        if isinstance(
            metadata,
            dict,
        ):
            return metadata

        return {}

    def _extract_code_blocks(
        self,
        text: str,
    ) -> list[CodeBlock]:

        blocks = []

        matches = re.findall(
            r"```([a-zA-Z0-9_+-]*)\s*\n(.*?)```",
            text,
            re.DOTALL,
        )

        for language, content in matches:

            blocks.append(
                CodeBlock(
                    language=language.strip(),
                    content=content.strip(),
                )
            )

        return blocks

    def _extract_commands(
        self,
        text: str,
    ) -> list[str]:

        commands = []

        for line in text.splitlines():

            line = line.strip()

            if line.startswith(
                "$ "
            ):

                command = line[2:].strip()

                if command:
                    commands.append(
                        command
                    )

        return commands

    def _extract_file_operations(
        self,
        text: str,
    ) -> list[FileOperation]:

        operations = []

        json_blocks = re.findall(
            r"```(?:json)?\s*(.*?)```",
            text,
            re.DOTALL | re.IGNORECASE,
        )

        for block in json_blocks:

            data = JsonRepair.parse(
                block
            )

            if data is None:
                continue

            items = []

            if isinstance(
                data,
                dict,
            ):

                if isinstance(
                    data.get("actions"),
                    list,
                ):
                    items = data["actions"]

                elif data.get("action"):
                    items = [data]

            if not isinstance(
                items,
                list,
            ):
                continue

            for item in items:

                if not isinstance(
                    item,
                    dict,
                ):
                    continue

                operation = item.get(
                    "action"
                )

                path = item.get(
                    "path"
                )

                if operation and path:

                    operations.append(
                        FileOperation(
                            operation=operation,
                            path=path,
                            content=item.get(
                                "content",
                                "",
                            ),
                        )
                    )

        return operations

    def _extract_actions(
        self,
        response,
        text: str,
    ) -> list[ProviderAction]:

        actions = []

        sources = []

        if isinstance(
            response,
            dict,
        ):
            sources.append(
                response
            )

        json_blocks = re.findall(
            r"```(?:json)?\s*(.*?)```",
            text,
            re.DOTALL | re.IGNORECASE,
        )

        for block in json_blocks:

            data = JsonRepair.parse(
                block
            )

            if isinstance(
                data,
                dict,
            ):
                sources.append(
                    data
                )

        seen = set()

        for source in sources:

            raw_actions = None

            if isinstance(
                source,
                dict,
            ):

                if isinstance(
                    source.get("actions"),
                    list,
                ):

                    raw_actions = source["actions"]

                elif source.get("action"):

                    raw_actions = [source]

            if not raw_actions:
                continue

            for item in raw_actions:

                if not isinstance(
                    item,
                    dict,
                ):
                    continue

                name = (
                    item.get("name")
                    or item.get("action")
                )

                if not isinstance(
                    name,
                    str,
                ):
                    continue

                name = name.strip()

                if not name:
                    continue

                parameters = item.get(
                    "parameters"
                )

                if not isinstance(
                    parameters,
                    dict,
                ):
                    parameters = {
                        key: value
                        for key, value in item.items()
                        if key not in {
                            "name",
                            "action",
                        }
                    }

                parameters = dict(
                    parameters
                )

                key = (
                    name,
                    repr(parameters),
                )

                if key in seen:
                    continue

                seen.add(key)

                actions.append(
                    ProviderAction(
                        name=name,
                        parameters=parameters,
                    )
                )

        return actions
