import json
from typing import Any


class JsonRepair:

    @classmethod
    def parse(cls, value: Any) -> Any | None:
        if not isinstance(value, str):
            return None

        text = value.strip()

        if not text:
            return None

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        repaired = cls.repair(text)

        if repaired == text:
            return None

        try:
            return json.loads(repaired)
        except json.JSONDecodeError:
            return None

    @classmethod
    def repair(cls, text: str) -> str:
        chars = []
        in_string = False
        escaped = False
        index = 0

        while index < len(text):
            char = text[index]

            if escaped:
                chars.append(char)
                escaped = False
                index += 1
                continue

            if char == "\\":
                chars.append(char)
                if in_string:
                    escaped = True
                index += 1
                continue

            if char == '"':
                if not in_string:
                    in_string = True
                    chars.append(char)
                    index += 1
                    continue

                next_non_space = cls._next_non_space(
                    text,
                    index + 1,
                )

                if next_non_space in {
                    ",",
                    "}",
                    "]",
                    ":",
                } or next_non_space is None:
                    in_string = False
                    chars.append(char)
                    index += 1
                    continue

                chars.append("\\")
                chars.append('"')
                index += 1
                continue

            chars.append(char)
            index += 1

        repaired = "".join(chars)

        repaired = cls._remove_trailing_commas(
            repaired
        )

        return repaired

    @staticmethod
    def _next_non_space(
        text: str,
        start: int,
    ) -> str | None:

        index = start

        while index < len(text):
            if not text[index].isspace():
                return text[index]
            index += 1

        return None

    @staticmethod
    def _remove_trailing_commas(
        text: str,
    ) -> str:

        result = []
        index = 0
        in_string = False
        escaped = False

        while index < len(text):
            char = text[index]

            if escaped:
                result.append(char)
                escaped = False
                index += 1
                continue

            if char == "\\":
                result.append(char)
                if in_string:
                    escaped = True
                index += 1
                continue

            if char == '"':
                in_string = not in_string
                result.append(char)
                index += 1
                continue

            if not in_string and char == ",":
                lookahead = index + 1

                while (
                    lookahead < len(text)
                    and text[lookahead].isspace()
                ):
                    lookahead += 1

                if (
                    lookahead < len(text)
                    and text[lookahead] in "}]"
                ):
                    index += 1
                    continue

            result.append(char)
            index += 1

        return "".join(result)
