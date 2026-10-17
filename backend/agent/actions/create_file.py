from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.filesystem import FileSystemManager, WorkspacePublicationConflictError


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

        if "content" not in request.parameters:
            return ActionResult(
                success=False,
                message="File content is required",
            )

        content = request.parameters["content"]
        if not isinstance(content, str):
            return ActionResult(
                success=False,
                message="File content must be a string",
            )

        try:
            self._filesystem.create_file(
                path,
                content,
            )

            return ActionResult(
                success=True,
                message=f"Created file: {path}",
                data={
                    "path": path,
                },
            )

        except WorkspacePublicationConflictError as exc:
            return ActionResult(
                success=False,
                message=str(exc),
                data={"error_code": exc.code},
            )

        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )
