from datetime import datetime

from agent.workspace import WorkspaceManager
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner


class TaskRunner:

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        orchestrator: Orchestrator,
        planner: ActionPlanner,
    ):
        self._workspace_manager = workspace_manager
        self._orchestrator = orchestrator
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
            "data": {},
            "actions": [],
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
            action_requests = self._planner.plan(task)

            if not action_requests:
                result["status"] = "failed"
                result["message"] = "No action plan available"
                return result

            action_results = self._orchestrator.execute(
                action_requests
            )

            for action_request, action_result in zip(
                action_requests,
                action_results,
            ):
                action_data = {
                    "name": action_request.name,
                    "success": action_result.success,
                    "message": action_result.message,
                    "data": action_result.data,
                }

                result["actions"].append(action_data)

                if action_result.data:
                    result["data"].update(
                        action_result.data
                    )

                if not action_result.success:
                    result["status"] = "failed"
                    result["message"] = action_result.message
                    return result

            result["status"] = "completed"
            result["message"] = "All actions completed successfully"

            return result

        except Exception as exc:
            result["status"] = "failed"
            result["message"] = str(exc)
            return result

    def get_history(self):
        return self.history