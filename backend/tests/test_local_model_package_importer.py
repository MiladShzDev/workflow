from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from agent.inference.local_model_package_importer import (
    LocalModelPackageImporter,
    LocalModelPackageImportError,
)


async def _chunks(data: bytes):
    for offset in range(0, len(data), 17):
        yield data[offset:offset + 17]


def _archive(entries: dict[str, bytes]) -> bytes:
    import io
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in entries.items():
            archive.writestr(name, payload)
    return buffer.getvalue()


class LocalModelPackageImporterTests(unittest.TestCase):
    def test_imports_arbitrary_nested_model_package_and_records_digests(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            payload = _archive({
                "flux/config.json": b'{"model_type":"flux"}',
                "flux/weights.safetensors": b"model weights",
                "flux/tokenizer/tokenizer.json": b"{}",
            })
            result = asyncio.run(LocalModelPackageImporter().import_stream(
                _chunks(payload),
                archive_name="flux-local.zip",
                model_store_root=root,
                content_length=len(payload),
            ))
            package = result["package"]
            package_path = Path(package["path"])
            marker = json.loads((package_path / ".myagent-local-package.json").read_text())
            self.assertEqual(result["status"], "imported_digest_verified")
            self.assertEqual(marker["source_kind"], "local_package")
            self.assertEqual(marker["status"], "imported_digest_verified")
            self.assertEqual(marker["file_count"], 3)
            self.assertEqual(len(marker["manifest_sha256"]), 64)
            self.assertTrue(all(len(entry["sha256"]) == 64 for entry in marker["files"]))
            self.assertFalse(result["generation_enabled"])
            self.assertFalse(result["model_loaded"])
            self.assertFalse(result["source_file_deleted"])
            self.assertEqual(
                (package_path / "contents/flux/weights.safetensors").read_bytes(),
                b"model weights",
            )

    def test_rejects_path_traversal_without_publishing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            payload = _archive({"../escape.bin": b"bad"})
            with self.assertRaises(LocalModelPackageImportError) as raised:
                asyncio.run(LocalModelPackageImporter().import_stream(
                    _chunks(payload), archive_name="bad.zip", model_store_root=root,
                ))
            self.assertEqual(raised.exception.code, "unsafe_package_entry")
            self.assertEqual(list(root.iterdir()), [])

    def test_rejects_symbolic_link_entries(self):
        import io
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            buffer = io.BytesIO()
            info = zipfile.ZipInfo("model/link")
            info.create_system = 3
            info.external_attr = (0o120777 << 16)
            with zipfile.ZipFile(buffer, "w") as archive:
                archive.writestr(info, b"../../outside")
            with self.assertRaises(LocalModelPackageImportError) as raised:
                asyncio.run(LocalModelPackageImporter().import_stream(
                    _chunks(buffer.getvalue()), archive_name="links.zip", model_store_root=root,
                ))
            self.assertEqual(raised.exception.code, "unsupported_package_entry_type")
            self.assertEqual(list(root.iterdir()), [])

    def test_rejects_non_zip_and_invalid_archive_name(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            with self.assertRaises(LocalModelPackageImportError) as bad_name:
                asyncio.run(LocalModelPackageImporter().import_stream(
                    _chunks(b"not a zip"), archive_name="../bad.zip", model_store_root=root,
                ))
            self.assertEqual(bad_name.exception.code, "invalid_package_filename")
            with self.assertRaises(LocalModelPackageImportError) as bad_archive:
                asyncio.run(LocalModelPackageImporter().import_stream(
                    _chunks(b"not a zip"), archive_name="model.zip", model_store_root=root,
                ))
            self.assertEqual(bad_archive.exception.code, "invalid_model_package_archive")
            self.assertEqual(list(root.iterdir()), [])

    def test_distinguishes_corrupt_zip_payload_from_non_zip_input(self):
        import io
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            payload = bytearray(_archive({"model.bin": b"A" * 10000}))
            with zipfile.ZipFile(io.BytesIO(payload), "r") as archive:
                info = archive.getinfo("model.bin")
                offset = info.header_offset
                name_length = int.from_bytes(payload[offset + 26:offset + 28], "little")
                extra_length = int.from_bytes(payload[offset + 28:offset + 30], "little")
                data_offset = offset + 30 + name_length + extra_length
                payload[data_offset + info.compress_size // 2] ^= 0xFF
            with self.assertRaises(LocalModelPackageImportError) as raised:
                asyncio.run(LocalModelPackageImporter().import_stream(
                    _chunks(bytes(payload)), archive_name="corrupt.zip", model_store_root=root,
                ))
            self.assertEqual(raised.exception.code, "corrupt_model_package_archive")
            self.assertEqual(list(root.iterdir()), [])

    def test_rejects_duplicate_package_content_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            payload = _archive({"model.bin": b"same model"})
            importer = LocalModelPackageImporter()
            first = asyncio.run(importer.import_stream(
                _chunks(payload), archive_name="first.zip", model_store_root=root,
            ))
            with self.assertRaises(LocalModelPackageImportError) as raised:
                asyncio.run(importer.import_stream(
                    _chunks(payload), archive_name="second.zip", model_store_root=root,
                ))
            self.assertEqual(raised.exception.code, "model_package_already_exists")
            self.assertTrue(Path(first["package"]["path"]).is_dir())


if __name__ == "__main__":
    unittest.main()
