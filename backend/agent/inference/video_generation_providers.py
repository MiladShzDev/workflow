"""Registry and component discovery for local video-generation Providers.

Records hold opaque model identities only. Model files are never moved,
modified or deleted by Provider operations.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from threading import RLock
from typing import Any

COMPONENT_DIRECTORY = "video-components"
RUNTIME_ID = "stable-diffusion.cpp"

_SUPPORTED_MODEL = re.compile(r"wan[-_ ]?2[._]2.*ti2v", re.IGNORECASE)
_COMPONENTS = {
    "vae": re.compile(r"wan[-_ ]?2[._]2.*vae.*\.(safetensors|gguf)$", re.IGNORECASE),
    "text_encoder": re.compile(r"umt5.*\.(safetensors|gguf)$", re.IGNORECASE),
}
_PROVIDER_ID = re.compile(r"sdcpp-video-[0-9a-f]{24}")


class VideoGenerationProviderError(RuntimeError):
    """The video Provider registry is invalid or unsafe."""


def is_supported_video_model(model_id: str) -> bool:
    """Only the family the stable-diffusion.cpp driver was written for."""
    return _SUPPORTED_MODEL.search(model_id) is not None


def provider_id_for(model_id: str) -> str:
    return "sdcpp-video-" + hashlib.sha256(model_id.encode("utf-8")).hexdigest()[:24]


def find_components(model_root: Path) -> dict[str, Path | None]:
    """Locate the VAE and text encoder among downloaded files.

    Looks in the component folder and in completed model packages, where a VAE
    shipped with the model repository is stored.
    """
    found: dict[str, Path | None] = dict.fromkeys(_COMPONENTS)
    if not model_root.is_dir():
        return found
    folders = [model_root / COMPONENT_DIRECTORY, *sorted(
        item for item in model_root.iterdir()
        if (item / ".myagent-package-complete.json").is_file()
    )]
    for folder in folders:
        if folder.is_symlink() or not folder.is_dir():
            continue
        for item in sorted(folder.rglob("*"), key=lambda path: path.name.casefold()):
            if item.is_symlink() or not item.is_file():
                continue
            for name, pattern in _COMPONENTS.items():
                if found[name] is None and pattern.search(item.name):
                    found[name] = item
    return found


class VideoGenerationProviderStore:
    FILE_NAME = "video-generation-providers.json"

    def __init__(self, app_state_root: Path) -> None:
        root = Path(app_state_root)
        if root.is_symlink() or not root.is_absolute() or not root.is_dir():
            raise VideoGenerationProviderError("unsafe_application_state_root")
        self._root = root.resolve(strict=True)
        self._path = self._root / self.FILE_NAME
        self._lock = RLock()

    @staticmethod
    def _validate(record: Any) -> dict[str, Any]:
        if (
            not isinstance(record, dict)
            or set(record) != {"provider_id", "model_id", "display_name", "enabled"}
            or type(record["enabled"]) is not bool
            or any(
                not isinstance(record[key], str)
                or not record[key].strip()
                or len(record[key]) > 512
                or "\x00" in record[key]
                for key in ("provider_id", "model_id", "display_name")
            )
            or not _PROVIDER_ID.fullmatch(record["provider_id"])
        ):
            raise VideoGenerationProviderError("invalid_video_provider_record")
        return dict(record)

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            if not self._path.exists():
                return []
            if self._path.is_symlink() or self._path.stat().st_size > 1024 * 1024:
                raise VideoGenerationProviderError("unsafe_video_provider_registry")
            try:
                payload = json.loads(self._path.read_text(encoding="utf-8"))
                providers = payload["providers"]
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise VideoGenerationProviderError("invalid_video_provider_registry") from exc
            if not isinstance(providers, list):
                raise VideoGenerationProviderError("invalid_video_provider_registry")
            return [self._validate(item) for item in providers]

    def _save(self, providers: list[dict[str, Any]]) -> None:
        descriptor, temporary = tempfile.mkstemp(prefix=".video-providers-", dir=self._root)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump({"schema_version": 1, "providers": providers}, stream)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self._path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def add(self, model_id: str, display_name: str) -> dict[str, Any]:
        record = self._validate({
            "provider_id": provider_id_for(model_id),
            "model_id": model_id,
            "display_name": display_name,
            "enabled": True,
        })
        with self._lock:
            others = [p for p in self.list() if p["provider_id"] != record["provider_id"]]
            self._save([*others, record])
        return record

    def set_enabled(self, provider_id: str, enabled: bool) -> dict[str, Any] | None:
        with self._lock:
            providers = self.list()
            for provider in providers:
                if provider["provider_id"] == provider_id:
                    provider["enabled"] = enabled
                    self._save(providers)
                    return provider
        return None

    def remove(self, provider_id: str) -> bool:
        with self._lock:
            providers = self.list()
            kept = [p for p in providers if p["provider_id"] != provider_id]
            if len(kept) == len(providers):
                return False
            self._save(kept)
        return True
