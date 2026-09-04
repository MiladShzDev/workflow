from datetime import datetime

from agent.actions.models import ActionRequest
from agent.workspace import WorkspaceManager
from agent.actions.executor import ActionExecutor
from agent.planner.planner import ActionPlanner


class TaskRunner:

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        action_executor: ActionExecutor,
        planner: ActionPlanner,
    ):
        self._workspace_manager = workspace_manager
        self._action_executor = action_executor
        self._planner = planner
        self.history = []


    async def run(
        self,
        task: str,
    ) -> dict:

        task = task.strip()

        result = {
            "id": len(self.history) + 1,
            "task": task,
            "status": "queued",
            "message": "Task received by agent",
            "created_at": datetime.now().isoformat(),
        }

        self.history.append(result)


        if not task:
            result["status"] = "failed"
            result["message"] = "Task cannot be empty"
            return result


        if not self._workspace_manager.is_configured():
            result["status"] = "failed"
            result["message"] = "Workspace is not configured"
            return result


        try:

            action_request = self._planner.plan(
                task
            )


            if action_request:

                action_result = self._action_executor.execute(
                    action_request
                )


                result["data"] = action_result.data


                if action_result.success:
                    result["status"] = "completed"
                    result["message"] = action_result.message
                else:
                    result["status"] = "failed"
                    result["message"] = action_result.message


                return result


            result["status"] = "failed"
            result["message"] = "No action plan available"

            return result


        except Exception as exc:

            result["status"] = "failed"
            result["message"] = str(exc)

            return result



    def get_history(self):

        return self.history
