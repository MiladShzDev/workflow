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

    def run(self, task: str) -> dict:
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

            result["status"] = "completed"
            result["message"] = (
                "Task received. No executable operation matched the task."
            )
            return result

        except Exception as exc:
            result["status"] = "failed"
            result["message"] = str(exc)
            return result

    def get_history(self) -> list[dict]:
        return self.history
