from agent.actions.models import Action, ActionRequest, ActionResult
from agent.filesystem import FileSystemManager


class ListFilesAction(Action):
    name = "list_files"

    def __init__(self, filesystem: FileSystemManager):
        self._filesystem = filesystem

    def execute(self, request: ActionRequest) -> ActionResult:
        path = request.parameters.get("path", ".")

        try:
            files = self._filesystem.scan(path)

            return ActionResult(
                success=True,
                message=f"Listed files in: {path}",
                data={
                    "path": path,
                    "files": files,
                },
            )
        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )