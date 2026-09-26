import json
from pathlib import Path
from typing import Any


class ContextStore:


    def __init__(
        self,
        storage_path: str = "data/projects",
    ):
        self.base_path = Path(storage_path)
        self.base_path.mkdir(
            parents=True,
            exist_ok=True,
        )


    def save(
        self,
        project_id: str,
        context: dict[str, Any],
    ):
        path = self._path(project_id)

        path.write_text(
            json.dumps(
                context,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )


    def load(
        self,
        project_id: str,
    ) -> dict[str, Any]:

        path = self._path(project_id)

        if not path.exists():
            return {}

        return json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )


    def exists(
        self,
        project_id: str,
    ) -> bool:

        return self._path(project_id).exists()


    def delete(
        self,
        project_id: str,
    ) -> bool:
        path = self._path(project_id)
        if not path.exists():
            return False
        path.unlink()
        return True

    def _path(
        self,
        project_id: str,
    ) -> Path:

        return (
            self.base_path /
            f"{project_id}.json"
        )
