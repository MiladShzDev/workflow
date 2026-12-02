import threading
from datetime import datetime, timezone
from typing import Any

from agent.storage.context_store import ContextStore


class ProjectContext:

    def __init__(
        self,
        project_id: str = "default",
        storage_path: str = "data/projects",
    ):
        self.project_id = project_id
        self.store = ContextStore(storage_path)
        self._lifecycle_lock = threading.RLock()
        self._active = True

        self.data = self.store.load(
            project_id
        )

        if not self.data:
            self.data = {
                "project": {},
                "tasks": [],
                "decisions": [],
                "files_changed": [],
                "provider_history": [],
                "updated_at": None,
            }


    def update_project(
        self,
        key: str,
        value: Any,
    ):
        self.data["project"][key] = value
        self._save()


    def add_task(
        self,
        task: str,
    ):
        self.data["tasks"].append({
            "task": task,
            "time": self._now(),
            "status": "queued",
            "message": "",
            "result": {},
            "actions": [],
        })

        self._save()


    def update_task(
        self,
        task_index: int,
        status: str,
        message: str,
        result: dict,
        actions: list,
    ):
        tasks = self.data.get(
            "tasks",
            []
        )

        if task_index < 0 or task_index >= len(tasks):
            return

        tasks[task_index].update({
            "status": status,
            "message": message,
            "result": result,
            "actions": actions,
            "updated_at": self._now(),
        })

        self._save()


    def add_decision(
        self,
        decision: str,
    ):
        self.data["decisions"].append({
            "decision": decision,
            "time": self._now(),
        })

        self._save()


    def add_file_change(
        self,
        file: str,
        action: str,
    ):
        self.data["files_changed"].append({
            "file": file,
            "action": action,
            "time": self._now(),
        })

        self._save()


    def add_provider_event(
        self,
        provider: str,
        event: str,
    ):
        self.data["provider_history"].append({
            "provider": provider,
            "event": event,
            "time": self._now(),
        })

        self._save()


    def get_context(self) -> dict:
        return self.data


    def invalidate(self) -> None:
        """Fence this cached context after its owning Project is deleted."""
        with self._lifecycle_lock:
            self._active = False

    def _save(self):
        with self._lifecycle_lock:
            # A request may still hold this object after Project deletion. Never
            # let that stale reference recreate the deleted durable context.
            if not self._active:
                return
            self.data["updated_at"] = self._now()
            self.store.save(
                self.project_id,
                self.data,
            )


    def _now(self):
        return datetime.now(
            timezone.utc
        ).isoformat()