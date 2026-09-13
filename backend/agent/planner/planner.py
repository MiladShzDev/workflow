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

    def plan_strict(
        self,
        actions: list[ActionRequest],
    ) -> list[ActionRequest]:
        """Plan actions without silently dropping malformed entries."""

        if not isinstance(actions, list):
            raise ValueError("Actions must be a list")

        for index, action in enumerate(actions):
            if not isinstance(action, ActionRequest):
                raise ValueError(
                    f"Invalid action at index {index}"
                )

            if not isinstance(action.name, str) or not action.name.strip():
                raise ValueError(
                    f"Invalid action name at index {index}"
                )

            if not isinstance(action.parameters, dict):
                raise ValueError(
                    f"Invalid action parameters at index {index}"
                )

        return sorted(
            actions,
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
