from typing import Any

from agent.actions.models import ActionRequest


class ActionProtocol:
    """
    Canonical boundary for executable agent actions.

    Every executable action entering the orchestration layer
    must be represented as ActionRequest.
    """

    _ALIASES = {
        "create": "create_file",
        "createfile": "create_file",
        "write": "write_file",
        "writefile": "write_file",
        "read": "read_file",
        "readfile": "read_file",
        "delete": "delete_file",
        "deletefile": "delete_file",
        "move": "move_file",
        "movefile": "move_file",
        "mkdir": "create_directory",
        "create_dir": "create_directory",
        "create_directory": "create_directory",
        "list": "list_files",
        "search": "search_files",
        "run": "command",
        "execute": "command",
        "terminal": "command",
        "process": "process",
        "git": "git",
        "ide": "ide",
        "computer": "computer_use",
        "computer_use": "computer_use",
    }

    _ALLOWED_PARAMETERS = {
        "create_file": frozenset({"path", "content"}),
        "write_file": frozenset({"path", "content", "expected_prior_sha256"}),
        "read_file": frozenset({"path"}),
        "delete_file": frozenset({"path"}),
        "move_file": frozenset({"source", "destination"}),
        "create_directory": frozenset({"path"}),
        "list_files": frozenset({"path"}),
        "search_files": frozenset({"query", "path"}),
        "command": frozenset({"command", "cwd", "timeout"}),
        "process": frozenset({"executable", "arguments", "cwd", "timeout"}),
        "git": frozenset({"operation"}),
        "ide": frozenset({"ide", "project_path", "timeout"}),
        "computer_use": frozenset({
            "action",
            "parameters",
            "timeout_seconds",
            "destructive",
            "confirmation_required",
        }),
    }

    @classmethod
    def normalize(
        cls,
        value: Any,
    ) -> ActionRequest | None:

        if isinstance(value, ActionRequest):
            return cls._from_request(value)

        if isinstance(value, dict):
            return cls._from_dict(value)

        name = getattr(value, "name", None)

        if isinstance(name, str):
            parameters = getattr(value, "parameters", {})
            if not isinstance(parameters, dict):
                parameters = {}
            return cls._build(name, parameters)

        return None

    @classmethod
    def normalize_many(
        cls,
        values: Any,
    ) -> list[ActionRequest]:
        if not isinstance(values, list):
            return []

        result = []
        seen = set()

        for value in values:
            action = cls.normalize(value)
            if action is None:
                continue

            key = (
                action.name,
                cls._freeze(action.parameters),
            )
            if key in seen:
                continue

            seen.add(key)
            result.append(action)

        return result

    @classmethod
    def normalize_many_strict(
        cls,
        values: Any,
    ) -> list[ActionRequest]:
        """Normalize executable actions and fail closed on malformed input."""
        if not isinstance(values, list):
            raise ValueError("Actions must be a list")

        result = []
        seen = set()

        for index, value in enumerate(values):
            action = cls.normalize(value)
            if action is None:
                raise ValueError(f"Invalid action at index {index}")

            allowed = cls._ALLOWED_PARAMETERS.get(action.name)
            if allowed is None:
                raise ValueError(
                    f"Unknown action at index {index}: {action.name}"
                )

            unexpected = set(action.parameters) - allowed
            if unexpected:
                names = ", ".join(sorted(str(name) for name in unexpected))
                raise ValueError(
                    f"Unexpected parameters at index {index}: {names}"
                )

            key = (
                action.name,
                cls._freeze(action.parameters),
            )
            if key in seen:
                raise ValueError(
                    f"Duplicate action at index {index}"
                )

            seen.add(key)
            result.append(action)

        return result

    @classmethod
    def deduplicate(
        cls,
        actions: list[ActionRequest],
    ) -> list[ActionRequest]:
        result = []
        seen = set()

        for action in actions:
            if not isinstance(action, ActionRequest):
                continue

            key = (
                action.name,
                cls._freeze(action.parameters),
            )

            if key in seen:
                continue

            seen.add(key)
            result.append(action)

        return result

    @classmethod
    def _from_request(
        cls,
        request: ActionRequest,
    ) -> ActionRequest | None:
        return cls._build(request.name, request.parameters)

    @classmethod
    def _from_dict(
        cls,
        data: dict,
    ) -> ActionRequest | None:
        name = data.get("name")
        if not isinstance(name, str):
            name = data.get("action")
        if not isinstance(name, str):
            return None

        parameters = data.get("parameters")
        if not isinstance(parameters, dict):
            parameters = {
                key: value
                for key, value in data.items()
                if key not in {"name", "action"}
            }

        parameters = dict(parameters)
        cls._normalize_parameters(parameters)
        return cls._build(name, parameters)

    @classmethod
    def _build(
        cls,
        name: str,
        parameters: dict,
    ) -> ActionRequest | None:
        if not isinstance(name, str):
            return None

        canonical_name = cls.canonical_name(name)
        if not canonical_name:
            return None

        if not isinstance(parameters, dict):
            parameters = {}

        normalized_parameters = dict(parameters)
        cls._normalize_parameters(normalized_parameters)

        return ActionRequest(
            name=canonical_name,
            parameters=normalized_parameters,
        )

    @classmethod
    def canonical_name(
        cls,
        name: str,
    ) -> str:
        if not isinstance(name, str):
            return ""

        normalized = name.strip().lower()
        if not normalized:
            return ""

        return cls._ALIASES.get(normalized, normalized)

    @staticmethod
    def _normalize_parameters(parameters: dict) -> None:
        if "path" not in parameters:
            if "filename" in parameters:
                parameters["path"] = parameters.pop("filename")
            elif "file" in parameters:
                parameters["path"] = parameters.pop("file")

        if "content" not in parameters:
            if "body" in parameters:
                parameters["content"] = parameters.pop("body")
            elif "text" in parameters:
                parameters["content"] = parameters.pop("text")

    @classmethod
    def _freeze(cls, value):
        if isinstance(value, dict):
            return tuple(
                sorted(
                    (
                        str(key),
                        cls._freeze(item),
                    )
                    for key, item in value.items()
                )
            )

        if isinstance(value, (list, tuple)):
            return tuple(cls._freeze(item) for item in value)

        if isinstance(value, set):
            return tuple(sorted(cls._freeze(item) for item in value))

        try:
            hash(value)
            return value
        except TypeError:
            return str(value)
