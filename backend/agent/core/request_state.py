from datetime import datetime


class RequestStateManager:

    def __init__(
        self,
    ):
        self.requests = {}


    def create(
        self,
        request_id: str,
        provider: str,
        prompt: str,
    ):

        self.requests[request_id] = {
            "request_id": request_id,
            "provider": provider,
            "prompt": prompt,
            "status": "created",
            "response": None,
            "created_at": datetime.utcnow().isoformat(),
        }


    def update_status(
        self,
        request_id: str,
        status: str,
    ):

        if request_id in self.requests:
            self.requests[request_id]["status"] = status


    def set_response(
        self,
        request_id: str,
        response,
    ):

        if request_id not in self.requests:
            return

        self.requests[request_id]["response"] = response

        if isinstance(response, dict):
            execution_status = response.get("status")

            if execution_status == "completed":
                self.requests[request_id]["status"] = "completed"
                return

            if execution_status in {
                "failed",
                "no_provider_available",
            }:
                self.requests[request_id]["status"] = "failed"
                return

            if response.get("success") is True:
                self.requests[request_id]["status"] = "completed"
                return

            if response.get("success") is False:
                self.requests[request_id]["status"] = "failed"
                return

        self.requests[request_id]["status"] = "completed"


    def get(
        self,
        request_id: str,
    ):

        return self.requests.get(
            request_id
        )
