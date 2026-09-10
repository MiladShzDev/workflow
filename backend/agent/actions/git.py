from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.git_sandbox import GitSandbox


class GitAction(Action):

    name = "git"

    def __init__(
        self,
        git_sandbox: GitSandbox,
    ):
        self._git_sandbox = git_sandbox

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        operation = request.parameters.get("operation")

        if not isinstance(operation, str) or not operation.strip():
            return ActionResult(
                success=False,
                message="Git operation is required",
            )

        try:
            result = self._git_sandbox.run(operation)

            return ActionResult(
                success=result["success"],
                message=(
                    "Git operation completed"
                    if result["success"]
                    else "Git operation failed"
                ),
                data=result,
            )

        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )
