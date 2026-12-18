from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import resolve_comfyui_macos_dependencies as resolver

PINNED_REQUIREMENTS = """comfyui-frontend-package==1.59.6
comfyui-workflow-templates==0.11.121
comfyui-embedded-docs==0.5.17
torch
torchsde
torchvision
numpy>=1.25.0
einops
transformers>=4.50.3
tokenizers>=0.13.3
sentencepiece
safetensors>=0.4.2
aiohttp>=3.11.8
yarl>=1.18.0
pyyaml
Pillow>=10.1.0
scipy
tqdm
psutil
alembic
SQLAlchemy>=2.0.0
filelock
av>=17.0.0
comfy-aimdo==0.6.0
comfy-kitchen==0.2.41
requests
simpleeval>=1.0.0
blake3

#non essential dependencies:
kornia>=0.7.1
spandrel
pydantic~=2.0
pydantic-settings~=2.0
PyOpenGL>=3.1.8
comfy-angle
"""


class ComfyUIMacOSResolverTests(unittest.TestCase):
    def _report(self, *, url: str | None = None, digest: str = "a" * 64) -> dict:
        return {
            "version": "1",
            "install": [
                {
                    "is_direct": False,
                    "is_yanked": False,
                    "requested": True,
                    "metadata": {
                        "name": "demo-pkg",
                        "version": "1.0",
                        "requires_python": ">=3.9",
                        "requires_dist": [],
                    },
                    "download_info": {
                        "url": url
                        or (
                            "https://files.pythonhosted.org/packages/aa/"
                            "demo_pkg-1.0-py3-none-any.whl"
                        ),
                        "archive_info": {"hashes": {"sha256": digest}},
                    },
                }
            ],
        }

    def test_loads_exact_pinned_core_roots_and_excludes_nonessential(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory)
            (checkout / "requirements.txt").write_text(
                PINNED_REQUIREMENTS, encoding="utf-8"
            )
            with patch.object(resolver, "_run", return_value=resolver.COMFYUI_COMMIT):
                roots, digest = resolver.load_roots(checkout)
        self.assertEqual(len(roots), 28)
        self.assertEqual(digest, resolver.REQUIREMENTS_SHA256)
        self.assertTrue(
            {
                "kornia>=0.7.1",
                "spandrel",
                "pydantic~=2.0",
                "pydantic-settings~=2.0",
                "PyOpenGL>=3.1.8",
                "comfy-angle",
            }.isdisjoint(roots)
        )
        self.assertIn("torch", roots)

    def test_rejects_requirements_digest_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory)
            (checkout / "requirements.txt").write_text(
                PINNED_REQUIREMENTS + "# drift\n", encoding="utf-8"
            )
            with (
                patch.object(resolver, "_run", return_value=resolver.COMFYUI_COMMIT),
                self.assertRaisesRegex(
                    resolver.ComfyUIResolutionError,
                    "COMFYUI_PINNED_REQUIREMENTS_MISMATCH",
                ),
            ):
                resolver.load_roots(checkout)

    def test_validates_pip_report_and_normalizes_package_name(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(json.dumps(self._report()), encoding="utf-8")
            packages = resolver.validate_report(report)
        self.assertEqual(packages[0]["project"], "demo-pkg")
        self.assertEqual(packages[0]["filename"], "demo_pkg-1.0-py3-none-any.whl")
        self.assertFalse(packages[0]["is_direct"])
        self.assertTrue(packages[0]["requested"])

    def test_rejects_direct_url_requirement(self):
        payload = self._report()
        payload["install"][0]["is_direct"] = True
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(
                resolver.ComfyUIResolutionError, "COMFYUI_PIP_DIRECT_URL_REJECTED"
            ):
                resolver.validate_report(report)

    def test_rejects_artifact_from_unapproved_host(self):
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
            with self.assertRaisesRegex(
                resolver.ComfyUIResolutionError, "COMFYUI_PIP_ARTIFACT_REJECTED"
            ):
                resolver.validate_report(report)

    def test_rejects_sdist_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(
                json.dumps(
                    self._report(
                        url="https://files.pythonhosted.org/packages/aa/demo_pkg-1.0.tar.gz"
                    )
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                resolver.ComfyUIResolutionError, "COMFYUI_PIP_ARTIFACT_REJECTED"
            ):
                resolver.validate_report(report)

    def test_rejects_missing_sha256(self):
        payload = self._report()
        payload["install"][0]["download_info"]["archive_info"]["hashes"] = {}
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(
                resolver.ComfyUIResolutionError, "COMFYUI_PIP_ARTIFACT_REJECTED"
            ):
                resolver.validate_report(report)

    def test_rejects_nonwheel_or_incompatible_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text(
                json.dumps(
                    self._report(
                        url="https://files.pythonhosted.org/packages/aa/"
                        "demo_pkg-1.0-cp311-cp311-win_amd64.whl"
                    )
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                resolver.ComfyUIResolutionError, "COMFYUI_PIP_WHEEL_INCOMPATIBLE"
            ):
                resolver.validate_report(report)

    def test_nightly_profile_fails_closed_before_resolution(self):
        with (
            patch.object(resolver, "validate_host", return_value={"os": "darwin"}),
            tempfile.TemporaryDirectory() as directory,
            self.assertRaisesRegex(
                resolver.ComfyUIResolutionError,
                "COMFYUI_TORCH_NIGHTLY_SOURCE_NOT_APPROVED",
            ),
        ):
            resolver.resolve(
                Path(directory) / "source",
                Path(directory) / "output",
                "nightly",
            )

    def test_subprocess_failure_diagnostic_redacts_url_credentials(self):
        completed = SimpleNamespace(
            returncode=1,
            stdout="",
            stderr="failed to fetch https://resolver-user:resolver-secret@example.com/file",
        )
        output = StringIO()
        with (
            patch.object(resolver.subprocess, "run", return_value=completed),
            redirect_stderr(output),
            self.assertRaisesRegex(
                resolver.ComfyUIResolutionError,
                "COMFYUI_PIP_RESOLUTION_FAILED",
            ),
        ):
            resolver._run(["pip", "install", "demo"])
        self.assertIn("https://[REDACTED]@example.com/file", output.getvalue())
        self.assertNotIn("resolver-secret", output.getvalue())

    def test_rejects_symlinked_source_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            actual = root / "actual"
            actual.mkdir()
            alias = root / "alias"
            alias.symlink_to(actual, target_is_directory=True)
            with (
                patch.object(resolver, "validate_host", return_value={"os": "darwin"}),
                self.assertRaisesRegex(
                    resolver.ComfyUIResolutionError,
                    "COMFYUI_SOURCE_CHECKOUT_INVALID",
                ),
            ):
                resolver.resolve(alias, root / "output", "stable-pypi")


if __name__ == "__main__":
    unittest.main()
