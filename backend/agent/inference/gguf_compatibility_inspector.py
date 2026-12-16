"""Bounded GGUF tensor/tokenizer inventory; never reads tensor payloads."""
from __future__ import annotations

import hashlib
import math
import struct
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import BinaryIO, ClassVar

GGML_TYPES = {
    0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1",
    8: "Q8_0", 9: "Q8_1", 10: "Q2_K", 11: "Q3_K", 12: "Q4_K",
    13: "Q5_K", 14: "Q6_K", 15: "Q8_K", 16: "IQ2_XXS", 17: "IQ2_XS",
    18: "IQ3_XXS", 19: "IQ1_S", 20: "IQ4_NL", 21: "IQ3_S", 22: "IQ2_S",
    23: "IQ4_XS", 24: "I8", 25: "I16", 26: "I32", 27: "I64", 28: "F64",
    29: "IQ1_M", 30: "BF16", 34: "TQ1_0", 35: "TQ2_0", 39: "MXFP4",
    40: "NVFP4", 41: "Q1_0", 42: "Q2_0", 43: "F8_E4M3",
}

# Snapshot used for this table: ggml-org/llama.cpp c8abb2d842ab729f9a5fb819f6348fd0d62518ef.
# (elements per block, bytes per block), aligned with upstream GGML type traits.
# Unknown/deprecated codes deliberately remain unmeasurable.
GGML_LAYOUT_SOURCE_REVISION = "c8abb2d842ab729f9a5fb819f6348fd0d62518ef"
GEMMA3_METADATA_SOURCE_REVISION = "c8abb2d842ab729f9a5fb819f6348fd0d62518ef"
# Gemma 3 metadata consumed by the pinned llama.cpp loader/writer.
# Inventory evidence only; this table is not a conversion allowlist.
GEMMA3_INTEGER_METADATA_KEYS = {
    "gemma3.context_length", "gemma3.embedding_length", "gemma3.block_count",
    "gemma3.feed_forward_length", "gemma3.attention.head_count",
    "gemma3.attention.head_count_kv", "gemma3.attention.key_length",
    "gemma3.attention.value_length", "gemma3.attention.sliding_window",
    "gemma3.rope.dimension_count", "gemma3.rope.dimension_count_swa",
}
GEMMA3_FLOAT_METADATA_KEYS = {
    "gemma3.attention.layer_norm_rms_epsilon", "gemma3.rope.freq_base",
    "gemma3.rope.freq_base_swa", "gemma3.final_logit_softcapping",
}
GEMMA3_NUMERIC_METADATA_KEYS = GEMMA3_INTEGER_METADATA_KEYS | GEMMA3_FLOAT_METADATA_KEYS
GEMMA3_ARRAY_METADATA_KEYS = {"gemma3.attention.sliding_window_pattern"}
GEMMA3_METADATA_KEYS = GEMMA3_NUMERIC_METADATA_KEYS | GEMMA3_ARRAY_METADATA_KEYS
GGML_BLOCK_LAYOUTS = {
    0: (1, 4), 1: (1, 2), 2: (32, 18), 3: (32, 20),
    6: (32, 22), 7: (32, 24), 8: (32, 34), 9: (32, 36),
    10: (256, 84), 11: (256, 110), 12: (256, 144),
    13: (256, 176), 14: (256, 210), 15: (256, 292),
    16: (256, 66), 17: (256, 74), 18: (256, 98),
    19: (256, 50), 20: (32, 18), 21: (256, 110),
    22: (256, 82), 23: (256, 136), 24: (1, 1),
    25: (1, 2), 26: (1, 4), 27: (1, 8), 28: (1, 8),
    29: (256, 56), 30: (1, 2), 34: (256, 54),
    35: (256, 66), 39: (32, 17), 40: (64, 36),
    41: (128, 18), 42: (64, 18), 43: (1, 1),
}


@dataclass(frozen=True, slots=True)
class GGUFTensorInfo:
    name: str
    dimensions: tuple[int, ...]
    type_code: int
    offset: int
    storage_size_bytes: int | None = None


@dataclass(frozen=True, slots=True)
class GGUFArrayFingerprint:
    element_count: int
    element_type: int
    sha256: str


@dataclass(frozen=True, slots=True)
class GGUFCompatibilityInventory:
    path: str
    file_size_bytes: int
    version: int
    architecture: str | None
    model_name: str | None
    file_type: int | None
    alignment: int
    tensor_data_offset: int
    tensors: tuple[GGUFTensorInfo, ...]
    tensor_type_counts: tuple[tuple[int, int], ...]
    tensor_payload_layout_complete: bool
    tensor_payload_unknown_type_codes: tuple[int, ...]
    ggml_layout_source_revision: str
    architecture_metadata: tuple[tuple[str, int | float | GGUFArrayFingerprint], ...]
    architecture_metadata_source_revision: str | None
    tokenizer_model: str | None
    tokenizer_pre: str | None
    tokenizer_tokens: GGUFArrayFingerprint | None
    tokenizer_scores: GGUFArrayFingerprint | None
    tokenizer_token_types: GGUFArrayFingerprint | None
    tokenizer_merges: GGUFArrayFingerprint | None
    tokenizer_added_tokens: GGUFArrayFingerprint | None
    special_token_ids: tuple[tuple[str, int], ...]
    add_bos_token: bool | None
    add_eos_token: bool | None
    chat_template_sha256: str | None
    huggingface_tokenizer_json_sha256: str | None

    @property
    def tensor_count(self) -> int:
        return len(self.tensors)

    @property
    def tensor_type_labels(self) -> tuple[tuple[str, int], ...]:
        return tuple((GGML_TYPES.get(code, f"UNKNOWN_{code}"), count) for code, count in self.tensor_type_counts)

    @property
    def tokenizer_vocab_count(self) -> int | None:
        return self.tokenizer_tokens.element_count if self.tokenizer_tokens else None

    @property
    def tokenizer_arrays_consistent(self) -> bool | None:
        if self.tokenizer_tokens is None:
            return None
        expected = self.tokenizer_tokens.element_count
        arrays = (self.tokenizer_scores, self.tokenizer_token_types)
        return all(array is None or array.element_count == expected for array in arrays)

    @property
    def tokenizer_special_ids_in_range(self) -> bool | None:
        count = self.tokenizer_vocab_count
        if count is None or not self.special_token_ids:
            return None
        return all(0 <= token_id < count for _, token_id in self.special_token_ids)


class GGUFCompatibilityInspectionError(ValueError):
    """Malformed or over-budget GGUF compatibility inventory."""


class _Reader:
    def __init__(self, handle: BinaryIO, budget: int):
        self.handle, self.budget, self.bytes_read = handle, budget, 0

    def read(self, size: int, digest=None) -> bytes:
        if size < 0 or self.bytes_read + size > self.budget:
            raise GGUFCompatibilityInspectionError("GGUF header exceeds the configured read budget")
        data = self.handle.read(size)
        self.bytes_read += len(data)
        if len(data) != size:
            raise GGUFCompatibilityInspectionError("GGUF file is truncated")
        if digest is not None:
            digest.update(data)
        return data

    def unpack(self, fmt: str, digest=None) -> tuple:
        return struct.unpack(fmt, self.read(struct.calcsize(fmt), digest))

    def string(self, limit: int, digest=None) -> str:
        (size,) = self.unpack("<Q", digest)
        if size > limit:
            raise GGUFCompatibilityInspectionError("GGUF string exceeds the configured length limit")
        try:
            return self.read(size, digest).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise GGUFCompatibilityInspectionError("GGUF metadata contains invalid UTF-8") from exc


class GGUFCompatibilityInspector:
    """Read bounded metadata and tensor descriptors, but never model weights."""
    MAX_METADATA_BYTES = 16 * 1024 * 1024
    MAX_TENSOR_INFO_BYTES = 32 * 1024 * 1024
    MAX_METADATA_KEYS = 4096
    MAX_TENSORS = 100_000
    MAX_STRING_BYTES = 1024 * 1024
    MAX_ARRAY_ELEMENTS = 1_000_000
    MAX_DIMENSIONS = 4
    MAX_ALIGNMENT = 4096
    SCALARS: ClassVar[dict[int, str]] = {
        0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i",
        6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d",
    }
    STRING_ARRAYS: ClassVar[set[str]] = {"tokenizer.ggml.tokens", "tokenizer.ggml.merges", "tokenizer.ggml.added_tokens"}
    ARRAY_TYPES: ClassVar[dict[str, int]] = {"tokenizer.ggml.scores": 6, "tokenizer.ggml.token_type": 5}
    SPECIAL_IDS: ClassVar[dict[str, str]] = {
        "tokenizer.ggml.bos_token_id": "bos", "tokenizer.ggml.eos_token_id": "eos",
        "tokenizer.ggml.unknown_token_id": "unknown", "tokenizer.ggml.separator_token_id": "separator",
        "tokenizer.ggml.padding_token_id": "padding",
    }
    STRING_KEYS: ClassVar[set[str]] = {
        "general.architecture", "general.name", "tokenizer.ggml.model", "tokenizer.ggml.pre",
        "tokenizer.chat_template", "tokenizer.huggingface.json",
    }
    BOOL_KEYS: ClassVar[set[str]] = {"tokenizer.ggml.add_bos_token", "tokenizer.ggml.add_eos_token"}

    def inspect(self, path: str | Path) -> GGUFCompatibilityInventory:
        source = Path(path).expanduser()
        if source.suffix.lower() != ".gguf":
            raise GGUFCompatibilityInspectionError("GGUF file must use the .gguf suffix")
        try:
            if source.is_symlink() or not source.is_file():
                raise GGUFCompatibilityInspectionError("GGUF path must be a regular, non-symlink file")
            size = source.stat().st_size
            if size < 24:
                raise GGUFCompatibilityInspectionError("GGUF file is too small to contain a complete header")
            with source.open("rb") as handle:
                return self._inspect_handle(source, size, handle)
        except OSError as exc:
            raise GGUFCompatibilityInspectionError("GGUF file could not be read") from exc

    def _inspect_handle(self, path: Path, file_size: int, handle: BinaryIO) -> GGUFCompatibilityInventory:
        meta = _Reader(handle, self.MAX_METADATA_BYTES)
        if meta.read(4) != b"GGUF":
            raise GGUFCompatibilityInspectionError("GGUF magic header is invalid")
        (version,) = meta.unpack("<I")
        if version not in (2, 3):
            raise GGUFCompatibilityInspectionError("Unsupported GGUF version")
        tensor_count, key_count = meta.unpack("<QQ")
        if tensor_count > self.MAX_TENSORS:
            raise GGUFCompatibilityInspectionError("GGUF tensor count exceeds the inspection limit")
        if key_count > self.MAX_METADATA_KEYS:
            raise GGUFCompatibilityInspectionError("GGUF metadata key count exceeds the inspection limit")

        values: dict[str, object] = {}
        seen: set[str] = set()
        capture_keys = self.STRING_ARRAYS | set(self.ARRAY_TYPES) | GEMMA3_ARRAY_METADATA_KEYS
        wanted = (
            self.STRING_KEYS | self.BOOL_KEYS | set(self.SPECIAL_IDS)
            | GEMMA3_METADATA_KEYS
            | {"general.file_type", "general.alignment", *capture_keys}
        )
        for _ in range(key_count):
            key = meta.string(65_535)
            if key in seen:
                raise GGUFCompatibilityInspectionError("GGUF metadata contains a duplicate key")
            seen.add(key)
            (value_type,) = meta.unpack("<I")
            value = self._value(meta, value_type, capture=key in capture_keys)
            if key in wanted:
                self._validate_value(key, value)
                if key in GEMMA3_METADATA_KEYS:
                    self._validate_gemma3_value(key, value)
                values[key] = value

        alignment = values.get("general.alignment", 32)
        if isinstance(alignment, bool) or not isinstance(alignment, int) or not 1 <= alignment <= self.MAX_ALIGNMENT:
            raise GGUFCompatibilityInspectionError("GGUF alignment metadata is invalid")
        if alignment & (alignment - 1):
            raise GGUFCompatibilityInspectionError("GGUF alignment must be a power of two")

        info = _Reader(handle, self.MAX_TENSOR_INFO_BYTES)
        tensors: list[GGUFTensorInfo] = []
        names: set[str] = set()
        type_counts: Counter[int] = Counter()
        for _ in range(tensor_count):
            name = info.string(64)
            if name in names:
                raise GGUFCompatibilityInspectionError("GGUF tensor inventory contains a duplicate name")
            names.add(name)
            (rank,) = info.unpack("<I")
            if not 1 <= rank <= self.MAX_DIMENSIONS:
                raise GGUFCompatibilityInspectionError("GGUF tensor dimension count is unsupported")
            dimensions = tuple(info.unpack("<Q")[0] for _ in range(rank))
            if any(d == 0 for d in dimensions):
                raise GGUFCompatibilityInspectionError("GGUF tensor dimensions must be positive")
            type_code, offset = info.unpack("<IQ")
            if offset % alignment:
                raise GGUFCompatibilityInspectionError("GGUF tensor offset violates declared alignment")
            tensors.append(GGUFTensorInfo(name, dimensions, type_code, offset))
            type_counts[type_code] += 1

        # meta.bytes_read starts at byte zero and already includes the fixed
        # 24-byte GGUF header; add tensor descriptors exactly once.
        data_offset = self._align(meta.bytes_read + info.bytes_read, alignment)
        data_size = file_size - data_offset
        if data_size < 0:
            raise GGUFCompatibilityInspectionError("GGUF tensor inventory exceeds the file size")

        measured: list[GGUFTensorInfo] = []
        unknown_types: set[int] = set()
        occupied: list[tuple[int, int]] = []
        for tensor in tensors:
            layout = GGML_BLOCK_LAYOUTS.get(tensor.type_code)
            if layout is None:
                unknown_types.add(tensor.type_code)
                if tensor.offset >= data_size:
                    raise GGUFCompatibilityInspectionError(
                        "GGUF tensor offset is outside the tensor data region"
                    )
                measured.append(tensor)
                continue
            block_elements, block_bytes = layout
            first_dimension = tensor.dimensions[0]
            if first_dimension % block_elements:
                raise GGUFCompatibilityInspectionError(
                    "GGUF tensor dimension is not divisible by its GGML block size"
                )
            rows = 1
            for dimension in tensor.dimensions[1:]:
                rows *= dimension
            storage_size = (first_dimension // block_elements) * block_bytes * rows
            end = tensor.offset + storage_size
            if storage_size <= 0 or end > data_size:
                raise GGUFCompatibilityInspectionError(
                    "GGUF tensor storage range exceeds the tensor data region (outside declared bounds)"
                )
            occupied.append((tensor.offset, end))
            measured.append(
                GGUFTensorInfo(
                    tensor.name, tensor.dimensions, tensor.type_code,
                    tensor.offset, storage_size,
                )
            )

        occupied.sort()
        for previous, current in pairwise(occupied):
            if previous[1] > current[0]:
                raise GGUFCompatibilityInspectionError(
                    "GGUF tensor storage ranges overlap"
                )
        tensors = measured

        arrays = {key: values.get(key) for key in capture_keys}
        fingerprints = {
            key: value if isinstance(value, GGUFArrayFingerprint) else None
            for key, value in arrays.items()
        }
        special = tuple(sorted(
            (name, value) for key, name in self.SPECIAL_IDS.items()
            if isinstance((value := values.get(key)), int) and not isinstance(value, bool)
        ))
        return GGUFCompatibilityInventory(
            path=str(path.resolve()), file_size_bytes=file_size, version=version,
            architecture=self._str(values, "general.architecture"), model_name=self._str(values, "general.name"),
            file_type=self._int(values, "general.file_type"), alignment=alignment,
            tensor_data_offset=data_offset, tensors=tuple(tensors),
            tensor_type_counts=tuple(sorted(type_counts.items())),
            tensor_payload_layout_complete=not unknown_types,
            tensor_payload_unknown_type_codes=tuple(sorted(unknown_types)),
            ggml_layout_source_revision=GGML_LAYOUT_SOURCE_REVISION,
            architecture_metadata=tuple(
                (key, values[key]) for key in sorted(GEMMA3_METADATA_KEYS)
                if self._str(values, "general.architecture") == "gemma3"
                and key in values
                and isinstance(values[key], (int, float, GGUFArrayFingerprint))
                and not isinstance(values[key], bool)
            ),
            architecture_metadata_source_revision=(
                GEMMA3_METADATA_SOURCE_REVISION
                if self._str(values, "general.architecture") == "gemma3" else None
            ),
            tokenizer_model=self._str(values, "tokenizer.ggml.model"),
            tokenizer_pre=self._str(values, "tokenizer.ggml.pre"),
            tokenizer_tokens=fingerprints["tokenizer.ggml.tokens"],
            tokenizer_scores=fingerprints["tokenizer.ggml.scores"],
            tokenizer_token_types=fingerprints["tokenizer.ggml.token_type"],
            tokenizer_merges=fingerprints["tokenizer.ggml.merges"],
            tokenizer_added_tokens=fingerprints["tokenizer.ggml.added_tokens"], special_token_ids=special,
            add_bos_token=self._bool(values, "tokenizer.ggml.add_bos_token"),
            add_eos_token=self._bool(values, "tokenizer.ggml.add_eos_token"),
            chat_template_sha256=self._string_hash(values, "tokenizer.chat_template"),
            huggingface_tokenizer_json_sha256=self._string_hash(values, "tokenizer.huggingface.json"),
        )

    def _value(self, reader: _Reader, kind: int, depth: int = 0, *, capture: bool = False, digest=None):
        if depth > 2:
            raise GGUFCompatibilityInspectionError("Nested GGUF arrays exceed the supported depth")
        if kind in self.SCALARS:
            fmt = self.SCALARS[kind]
            raw = reader.read(struct.calcsize(fmt), digest)
            if kind == 7 and raw not in (b"\x00", b"\x01"):
                raise GGUFCompatibilityInspectionError("GGUF boolean metadata must be encoded as 0 or 1")
            return struct.unpack(fmt, raw)[0]
        if kind == 8:
            return reader.string(self.MAX_STRING_BYTES, digest)
        if kind == 9:
            element_type, count = reader.unpack("<IQ", digest)
            if count > self.MAX_ARRAY_ELEMENTS:
                raise GGUFCompatibilityInspectionError("GGUF metadata array exceeds the element limit")
            hasher = hashlib.sha256() if capture else digest
            if capture:
                hasher.update(struct.pack("<IQ", element_type, count))
            for _ in range(count):
                self._value(reader, element_type, depth + 1, digest=hasher)
            return GGUFArrayFingerprint(count, element_type, hasher.hexdigest()) if capture else count
        raise GGUFCompatibilityInspectionError(f"Unsupported GGUF metadata value type: {kind}")

    @staticmethod
    def _validate_gemma3_value(key: str, value: object) -> None:
        if key in GEMMA3_NUMERIC_METADATA_KEYS:
            expected_type = int if key in GEMMA3_INTEGER_METADATA_KEYS else float
            if (
                isinstance(value, bool) or not isinstance(value, expected_type)
                or not math.isfinite(value)
            ):
                raise GGUFCompatibilityInspectionError(
                    f"{key} has an invalid GGUF scalar type or non-finite value"
                )
            if key in {
                "gemma3.final_logit_softcapping",
                "gemma3.attention.sliding_window",
            }:
                if value < 0:
                    raise GGUFCompatibilityInspectionError(f"{key} must not be negative")
            elif value <= 0:
                raise GGUFCompatibilityInspectionError(f"{key} must be positive")
            return
        if key in GEMMA3_ARRAY_METADATA_KEYS and not (
            (isinstance(value, int) and not isinstance(value, bool) and value > 0)
            or (
                isinstance(value, GGUFArrayFingerprint)
                and value.element_type == 7 and value.element_count > 0
            )
        ):
            raise GGUFCompatibilityInspectionError(
                f"{key} must be a positive scalar or boolean array"
            )

    def _validate_value(self, key: str, value: object) -> None:
        if key in self.STRING_KEYS and not isinstance(value, str):
            raise GGUFCompatibilityInspectionError(f"{key} must be a GGUF string")
        if key in self.BOOL_KEYS and not isinstance(value, bool):
            raise GGUFCompatibilityInspectionError(f"{key} must be a GGUF boolean")
        if key in {"general.file_type", "general.alignment", *self.SPECIAL_IDS} and (
            isinstance(value, bool) or not isinstance(value, int)
        ):
            raise GGUFCompatibilityInspectionError(f"{key} must be a GGUF integer")
        if key in self.STRING_ARRAYS | set(self.ARRAY_TYPES):
            if not isinstance(value, GGUFArrayFingerprint):
                raise GGUFCompatibilityInspectionError(f"{key} must be a GGUF array")
            expected = 8 if key in self.STRING_ARRAYS else self.ARRAY_TYPES[key]
            if value.element_type != expected:
                raise GGUFCompatibilityInspectionError(f"{key} has an invalid GGUF array element type")

    @staticmethod
    def _align(value: int, alignment: int) -> int:
        return value + (alignment - value % alignment) % alignment

    @staticmethod
    def _str(values: dict[str, object], key: str) -> str | None:
        value = values.get(key)
        return value if isinstance(value, str) else None

    @staticmethod
    def _int(values: dict[str, object], key: str) -> int | None:
        value = values.get(key)
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @staticmethod
    def _bool(values: dict[str, object], key: str) -> bool | None:
        value = values.get(key)
        return value if isinstance(value, bool) else None

    @staticmethod
    def _string_hash(values: dict[str, object], key: str) -> str | None:
        value = values.get(key)
        return hashlib.sha256(value.encode("utf-8")).hexdigest() if isinstance(value, str) else None
