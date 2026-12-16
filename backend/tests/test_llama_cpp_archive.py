from __future__ import annotations

import io
import struct
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from agent.inference.llama_cpp_archive import (
    LlamaCppArchiveError,
    extract_llama_cpp_archive,
)


def macho_arm64() -> bytes:
    return b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x0100000C) + b"\x00" * 24


class LlamaCppArchiveTests(unittest.TestCase):
    def test_extracts_tar_gz_and_returns_unique_cli_entrypoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                payload = macho_arm64()
                item = tarfile.TarInfo("llama-b5000/bin/llama-cli")
                item.size = len(payload)
                item.mode = 0o755
                output.addfile(item, io.BytesIO(payload))
                library = b"library"
                item = tarfile.TarInfo("llama-b5000/lib/libllama.dylib")
                item.size = len(library)
                item.mode = 0o644
                output.addfile(item, io.BytesIO(library))
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            entrypoint = extract_llama_cpp_archive(archive, destination)
            self.assertEqual(entrypoint, "llama-b5000/bin/llama-cli")
            self.assertTrue((destination / entrypoint).stat().st_mode & 0o111)

    def test_extracts_zip_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.zip"
            info = zipfile.ZipInfo("bin/llama-cli")
            info.external_attr = (0o100755 << 16)
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr(info, macho_arm64())
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            self.assertEqual(
                extract_llama_cpp_archive(archive, destination),
                "bin/llama-cli",
            )

    def test_rejects_tar_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("../escape")
                item.size = 1
                output.addfile(item, io.BytesIO(b"x"))
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "path_traversal_rejected"
            ):
                extract_llama_cpp_archive(archive, destination)
            self.assertFalse((root / "escape").exists())

    def test_materializes_internal_tar_symlink_chains_as_regular_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            library = b"versioned dylib payload"
            with tarfile.open(archive, "w:gz") as output:
                alias = tarfile.TarInfo("llama-b5000/lib/libggml.dylib")
                alias.type = tarfile.SYMTYPE
                alias.linkname = "libggml.1.dylib"
                output.addfile(alias)
                version_alias = tarfile.TarInfo("llama-b5000/lib/libggml.1.dylib")
                version_alias.type = tarfile.SYMTYPE
                version_alias.linkname = "libggml.1.1.1.dylib"
                output.addfile(version_alias)
                item = tarfile.TarInfo("llama-b5000/lib/libggml.1.1.1.dylib")
                item.size = len(library)
                item.mode = 0o644
                output.addfile(item, io.BytesIO(library))
                payload = macho_arm64()
                cli = tarfile.TarInfo("llama-b5000/bin/llama-cli")
                cli.size = len(payload)
                cli.mode = 0o755
                output.addfile(cli, io.BytesIO(payload))
            destination = root / "stage"
            destination.mkdir(mode=0o700)

            entrypoint = extract_llama_cpp_archive(archive, destination)

            self.assertEqual(entrypoint, "llama-b5000/bin/llama-cli")
            for name in ("libggml.dylib", "libggml.1.dylib", "libggml.1.1.1.dylib"):
                alias_path = destination / "llama-b5000/lib" / name
                self.assertTrue(alias_path.is_file())
                self.assertFalse(alias_path.is_symlink())
                self.assertEqual(alias_path.read_bytes(), library)
                self.assertEqual(alias_path.stat().st_nlink, 1)

    def test_rejects_tar_symlink_target_outside_archive_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("package/lib/libbad.dylib")
                item.type = tarfile.SYMTYPE
                item.linkname = "../../../outside"
                output.addfile(item)
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "symlink_target_invalid"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_tar_symlink_with_missing_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("package/lib/libmissing.dylib")
                item.type = tarfile.SYMTYPE
                item.linkname = "not-present.dylib"
                output.addfile(item)
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "symlink_target_invalid"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_tar_symlink_cycle(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                first = tarfile.TarInfo("package/lib/first.dylib")
                first.type = tarfile.SYMTYPE
                first.linkname = "second.dylib"
                output.addfile(first)
                second = tarfile.TarInfo("package/lib/second.dylib")
                second.type = tarfile.SYMTYPE
                second.linkname = "first.dylib"
                output.addfile(second)
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "symlink_cycle_rejected"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_entries_nested_under_tar_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                link = tarfile.TarInfo("package/alias")
                link.type = tarfile.SYMTYPE
                link.linkname = "target"
                output.addfile(link)
                target = tarfile.TarInfo("package/target")
                target.size = 1
                output.addfile(target, io.BytesIO(b"x"))
                nested = tarfile.TarInfo("package/alias/child")
                nested.size = 1
                output.addfile(nested, io.BytesIO(b"x"))
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "link_or_special_file_rejected"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_tar_hardlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("package/lib/libhard.dylib")
                item.type = tarfile.LNKTYPE
                item.linkname = "package/lib/libtarget.dylib"
                output.addfile(item)
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "link_or_special_file_rejected"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_tar_absolute_symlink_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("bin/llama-cli")
                item.type = tarfile.SYMTYPE
                item.linkname = "/tmp/evil"
                output.addfile(item)
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "symlink_target_invalid"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_x86_64_cli_inside_arm64_release_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            payload = b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x01000007) + b"\x00" * 24
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("bin/llama-cli")
                item.size = len(payload)
                item.mode = 0o755
                output.addfile(item, io.BytesIO(payload))
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "binary_architecture_invalid"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_archive_without_unique_executable_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                payload = b"not executable"
                item = tarfile.TarInfo("bin/llama-cli")
                item.size = len(payload)
                item.mode = 0o644
                output.addfile(item, io.BytesIO(payload))
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "cli_entrypoint_ambiguous"
            ):
                extract_llama_cpp_archive(archive, destination)


if __name__ == "__main__":
    unittest.main()
