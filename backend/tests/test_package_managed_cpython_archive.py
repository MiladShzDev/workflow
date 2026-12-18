from __future__ import annotations

import hashlib
import io
import tarfile
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from scripts import package_managed_cpython_archive as packager


class PackageManagedCPythonArchiveTests(unittest.TestCase):
    def _archive(self, path: Path, *, traversal: bool = False) -> bytes:
        contents = {
            "python/bin/python3.13": (b"interpreter", 0o755),
            "python/lib/python3.13/LICENSE.txt": (b"license", 0o644),
            "python/lib/python3.13/__future__.py": (b"stdlib", 0o644),
            "python/lib/libpython3.13.dylib": (b"library", 0o644),
        }
        with tarfile.open(path, "w:gz") as archive:
            for name, (payload, mode) in contents.items():
                info = tarfile.TarInfo("../escape" if traversal else name)
                info.size = len(payload)
                info.mode = mode
                archive.addfile(info, io.BytesIO(payload))
        return path.read_bytes()

    def _arguments(self, archive: Path, destination: Path, data: bytes) -> Namespace:
        return Namespace(
            archive=archive,
            destination=destination,
            release="20261124",
            asset="cpython-3.13.18+20261124-aarch64-apple-darwin-install_only.tar.gz",
            asset_id="788328707",
            asset_size=len(data),
            asset_sha256=hashlib.sha256(data).hexdigest(),
            python_version="3.13.18",
        )

    def test_packages_only_verified_runtime_files_and_records_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "python.tar.gz"
            destination = root / "managed-cpython-3.13"
            data = self._archive(archive)

            result = packager.package_archive(
                self._arguments(archive, destination, data)
            )

            self.assertEqual(result, destination)
            self.assertTrue((destination / "python/bin/python3.13").stat().st_mode & 0o111)
            self.assertIn(
                '"python_version": "3.13.18"',
                (destination / "PROVENANCE.json").read_text(encoding="utf-8"),
            )
            self.assertFalse((root / "escape").exists())

    def test_rejects_traversal_before_publishing_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "python.tar.gz"
            destination = root / "managed-cpython-3.13"
            data = self._archive(archive, traversal=True)

            with self.assertRaisesRegex(ValueError, "archive_member_invalid"):
                packager.package_archive(
                    self._arguments(archive, destination, data)
                )

            self.assertFalse(destination.exists())
            self.assertFalse((root / "escape").exists())

    def test_rejects_digest_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "python.tar.gz"
            destination = root / "managed-cpython-3.13"
            data = self._archive(archive)
            arguments = self._arguments(archive, destination, data)
            arguments.asset_sha256 = "0" * 64

            with self.assertRaisesRegex(ValueError, "digest_mismatch"):
                packager.package_archive(arguments)

            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
