"""Securely import one local GGUF model into the managed model store."""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import tempfile
from collections.abc import AsyncIterable
from pathlib import Path

from agent.inference.gguf_parser import GGUFMetadataParser, GGUFParseError

_MAX_MODEL_BYTES = 8 * 1024**3
_FILENAME_PATTERN = re.compile(r"^[^/\\:\x00-\x1f\x7f]{1,200}\.gguf$", re.IGNORECASE)


class LocalGGUFImportError(RuntimeError):
    """A local GGUF import failed a validation or storage policy."""

    def __init__(self, code: str, status_code: int = 422):
        super().__init__(code)
        self.code = code
        self.status_code = status_code


class LocalGGUFModelImporter:
    """Stream, inspect, and atomically publish a user-selected GGUF file."""

    def __init__(self, *, max_model_bytes: int = _MAX_MODEL_BYTES):
        if isinstance(max_model_bytes, bool) or not isinstance(max_model_bytes, int) or not 1 <= max_model_bytes <= _MAX_MODEL_BYTES:
            raise ValueError("invalid_max_model_bytes")
        self.max_model_bytes = max_model_bytes

    @staticmethod
    def _validate_filename(filename: object) -> str:
        if (
            not isinstance(filename, str)
            or not filename
            or filename in {".", ".."}
            or filename != filename.strip()
            or not _FILENAME_PATTERN.fullmatch(filename)
            or Path(filename).name != filename
        ):
            raise LocalGGUFImportError("invalid_model_filename")
        return filename

    async def import_stream(
        self,
        chunks: AsyncIterable[bytes],
        *,
        filename: str,
        model_store_root: str | Path,
        content_length: int | None = None,
    ) -> dict[str, object]:
        filename = self._validate_filename(filename)
        if content_length is not None and (isinstance(content_length, bool) or not isinstance(content_length, int) or content_length < 1):
            raise LocalGGUFImportError("invalid_content_length")
        if content_length is not None and content_length > self.max_model_bytes:
            raise LocalGGUFImportError("model_file_too_large", 413)

        try:
            root = Path(model_store_root)
            if root.is_symlink() or not root.is_dir():
                raise LocalGGUFImportError("model_store_not_ready", 503)
            resolved_root = root.resolve(strict=True)
            if resolved_root != root:
                raise LocalGGUFImportError("unsafe_model_store_root", 503)
            destination = resolved_root / filename
            if destination.exists() or destination.is_symlink():
                raise LocalGGUFImportError("model_already_exists", 409)

            fd, temporary_name = tempfile.mkstemp(prefix=".myagent-import-", suffix=".partial.gguf", dir=str(resolved_root))
            temporary_path = Path(temporary_name)
            digest = hashlib.sha256()
            received = 0
            try:
                with os.fdopen(fd, "wb") as handle:
                    os.chmod(temporary_path, 0o600)
                    async for chunk in chunks:
                        if not isinstance(chunk, bytes):
                            raise LocalGGUFImportError("invalid_upload_stream")
                        if not chunk:
                            continue
                        received += len(chunk)
                        if received > self.max_model_bytes:
                            raise LocalGGUFImportError("model_file_too_large", 413)
                        if content_length is not None and received > content_length:
                            raise LocalGGUFImportError("content_length_mismatch")
                        digest.update(chunk)
                        await asyncio.to_thread(handle.write, chunk)
                    if received < 1:
                        raise LocalGGUFImportError("empty_model_file")
                    if content_length is not None and received != content_length:
                        raise LocalGGUFImportError("content_length_mismatch")
                    await asyncio.to_thread(handle.flush)
                    await asyncio.to_thread(os.fsync, handle.fileno())

                try:
                    metadata = await asyncio.to_thread(GGUFMetadataParser().parse, temporary_path)
                except (GGUFParseError, OSError, ValueError) as exc:
                    raise LocalGGUFImportError("invalid_gguf_file") from exc

                if destination.exists() or destination.is_symlink():
                    raise LocalGGUFImportError("model_already_exists", 409)
                try:
                    os.link(temporary_path, destination)
                except FileExistsError as exc:
                    raise LocalGGUFImportError("model_already_exists", 409) from exc
                os.chmod(destination, 0o600)
                temporary_path.unlink(missing_ok=True)
                return {
                    "status": "imported_and_inspected",
                    "model": {
                        "model_id": destination.name,
                        "path": str(destination),
                        "size_bytes": received,
                        "sha256": digest.hexdigest(),
                        "source_kind": "local_file",
                        "format": "gguf",
                        "metadata": {
                            "version": metadata.version,
                            "tensor_count": metadata.tensor_count,
                            "metadata_kv_count": metadata.metadata_kv_count,
                            "architecture": metadata.architecture,
                            "model_name": metadata.model_name,
                            "context_length": metadata.context_length,
                            "block_count": metadata.block_count,
                            "embedding_length": metadata.embedding_length,
                        },
                    },
                    "generation_enabled": False,
                    "model_loaded": False,
                    "source_file_deleted": False,
                }
            finally:
                temporary_path.unlink(missing_ok=True)
        except LocalGGUFImportError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise LocalGGUFImportError("model_import_failed", 500) from exc
