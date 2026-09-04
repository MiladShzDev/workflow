from agent.actions.models import Action


class ActionRegistry:

    def __init__(self):
        self._actions: dict[str, Action] = {}

    def register(
        self,
        action: Action,
    ):
        self._actions[action.name] = action

    def get(
        self,
        name: str,
    ) -> Action | None:
        return self._actions.get(name)

    def list_actions(self):
        return list(self._actions.keys())