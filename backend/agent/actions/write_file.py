from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.filesystem import FileSystemManager, WorkspacePublicationConflictError


class WriteFileAction(Action):

    name = "write_file"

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
        content = request.parameters.get("content")
        expected_prior_sha256 = request.parameters.get("expected_prior_sha256")


        if not path:
            return ActionResult(
                success=False,
                message="File path is required",
            )


        if content is None:
            return ActionResult(
                success=False,
                message="File content is required",
            )


        try:

            self._filesystem.write_text(
                path,
                content,
                expected_prior_sha256=expected_prior_sha256,
            )


            return ActionResult(
                success=True,
                message=f"Wrote file: {path}",
                data={
                    "path": path,
                    "size": len(content),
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
