from pathlib import Path

from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.filesystem import FileSystemManager


class MoveFileAction(Action):

    name = "move_file"

    def __init__(
        self,
        filesystem: FileSystemManager,
    ):
        self._filesystem = filesystem

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        source = request.parameters.get("source")
        destination = request.parameters.get("destination")

        if not source or not destination:
            return ActionResult(
                success=False,
                message="Source and destination are required",
            )

        try:
            self._filesystem.move_file(
                source,
                destination,
            )

            return ActionResult(
                success=True,
                message=f"Moved file: {source} -> {destination}",
                data={
                    "source": source,
                    "destination": destination,
                },
            )

        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )