import json
from pathlib import Path
from datetime import datetime


class ProviderSessionStore:

    def __init__(self):

        self.base_path = Path(
            "data/provider_sessions"
        )

        self.base_path.mkdir(
            parents=True,
            exist_ok=True
        )


    def save(
        self,
        provider: str,
        data: dict,
    ):

        data["updated_at"] = (
            datetime.utcnow()
            .isoformat()
        )

        path = self._path(
            provider
        )

        path.write_text(
            json.dumps(
                data,
                indent=2
            )
        )


    def load(
        self,
        provider: str,
    ):

        path = self._path(
            provider
        )

        if not path.exists():
            return None


        return json.loads(
            path.read_text()
        )


    def exists(
        self,
        provider: str,
    ) -> bool:

        return self._path(
            provider
        ).exists()


    def delete(
        self,
        provider: str,
    ):

        path = self._path(
            provider
        )

        if path.exists():
            path.unlink()
            return True

        return False


    def _path(
        self,
        provider: str,
    ):

        return (
            self.base_path /
            f"{provider}.json"
        )
