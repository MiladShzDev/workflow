"""Bounded GGUF metadata parser; never loads tensor payloads or model runtimes."""

from __future__ import annotations

import hashlib
import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, ClassVar


@dataclass(frozen=True, slots=True)
class GGUFChatTemplate:
    path: str
    version: int
    template: str
    sha256: str
    utf8_bytes: int


@dataclass(frozen=True, slots=True)
class GGUFTokenizerSample:
    path: str
    version: int
    tokenizer_model: str | None
    vocab_count: int
    token_samples: tuple[tuple[int, str], ...]
    special_token_ids: tuple[tuple[str, int], ...]
    add_bos_token: bool | None
    add_eos_token: bool | None


@dataclass(frozen=True, slots=True)
class GGUFMetadata:
    path: str
    version: int
    tensor_count: int
    metadata_kv_count: int
    architecture: str | None = None
    model_name: str | None = None
    context_length: int | None = None
    block_count: int | None = None
    embedding_length: int | None = None
    file_type: int | None = None
    tokenizer_model: str | None = None


class GGUFParseError(ValueError):
    """Malformed or out-of-policy GGUF metadata."""


class _BoundedReader:
    def __init__(self, handle: BinaryIO, max_bytes: int):
        self._handle = handle
        self._max_bytes = max_bytes
        self.bytes_read = 0

    def read(self, size: int) -> bytes:
        if size < 0 or self.bytes_read + size > self._max_bytes:
            raise GGUFParseError("GGUF metadata exceeds the configured read budget")
        data = self._handle.read(size)
        self.bytes_read += len(data)
        if len(data) != size:
            raise GGUFParseError("GGUF file is truncated")
        return data

    def skip(self, size: int) -> None:
        if size < 0 or self.bytes_read + size > self._max_bytes:
            raise GGUFParseError("GGUF metadata exceeds the configured read budget")
        remaining = size
        while remaining:
            chunk = min(remaining, 64 * 1024)
            self.read(chunk)
            remaining -= chunk

    def unpack(self, fmt: str) -> tuple:
        return struct.unpack(fmt, self.read(struct.calcsize(fmt)))

    def string(self, max_length: int) -> str:
        (length,) = self.unpack("<Q")
        if length > max_length:
            raise GGUFParseError("GGUF string exceeds the configured length limit")
        try:
            return self.read(length).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise GGUFParseError("GGUF metadata contains invalid UTF-8") from exc


