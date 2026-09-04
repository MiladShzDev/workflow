from agent.actions.models import ActionRequest


class ActionPlanner:

    def plan(
        self,
        task: str,
    ) -> ActionRequest | None:

        task = task.strip()

        if task.lower().startswith("create file "):

            path = task[12:].strip()

            if not path:
                return None

            return ActionRequest(
                name="create_file",
                parameters={
                    "path": path,
                },
            )

        if task.lower().startswith("read file "):

            path = task[10:].strip()

            if not path:
                return None

            return ActionRequest(
                name="read_file",
                parameters={
                    "path": path,
                },
            )

        if task.lower().startswith("write file "):

            command = task[11:].strip()

            parts = command.split(" ", 1)

            if len(parts) != 2:
                return None

            path = parts[0]
            content = parts[1]

            return ActionRequest(
                name="write_file",
                parameters={
                    "path": path,
                    "content": content,
                },
            )

        if task.lower().startswith("delete file "):

            path = task[12:].strip()

            if not path:
                return None

            return ActionRequest(
                name="delete_file",
                parameters={
                    "path": path,
                },
            )

        if task.lower().startswith("move file "):

            parts = task[10:].strip().split(
                " to ",
                1,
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

        if task.lower().startswith("create directory "):

            path = task[17:].strip()

            if not path:
                return None

            return ActionRequest(
                name="create_directory",
                parameters={
                    "path": path,
                },
            )

        if task.lower() == "list files":

            return ActionRequest(
                name="list_files",
                parameters={
                    "path": ".",
                },
            )

        if task.lower().startswith("list files "):

            path = task[11:].strip()

            if not path:
                return None

            return ActionRequest(
                name="list_files",
                parameters={
                    "path": path,
                },
            )

        if task.lower().startswith("search files "):

            query = task[13:].strip()

            if not query:
                return None

            return ActionRequest(
                name="search_files",
                parameters={
                    "query": query,
                    "path": ".",
                },
            )

        return None