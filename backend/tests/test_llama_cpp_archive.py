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
    return b"\\xcf\\xfa\\xed\\xfe" + struct.pack("<I", 0x0100000C) + b"\\x00" * 24


class LlamaCppArchiveTests(unittest.TestCase):
    def test_extracts_tar_gz_and_returns_unique_cli_entrypoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                payload = b"#!/bin/sh\nexit 0\n"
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

    def test_rejects_tar_symlink(self):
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
                LlamaCppArchiveError, "link_or_special_file_rejected"
            ):
                extract_llama_cpp_archive(archive, destination)

    def test_rejects_x86_64_cli_inside_arm64_release_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "runtime.tar.gz"
            payload = b"\\xcf\\xfa\\xed\\xfe" + struct.pack("<I", 0x01000007) + b"\\x00" * 24
            with tarfile.open(archive, "w:gz") as output:
                item = tarfile.TarInfo("bin/llama-cli")
                item.size = len(payload)
                item.mode = 0o755
                output.addfile(item, io.BytesIO(payload))
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            with self.assertRaisesRegex(
                LlamaCppArchiveError, "cli_architecture_invalid"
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
