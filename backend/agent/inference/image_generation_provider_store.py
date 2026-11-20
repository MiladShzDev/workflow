"""Persistent, typed registry for user-added MLX-Gen image providers.

This registry is deliberately separate from the generic ProviderFactory. It
stores opaque model identities only; model files remain owned by managed
inference storage and are never moved or deleted by Provider operations.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from threading import RLock
from typing import Any


class ImageGenerationProviderStoreError(RuntimeError):
    """The typed image Provider registry is invalid or unsafe."""


class ImageGenerationProviderStore:
    FILE_NAME = "image-generation-providers.json"

    def __init__(self, app_state_root: Path) -> None:
        root = Path(app_state_root)
        if root.is_symlink() or not root.is_absolute() or not root.is_dir():
            raise ImageGenerationProviderStoreError("unsafe_application_state_root")
        self._root = root.resolve(strict=True)
        self._path = self._root / self.FILE_NAME
        self._lock = RLock()

    @staticmethod
    def _validate(record: Any) -> dict[str, Any]:
        if not isinstance(record, dict):
            raise ImageGenerationProviderStoreError("invalid_image_provider_record")
        required = {
            "provider_id", "display_name", "runtime_id", "model_id",
            "repo_id", "revision", "runtime_fingerprint",
            "model_fingerprint", "enabled",
        }
        if set(record) != required:
            raise ImageGenerationProviderStoreError("invalid_image_provider_record")
        for key in (
            "provider_id", "display_name", "runtime_id", "model_id",
            "repo_id", "revision", "runtime_fingerprint", "model_fingerprint",
        ):
            value = record[key]
            if not isinstance(value, str) or not value.strip() or len(value) > 512 or "\x00" in value:
                raise ImageGenerationProviderStoreError("invalid_image_provider_record")
        if record["runtime_id"] != "mlxgen_mlx":
            raise ImageGenerationProviderStoreError("unsupported_image_provider_runtime")
        if not re.fullmatch(r"mlxgen-image-[0-9a-f]{24}", record["provider_id"]):
            raise ImageGenerationProviderStoreError("invalid_image_provider_id")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._:-]{0,127}", record["model_id"]):
            raise ImageGenerationProviderStoreError("invalid_image_provider_model_id")
        if len(record["revision"]) != 40 or any(c not in "0123456789abcdef" for c in record["revision"]):
            raise ImageGenerationProviderStoreError("invalid_image_provider_revision")
        for key in ("runtime_fingerprint", "model_fingerprint"):
            value = record[key]
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ImageGenerationProviderStoreError("invalid_image_provider_fingerprint")
        if type(record["enabled"]) is not bool:
            raise ImageGenerationProviderStoreError("invalid_image_provider_enabled_state")
        return dict(record)

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            if not self._path.exists():
                return []
            if self._path.is_symlink() or not self._path.is_file() or self._path.stat().st_size > 1024 * 1024:
                raise ImageGenerationProviderStoreError("unsafe_image_provider_registry")
            try:
                payload = json.loads(self._path.read_text(encoding="utf-8"))
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                raise ImageGenerationProviderStoreError("invalid_image_provider_registry") from exc
            if not isinstance(payload, dict) or payload.get("schema_version") != 1 or not isinstance(payload.get("providers"), list):
                raise ImageGenerationProviderStoreError("invalid_image_provider_registry")
            providers = [self._validate(item) for item in payload["providers"]]
            ids = [item["provider_id"] for item in providers]
            if len(ids) != len(set(ids)):
                raise ImageGenerationProviderStoreError("duplicate_image_provider_id")
            return providers

    def _save(self, providers: list[dict[str, Any]]) -> None:
        payload = json.dumps(
            {"schema_version": 1, "providers": providers},
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".image-generation-providers-", dir=self._root
        )
        try:
            os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            if self._path.is_symlink():
                raise ImageGenerationProviderStoreError("unsafe_image_provider_registry")
            os.replace(temporary_path, self._path)
            os.chmod(self._path, 0o600)
        finally:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass

    def add(self, record: dict[str, Any]) -> dict[str, Any]:
        validated = self._validate(record)
        with self._lock:
            providers = self.list()
            if any(item["provider_id"] == validated["provider_id"] for item in providers):
                raise ImageGenerationProviderStoreError("image_provider_already_exists")
            providers.append(validated)
            self._save(providers)
        return dict(validated)

    def set_enabled(self, provider_id: str, enabled: bool) -> dict[str, Any]:
        if not isinstance(provider_id, str) or not provider_id.strip() or type(enabled) is not bool:
            raise ImageGenerationProviderStoreError("invalid_image_provider_update")
        with self._lock:
            providers = self.list()
            for index, item in enumerate(providers):
                if item["provider_id"] == provider_id:
                    updated = {**item, "enabled": enabled}
                    providers[index] = updated
                    self._save(providers)
                    return dict(updated)
        raise KeyError("image_provider_not_found")

    def remove(self, provider_id: str) -> bool:
        if not isinstance(provider_id, str) or not provider_id.strip():
            raise ImageGenerationProviderStoreError("invalid_image_provider_id")
        with self._lock:
            providers = self.list()
            remaining = [item for item in providers if item["provider_id"] != provider_id]
            if len(remaining) == len(providers):
                return False
            self._save(remaining)
            return True
