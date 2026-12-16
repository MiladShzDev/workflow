"""Bounded lifecycle for ordinary Chat image assets.

Transient inputs and generated results live in process memory. Generated results
become durable only after an explicit save request from the trusted Desktop.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import secrets
import shutil
import stat
import tempfile
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, ClassVar

from agent.inference.image_input import (
    MAX_IMAGE_BYTES,
    MAX_IMAGE_DIMENSION,
    MAX_IMAGE_PIXELS,
    ImageInputError,
    validate_image_input,
)


class ChatAssetError(ValueError):
    """A Chat asset failed validation, ownership, quota, or storage policy."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class ChatAssetManager:
    """Request-bound opaque asset store with transient and saved lifetimes."""

    MAX_TRANSIENT_ENTRIES = 64
    MAX_TRANSIENT_BYTES = 16 * 1024 * 1024
    TRANSIENT_TTL_SECONDS = 15 * 60
    MAX_SAVED_ENTRIES = 256
    MAX_SAVED_BYTES = 512 * 1024 * 1024
    _ASSET_ID = re.compile(r"^ast_[A-Za-z0-9_-]{32}$")
    _MEDIA_EXTENSIONS: ClassVar[dict[str, str]] = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }

    def __init__(self, app_state_root: Path) -> None:
        self._app_state_root = Path(app_state_root)
        self._asset_root = self._app_state_root / "assets"
        self._entries: dict[str, dict[str, Any]] = {}
        self._transient_bytes = 0
        self._lock = threading.RLock()
        self._decode_lock = threading.Lock()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    @staticmethod
    def _timestamp(value: datetime) -> str:
        return value.isoformat(timespec="seconds")

    @staticmethod
    def _write_private_file(path: Path, payload: bytes) -> None:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        descriptor = os.open(path, flags, 0o600)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            try:
                os.close(descriptor)
            except OSError:
                pass
            raise

    @staticmethod
    def _decode_bounded(image: bytes, media_type: str) -> tuple[int, int]:
        """Fully decode one frame only after enforcing the pixel budget."""
        try:
            from PIL import Image, UnidentifiedImageError
        except ImportError as exc:
            raise ChatAssetError("image_decoder_unavailable") from exc

        expected_format = {
            "image/jpeg": "JPEG",
            "image/png": "PNG",
            "image/webp": "WEBP",
        }[media_type]
        try:
            with Image.open(io.BytesIO(image), formats=[expected_format]) as decoded:
                width, height = decoded.size
                if (
                    width <= 0
                    or height <= 0
                    or width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or width * height > MAX_IMAGE_PIXELS
                ):
                    raise ChatAssetError("image_dimensions_out_of_bounds")
                if getattr(decoded, "n_frames", 1) != 1:
                    raise ChatAssetError("animated_images_not_supported")
                decoded.load()
                return width, height
        except ChatAssetError:
            raise
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
            raise ChatAssetError("invalid_image_data") from exc

    def _new_asset_id(self) -> str:
        return "ast_" + secrets.token_urlsafe(24)

    def _purge_expired_locked(self, now_monotonic: float) -> int:
        expired = [
            asset_id
            for asset_id, item in self._entries.items()
            if item["expires_at_monotonic"] <= now_monotonic
        ]
        for asset_id in expired:
            item = self._entries.pop(asset_id)
            self._transient_bytes -= len(item["image"])
        return len(expired)

    def cleanup_expired(self) -> int:
        with self._lock:
            return self._purge_expired_locked(time.monotonic())

    def clear_request(
        self,
        request_id: str,
        conversation_id: str | None = None,
        *,
        purpose: str | None = None,
        capture_generation: int | None = None,
    ) -> int:
        """Release selected transient assets for a request or capture generation."""
        identities = (
            (request_id,) if conversation_id is None else (request_id, conversation_id)
        )
        if purpose is not None and (
            not isinstance(purpose, str) or purpose not in {"input", "generated"}
        ):
            raise ChatAssetError("invalid_asset_purpose")
        if capture_generation is not None and (
            isinstance(capture_generation, bool)
            or not isinstance(capture_generation, int)
            or capture_generation < 1
            or purpose != "generated"
        ):
            raise ChatAssetError("invalid_capture_generation")
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 128
            for value in identities
        ):
            raise ChatAssetError("invalid_asset_ownership")
        with self._lock:
            self._purge_expired_locked(time.monotonic())
            owned = [
                asset_id
                for asset_id, item in self._entries.items()
                if item["metadata"]["request_id"] == request_id
                and (
                    conversation_id is None
                    or item["metadata"]["conversation_id"] == conversation_id
                )
                and (purpose is None or item["metadata"]["purpose"] == purpose)
                and (
                    capture_generation is None
                    or item["metadata"].get("capture_generation") == capture_generation
                )
            ]
            for asset_id in owned:
                item = self._entries.pop(asset_id)
                self._transient_bytes -= len(item["image"])
            return len(owned)

    def close(self) -> None:
        """Release all transient image bytes when the owning app shuts down."""
        with self._lock:
            self._entries.clear()
            self._transient_bytes = 0

    def create_transient(
        self,
        image: bytes,
        media_type: str,
        *,
        purpose: str = "input",
        source_asset_id: str | None = None,
        request_id: str,
        conversation_id: str,
        capture_generation: int | None = None,
    ) -> dict[str, Any]:
        if not isinstance(purpose, str) or purpose not in {"input", "generated"}:
            raise ChatAssetError("invalid_asset_purpose")
        if capture_generation is not None and (
            isinstance(capture_generation, bool)
            or not isinstance(capture_generation, int)
            or capture_generation < 1
            or purpose != "generated"
        ):
            raise ChatAssetError("invalid_capture_generation")
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 128
            for value in (request_id, conversation_id)
        ):
            raise ChatAssetError("invalid_asset_ownership")
        try:
            validated, normalized_media_type = validate_image_input(image, media_type)
        except ImageInputError as exc:
            raise ChatAssetError(str(exc)) from exc

        with self._lock:
            self._purge_expired_locked(time.monotonic())
            if len(self._entries) >= self.MAX_TRANSIENT_ENTRIES:
                raise ChatAssetError("transient_asset_entry_quota_exceeded")
            if self._transient_bytes + len(validated) > self.MAX_TRANSIENT_BYTES:
                raise ChatAssetError("transient_asset_byte_quota_exceeded")

        with self._decode_lock:
            dimensions = self._decode_bounded(validated, normalized_media_type)

        with self._lock:
            self._purge_expired_locked(time.monotonic())
            if len(self._entries) >= self.MAX_TRANSIENT_ENTRIES:
                raise ChatAssetError("transient_asset_entry_quota_exceeded")
            if self._transient_bytes + len(validated) > self.MAX_TRANSIENT_BYTES:
                raise ChatAssetError("transient_asset_byte_quota_exceeded")

            source_metadata = None
            if source_asset_id is not None:
                source_metadata = self._metadata_locked(source_asset_id)
                if source_metadata is None:
                    raise ChatAssetError("source_asset_not_found")
                if purpose != "generated":
                    raise ChatAssetError("asset_lineage_requires_generated_output")
                if source_metadata.get("saved") is not True and (
                    source_metadata.get("request_id") != request_id
                    or source_metadata.get("conversation_id") != conversation_id
                ):
                    raise ChatAssetError("source_asset_ownership_mismatch")

            now = self._now()
            expires = now + timedelta(seconds=self.TRANSIENT_TTL_SECONDS)
            asset_id = self._new_asset_id()
            metadata = {
                "asset_id": asset_id,
                "purpose": purpose,
                "media_type": normalized_media_type,
                "size_bytes": len(validated),
                "sha256": hashlib.sha256(validated).hexdigest(),
                "width": None,
                "height": None,
                "created_at": self._timestamp(now),
                "expires_at": self._timestamp(expires),
                "saved": False,
                "source_asset_id": source_asset_id,
                "request_id": request_id,
                "conversation_id": conversation_id,
            }
            if capture_generation is not None:
                metadata["capture_generation"] = capture_generation
            # The original encoded bytes are retained only after full bounded raster decoding.
            metadata["width"], metadata["height"] = dimensions
            self._entries[asset_id] = {
                "image": bytes(validated),
                "metadata": metadata,
                "expires_at_monotonic": time.monotonic() + self.TRANSIENT_TTL_SECONDS,
            }
            self._transient_bytes += len(validated)
            return dict(metadata)

    def _safe_asset_root(self, *, create: bool, missing_ok: bool = False) -> Path:
        root = self._app_state_root
        try:
            if not root.is_absolute():
                raise ChatAssetError("unsafe_asset_storage_root")
            if root.is_symlink():
                raise ChatAssetError("unsafe_asset_storage_root")
            if not root.exists():
                raise ChatAssetError("asset_storage_not_configured")
            # macOS commonly exposes temporary and user directories through
            # symlinked ancestors (for example /var -> /private/var). Reject a
            # symlink at the configured root itself, but compare its resolved
            # location with the resolved parent rather than the lexical path.
            resolved_parent = root.parent.resolve(strict=True)
            resolved_root = root.resolve(strict=True)
            if (
                resolved_root != resolved_parent / root.name
                or not resolved_root.is_dir()
            ):
                raise ChatAssetError("unsafe_asset_storage_root")
            if self._asset_root.is_symlink():
                raise ChatAssetError("unsafe_asset_storage_directory")
            if not self._asset_root.exists():
                if not create:
                    if missing_ok:
                        return resolved_root / "assets"
                    raise ChatAssetError("asset_storage_not_configured")
                self._asset_root.mkdir(mode=0o700)
            info = self._asset_root.lstat()
            if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
                raise ChatAssetError("unsafe_asset_storage_directory")
            resolved_assets = self._asset_root.resolve(strict=True)
            if resolved_assets.parent != resolved_root:
                raise ChatAssetError("unsafe_asset_storage_directory")
            if os.name != "nt":
                os.chmod(resolved_assets, 0o700)
            return resolved_assets
        except ChatAssetError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ChatAssetError("asset_storage_unavailable") from exc

    def _read_saved_metadata_locked(self, asset_id: str) -> dict[str, Any] | None:
        if not isinstance(asset_id, str) or not self._ASSET_ID.fullmatch(asset_id):
            return None
        try:
            root = self._safe_asset_root(create=False)
            directory = root / asset_id
            if directory.is_symlink() or not directory.is_dir():
                return None
            if directory.resolve(strict=True).parent != root:
                return None
            manifest = directory / "manifest.json"
            image_path = directory / "image.bin"
            if (
                manifest.is_symlink()
                or image_path.is_symlink()
                or not manifest.is_file()
                or not image_path.is_file()
                or manifest.stat().st_size > 8192
                or not 1 <= image_path.stat().st_size <= MAX_IMAGE_BYTES
            ):
                return None
            data = json.loads(manifest.read_text(encoding="utf-8"))
            required = {
                "asset_id",
                "purpose",
                "media_type",
                "size_bytes",
                "sha256",
                "width",
                "height",
                "created_at",
                "saved_at",
                "source_asset_id",
                "request_id",
                "conversation_id",
            }
            if (
                not isinstance(data, dict)
                or set(data) != required
                or data.get("asset_id") != asset_id
                or data.get("purpose") != "generated"
                or data.get("size_bytes") != image_path.stat().st_size
            ):
                return None
            if (
                type(data.get("size_bytes")) is not int
                or not 1 <= data["size_bytes"] <= MAX_IMAGE_BYTES
                or type(data.get("width")) is not int
                or not 1 <= data["width"] <= MAX_IMAGE_DIMENSION
                or type(data.get("height")) is not int
                or not 1 <= data["height"] <= MAX_IMAGE_DIMENSION
                or data["width"] * data["height"] > MAX_IMAGE_PIXELS
                or data.get("media_type") not in self._MEDIA_EXTENSIONS
                or not isinstance(data.get("sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", data["sha256"])
                or not isinstance(data.get("created_at"), str)
                or not isinstance(data.get("saved_at"), str)
                or (
                    data.get("source_asset_id") is not None
                    and (
                        not isinstance(data["source_asset_id"], str)
                        or not self._ASSET_ID.fullmatch(data["source_asset_id"])
                    )
                )
            ):
                return None
            if any(
                not isinstance(data.get(key), str)
                or not data[key].strip()
                or len(data[key]) > 128
                for key in ("request_id", "conversation_id")
            ):
                return None
            return {**data, "saved": True}
        except (
            OSError,
            RuntimeError,
            ValueError,
            TypeError,
            json.JSONDecodeError,
            ChatAssetError,
        ):
            return None

    def _metadata_locked(self, asset_id: str) -> dict[str, Any] | None:
        if not isinstance(asset_id, str) or not self._ASSET_ID.fullmatch(asset_id):
            return None
        item = self._entries.get(asset_id)
        if item is not None:
            return dict(item["metadata"])
        return self._read_saved_metadata_locked(asset_id)

    def _require_transient_owner(
        self,
        metadata: dict[str, Any],
        request_id: str | None,
        conversation_id: str | None,
    ) -> None:
        if metadata.get("saved") is True:
            return
        if (
            not isinstance(request_id, str)
            or not isinstance(conversation_id, str)
            or metadata.get("request_id") != request_id
            or metadata.get("conversation_id") != conversation_id
        ):
            raise ChatAssetError("asset_not_found")

    def get_metadata(
        self,
        asset_id: str,
        *,
        request_id: str | None = None,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self._purge_expired_locked(time.monotonic())
            metadata = self._metadata_locked(asset_id)
            if metadata is None:
                raise ChatAssetError("asset_not_found")
            self._require_transient_owner(metadata, request_id, conversation_id)
            return metadata

    def get_bytes(
        self,
        asset_id: str,
        *,
        request_id: str | None = None,
        conversation_id: str | None = None,
    ) -> tuple[bytes, str]:
        with self._lock:
            self._purge_expired_locked(time.monotonic())
            item = self._entries.get(asset_id) if isinstance(asset_id, str) else None
            if item is not None:
                self._require_transient_owner(
                    item["metadata"], request_id, conversation_id
                )
                return bytes(item["image"]), str(item["metadata"]["media_type"])
            metadata = self._read_saved_metadata_locked(asset_id)
            if metadata is None:
                raise ChatAssetError("asset_not_found")
            root = self._safe_asset_root(create=False)
            image_path = root / asset_id / "image.bin"
            try:
                image = image_path.read_bytes()
            except OSError as exc:
                raise ChatAssetError("asset_read_failed") from exc
            if (
                len(image) != metadata["size_bytes"]
                or hashlib.sha256(image).hexdigest() != metadata["sha256"]
            ):
                raise ChatAssetError("saved_asset_integrity_failed")
            try:
                validate_image_input(image, metadata["media_type"])
                with self._decode_lock:
                    dimensions = self._decode_bounded(image, metadata["media_type"])
            except (ImageInputError, ChatAssetError) as exc:
                raise ChatAssetError("saved_asset_integrity_failed") from exc
            if dimensions != (metadata["width"], metadata["height"]):
                raise ChatAssetError("saved_asset_integrity_failed")
            return image, str(metadata["media_type"])

    def _cleanup_staging_locked(self, root: Path) -> None:
        """Remove only unpublished direct-child staging directories after a crash."""
        try:
            with os.scandir(root) as entries:
                for entry in entries:
                    if not entry.name.startswith(".tmp-"):
                        continue
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                        continue
                    staging = Path(entry.path)
                    if staging.resolve(strict=True).parent == root:
                        shutil.rmtree(staging)
        except OSError as exc:
            raise ChatAssetError("asset_storage_cleanup_failed") from exc

    def _saved_inventory_locked(self, root: Path) -> tuple[int, int]:
        self._cleanup_staging_locked(root)
        count = total_bytes = 0
        try:
            with os.scandir(root) as entries:
                for entry in entries:
                    if entry.name.startswith(".tmp-"):
                        continue
                    if not self._ASSET_ID.fullmatch(entry.name):
                        continue
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                        raise ChatAssetError("unsafe_asset_storage_entry")
                    metadata = self._read_saved_metadata_locked(entry.name)
                    if metadata is None:
                        raise ChatAssetError("saved_asset_manifest_invalid")
                    count += 1
                    total_bytes += (root / entry.name / "image.bin").stat().st_size
        except ChatAssetError:
            raise
        except OSError as exc:
            raise ChatAssetError("asset_storage_unavailable") from exc
        return count, total_bytes

    def save_generated(
        self, asset_id: str, *, request_id: str, conversation_id: str
    ) -> dict[str, Any]:
        with self._lock:
            self._purge_expired_locked(time.monotonic())
            if not isinstance(asset_id, str) or not self._ASSET_ID.fullmatch(asset_id):
                raise ChatAssetError("invalid_asset_id")
            item = self._entries.get(asset_id)
            if item is None:
                saved = self._read_saved_metadata_locked(asset_id)
                if saved is None:
                    raise ChatAssetError("asset_not_found")
                return {**saved, "saved": True}
            metadata = item["metadata"]
            self._require_transient_owner(metadata, request_id, conversation_id)
            if metadata["purpose"] != "generated":
                raise ChatAssetError("only_generated_assets_can_be_saved")
            root = self._safe_asset_root(create=True)
            count, total_bytes = self._saved_inventory_locked(root)
            image = bytes(item["image"])
            if count >= self.MAX_SAVED_ENTRIES:
                raise ChatAssetError("saved_asset_entry_quota_exceeded")
            if total_bytes + len(image) > self.MAX_SAVED_BYTES:
                raise ChatAssetError("saved_asset_byte_quota_exceeded")

            final_directory = root / asset_id
            if final_directory.exists() or final_directory.is_symlink():
                raise ChatAssetError("asset_already_exists")
            now = self._timestamp(self._now())
            manifest = {
                "asset_id": asset_id,
                "purpose": "generated",
                "media_type": metadata["media_type"],
                "size_bytes": len(image),
                "sha256": metadata["sha256"],
                "width": metadata["width"],
                "height": metadata["height"],
                "created_at": metadata["created_at"],
                "saved_at": now,
                "source_asset_id": metadata["source_asset_id"],
                "request_id": metadata["request_id"],
                "conversation_id": metadata["conversation_id"],
            }
            staging_directory = Path(tempfile.mkdtemp(prefix=".tmp-", dir=root))
            published = False
            try:
                if os.name != "nt":
                    os.chmod(staging_directory, 0o700)
                self._write_private_file(staging_directory / "image.bin", image)
                self._write_private_file(
                    staging_directory / "manifest.json",
                    json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode(
                        "utf-8"
                    ),
                )
                if os.name != "nt":
                    directory_fd = os.open(staging_directory, os.O_RDONLY)
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
                if final_directory.exists() or final_directory.is_symlink():
                    raise ChatAssetError("asset_already_exists")
                os.rename(staging_directory, final_directory)
                published = True
                if os.name != "nt":
                    root_fd = os.open(root, os.O_RDONLY)
                    try:
                        os.fsync(root_fd)
                    finally:
                        os.close(root_fd)
            except Exception as exc:
                if published:
                    shutil.rmtree(final_directory, ignore_errors=True)
                if staging_directory.exists():
                    shutil.rmtree(staging_directory, ignore_errors=True)
                if isinstance(exc, ChatAssetError):
                    raise
                raise ChatAssetError("asset_persistence_failed") from exc

            self._entries.pop(asset_id, None)
            self._transient_bytes -= len(image)
            return {**manifest, "saved": True}

    def list_saved(self) -> list[dict[str, Any]]:
        with self._lock:
            root = self._safe_asset_root(create=False, missing_ok=True)
            try:
                info = root.lstat()
            except FileNotFoundError:
                return []
            except OSError as exc:
                raise ChatAssetError("asset_storage_unavailable") from exc
            if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
                raise ChatAssetError("unsafe_asset_storage_directory")
            resolved_root = root.resolve(strict=True)
            resolved_app_state = self._app_state_root.resolve(strict=True)
            if resolved_root.parent != resolved_app_state:
                raise ChatAssetError("unsafe_asset_storage_directory")
            root = resolved_root
            self._cleanup_staging_locked(root)
            result = []
            with os.scandir(root) as entries:
                for entry in sorted(entries, key=lambda item: item.name):
                    if not self._ASSET_ID.fullmatch(entry.name):
                        continue
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                        raise ChatAssetError("unsafe_asset_storage_entry")
                    metadata = self._read_saved_metadata_locked(entry.name)
                    if metadata is None:
                        raise ChatAssetError("saved_asset_manifest_invalid")
                    result.append(metadata)
            return result

    def delete_transient(
        self, asset_id: str, *, request_id: str, conversation_id: str
    ) -> bool:
        """Release one transient asset owned by the specified request."""
        with self._lock:
            self._purge_expired_locked(time.monotonic())
            item = self._entries.get(asset_id)
            if item is None:
                return False
            self._require_transient_owner(item["metadata"], request_id, conversation_id)
            self._entries.pop(asset_id)
            self._transient_bytes -= len(item["image"])
            return True

    def delete(
        self,
        asset_id: str,
        *,
        request_id: str | None = None,
        conversation_id: str | None = None,
    ) -> None:
        with self._lock:
            self._purge_expired_locked(time.monotonic())
            if not isinstance(asset_id, str) or not self._ASSET_ID.fullmatch(asset_id):
                raise ChatAssetError("invalid_asset_id")
            item = self._entries.get(asset_id)
            if item is not None:
                self._require_transient_owner(
                    item["metadata"], request_id, conversation_id
                )
                self._entries.pop(asset_id)
                self._transient_bytes -= len(item["image"])
                return
            root = self._safe_asset_root(create=False)
            directory = root / asset_id
            if directory.is_symlink() or not directory.is_dir():
                raise ChatAssetError("asset_not_found")
            if directory.resolve(strict=True).parent != root:
                raise ChatAssetError("unsafe_asset_storage_entry")
            shutil.rmtree(directory)


_SHARED_MANAGER_LOCK = threading.Lock()


def get_shared_chat_asset_manager() -> ChatAssetManager:
    """Return the single process-owned ChatAssetManager shared by all ingress paths."""
    from core.agent_container import container

    manager = getattr(container, "chat_asset_manager", None)
    if isinstance(manager, ChatAssetManager):
        return manager
    with _SHARED_MANAGER_LOCK:
        manager = getattr(container, "chat_asset_manager", None)
        if isinstance(manager, ChatAssetManager):
            return manager
        from agent.inference.managed_storage import ManagedInferenceStorage

        storage = ManagedInferenceStorage.from_environment()
        manager = ChatAssetManager(storage.app_state_root)
        container.chat_asset_manager = manager
        return manager
