from agent.actions.models import ActionRequest


class ActionPlanner:

    _PRIORITY = {
        "create_directory": 10,
        "create_file": 20,
        "write_file": 30,
        "move_file": 40,
        "read_file": 50,
        "list_files": 60,
        "search_files": 70,
        "delete_file": 80,
        "command": 90,
    }

    def plan(
        self,
        actions: list[ActionRequest],
    ) -> list[ActionRequest]:

        if not isinstance(actions, list):
            return []

        valid_actions = [
            action
            for action in actions
            if isinstance(action, ActionRequest)
            and isinstance(action.name, str)
            and action.name.strip()
            and isinstance(action.parameters, dict)
        ]

        return sorted(
            valid_actions,
            key=self._priority,
        )

    def _priority(
        self,
        action: ActionRequest,
    ) -> int:

        return self._PRIORITY.get(
            action.name.strip(),
            100,
        )
