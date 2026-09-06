from datetime import datetime

from agent.workspace import WorkspaceManager
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.execution.request_worker import RequestWorker


class TaskRunner:

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        orchestrator: Orchestrator,
        planner: ActionPlanner,
        request_worker: RequestWorker,
    ):
        self._workspace_manager = workspace_manager
        self._orchestrator = orchestrator
        self._planner = planner
        self._request_worker = request_worker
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
            execution = await self._request_worker.process(
                request_id=str(result["id"]),
                project_id="default",
                capability="coding",
                task=task,
                request_manager=_TaskRequestManagerAdapter(result),
                provider_name=None,
            )

            if not isinstance(execution, dict):
                result["status"] = "failed"
                result["message"] = "Invalid execution result"
                return result

            result["data"] = execution

            status = execution.get("status")

            if status == "completed":
                result["status"] = "completed"
                result["message"] = "All actions completed successfully"
            else:
                result["status"] = "failed"
                result["message"] = (
                    execution.get("execution", {}).get(
                        "reason",
                        execution.get(
                            "message",
                            "Task execution failed",
                        ),
                    )
                )

            execution_actions = execution.get(
                "execution",
                {},
            ).get(
                "actions",
                [],
            )

            if isinstance(execution_actions, list):
                result["actions"] = execution_actions

            return result

        except Exception as exc:
            result["status"] = "failed"
            result["message"] = str(exc)
            return result

    def get_history(self):
        return self.history


class _TaskRequestManagerAdapter:

    def __init__(
        self,
        result: dict,
    ):
        self._result = result

    def update_status(
        self,
        request_id: str,
        status: str,
    ):
        self._result["status"] = status

    def set_response(
        self,
        request_id: str,
        response: dict,
    ):
        self._result["data"] = response
