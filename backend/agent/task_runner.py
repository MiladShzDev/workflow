from datetime import datetime

from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class TaskRunner:
    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        filesystem_manager: FileSystemManager,
    ):
        self._workspace_manager = workspace_manager
        self._filesystem_manager = filesystem_manager
        self.history = []

    async def run(self, task: str) -> dict:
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
            if task.lower().startswith("create file "):
                relative_path = task[12:].strip()

                if not relative_path:
                    result["status"] = "failed"
                    result["message"] = "File path is required"
                    return result

                self._filesystem_manager.write_text(
                    relative_path,
                    "",
                )

                result["status"] = "completed"
                result["message"] = f"Created file: {relative_path}"
                return result

            from api.providers import (
                request_manager,
                request_worker,
            )

            import uuid

            request_id = str(uuid.uuid4())

            request_manager.create(
                request_id,
                "auto",
                task,
            )

            request_manager.update_status(
                request_id,
                "queued",
            )

            execution_result = await request_worker.process(
                request_id=request_id,
                project_id="default",
                capability="coding",
                task=task,
                request_manager=request_manager,
            )

            result["request_id"] = request_id
            result["execution"] = execution_result

            if execution_result.get("status") == "completed":
                result["status"] = "completed"
                result["message"] = "Task completed"
            elif execution_result.get("status") == "timeout":
                result["status"] = "failed"
                result["message"] = "Timeout waiting for ChatGPT response"
            else:
                result["status"] = "failed"
                result["message"] = execution_result.get(
                    "execution",
                    {},
                ).get(
                    "result",
                    "Task execution failed",
                )

            return result

        except Exception as exc:
            result["status"] = "failed"
            result["message"] = str(exc)
            return result

    def get_history(self) -> list[dict]:
        return self.history
