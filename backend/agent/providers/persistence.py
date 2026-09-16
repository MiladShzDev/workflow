from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from threading import RLock
from typing import Any

from agent.providers.models import ProviderDefinition, ProviderType


class ProviderStore:
    """Durable storage for non-secret, user-managed provider definitions."""

    VERSION = 1

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = RLock()

    def load(self) -> tuple[ProviderDefinition, ...]:
        with self._lock:
            if not self.path.exists():
                return ()
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != self.VERSION:
                raise ValueError("Unsupported provider store version")
            entries = raw.get("providers", [])
            if not isinstance(entries, list):
                raise ValueError("Provider store providers must be a list")
            return tuple(self._from_dict(entry) for entry in entries)

    def save(self, providers: tuple[ProviderDefinition, ...]) -> None:
        payload = {
            "version": self.VERSION,
            "providers": [self._to_dict(provider) for provider in providers],
        }
        self._atomic_write(payload)

    def _atomic_write(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.path.name}.",
            dir=self.path.parent,
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    @staticmethod
    def _to_dict(provider: ProviderDefinition) -> dict[str, Any]:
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
    def _from_dict(raw: Any) -> ProviderDefinition:
        if not isinstance(raw, dict):
            raise ValueError("Provider entry must be an object")
        allowed = {
            "id", "display_name", "provider_type", "endpoint",
            "capabilities", "enabled", "configuration",
        }
        if set(raw) != allowed:
            raise ValueError("Provider entry has invalid fields")
        capabilities = raw["capabilities"]
        configuration = raw["configuration"]
        if not isinstance(capabilities, list) or not all(isinstance(v, str) for v in capabilities):
            raise ValueError("Provider capabilities must be a list of strings")
        if not isinstance(configuration, dict):
            raise ValueError("Provider configuration must be an object")
        return ProviderDefinition(
            id=raw["id"],
            display_name=raw["display_name"],
            provider_type=ProviderType(raw["provider_type"]),
            endpoint=raw["endpoint"],
            capabilities=tuple(capabilities),
            enabled=raw["enabled"],
            configuration=configuration,
        )
