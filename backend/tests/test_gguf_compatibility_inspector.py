import hashlib
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference.gguf_compatibility_inspector import (
    GGUFCompatibilityInspectionError,
    GGUFCompatibilityInspector,
)


def _string(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack("<Q", len(encoded)) + encoded


def _scalar(key: str, value_type: int, fmt: str, value) -> bytes:
    return _string(key) + struct.pack("<I", value_type) + struct.pack(fmt, value)


def _array(key: str, element_type: int, values: list[bytes]) -> bytes:
    return _string(key) + struct.pack("<IIQ", 9, element_type, len(values)) + b"".join(values)


def _string_array(key: str, values: list[str]) -> bytes:
    return _array(key, 8, [_string(value) for value in values])


def _tensor(name: str, dimensions: tuple[int, ...], type_code: int, offset: int) -> bytes:
    return (
        _string(name) + struct.pack("<I", len(dimensions))
        + b"".join(struct.pack("<Q", dimension) for dimension in dimensions)
        + struct.pack("<IQ", type_code, offset)
    )


def _fixture(
    metadata: list[bytes], tensors: list[bytes], *, version: int = 3,
    tensor_data_bytes: int = 64,
) -> bytes:
    metadata_bytes = b"".join(metadata)
    header = b"GGUF" + struct.pack("<IQQ", version, len(tensors), len(metadata)) + metadata_bytes
    tensor_info = b"".join(tensors)
    unaligned = len(header) + len(tensor_info)
    data_start = (unaligned + 31) // 32 * 32
    return (
        header + tensor_info + b"\x00" * (data_start - unaligned)
        + b"\x00" * tensor_data_bytes
    )


class GGUFCompatibilityInspectorTests(unittest.TestCase):
    def _inspect(self, root: Path, payload: bytes):
        path = root / "model.gguf"
        path.write_bytes(payload)
        return GGUFCompatibilityInspector().inspect(path)

    def test_reads_tensor_shapes_types_tokenizer_and_template_without_tensor_payload(self):
        tokens = ["<unk>", "hello", "world"]
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("phi3"),
            _string("general.name") + struct.pack("<I", 8) + _string("Phi candidate"),
            _scalar("general.alignment", 4, "<I", 32),
            _string("tokenizer.ggml.model") + struct.pack("<I", 8) + _string("gpt2"),
            _string_array("tokenizer.ggml.tokens", tokens),
            _scalar("tokenizer.ggml.bos_token_id", 4, "<I", 1),
            _scalar("tokenizer.ggml.eos_token_id", 4, "<I", 2),
            _string("tokenizer.chat_template") + struct.pack("<I", 8) + _string("{{ messages }}"),
        ]
        tensors = [
            _tensor("token_embd.weight", (32, 32), 8, 0),
            _tensor("blk.0.attn_q.weight", (32, 32), 1, 2048),
        ]
        payload = _fixture(metadata, tensors, tensor_data_bytes=4096)
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), payload)
        self.assertEqual(result.architecture, "phi3")
        self.assertEqual(result.model_name, "Phi candidate")
        self.assertEqual(result.tensor_count, 2)
        self.assertEqual(result.tensors[0].name, "token_embd.weight")
        self.assertEqual(result.tensors[0].dimensions, (32, 32))
        self.assertEqual(result.tensors[0].storage_size_bytes, 1088)
        self.assertEqual(result.tensors[1].storage_size_bytes, 2048)
        self.assertTrue(result.tensor_payload_layout_complete)
        self.assertEqual(result.tensor_type_counts, ((1, 1), (8, 1)))
        self.assertEqual(result.tokenizer_vocab_count, 3)
        self.assertEqual(dict(result.special_token_ids)["bos"], 1)
        self.assertEqual(dict(result.special_token_ids)["eos"], 2)
        self.assertIsNotNone(result.chat_template_sha256)
        self.assertEqual(result.tensor_data_offset % 32, 0)
        self.assertEqual(result.tensor_data_offset, len(payload) - 4096)

    def test_captures_gemma3_architecture_metadata_and_swa_pattern(self):
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("gemma3"),
            _scalar("gemma3.context_length", 4, "<I", 32768),
            _scalar("gemma3.embedding_length", 4, "<I", 2560),
            _scalar("gemma3.block_count", 4, "<I", 26),
            _scalar("gemma3.attention.layer_norm_rms_epsilon", 6, "<f", 1e-6),
            _scalar("gemma3.attention.sliding_window", 4, "<I", 1024),
            _array(
                "gemma3.attention.sliding_window_pattern", 7,
                [b"\x01", b"\x00", b"\x01"],
            ),
        ]
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture(metadata, []))
        values = dict(result.architecture_metadata)
        self.assertEqual(result.architecture_metadata_source_revision,
                         "c8abb2d842ab729f9a5fb819f6348fd0d62518ef")
        self.assertEqual(values["gemma3.context_length"], 32768)
        self.assertEqual(values["gemma3.embedding_length"], 2560)
        self.assertEqual(values["gemma3.block_count"], 26)
        self.assertEqual(values["gemma3.attention.sliding_window"], 1024)
        self.assertEqual(
            values["gemma3.attention.sliding_window_pattern"].element_count, 3
        )
        self.assertEqual(
            values["gemma3.attention.sliding_window_pattern"].element_type, 7
        )

    def test_accepts_zero_gemma3_sliding_window_as_disabled(self):
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("gemma3"),
            _scalar("gemma3.attention.sliding_window", 4, "<I", 0),
        ]
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture(metadata, []))
        self.assertEqual(
            dict(result.architecture_metadata)["gemma3.attention.sliding_window"], 0
        )

    def test_accepts_gemma3_scalar_sliding_window_pattern(self):
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("gemma3"),
            _scalar("gemma3.attention.sliding_window_pattern", 4, "<I", 6),
        ]
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture(metadata, []))
        self.assertEqual(
            dict(result.architecture_metadata)[
                "gemma3.attention.sliding_window_pattern"
            ],
            6,
        )

    def test_rejects_empty_gemma3_sliding_window_pattern(self):
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("gemma3"),
            _array("gemma3.attention.sliding_window_pattern", 7, []),
        ]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture(metadata, []))
            with self.assertRaisesRegex(
                GGUFCompatibilityInspectionError, "positive scalar or boolean array"
            ):
                GGUFCompatibilityInspector().inspect(path)

    def test_rejects_float_for_integer_gemma3_dimension(self):
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("gemma3"),
            _scalar("gemma3.block_count", 6, "<f", 26.0),
        ]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture(metadata, []))
            with self.assertRaisesRegex(
                GGUFCompatibilityInspectionError, "invalid GGUF scalar type"
            ):
                GGUFCompatibilityInspector().inspect(path)

    def test_rejects_non_finite_gemma3_architecture_metadata(self):
        metadata = [
            _string("general.architecture") + struct.pack("<I", 8) + _string("gemma3"),
            _scalar("gemma3.attention.layer_norm_rms_epsilon", 6, "<f", float("nan")),
        ]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture(metadata, []))
            with self.assertRaisesRegex(
                GGUFCompatibilityInspectionError, "non-finite value"
            ):
                GGUFCompatibilityInspector().inspect(path)

    def test_tokenizer_vocab_fingerprint_is_deterministic(self):
        metadata = [_string_array("tokenizer.ggml.tokens", ["a", "b"])]
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture(metadata, []))
        expected = hashlib.sha256(
            struct.pack("<IQ", 8, 2) + _string("a") + _string("b")
        ).hexdigest()
        self.assertEqual(result.tokenizer_tokens.sha256, expected)

    def test_rejects_duplicate_tensor_names(self):
        tensors = [_tensor("dup", (2,), 0, 0), _tensor("dup", (2,), 0, 32)]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture([], tensors))
            with self.assertRaisesRegex(GGUFCompatibilityInspectionError, "duplicate name"):
                GGUFCompatibilityInspector().inspect(path)

    def test_rejects_invalid_tensor_alignment_and_out_of_region_offset(self):
        for tensor, expected in [
            (_tensor("bad", (2,), 0, 1), "alignment"),
            (_tensor("outside", (2,), 0, 4096), "outside"),
        ]:
            with self.subTest(expected=expected), TemporaryDirectory() as temp:
                path = Path(temp) / "model.gguf"
                path.write_bytes(_fixture([], [tensor]))
                with self.assertRaisesRegex(GGUFCompatibilityInspectionError, expected):
                    GGUFCompatibilityInspector().inspect(path)

    def test_rejects_invalid_alignment_and_duplicate_metadata_keys(self):
        for metadata, expected in [
            ([_scalar("general.alignment", 4, "<I", 3)], "power of two"),
            ([_string("general.architecture") + struct.pack("<I", 8) + _string("a")] * 2, "duplicate key"),
        ]:
            with self.subTest(expected=expected), TemporaryDirectory() as temp:
                path = Path(temp) / "model.gguf"
                path.write_bytes(_fixture(metadata, []))
                with self.assertRaisesRegex(GGUFCompatibilityInspectionError, expected):
                    GGUFCompatibilityInspector().inspect(path)

    def test_reports_tokenizer_array_cardinality_mismatch(self):
        metadata = [
            _string_array("tokenizer.ggml.tokens", ["a", "b"]),
            _array("tokenizer.ggml.scores", 6, [struct.pack("<f", 0.1)]),
            _array("tokenizer.ggml.token_type", 5, [struct.pack("<i", 1), struct.pack("<i", 1)]),
        ]
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture(metadata, []))
        self.assertFalse(result.tokenizer_arrays_consistent)

    def test_rejects_wrong_tokenizer_array_element_type_and_invalid_boolean(self):
        cases = [
            (_array("tokenizer.ggml.tokens", 5, [struct.pack("<i", 1)]), "element type"),
            (_string("tokenizer.ggml.add_bos_token") + struct.pack("<I", 7) + b"\x02", "0 or 1"),
        ]
        for entry, expected in cases:
            with self.subTest(expected=expected), TemporaryDirectory() as temp:
                path = Path(temp) / "model.gguf"
                path.write_bytes(_fixture([entry], []))
                with self.assertRaisesRegex(GGUFCompatibilityInspectionError, expected):
                    GGUFCompatibilityInspector().inspect(path)

    def test_reports_out_of_range_special_token_ids(self):
        metadata = [
            _string_array("tokenizer.ggml.tokens", ["a", "b"]),
            _scalar("tokenizer.ggml.eos_token_id", 4, "<I", 9),
        ]
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture(metadata, []))
        self.assertFalse(result.tokenizer_special_ids_in_range)

    def test_rejects_excessive_tensor_count_before_inventory_allocation(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 100_001, 0))
            with self.assertRaisesRegex(GGUFCompatibilityInspectionError, "tensor count"):
                GGUFCompatibilityInspector().inspect(path)

    def test_rejects_symlink_and_non_gguf_suffix(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.gguf"
            source.write_bytes(_fixture([], []))
            link = root / "link.gguf"
            try:
                link.symlink_to(source)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are unavailable")
            with self.assertRaises(GGUFCompatibilityInspectionError):
                GGUFCompatibilityInspector().inspect(link)
            wrong_suffix = root / "model.bin"
            wrong_suffix.write_bytes(_fixture([], []))
            with self.assertRaisesRegex(GGUFCompatibilityInspectionError, "suffix"):
                GGUFCompatibilityInspector().inspect(wrong_suffix)


    def test_rejects_tensor_storage_outside_data_region(self):
        tensor = _tensor("too_large", (32, 32), 8, 0)
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture([], [tensor], tensor_data_bytes=64))
            with self.assertRaisesRegex(
                GGUFCompatibilityInspectionError, "storage range exceeds"
            ):
                GGUFCompatibilityInspector().inspect(path)

    def test_rejects_overlapping_tensor_storage_ranges(self):
        tensors = [
            _tensor("first", (32,), 8, 0),
            _tensor("second", (32,), 8, 0),
        ]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture([], tensors, tensor_data_bytes=128))
            with self.assertRaisesRegex(
                GGUFCompatibilityInspectionError, "storage ranges overlap"
            ):
                GGUFCompatibilityInspector().inspect(path)

    def test_rejects_quantized_dimensions_not_divisible_by_block_size(self):
        tensor = _tensor("bad_q8", (31,), 8, 0)
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(_fixture([], [tensor]))
            with self.assertRaisesRegex(
                GGUFCompatibilityInspectionError, "not divisible"
            ):
                GGUFCompatibilityInspector().inspect(path)

    def test_unknown_tensor_type_is_reported_without_claiming_complete_layout(self):
        tensor = _tensor("future_type", (8,), 44, 0)
        with TemporaryDirectory() as temp:
            result = self._inspect(Path(temp), _fixture([], [tensor]))
        self.assertFalse(result.tensor_payload_layout_complete)
        self.assertEqual(result.tensor_payload_unknown_type_codes, (44,))
        self.assertIsNone(result.tensors[0].storage_size_bytes)


if __name__ == "__main__":
    unittest.main()
