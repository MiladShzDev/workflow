from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import httpx

from agent.inference.comfyui_package_installer import (
    ComfyUINodePackageInstallError,
    ComfyUINodePackageSetInstaller,
    _raw_file_url,
    _source_parts,
)


class ComfyUINodePackageInstallerTests(unittest.IsolatedAsyncioTestCase):
    def package(self, **overrides):
        values = {
            "package_id": "sample-node",
            "version": "1.0.0",
            "source_repository": "https://github.com/example/sample-node",
            "source_revision": "a" * 40,
            "files": (),
            "dependencies": (),
            "declared_capabilities": ("models.read",),
            "node_classes": (),
            "review_status": "approved",
            "review_evidence_id": "review-1",
            "license_id": "MIT",
            "provenance_url": "https://github.com/example/sample-node",
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_source_repository_requires_exact_github_origin(self):
        for source in (
            "http://github.com/example/repo",
            "https://github.com.evil.example/example/repo",
            "https://user@github.com/example/repo",
            "https://github.com/example/repo.git",
            "https://github.com/example/repo?ref=main",
            "https://github.com/example/repo/tree/main",
        ):
            with self.subTest(source=source), self.assertRaises(
                ComfyUINodePackageInstallError
            ):
                _source_parts(self.package(source_repository=source))

    def test_source_file_url_is_pinned_and_each_path_segment_is_quoted(self):
        package = self.package()
        self.assertEqual(
            _raw_file_url(package, "custom nodes/model file.py"),
            "https://raw.githubusercontent.com/example/sample-node/"
            + "a" * 40
            + "/custom%20nodes/model%20file.py",
        )

    def test_constructor_rejects_symlink_store_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "store"
            target.mkdir()
            link = root / "link"
            link.symlink_to(target, target_is_directory=True)
            with self.assertRaises(ComfyUINodePackageInstallError):
                ComfyUINodePackageSetInstaller(link)

    async def test_acquires_exact_pinned_file_and_checks_digest(self):
        data = b"trusted package source"
        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                content=data,
                headers={"content-length": str(len(data))},
            )
        )
        async with httpx.AsyncClient(transport=transport) as client:
            with tempfile.TemporaryDirectory() as temporary:
                installer = ComfyUINodePackageSetInstaller(
                    Path(temporary), client=client
                )
                destination = Path(temporary) / "stage" / "sample-node" / "node.py"
                package = self.package()
                await installer._acquire_file(
                    package,
                    "node.py",
                    destination,
                    expected_size=len(data),
                    expected_sha256=hashlib.sha256(data).hexdigest(),
                    cancel_event=None,
                )
                self.assertEqual(destination.read_bytes(), data)
                await installer.close()

    async def test_rejects_source_digest_mismatch(self):
        data = b"tampered"
        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                content=data,
                headers={"content-length": str(len(data))},
            )
        )
        async with httpx.AsyncClient(transport=transport) as client:
            with tempfile.TemporaryDirectory() as temporary:
                installer = ComfyUINodePackageSetInstaller(
                    Path(temporary), client=client
                )
                with self.assertRaisesRegex(
                    ComfyUINodePackageInstallError,
                    "COMFYUI_NODE_PACKAGE_SOURCE_DIGEST_MISMATCH",
                ):
                    await installer._acquire_file(
                        self.package(),
                        "node.py",
                        Path(temporary) / "stage" / "node.py",
                        expected_size=len(data),
                        expected_sha256="a" * 64,
                        cancel_event=None,
                    )
                await installer.close()

    async def test_close_only_closes_owned_http_client(self):
        with tempfile.TemporaryDirectory() as temporary:
            client = httpx.AsyncClient()
            installer = ComfyUINodePackageSetInstaller(
                Path(temporary), client=client
            )
            await installer.close()
            self.assertFalse(client.is_closed)
            await client.aclose()

    async def test_closed_installer_rejects_install_before_consent(self):
        with tempfile.TemporaryDirectory() as temporary:
            installer = ComfyUINodePackageSetInstaller(Path(temporary))
            await installer.close()
            with self.assertRaisesRegex(
                ComfyUINodePackageInstallError,
                "COMFYUI_NODE_PACKAGE_INSTALLER_CLOSED",
            ):
                await installer.install_approved(
                    catalog=None,
                    binding=None,
                    reviewed=None,
                    current=None,
                    decision_id="0" * 32,
                    decision_store=None,
                )


if __name__ == "__main__":
    unittest.main()
