import json
import os
from pathlib import Path
from typing import Any


class RequestStore:

    def __init__(self, storage_path: str = "data/requests"):
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save(self, request_id: str, state: dict[str, Any]) -> None:
        path = self._path(request_id)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(state, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(temporary, path)

    def load(self, request_id: str) -> dict[str, Any] | None:
        path = self._path(request_id)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def load_all(self) -> dict[str, dict[str, Any]]:
        requests: dict[str, dict[str, Any]] = {}
        for path in self.base_path.glob("*.json"):
            state = json.loads(path.read_text(encoding="utf-8"))
            request_id = state.get("request_id")
            if isinstance(request_id, str) and request_id:
                requests[request_id] = state
        return requests

    def _path(self, request_id: str) -> Path:
        safe_id = Path(request_id).name
        if safe_id != request_id or not safe_id:
            raise ValueError("Invalid request id")
        return self.base_path / f"{safe_id}.json"
