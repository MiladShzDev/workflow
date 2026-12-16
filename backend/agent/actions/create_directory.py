from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.filesystem import FileSystemManager


class CreateDirectoryAction(Action):

    name = "create_directory"

    def __init__(
        self,
        filesystem: FileSystemManager,
    ):
        self._filesystem = filesystem

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        path = request.parameters.get("path")

        if not path:
            return ActionResult(
                success=False,
                message="Directory path is required",
            )

        try:
            self._filesystem.create_directory(
                path,
            )

            return ActionResult(
                success=True,
                message=f"Created directory: {path}",
                data={
                    "path": path,
                },
            )

        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )