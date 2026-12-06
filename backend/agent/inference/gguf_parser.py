"""Bounded GGUF metadata parser; never loads tensor payloads or model runtimes."""

from __future__ import annotations

import hashlib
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
