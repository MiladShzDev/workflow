import json
import os
import tempfile
from pathlib import Path
from typing import Any


class HistoryMetadataStore:
    """Persists user-editable history metadata separately from execution records."""

    def __init__(self, storage_path: str = "data/history"):
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def get(self, request_id: str) -> dict[str, Any]:
        path = self._path(request_id)
        if not path.exists():
            return {}
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Invalid history metadata")
        return payload

    def set(self, request_id: str, metadata: dict[str, Any]) -> None:
        path = self._path(request_id)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.base_path,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as handle:
                temporary = Path(handle.name)
                json.dump(metadata, handle, indent=2, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            self._sync_directory()
            temporary = None
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def delete(self, request_id: str) -> bool:
        path = self._path(request_id)
        if not path.exists():
            return False
        path.unlink()
        self._sync_directory()
        return True

    def _path(self, request_id: str) -> Path:
        safe_id = Path(request_id).name
        if safe_id != request_id or not safe_id:
            raise ValueError("Invalid request id")
        return self.base_path / f"{safe_id}.json"

    def _sync_directory(self) -> None:
        directory_fd = os.open(self.base_path, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
