import json
import re
from typing import Any


class ResponseParser:

    @staticmethod
    def clean(text: str) -> str:
        if not text:
            return ""

        text = str(text).strip()

        # Remove common injected/config fragments.
        text = re.sub(
            r'\$[A-Z_][A-Z0-9_]*\s*=.*?\};',
            '',
            text,
            flags=re.DOTALL,
        )

        # Remove HTML tags.
        text = re.sub(r'<[^>]+>', '', text)

        # Normalize excessive blank lines.
        text = re.sub(r'\n{3,}', '\n\n', text)

        return text.strip()

    @staticmethod
    def extract(response: Any) -> str:
        if response is None:
            return ""

        if isinstance(response, dict):
            for key in ("response", "text", "content", "message"):
                value = response.get(key)

                if isinstance(value, str):
                    return ResponseParser.clean(value)

                if isinstance(value, dict):
                    nested = ResponseParser.extract(value)
                    if nested:
                        return nested

            return ""

        if isinstance(response, str):
            return ResponseParser.clean(response)

        return ""

    @staticmethod
    def parse(response: Any) -> dict:
        """
        Convert a raw Provider response into a normalized structure.

        Result:
        {
            "success": bool,
            "text": str,
            "actions": list,
            "metadata": dict,
            "raw": Any
        }
        """

        text = ResponseParser.extract(response)

        result = {
            "success": bool(text),
            "text": text,
            "actions": ResponseParser.extract_actions(text),
            "metadata": ResponseParser.extract_metadata(response),
            "raw": response,
        }

        return result

    @staticmethod
    def extract_actions(text: str) -> list[dict]:
        """
        Extract JSON actions returned by an AI Provider.

        Supported forms:

        {
            "action": "create_file",
            "path": "test.txt"
        }

        or:

        {
            "actions": [
                {
                    "action": "create_file",
                    "path": "test.txt"
                }
            ]
        }
        """

        if not text:
            return []

        actions = []

        # First try fenced JSON blocks.
        blocks = re.findall(
            r'```(?:json)?\s*(.*?)```',
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )

        for block in blocks:
            parsed = ResponseParser._parse_json(block)

            if parsed is not None:
                actions.extend(
                    ResponseParser._normalize_actions(parsed)
                )

        # If no fenced JSON was found, try the complete response.
        if not actions:
            parsed = ResponseParser._parse_json(text)

            if parsed is not None:
                actions.extend(
                    ResponseParser._normalize_actions(parsed)
                )

        return actions

    @staticmethod
    def _parse_json(value: str):
        value = value.strip()

        if not value:
            return None

        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            pass

        # Try extracting the first JSON object.
        start = value.find("{")
        end = value.rfind("}")

        if start != -1 and end > start:
            try:
                return json.loads(value[start:end + 1])
            except json.JSONDecodeError:
                pass

        # Try extracting the first JSON array.
        start = value.find("[")
        end = value.rfind("]")

        if start != -1 and end > start:
            try:
                return json.loads(value[start:end + 1])
            except json.JSONDecodeError:
                pass

        return None

    @staticmethod
    def _normalize_actions(parsed: Any) -> list[dict]:
        if isinstance(parsed, dict):

            if isinstance(parsed.get("actions"), list):
                return [
                    item
                    for item in parsed["actions"]
                    if isinstance(item, dict)
                ]

            if isinstance(parsed.get("action"), str):
                return [parsed]

            return []

        if isinstance(parsed, list):
            return [
                item
                for item in parsed
                if isinstance(item, dict)
                and isinstance(item.get("action"), str)
            ]

        return []

    @staticmethod
    def extract_metadata(response: Any) -> dict:
        if not isinstance(response, dict):
            return {}

        metadata = response.get("metadata")

        if isinstance(metadata, dict):
            return metadata

        return {}

    @staticmethod
    def is_action_response(response: Any) -> bool:
        parsed = ResponseParser.parse(response)
        return bool(parsed["actions"])