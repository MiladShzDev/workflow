from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile

from scripts.prepare_diffusers_macos_wheelhouse import (
    WheelhouseBuildError,
    _read_report,
    _run_offline_video_export_smoke,
    _verify_wheel,
)


class PrepareDiffusersMacosWheelhouseTests(unittest.TestCase):
    def _report(
        self,
        *,
        url: str = (
            "https://files.pythonhosted.org/packages/aa/"
            "demo_pkg-1.0-py3-none-any.whl"
        ),
        digest: str | None = None,
    ) -> dict:
        return {
            "version": "1",
            "install": [{
                "is_direct": False,
                "is_yanked": False,
                "metadata": {
                    "name": "demo-pkg",
                    "version": "1.0",
                    "requires_python": ">=3.9",
                    "requires_dist": [],
                },
                "download_info": {
                    "url": url,
                    "archive_info": {
                        "hashes": {"sha256": digest or "a" * 64},
                    },
                },
            }],
        }

    def test_reads_bounded_pypi_wheel_report(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(json.dumps(self._report()), encoding="utf-8")
            packages = _read_report(report)
        self.assertEqual(len(packages), 1)
        self.assertEqual(packages[0]["project"], "demo-pkg")
        self.assertEqual(packages[0]["filename"], "demo_pkg-1.0-py3-none-any.whl")

    def test_rejects_non_pypi_artifact_host(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(
                json.dumps(
                    self._report(
                        url="https://example.com/demo_pkg-1.0-py3-none-any.whl"
                    )
                ),
                encoding="utf-8",
            )
            with self.assertRaises(WheelhouseBuildError):
                _read_report(report)

    def test_rejects_non_wheel_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(
                json.dumps(
                    self._report(
                        url=(
                            "https://files.pythonhosted.org/packages/aa/"
                            "demo_pkg-1.0.tar.gz"
                        )
                    )
                ),
                encoding="utf-8",
            )
            with self.assertRaises(WheelhouseBuildError):
                _read_report(report)

    def test_rejects_invalid_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(
                json.dumps(self._report(digest="not-a-digest")),
                encoding="utf-8",
            )
            with self.assertRaises(WheelhouseBuildError):
                _read_report(report)

    def test_verifies_actual_wheel_metadata_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wheel = Path(directory) / "demo_pkg-1.0-py3-none-any.whl"
            metadata = (
                "Metadata-Version: 2.1\n"
                "Name: demo-pkg\n"
                "Version: 1.0\n\n"
            )
            with ZipFile(wheel, "w") as archive:
                archive.writestr("demo_pkg-1.0.dist-info/METADATA", metadata)
            digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
            expected = {
                "project": "demo-pkg",
                "version": "1.0",
                "filename": wheel.name,
                "sha256": digest,
            }
            self.assertGreater(_verify_wheel(wheel, expected), 0)

    def test_ignores_nested_vendored_dist_info_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wheel = Path(directory) / "demo_pkg-1.0-py3-none-any.whl"
            metadata = (
                "Metadata-Version: 2.1\n"
                "Name: demo-pkg\n"
                "Version: 1.0\n\n"
            )
            with ZipFile(wheel, "w") as archive:
                archive.writestr("demo_pkg-1.0.dist-info/METADATA", metadata)
                archive.writestr(
                    "demo_pkg/_vendor/other-1.0.dist-info/METADATA",
                    "vendored metadata",
                )
            digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
            expected = {
                "project": "demo-pkg",
                "version": "1.0",
                "filename": wheel.name,
                "sha256": digest,
                "requires_python": None,
                "requires_dist": [],
            }
            self.assertGreater(_verify_wheel(wheel, expected), 0)

    def test_rejects_multiple_root_dist_info_metadata_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wheel = Path(directory) / "demo_pkg-1.0-py3-none-any.whl"
            metadata = (
                "Metadata-Version: 2.1\n"
                "Name: demo-pkg\n"
                "Version: 1.0\n\n"
            )
            with ZipFile(wheel, "w") as archive:
                archive.writestr("demo_pkg-1.0.dist-info/METADATA", metadata)
                archive.writestr("other-1.0.dist-info/METADATA", metadata)
            digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
            expected = {
                "project": "demo-pkg",
                "version": "1.0",
                "filename": wheel.name,
                "sha256": digest,
            }
            with self.assertRaisesRegex(
                WheelhouseBuildError,
                r"metadata_files=2",
            ):
                _verify_wheel(wheel, expected)

    def test_rejects_wheel_digest_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wheel = Path(directory) / "demo_pkg-1.0-py3-none-any.whl"
            with ZipFile(wheel, "w") as archive:
                archive.writestr(
                    "demo_pkg-1.0.dist-info/METADATA",
                    "Metadata-Version: 2.1\nName: demo-pkg\nVersion: 1.0\n\n",
                )
            expected = {
                "project": "demo-pkg",
                "version": "1.0",
                "filename": wheel.name,
                "sha256": "0" * 64,
            }
            with self.assertRaises(WheelhouseBuildError):
                _verify_wheel(wheel, expected)


    def test_offline_video_export_smoke_validates_mp4_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            python = root / "python"
            python.touch()
            def fake_run(arguments):
                self.assertIn("export_to_video", arguments[2])
                Path(arguments[-1]).write_bytes(
                    b"\\x00\\x00\\x00\\x18ftypmp42\\x00\\x00\\x00\\x00"
                )
                return ""
            with patch(
                "scripts.prepare_diffusers_macos_wheelhouse._run",
                side_effect=fake_run,
            ):
                _run_offline_video_export_smoke(python, root)

    def test_offline_video_export_smoke_rejects_non_mp4_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            python = root / "python"
            python.touch()
            with (
                patch(
                    "scripts.prepare_diffusers_macos_wheelhouse._run",
                    side_effect=lambda arguments: Path(arguments[-1]).write_bytes(
                        b"not-an-mp4-file"
                    ),
                ),
                self.assertRaisesRegex(
                    WheelhouseBuildError,
                    "diffusers_video_export_smoke_invalid",
                ),
            ):
                _run_offline_video_export_smoke(python, root)


if __name__ == "__main__":
    unittest.main()
