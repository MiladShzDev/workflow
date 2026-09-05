import json
import re
from typing import Any

from agent.actions.models import ActionRequest


class ActionExtractor:

    @staticmethod
    def extract(response: Any) -> list[ActionRequest]:
        if response is None:
            return []

        if isinstance(response, dict):
            return ActionExtractor._from_object(response)

        if isinstance(response, list):
            return ActionExtractor._from_list(response)

        if isinstance(response, str):
            return ActionExtractor._from_text(response)

        return []

    @staticmethod
    def _from_text(text: str) -> list[ActionRequest]:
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
            parsed = ActionExtractor._parse_json(block)

            if parsed is not None:
                requests.extend(
                    ActionExtractor.extract(parsed)
                )

        if requests:
            return requests

        parsed = ActionExtractor._parse_json(text)

        if parsed is not None:
            return ActionExtractor.extract(parsed)

        return []

    @staticmethod
    def _parse_json(text: str):
        try:
            return json.loads(text.strip())
        except (json.JSONDecodeError, TypeError):
            return None

    @staticmethod
    def _from_object(data: dict) -> list[ActionRequest]:
        actions = data.get("actions")

        if isinstance(actions, list):
            return ActionExtractor._from_list(actions)

        action_name = data.get("action")

        if isinstance(action_name, str) and action_name.strip():
            parameters = data.get("parameters", {})

            if not isinstance(parameters, dict):
                parameters = {}

            return [
                ActionRequest(
                    name=action_name.strip(),
                    parameters=parameters,
                )
            ]

        return []

    @staticmethod
    def _from_list(items: list) -> list[ActionRequest]:
        requests: list[ActionRequest] = []

        for item in items:
            if isinstance(item, ActionRequest):
                requests.append(item)
                continue

            if not isinstance(item, dict):
                continue

            action_name = item.get("action")

            if not isinstance(action_name, str):
                action_name = item.get("name")

            if not isinstance(action_name, str):
                continue

            action_name = action_name.strip()

            if not action_name:
                continue

            parameters = item.get("parameters")

            if not isinstance(parameters, dict):
                parameters = {
                    key: value
                    for key, value in item.items()
                    if key not in {"action", "name"}
                }

            requests.append(
                ActionRequest(
                    name=action_name,
                    parameters=parameters,
                )
            )

        return requests