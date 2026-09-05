import re

from agent.actions.models import ActionRequest


class ActionPlanner:

    def plan(
        self,
        task: str,
    ) -> list[ActionRequest]:

        task = task.strip()

        if not task:
            return []

        commands = self._split_commands(task)

        actions = []

        for command in commands:
            action = self._plan_single(command)

            if action is not None:
                actions.append(action)

        return actions

    def _split_commands(
        self,
        task: str,
    ) -> list[str]:

        pattern = re.compile(
            r"\s+and\s+(?="
            r"create file\s+"
            r"|read file\s+"
            r"|write file\s+"
            r"|delete file\s+"
            r"|move file\s+"
            r"|create directory\s+"
            r"|list files"
            r"|search files\s+"
            r"|run command\s+"
            r")",
            re.IGNORECASE,
        )

        return [
            command.strip()
            for command in pattern.split(task)
            if command.strip()
        ]

    def _plan_single(
        self,
        task: str,
    ) -> ActionRequest | None:

        task = task.strip()

        if not task:
            return None

        planners = (
            self._plan_create_file,
            self._plan_read_file,
            self._plan_write_file,
            self._plan_delete_file,
            self._plan_move_file,
            self._plan_create_directory,
            self._plan_list_files,
            self._plan_search_files,
            self._plan_command,
        )

        for planner in planners:
            action = planner(task)

            if action is not None:
                return action

        return None

    def _plan_create_file(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "create file "

        if not task.lower().startswith(prefix):
            return None

        path = task[len(prefix):].strip()

        if not path:
            return None

        return ActionRequest(
            name="create_file",
            parameters={
                "path": path,
            },
        )

    def _plan_read_file(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "read file "

        if not task.lower().startswith(prefix):
            return None

        path = task[len(prefix):].strip()

        if not path:
            return None

        return ActionRequest(
            name="read_file",
            parameters={
                "path": path,
            },
        )

    def _plan_write_file(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "write file "

        if not task.lower().startswith(prefix):
            return None

        value = task[len(prefix):].strip()

        match = re.match(
            r"(.+?)\s+(?:with\s+content|content|contents)\s+(.+)$",
            value,
            re.IGNORECASE,
        )

        if match:
            path = match.group(1).strip()
            content = match.group(2)
        else:
            parts = value.split(" ", 1)

            if len(parts) != 2:
                return None

            path = parts[0].strip()
            content = parts[1]

        if not path:
            return None

        return ActionRequest(
            name="write_file",
            parameters={
                "path": path,
                "content": content,
            },
        )

    def _plan_delete_file(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "delete file "

        if not task.lower().startswith(prefix):
            return None

        path = task[len(prefix):].strip()

        if not path:
            return None

        return ActionRequest(
            name="delete_file",
            parameters={
                "path": path,
            },
        )

    def _plan_move_file(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "move file "

        if not task.lower().startswith(prefix):
            return None

        value = task[len(prefix):].strip()

        parts = re.split(
            r"\s+to\s+",
            value,
            maxsplit=1,
            flags=re.IGNORECASE,
        )

        if len(parts) != 2:
            return None

        source = parts[0].strip()
        destination = parts[1].strip()

        if not source or not destination:
            return None

        return ActionRequest(
            name="move_file",
            parameters={
                "source": source,
                "destination": destination,
            },
        )

    def _plan_create_directory(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "create directory "

        if not task.lower().startswith(prefix):
            return None

        path = task[len(prefix):].strip()

        if not path:
            return None

        return ActionRequest(
            name="create_directory",
            parameters={
                "path": path,
            },
        )

    def _plan_list_files(
        self,
        task: str,
    ) -> ActionRequest | None:

        lower_task = task.lower()

        if lower_task == "list files":
            return ActionRequest(
                name="list_files",
                parameters={
                    "path": ".",
                },
            )

        prefix = "list files "

        if not lower_task.startswith(prefix):
            return None

        path = task[len(prefix):].strip()

        if not path:
            return None

        return ActionRequest(
            name="list_files",
            parameters={
                "path": path,
            },
        )

    def _plan_search_files(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "search files "

        if not task.lower().startswith(prefix):
            return None

        query = task[len(prefix):].strip()

        if not query:
            return None

        return ActionRequest(
            name="search_files",
            parameters={
                "query": query,
                "path": ".",
            },
        )

    def _plan_command(
        self,
        task: str,
    ) -> ActionRequest | None:

        prefix = "run command "

        if not task.lower().startswith(prefix):
            return None

        command = task[len(prefix):].strip()

        if not command:
            return None

        return ActionRequest(
            name="command",
            parameters={
                "command": command,
            },
        )