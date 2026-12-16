from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from threading import RLock
from typing import Any

from agent.providers.models import ProviderDefinition, ProviderType


class ProviderStore:
    """Durable storage for non-secret provider metadata and secret references."""

    VERSION = 2
    LEGACY_VERSION = 1

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = RLock()

    def load(self) -> tuple[ProviderDefinition, ...]:
        with self._lock:
            if not self.path.exists():
                return ()
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Provider store must be an object")
            version = raw.get("version")
            if version not in {self.LEGACY_VERSION, self.VERSION}:
                raise ValueError("Unsupported provider store version")
            entries = raw.get("providers", [])
            if not isinstance(entries, list):
                raise ValueError("Provider store providers must be a list")
            providers = tuple(self._from_dict(entry, version=version) for entry in entries)
            ids = tuple(provider.id for provider in providers)
            if len(ids) != len(set(ids)):
                raise ValueError("Provider store contains duplicate provider ids")
            return providers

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
            "secret_refs": dict(provider.secret_refs),
        }

    @staticmethod
    def _from_dict(raw: Any, *, version: int) -> ProviderDefinition:
        if not isinstance(raw, dict):
            raise ValueError("Provider entry must be an object")
        allowed = {
            "id", "display_name", "provider_type", "endpoint",
            "capabilities", "enabled", "configuration",
        }
        if version == ProviderStore.VERSION:
            allowed.add("secret_refs")
        if set(raw) != allowed:
            raise ValueError("Provider entry has invalid fields")

        provider_id = raw["id"]
        display_name = raw["display_name"]
        provider_type = raw["provider_type"]
        endpoint = raw["endpoint"]
        capabilities = raw["capabilities"]
        enabled = raw["enabled"]
        configuration = raw["configuration"]
        secret_refs = raw.get("secret_refs", {})

        if not isinstance(provider_id, str):
            raise ValueError("Provider id must be a string")
        if not isinstance(display_name, str):
            raise ValueError("Provider display name must be a string")
        if not isinstance(provider_type, str):
            raise ValueError("Provider type must be a string")
        if endpoint is not None and not isinstance(endpoint, str):
            raise ValueError("Provider endpoint must be a string or null")
        if not isinstance(enabled, bool):
            raise ValueError("Provider enabled must be a boolean")
        if not isinstance(capabilities, list) or not all(isinstance(v, str) for v in capabilities):
            raise ValueError("Provider capabilities must be a list of strings")
        if not isinstance(configuration, dict):
            raise ValueError("Provider configuration must be an object")
        if not isinstance(secret_refs, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in secret_refs.items()
        ):
            raise ValueError("Provider secret references must be an object of strings")

        try:
            provider_type_value = ProviderType(provider_type)
        except (TypeError, ValueError) as exc:
            raise ValueError("Unsupported provider type") from exc

        try:
            return ProviderDefinition(
                id=provider_id,
                display_name=display_name,
                provider_type=provider_type_value,
                endpoint=endpoint,
                capabilities=tuple(capabilities),
                enabled=enabled,
                configuration=configuration,
                secret_refs=secret_refs,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid provider definition: {exc}") from exc
