from agent.actions.models import Action


class ActionRegistry:

    def __init__(self):
        self._actions: dict[str, Action] = {}

    def register(
        self,
        action: Action,
    ):
        if not isinstance(action, Action):
            name = getattr(action, "name", None)
            execute = getattr(action, "execute", None)
            if not isinstance(name, str) or not callable(execute):
                raise TypeError("Action must implement the Action contract")

        name = action.name

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Action name is required")

        normalized_name = name.strip()

        if normalized_name != name:
            raise ValueError("Action name must not contain surrounding whitespace")

        self._actions[normalized_name] = action

    def get(
        self,
        name: str,
    ) -> Action | None:
        if not isinstance(name, str) or not name.strip():
            return None

        normalized_name = name.strip()

        if normalized_name != name:
            return None

        return self._actions.get(normalized_name)

    def list_actions(self):
        return list(self._actions.keys())
