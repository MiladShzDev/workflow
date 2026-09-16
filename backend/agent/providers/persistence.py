from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path
from threading import RLock
from typing import Any

from agent.providers.models import ProviderDefinition, ProviderType


class ProviderPersistence:
    """Atomic JSON persistence for non-secret provider definitions."""

    SCHEMA_VERSION = 1

    def __init__(self, path: str | Path):
        self._path = Path(path)
        self._lock = RLock()

    def load(self) -> list[ProviderDefinition]:
        with self._lock:
            if not self._path.exists():
                return []
            with self._path.open("r", encoding="utf-8") as handle:
                document = json.load(handle)
            if not isinstance(document, dict) or document.get("schema_version") != self.SCHEMA_VERSION:
                raise ValueError("Unsupported provider persistence schema")
            raw_items = document.get("providers", [])
            if not isinstance(raw_items, list):
                raise ValueError("Provider persistence providers must be a list")
            return [self._from_json(item) for item in raw_items]

    def save(self, providers: list[ProviderDefinition]) -> None:
        document = {
            "schema_version": self.SCHEMA_VERSION,
            "providers": [self._to_json(provider) for provider in providers],
        }
        payload = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            fd, temporary = tempfile.mkstemp(prefix=f".{self._path.name}.", dir=self._path.parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, self._path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)

    @staticmethod
    def _to_json(provider: ProviderDefinition) -> dict[str, Any]:
        return {
            "id": provider.id,
            "display_name": provider.display_name,
            "provider_type": provider.provider_type.value,
            "endpoint": provider.endpoint,
            "capabilities": list(provider.capabilities),
            "enabled": provider.enabled,
            "configuration": dict(provider.configuration),
        }

    @staticmethod
    def _from_json(item: Any) -> ProviderDefinition:
        if not isinstance(item, dict):
            raise ValueError("Provider entry must be an object")
        return ProviderDefinition(
            id=item["id"],
            display_name=item["display_name"],
            provider_type=ProviderType(item["provider_type"]),
            endpoint=item.get("endpoint"),
            capabilities=tuple(item.get("capabilities", [])),
            enabled=item.get("enabled", True),
            configuration=item.get("configuration", {}),
        )
