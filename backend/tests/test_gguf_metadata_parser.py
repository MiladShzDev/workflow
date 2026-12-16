import hashlib
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference import GGUFMetadataParser, GGUFParseError


def _gguf_string(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack("<Q", len(encoded)) + encoded


def _gguf_scalar(key: str, value_type: int, fmt: str, value: int) -> bytes:
    return _gguf_string(key) + struct.pack("<I", value_type) + struct.pack(fmt, value)


class GGUFMetadataParserTests(unittest.TestCase):
    def _write_model(self, root: Path, metadata: bytes, metadata_count: int, version: int = 3) -> Path:
        path = root / "fixture.gguf"
        path.write_bytes(b"GGUF" + struct.pack("<IQQ", version, 0, metadata_count) + metadata)
        return path

    def test_reads_selected_metadata_without_reading_tensor_payload(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            entries = [
                _gguf_string("general.architecture") + struct.pack("<I", 8) + _gguf_string("llama"),
                _gguf_string("general.name") + struct.pack("<I", 8) + _gguf_string("Example model"),
                _gguf_scalar("llama.context_length", 4, "<I", 4096),
                _gguf_scalar("llama.block_count", 4, "<I", 32),
                _gguf_scalar("general.file_type", 4, "<I", 15),
            ]
            path = self._write_model(root, b"".join(entries), len(entries))
            with path.open("ab") as handle:
                handle.write(b"tensor payload must not be parsed")
            result = GGUFMetadataParser().parse(path)
            self.assertEqual(result.version, 3)
            self.assertEqual(result.architecture, "llama")
            self.assertEqual(result.model_name, "Example model")
            self.assertEqual(result.context_length, 4096)
            self.assertEqual(result.block_count, 32)
            self.assertEqual(result.file_type, 15)

    def test_extracts_embedded_chat_template_as_inert_text_with_digest(self):
        template = "{% if json_schema %}{{ json_schema }}{% endif %}"
        entry = (
            _gguf_string("tokenizer.chat_template")
            + struct.pack("<I", 8)
            + _gguf_string(template)
        )
        with TemporaryDirectory() as temp:
            path = self._write_model(Path(temp), entry, 1)
            result = GGUFMetadataParser().extract_chat_template(path)
        self.assertEqual(result.template, template)
        self.assertEqual(result.utf8_bytes, len(template.encode("utf-8")))
        self.assertEqual(
            result.sha256, hashlib.sha256(template.encode("utf-8")).hexdigest()
        )

    def test_chat_template_extraction_rejects_missing_wrong_type_and_oversized_value(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            missing = self._write_model(root, b"", 0)
            with self.assertRaisesRegex(GGUFParseError, "unavailable"):
                GGUFMetadataParser().extract_chat_template(missing)

            wrong_type_entry = _gguf_scalar(
                "tokenizer.chat_template", 4, "<I", 1
            )
            wrong_type = self._write_model(root, wrong_type_entry, 1)
            with self.assertRaisesRegex(GGUFParseError, "must be a GGUF string"):
                GGUFMetadataParser().extract_chat_template(wrong_type)

            oversized_entry = (
                _gguf_string("tokenizer.chat_template")
                + struct.pack("<I", 8)
                + _gguf_string("x" * (GGUFMetadataParser.MAX_CHAT_TEMPLATE_BYTES + 1))
            )
            oversized = self._write_model(root, oversized_entry, 1)
            with self.assertRaisesRegex(GGUFParseError, "length limit"):
                GGUFMetadataParser().extract_chat_template(oversized)

    def test_extracts_bounded_tokenizer_samples_and_special_tokens(self):
        tokens = ["<pad>", "<bos>", "<eos>", "<unk>", "hello", "world"]
        entries = [
            _gguf_string("tokenizer.ggml.tokens")
            + struct.pack("<I", 9)
            + struct.pack("<IQ", 8, len(tokens))
            + b"".join(_gguf_string(token) for token in tokens),
            _gguf_string("tokenizer.ggml.model")
            + struct.pack("<I", 8)
            + _gguf_string("llama"),
            _gguf_scalar("tokenizer.ggml.bos_token_id", 4, "<I", 1),
            _gguf_scalar("tokenizer.ggml.eos_token_id", 4, "<I", 2),
            _gguf_scalar("tokenizer.ggml.unknown_token_id", 4, "<I", 3),
            _gguf_scalar("tokenizer.ggml.padding_token_id", 4, "<I", 0),
            _gguf_string("tokenizer.ggml.add_bos_token")
            + struct.pack("<I", 7) + b"\x01",
            _gguf_string("tokenizer.ggml.add_eos_token")
            + struct.pack("<I", 7) + b"\x00",
        ]
        with TemporaryDirectory() as temp:
            path = self._write_model(Path(temp), b"".join(entries), len(entries))
            result = GGUFMetadataParser().extract_tokenizer_sample(path, [5])
        self.assertEqual(result.tokenizer_model, "llama")
        self.assertEqual(result.vocab_count, len(tokens))
        self.assertEqual(dict(result.token_samples), {
            0: "<pad>", 1: "<bos>", 2: "<eos>", 3: "<unk>",
            4: "hello", 5: "world",
        })
        self.assertEqual(dict(result.special_token_ids), {
            "bos": 1, "eos": 2, "padding": 0, "unknown": 3,
        })
        self.assertTrue(result.add_bos_token)
        self.assertFalse(result.add_eos_token)

    def test_tokenizer_sample_rejects_out_of_range_ids_and_wrong_array_type(self):
        tokens = ["a", "b"]
        entry = (
            _gguf_string("tokenizer.ggml.tokens")
            + struct.pack("<I", 9) + struct.pack("<IQ", 8, 2)
            + b"".join(_gguf_string(token) for token in tokens)
        )
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = self._write_model(root, entry, 1)
            with self.assertRaisesRegex(GGUFParseError, "outside the vocabulary"):
                GGUFMetadataParser().extract_tokenizer_sample(path, [2])

            wrong = (
                _gguf_string("tokenizer.ggml.tokens")
                + struct.pack("<I", 9) + struct.pack("<IQ", 6, 1)
                + struct.pack("<f", 0.5)
            )
            wrong_path = self._write_model(root, wrong, 1)
            with self.assertRaisesRegex(GGUFParseError, "must contain strings"):
                GGUFMetadataParser().extract_tokenizer_sample(wrong_path)

    def test_tokenizer_sample_rejects_out_of_range_special_id(self):
        tokens = ["a", "b"]
        entries = [
            _gguf_string("tokenizer.ggml.tokens") + struct.pack("<I", 9)
            + struct.pack("<IQ", 8, 2)
            + b"".join(_gguf_string(token) for token in tokens),
            _gguf_scalar("tokenizer.ggml.bos_token_id", 4, "<I", 9),
        ]
        with TemporaryDirectory() as temp:
            path = self._write_model(Path(temp), b"".join(entries), len(entries))
            with self.assertRaisesRegex(GGUFParseError, "special-token ID"):
                GGUFMetadataParser().extract_tokenizer_sample(path)

    def test_rejects_bad_magic_and_unsupported_version(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            bad_magic = root / "bad.gguf"
            bad_magic.write_bytes(b"NOPE" + struct.pack("<IQQ", 3, 0, 0))
            with self.assertRaises(GGUFParseError):
                GGUFMetadataParser().parse(bad_magic)
            bad_version = root / "version.gguf"
            bad_version.write_bytes(b"GGUF" + struct.pack("<IQQ", 99, 0, 0))
            with self.assertRaises(GGUFParseError):
                GGUFMetadataParser().parse(bad_version)

    def test_rejects_excessive_metadata_count(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "large.gguf"
            path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 4097))
            with self.assertRaises(GGUFParseError):
                GGUFMetadataParser().parse(path)

    def test_rejects_truncated_metadata(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "truncated.gguf"
            path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + b"\x05")
            with self.assertRaises(GGUFParseError):
                GGUFMetadataParser().parse(path)

    def test_rejects_non_gguf_suffix(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.bin"
            path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 0))
            with self.assertRaises(GGUFParseError):
                GGUFMetadataParser().parse(path)


if __name__ == "__main__":
    unittest.main()
