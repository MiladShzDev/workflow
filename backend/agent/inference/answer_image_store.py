"""Durable, conversation-owned storage for images shown in WebView Provider answers.

The trusted Desktop bridge downloads each image inside the Provider WebView (so
login-protected URLs work) and uploads the bytes here. The conversation
transcript then references only opaque local IDs; Provider URLs are never
stored. Images are bounded in type, pixels, count and bytes, and are removed
together with their conversation.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import shutil
import stat
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agent.inference.chat_asset_manager import ChatAssetError, ChatAssetManager
from agent.inference.image_input import MAX_IMAGE_BYTES

MAX_IMAGES_PER_REQUEST = 12
MAX_IMAGES_PER_CONVERSATION = 96
MAX_BYTES_PER_CONVERSATION = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
MAX_TOTAL_ENTRIES = 4096
ANSWER_IMAGE_ID = re.compile(r"^ans_[A-Za-z0-9_-]{32}$")
_ID_PART = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


class AnswerImageStore:
    """Filesystem store: ``<root>/answer_images/<conversation>/<id>.<ext>`` + ``<id>.json``."""

    def __init__(self, app_state_root: Path) -> None:
        self._app_state_root = Path(app_state_root)
        self._root = self._app_state_root / "answer_images"
        self._lock = threading.RLock()

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _check_part(value: Any, code: str) -> str:
        if not isinstance(value, str) or not _ID_PART.fullmatch(value):
            raise ChatAssetError(code)
        return value

    def _ensure_root(self) -> Path:
        base = self._app_state_root
        if not base.is_absolute() or base.is_symlink() or not base.is_dir():
            raise ChatAssetError("asset_storage_not_configured")
        if self._root.is_symlink():
            raise ChatAssetError("unsafe_asset_storage_directory")
        if not self._root.exists():
            self._root.mkdir(mode=0o700)
        info = self._root.lstat()
        if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
            raise ChatAssetError("unsafe_asset_storage_directory")
        return self._root

    def _conversation_dir(self, conversation_id: str, *, create: bool) -> Path | None:
        root = self._ensure_root()
        directory = root / conversation_id
        if directory.is_symlink():
            raise ChatAssetError("unsafe_asset_storage_entry")
        if not directory.exists():
            if not create:
                return None
            directory.mkdir(mode=0o700)
        if not directory.is_dir() or directory.resolve(strict=True).parent != root.resolve(strict=True):
            raise ChatAssetError("unsafe_asset_storage_entry")
        return directory

    @staticmethod
    def _usage(directory: Path | None) -> tuple[int, int]:
        if directory is None or not directory.exists():
            return 0, 0
        count = total = 0
        for entry in directory.iterdir():
            if entry.suffix == ".json":
                continue
            if entry.is_file() and not entry.is_symlink():
                count += 1
                total += entry.stat().st_size
        return count, total

    def _global_usage(self, root: Path) -> tuple[int, int]:
        count = total = 0
        for conversation in root.iterdir():
            if conversation.is_dir() and not conversation.is_symlink():
                c, t = self._usage(conversation)
                count += c
                total += t
        return count, total

    # -- public API --------------------------------------------------------
    def create(
        self,
        image: bytes,
        media_type: str,
        *,
        conversation_id: str,
        request_id: str,
    ) -> dict[str, Any]:
        conversation_id = self._check_part(conversation_id, "invalid_asset_ownership")
        request_id = self._check_part(request_id, "invalid_asset_ownership")
        if media_type not in _EXTENSIONS:
            raise ChatAssetError("unsupported_image_media_type")
        if not isinstance(image, bytes) or not 1 <= len(image) <= MAX_IMAGE_BYTES:
            raise ChatAssetError("image_size_out_of_bounds")
        width, height = ChatAssetManager._decode_bounded(image, media_type)
        with self._lock:
            root = self._ensure_root()
            directory = self._conversation_dir(conversation_id, create=True)
            assert directory is not None
            count, total = self._usage(directory)
            if (
                count + 1 > MAX_IMAGES_PER_CONVERSATION
                or total + len(image) > MAX_BYTES_PER_CONVERSATION
            ):
                raise ChatAssetError("answer_image_conversation_quota_exceeded")
            global_count, global_total = self._global_usage(root)
            if (
                global_count + 1 > MAX_TOTAL_ENTRIES
                or global_total + len(image) > MAX_TOTAL_BYTES
            ):
                raise ChatAssetError("answer_image_storage_quota_exceeded")
            asset_id = "ans_" + secrets.token_urlsafe(24)
            metadata = {
                "asset_id": asset_id,
                "conversation_id": conversation_id,
                "request_id": request_id,
                "media_type": media_type,
                "size_bytes": len(image),
                "sha256": hashlib.sha256(image).hexdigest(),
                "width": width,
                "height": height,
                "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            data_path = directory / (asset_id + _EXTENSIONS[media_type])
            meta_path = directory / (asset_id + ".json")
            try:
                ChatAssetManager._write_private_file(data_path, image)
                ChatAssetManager._write_private_file(
                    meta_path, json.dumps(metadata, sort_keys=True).encode("utf-8")
                )
            except OSError as exc:
                for path in (data_path, meta_path):
                    path.unlink(missing_ok=True)
                raise ChatAssetError("asset_persistence_failed") from exc
            return metadata

    def _read_metadata(self, directory: Path, asset_id: str) -> dict[str, Any]:
        if not isinstance(asset_id, str) or not ANSWER_IMAGE_ID.fullmatch(asset_id):
            raise ChatAssetError("asset_not_found")
        meta_path = directory / (asset_id + ".json")
        if meta_path.is_symlink() or not meta_path.is_file():
            raise ChatAssetError("asset_not_found")
        try:
            data = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ChatAssetError("asset_read_failed") from exc
        if (
            not isinstance(data, dict)
            or data.get("asset_id") != asset_id
            or data.get("media_type") not in _EXTENSIONS
        ):
            raise ChatAssetError("asset_read_failed")
        return data

    def get_bytes(self, asset_id: str, *, conversation_id: str) -> tuple[bytes, str, dict[str, Any]]:
        conversation_id = self._check_part(conversation_id, "invalid_asset_ownership")
        with self._lock:
            directory = self._conversation_dir(conversation_id, create=False)
            if directory is None:
                raise ChatAssetError("asset_not_found")
            metadata = self._read_metadata(directory, asset_id)
            if metadata.get("conversation_id") != conversation_id:
                raise ChatAssetError("asset_not_found")
            data_path = directory / (asset_id + _EXTENSIONS[metadata["media_type"]])
            if data_path.is_symlink() or not data_path.is_file():
                raise ChatAssetError("asset_not_found")
            try:
                image = data_path.read_bytes()
            except OSError as exc:
                raise ChatAssetError("asset_read_failed") from exc
            if hashlib.sha256(image).hexdigest() != metadata.get("sha256"):
                raise ChatAssetError("saved_asset_integrity_failed")
            return image, metadata["media_type"], metadata

    def delete_conversation(self, conversation_id: str) -> int:
        """Remove every answer image owned by one conversation."""
        conversation_id = self._check_part(conversation_id, "invalid_asset_ownership")
        with self._lock:
            try:
                directory = self._conversation_dir(conversation_id, create=False)
            except ChatAssetError as exc:
                if exc.code == "asset_storage_not_configured":
                    return 0
                raise
            if directory is None:
                return 0
            count, _ = self._usage(directory)
            shutil.rmtree(directory)
            return count


_SHARED_LOCK = threading.Lock()


def get_shared_answer_image_store() -> AnswerImageStore:
    from core.agent_container import container

    store = getattr(container, "answer_image_store", None)
    if isinstance(store, AnswerImageStore):
        return store
    with _SHARED_LOCK:
        store = getattr(container, "answer_image_store", None)
        if isinstance(store, AnswerImageStore):
            return store
        from agent.inference.managed_storage import ManagedInferenceStorage

        store = AnswerImageStore(ManagedInferenceStorage.from_environment().app_state_root)
        container.answer_image_store = store
        return store


__all__ = [
    "ANSWER_IMAGE_ID",
    "MAX_IMAGES_PER_REQUEST",
    "AnswerImageStore",
    "ChatAssetError",
    "get_shared_answer_image_store",
]
