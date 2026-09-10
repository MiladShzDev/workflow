from datetime import datetime, timezone


class RequestStateManager:

    TERMINAL_STATUSES = frozenset({
        "completed",
        "failed",
    })

    ALLOWED_TRANSITIONS = {
        "created": frozenset({"queued", "failed"}),
        "queued": frozenset({"running", "failed"}),
        "running": frozenset({"completed", "failed"}),
        "completed": frozenset(),
        "failed": frozenset(),
    }

    def __init__(self):
        self.requests = {}

    def create(self, request_id: str, provider: str, prompt: str):
        now = datetime.now(timezone.utc).isoformat()
        self.requests[request_id] = {
            "request_id": request_id,
            "provider": provider,
            "prompt": prompt,
            "status": "created",
            "response": None,
            "created_at": now,
            "updated_at": now,
        }

    def update_status(self, request_id: str, status: str) -> bool:
        state = self.requests.get(request_id)
        if state is None:
            return False

        current = state["status"]
        if current == status:
            return True

        if status not in self.ALLOWED_TRANSITIONS.get(current, frozenset()):
            return False

        state["status"] = status
        state["updated_at"] = datetime.now(timezone.utc).isoformat()
        return True

    def set_response(self, request_id: str, response):
        state = self.requests.get(request_id)
        if state is None:
            return False

        state["response"] = response

        if isinstance(response, dict):
            execution_status = response.get("status")
            if execution_status == "completed":
                target_status = "completed"
            elif execution_status in {"failed", "no_provider_available"}:
                target_status = "failed"
            elif response.get("success") is True:
                target_status = "completed"
            elif response.get("success") is False:
                target_status = "failed"
            else:
                target_status = "completed"
        else:
            target_status = "completed"

        if state["status"] not in self.TERMINAL_STATUSES:
            self.update_status(request_id, target_status)
        return True

    def get(self, request_id: str):
        return self.requests.get(request_id)
