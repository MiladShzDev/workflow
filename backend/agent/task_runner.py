from datetime import datetime
from typing import Any

from agent.workspace import WorkspaceManager
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.execution.request_worker import RequestWorker
from agent.context.project_context import ProjectContext

class _TaskRequestManagerAdapter:

    def __init__(
        self,
        result: dict,
    ):
        self.result = result


    def update_status(
        self,
        request_id: str,
        status: str,
    ):
        self.result["status"] = status


    def set_response(
        self,
        request_id: str,
        response: dict,
    ):
        self.result["data"] = response

class TaskRunner:

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        orchestrator: Orchestrator,
        planner: ActionPlanner,
        request_worker: RequestWorker,
        context,
    ):
        self._workspace_manager = workspace_manager
        self._orchestrator = orchestrator
        self._planner = planner
        self._request_worker = request_worker

        self.context = context


    async def run(
        self,
        task: str,
        provider_name: str | None = None,
    ) -> dict[str, Any]:

        task = task.strip()

        history = self.context.get_context().get(
            "tasks",
            []
        )

        result: dict[str, Any] = {
            "id": len(history) + 1,
            "task": task,
            "status": "queued",
            "message": "Task received by agent",
            "created_at": datetime.now().isoformat(),
            "data": {},
            "actions": [],
        }


        if not task:
            result["status"] = "failed"
            result["message"] = "Task cannot be empty"
            return result


        try:

            execution = await self._request_worker.process(
                request_id=str(result["id"]),
                project_id="default",
                capability="coding",
                task=task,
                request_manager=_TaskRequestManagerAdapter(result),
                provider_name=provider_name,
            )


            if not isinstance(execution, dict):

                result["status"] = "failed"
                result["message"] = "Invalid execution result"

                return result


            result["data"] = {
                key: value
                for key, value in execution.items()
                if key != "context"
            }


            if execution.get("status") == "completed":

                result["status"] = "completed"
                result["message"] = (
                    "Task completed successfully"
                )

            else:

                result["status"] = "failed"
                result["message"] = execution.get(
                    "message",
                    "Task execution failed",
                )


            execution_data = execution.get(
                "execution",
                {}
            )


            if isinstance(
                execution_data,
                dict
            ):

                result["actions"] = execution_data.get(
                    "actions",
                    []
                )


            return result


        except Exception as exc:

            result["status"] = "failed"
            result["message"] = str(exc)

            return result

    def get_history(
        self,
    ) -> list:

        return self.context.get_context().get(
            "tasks",
            [],
        )
