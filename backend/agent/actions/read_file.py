from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.filesystem import FileSystemManager


class ReadFileAction(Action):

    name = "read_file"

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
                message="File path is required",
            )

        try:

            result = self._filesystem.read_file(
                path
            )

            return ActionResult(
                success=True,
                message=f"Read file: {path}",
                data=result,
            )

        except Exception as exc:

            return ActionResult(
                success=False,
                message=str(exc),
            )