class GGUFMetadataParser:
    """Read GGUF header and bounded metadata key/value pairs only.

    Tensor data is never read. Unknown metadata values are skipped using the
    GGUF type table, with strict bounds on total bytes, strings, keys and arrays.
    """

    MAGIC = b"GGUF"
    MAX_METADATA_BYTES = 8 * 1024 * 1024
    MAX_METADATA_KEYS = 4096
    MAX_STRING_BYTES = 1024 * 1024
    MAX_CHAT_TEMPLATE_BYTES = 256 * 1024
    MAX_TOKEN_SAMPLE_BYTES = 4096
    MAX_TOKEN_SAMPLES = 64
    MAX_ARRAY_ELEMENTS = 1_000_000
    MAX_TENSORS = 10_000_000

    _SCALARS: ClassVar[dict[int, tuple[str, type]]] = {
        0: ("<B", int), 1: ("<b", int), 2: ("<H", int), 3: ("<h", int),
        4: ("<I", int), 5: ("<i", int), 6: ("<f", float),
        7: ("<?", bool), 10: ("<Q", int), 11: ("<q", int), 12: ("<d", float),
    }

    def parse(self, path: str | Path) -> GGUFMetadata:
        model_path = Path(path).expanduser()
        if model_path.suffix.lower() != ".gguf":
            raise GGUFParseError("GGUF file must use the .gguf suffix")
        try:
            if model_path.is_symlink() or not model_path.is_file():
                raise GGUFParseError("GGUF path must be a regular, non-symlink file")
            if model_path.stat().st_size < 24:
                raise GGUFParseError("GGUF file is too small to contain a complete header")
            with model_path.open("rb") as handle:
                return self._parse_handle(model_path, handle)
        except OSError as exc:
            raise GGUFParseError("GGUF file could not be read") from exc

    def extract_chat_template(self, path: str | Path) -> GGUFChatTemplate:
        """Extract the embedded template as inert text; never evaluate Jinja or model code."""
        model_path = Path(path).expanduser()
        if model_path.suffix.lower() != ".gguf":
            raise GGUFParseError("GGUF file must use the .gguf suffix")
        try:
            if model_path.is_symlink() or not model_path.is_file():
                raise GGUFParseError("GGUF path must be a regular, non-symlink file")
            if model_path.stat().st_size < 24:
                raise GGUFParseError("GGUF file is too small to contain a complete header")
            with model_path.open("rb") as handle:
                reader = _BoundedReader(handle, self.MAX_METADATA_BYTES)
                if reader.read(4) != self.MAGIC:
                    raise GGUFParseError("GGUF magic header is invalid")
                (version,) = reader.unpack("<I")
                if version not in (2, 3):
                    raise GGUFParseError("Unsupported GGUF version")
                _tensor_count, metadata_count = reader.unpack("<QQ")
                if _tensor_count > self.MAX_TENSORS:
                    raise GGUFParseError("GGUF tensor count exceeds the safety limit")
                if metadata_count > self.MAX_METADATA_KEYS:
                    raise GGUFParseError("GGUF metadata key count exceeds the safety limit")

                template = None
                seen: set[str] = set()
                for _ in range(metadata_count):
                    key = reader.string(self.MAX_STRING_BYTES)
                    if key in seen:
                        raise GGUFParseError("GGUF metadata contains a duplicate key")
                    seen.add(key)
                    (value_type,) = reader.unpack("<I")
                    if key == "tokenizer.chat_template":
                        if value_type != 8:
                            raise GGUFParseError("tokenizer.chat_template must be a GGUF string")
                        template = reader.string(self.MAX_CHAT_TEMPLATE_BYTES)
                    else:
                        self._read_value(reader, value_type, 0)
                if not isinstance(template, str) or not template:
                    raise GGUFParseError("GGUF chat template is unavailable")
                encoded = template.encode("utf-8")
                return GGUFChatTemplate(
                    path=str(model_path.resolve()),
                    version=version,
                    template=template,
                    sha256=hashlib.sha256(encoded).hexdigest(),
                    utf8_bytes=len(encoded),
                )
        except OSError as exc:
            raise GGUFParseError("GGUF file could not be read") from exc

    def extract_tokenizer_sample(
        self, path: str | Path, sample_ids: tuple[int, ...] | list[int] = ()
    ) -> GGUFTokenizerSample:
        """Extract a bounded set of vocabulary strings and special-token strings.

        The vocabulary array is streamed twice so special-token IDs may appear
        after it in GGUF metadata. Only selected strings are retained in memory.
        Tensor payloads and chat-template code are never read or executed.
        """
        model_path = Path(path).expanduser()
        if model_path.suffix.lower() != ".gguf":
            raise GGUFParseError("GGUF file must use the .gguf suffix")
        if len(sample_ids) > self.MAX_TOKEN_SAMPLES - 16:
            raise GGUFParseError("Too many explicit tokenizer sample IDs")
        if any(
            not isinstance(token_id, int) or isinstance(token_id, bool) or token_id < 0
            for token_id in sample_ids
        ):
            raise GGUFParseError("Tokenizer sample IDs must be non-negative integers")
        try:
            if model_path.is_symlink() or not model_path.is_file():
                raise GGUFParseError("GGUF path must be a regular, non-symlink file")
            if model_path.stat().st_size < 24:
                raise GGUFParseError("GGUF file is too small to contain a complete header")
            with model_path.open("rb") as handle:
                before = os.fstat(handle.fileno())
                first = self._read_tokenizer_metadata(handle, capture_ids=None)
                special_ids = dict(first["special_token_ids"])
                if any(token_id >= first["vocab_count"] for token_id in sample_ids):
                    raise GGUFParseError("Requested tokenizer sample ID is outside the vocabulary")
                requested_ids = set(range(min(16, first["vocab_count"]))) | set(sample_ids)
                if any(
                    token_id < 0 or token_id >= first["vocab_count"]
                    for token_id in special_ids.values()
                ):
                    raise GGUFParseError("GGUF special-token ID is outside the vocabulary")
                capture_ids = requested_ids | set(special_ids.values())
                if len(capture_ids) > self.MAX_TOKEN_SAMPLES:
                    raise GGUFParseError("Tokenizer sample exceeds the configured item limit")
                handle.seek(0)
                second = self._read_tokenizer_metadata(handle, capture_ids=capture_ids)
                after = os.fstat(handle.fileno())
                identity_before = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                identity_after = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                if identity_before != identity_after:
                    raise GGUFParseError("GGUF file changed during tokenizer inspection")
                if any(
                    first[key] != second[key]
                    for key in (
                        "special_token_ids", "vocab_count", "tokenizer_model",
                        "add_bos_token", "add_eos_token", "version",
                    )
                ):
                    raise GGUFParseError("GGUF tokenizer metadata changed during inspection")
                samples = second["token_samples"]
                if set(samples) != capture_ids:
                    raise GGUFParseError("GGUF tokenizer sample extraction was incomplete")
                return GGUFTokenizerSample(
                    path=str(model_path.resolve()),
                    version=second["version"],
                    tokenizer_model=second["tokenizer_model"],
                    vocab_count=second["vocab_count"],
                    token_samples=tuple(sorted(samples.items())),
                    special_token_ids=second["special_token_ids"],
                    add_bos_token=second["add_bos_token"],
                    add_eos_token=second["add_eos_token"],
                )
        except OSError as exc:
            raise GGUFParseError("GGUF file could not be read") from exc

    def _read_tokenizer_metadata(
        self, handle: BinaryIO, capture_ids: set[int] | None
    ) -> dict[str, object]:
        reader = _BoundedReader(handle, self.MAX_METADATA_BYTES)
        if reader.read(4) != self.MAGIC:
            raise GGUFParseError("GGUF magic header is invalid")
        (version,) = reader.unpack("<I")
        if version not in (2, 3):
            raise GGUFParseError("Unsupported GGUF version")
        tensor_count, metadata_count = reader.unpack("<QQ")
        if tensor_count > self.MAX_TENSORS:
            raise GGUFParseError("GGUF tensor count exceeds the safety limit")
        if metadata_count > self.MAX_METADATA_KEYS:
            raise GGUFParseError("GGUF metadata key count exceeds the safety limit")

        special_keys = {
            "tokenizer.ggml.bos_token_id": "bos",
            "tokenizer.ggml.eos_token_id": "eos",
            "tokenizer.ggml.unknown_token_id": "unknown",
            "tokenizer.ggml.separator_token_id": "separator",
            "tokenizer.ggml.padding_token_id": "padding",
        }
        special_ids: dict[str, int] = {}
        selected: dict[str, object] = {}
        token_samples: dict[int, str] = {}
        vocab_count = None
        seen: set[str] = set()
        for _ in range(metadata_count):
            key = reader.string(self.MAX_STRING_BYTES)
            if key in seen:
                raise GGUFParseError("GGUF metadata contains a duplicate key")
            seen.add(key)
            (value_type,) = reader.unpack("<I")
            if key == "tokenizer.ggml.tokens":
                if value_type != 9:
                    raise GGUFParseError("tokenizer.ggml.tokens must be a GGUF array")
                vocab_count, token_samples = self._read_token_array(reader, capture_ids)
                continue
            value = self._read_value(reader, value_type, 0)
            if key in special_keys:
                if not isinstance(value, int) or isinstance(value, bool):
                    raise GGUFParseError("GGUF special-token IDs must be integers")
                special_ids[special_keys[key]] = value
            elif key == "tokenizer.ggml.model":
                if not isinstance(value, str):
                    raise GGUFParseError("tokenizer.ggml.model must be a GGUF string")
                selected["tokenizer_model"] = value
            elif key in ("tokenizer.ggml.add_bos_token", "tokenizer.ggml.add_eos_token"):
                if not isinstance(value, bool):
                    raise GGUFParseError("GGUF add-token flags must be booleans")
                selected[key] = value

        if vocab_count is None:
            raise GGUFParseError("GGUF tokenizer vocabulary is unavailable")
        return {
            "version": version,
            "vocab_count": vocab_count,
            "token_samples": token_samples,
            "special_token_ids": tuple(sorted(special_ids.items())),
            "tokenizer_model": selected.get("tokenizer_model"),
            "add_bos_token": selected.get("tokenizer.ggml.add_bos_token"),
            "add_eos_token": selected.get("tokenizer.ggml.add_eos_token"),
        }

    def _read_token_array(
        self, reader: _BoundedReader, capture_ids: set[int] | None
    ) -> tuple[int, dict[int, str]]:
        (element_type,) = reader.unpack("<I")
        (count,) = reader.unpack("<Q")
        if count > self.MAX_ARRAY_ELEMENTS:
            raise GGUFParseError("GGUF tokenizer vocabulary exceeds the element limit")
        if element_type != 8:
            raise GGUFParseError("GGUF tokenizer vocabulary must contain strings")
        samples: dict[int, str] = {}
        for index in range(count):
            (length,) = reader.unpack("<Q")
            if length > self.MAX_STRING_BYTES:
                raise GGUFParseError("GGUF tokenizer token exceeds the string length limit")
            if capture_ids is not None and index in capture_ids:
                if length > self.MAX_TOKEN_SAMPLE_BYTES:
                    raise GGUFParseError("Selected GGUF tokenizer token exceeds the sample byte limit")
                try:
                    samples[index] = reader.read(length).decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise GGUFParseError("GGUF tokenizer token contains invalid UTF-8") from exc
            else:
                reader.skip(length)
        return count, samples

    def _parse_handle(self, path: Path, handle: BinaryIO) -> GGUFMetadata:
        reader = _BoundedReader(handle, self.MAX_METADATA_BYTES)
        if reader.read(4) != self.MAGIC:
            raise GGUFParseError("GGUF magic header is invalid")
        (version,) = reader.unpack("<I")
        if version not in (2, 3):
            raise GGUFParseError("Unsupported GGUF version")
        tensor_count, metadata_count = reader.unpack("<QQ")
        if tensor_count > self.MAX_TENSORS:
            raise GGUFParseError("GGUF tensor count exceeds the safety limit")
        if metadata_count > self.MAX_METADATA_KEYS:
            raise GGUFParseError("GGUF metadata key count exceeds the safety limit")

        selected: dict[str, object] = {}
        wanted = {
            "general.architecture": "architecture",
            "general.name": "model_name",
            "llama.context_length": "context_length",
            "llama.block_count": "block_count",
            "llama.embedding_length": "embedding_length",
            "general.file_type": "file_type",
            "tokenizer.ggml.model": "tokenizer_model",
        }
        for _ in range(metadata_count):
            key = reader.string(self.MAX_STRING_BYTES)
            (value_type,) = reader.unpack("<I")
            value = self._read_value(reader, value_type, 0)
            field = wanted.get(key)
            if field is not None and isinstance(value, (str, int)) and not isinstance(value, bool):
                selected[field] = value
        return GGUFMetadata(
            path=str(path.resolve()), version=version, tensor_count=tensor_count,
            metadata_kv_count=metadata_count,
            architecture=self._optional_str(selected, "architecture"),
            model_name=self._optional_str(selected, "model_name"),
            context_length=self._optional_int(selected, "context_length"),
            block_count=self._optional_int(selected, "block_count"),
            embedding_length=self._optional_int(selected, "embedding_length"),
            file_type=self._optional_int(selected, "file_type"),
            tokenizer_model=self._optional_str(selected, "tokenizer_model"),
        )

    def _read_value(self, reader: _BoundedReader, value_type: int, depth: int) -> object:
        if depth > 2:
            raise GGUFParseError("Nested GGUF arrays exceed the supported depth")
        if value_type in self._SCALARS:
            fmt, _ = self._SCALARS[value_type]
            return reader.unpack(fmt)[0]
        if value_type == 8:
            return reader.string(self.MAX_STRING_BYTES)
        if value_type == 9:
            (element_type,) = reader.unpack("<I")
            (count,) = reader.unpack("<Q")
            if count > self.MAX_ARRAY_ELEMENTS:
                raise GGUFParseError("GGUF metadata array exceeds the element limit")
            if element_type == 9:
                raise GGUFParseError("Nested GGUF arrays are not supported")
            for _ in range(count):
                self._read_value(reader, element_type, depth + 1)
            return None
        raise GGUFParseError(f"Unsupported GGUF metadata value type: {value_type}")

    @staticmethod
    def _optional_str(values: dict[str, object], key: str) -> str | None:
        value = values.get(key)
        return value if isinstance(value, str) else None

    @staticmethod
    def _optional_int(values: dict[str, object], key: str) -> int | None:
        value = values.get(key)
        return value if isinstance(value, int) and not isinstance(value, bool) else None
