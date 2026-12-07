import io
import stat
import struct
import tempfile
import unittest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from agent.inference.runtime_upstream_acquisition import _matches_release_asset
from agent.inference.stable_diffusion_cpp_archive import (
    StableDiffusionCppArchiveError,
    extract_stable_diffusion_cpp_archive,
)


def _macho_arm64() -> bytes:
    return b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x0100000C)


def _archive(entries):
    stream = io.BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as package:
        for name, payload, mode in entries:
            item = ZipInfo(name)
            item.external_attr = (stat.S_IFREG | mode) << 16
            package.writestr(item, payload)
    return stream.getvalue()


class StableDiffusionCppArchiveTests(unittest.TestCase):
    def test_official_release_matcher_requires_exact_macos_arm64_asset_shape(self):
        self.assertTrue(_matches_release_asset(
            "leejet/stable-diffusion.cpp",
            ("darwin", "arm64"),
            "sd-master-825c96f-bin-Darwin-macOS-27.0-arm64.zip",
        ))
        self.assertFalse(_matches_release_asset(
            "leejet/stable-diffusion.cpp",
            ("darwin", "x86_64"),
            "sd-master-825c96f-bin-Darwin-macOS-27.0-arm64.zip",
        ))
        self.assertFalse(_matches_release_asset(
            "leejet/stable-diffusion.cpp",
            ("darwin", "arm64"),
            "unrelated-macos-arm64.zip",
        ))

    def test_extracts_arm64_sd_cli_from_official_zip_layout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "release.zip"
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            archive.write_bytes(_archive([
                ("bin/sd-cli", _macho_arm64(), 0o755),
                ("bin/sd-server", _macho_arm64(), 0o755),
                ("README.md", b"stable-diffusion.cpp", 0o644),
            ]))

            entrypoint = extract_stable_diffusion_cpp_archive(archive, destination)

            self.assertEqual(entrypoint, "bin/sd-cli")
            self.assertTrue((destination / entrypoint).stat().st_mode & 0o111)

    def test_rejects_archive_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "release.zip"
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            archive.write_bytes(_archive([
                ("../escape", b"no", 0o644),
                ("bin/sd-cli", _macho_arm64(), 0o755),
            ]))

            with self.assertRaisesRegex(
                StableDiffusionCppArchiveError, "path_traversal_rejected"
            ):
                extract_stable_diffusion_cpp_archive(archive, destination)

    def test_rejects_archive_without_unique_sd_cli(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "release.zip"
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            archive.write_bytes(_archive([("bin/sd-server", _macho_arm64(), 0o755)]))

            with self.assertRaisesRegex(
                StableDiffusionCppArchiveError, "cli_entrypoint_ambiguous"
            ):
                extract_stable_diffusion_cpp_archive(archive, destination)

    def test_rejects_non_arm64_sd_cli(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "release.zip"
            destination = root / "stage"
            destination.mkdir(mode=0o700)
            x86 = b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x01000007)
            archive.write_bytes(_archive([("bin/sd-cli", x86, 0o755)]))

            with self.assertRaisesRegex(
                StableDiffusionCppArchiveError, "binary_architecture_invalid"
            ):
                extract_stable_diffusion_cpp_archive(archive, destination)


if __name__ == "__main__":
    unittest.main()
