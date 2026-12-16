import re
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.response.json_repair import JsonRepair


class ActionExtractor:

    @staticmethod
    def extract(response: Any) -> list[ActionRequest]:
        if response is None:
            return []

        if isinstance(response, dict):
            return ActionProtocol.normalize_many(
                ActionExtractor._from_object(response)
            )

        if isinstance(response, list):
            return ActionProtocol.normalize_many(
                response
            )

        if isinstance(response, str):
            return ActionProtocol.normalize_many(
                ActionExtractor._from_text(response)
            )

        return []

    @staticmethod
    def _from_text(
        text: str,
    ) -> list[ActionRequest]:

        text = text.strip()

        if not text:
            return []

        requests: list[ActionRequest] = []

        blocks = re.findall(
            r"```(?:json)?\s*(.*?)```",
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )

        for block in blocks:
            parsed = JsonRepair.parse(block)

            if parsed is not None:
                requests.extend(
                    ActionExtractor.extract(
                        parsed
                    )
                )

        if requests:
            return requests

        parsed = JsonRepair.parse(text)

        if parsed is not None:
            return ActionExtractor.extract(
                parsed
            )

        return []

    @staticmethod
    def _from_object(
        data: dict,
    ) -> list[ActionRequest]:

        actions = data.get("actions")

        if isinstance(actions, list):
            return ActionExtractor._from_list(
                actions
            )

        action_name = data.get("action")

        if not isinstance(
            action_name,
            str,
        ):
            action_name = data.get("name")

        if isinstance(
            action_name,
            str,
        ) and action_name.strip():

            parameters = data.get(
                "parameters"
            )

            if not isinstance(
                parameters,
                dict,
            ):
                parameters = {
                    key: value
                    for key, value in data.items()
                    if key not in {
                        "action",
                        "name",
                    }
                }

            return [
                ActionRequest(
                    name=action_name.strip(),
                    parameters=dict(
                        parameters
                    ),
                )
            ]

        return []

    @staticmethod
    def _from_list(
        items: list,
    ) -> list[ActionRequest]:

        requests: list[ActionRequest] = []

        for item in items:

            action = ActionProtocol.normalize(
                item
            )

            if action is None:
                continue

            requests.append(
                action
            )

        return requests
