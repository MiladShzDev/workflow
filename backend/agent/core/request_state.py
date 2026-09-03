from datetime import datetime


class RequestStateManager:

    def __init__(self):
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

        if request_id in self.requests:
            self.requests[request_id]["response"] = response
            self.requests[request_id]["status"] = "completed"


    def get(
        self,
        request_id: str,
    ):

        return self.requests.get(
            request_id
        )