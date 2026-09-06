from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.filesystem import FileSystemManager


class CreateFileAction(Action):

    name = "create_file"

    def __init__(
        self,
        filesystem: FileSystemManager,
    ):
        self._filesystem = filesystem

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        path = (
            request.parameters.get("path")
            or request.parameters.get("filename")
        )

        if not path:
            return ActionResult(
                success=False,
                message="File path is required",
            )

        content = request.parameters.get(
            "content",
            "",
        )

        if content is None:
            content = ""

        try:
            self._filesystem.write_text(
                path,
                str(content),
            )

            return ActionResult(
                success=True,
                message=f"Created file: {path}",
                data={
                    "path": path,
                },
            )

        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )