import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import httpx

from agent.inference.model_artifact_downloader import (
    HuggingFaceModelArtifactDownloader,
    ModelArtifactDownloadError,
)

REVISION = "a" * 40
BODY = b"small test model bytes"
DIGEST = hashlib.sha256(BODY).hexdigest()


def _response(status, *, body=b"", headers=None, url=None):
    return httpx.Response(
        status,
        content=body,
        headers=headers,
        request=httpx.Request(
            "GET", url or f"https://huggingface.co/org/model/resolve/{REVISION}/model.gguf"
        ),
    )


class HuggingFaceModelArtifactDownloaderTests(unittest.IsolatedAsyncioTestCase):
    def _client_manager(self, responses):
        client = AsyncMock()
        managers = []
        for response in responses:
            manager = AsyncMock()
            manager.__aenter__.return_value = response
            manager.__aexit__.return_value = False
            managers.append(manager)
        client.stream = Mock(side_effect=managers)
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        return client, manager

    async def test_downloads_pinned_artifact_and_verifies_digest_before_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            response = _response(200, body=BODY, headers={"content-length": str(len(BODY))})
            _, manager = self._client_manager([response])
            with patch("agent.inference.model_artifact_downloader.httpx.AsyncClient", return_value=manager):
                result = await HuggingFaceModelArtifactDownloader().download(
                    repo_id="org/model", revision=REVISION, filename="model.gguf",
                    expected_sha256=DIGEST, model_store_root=root, consent_granted=True,
                )
            destination = root / "model.gguf"
            self.assertEqual(destination.read_bytes(), BODY)
            self.assertEqual(result["sha256"], DIGEST)
            self.assertFalse(result["generation_enabled"])
            self.assertFalse(result["model_loaded"])

    async def test_requires_explicit_consent_and_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            service = HuggingFaceModelArtifactDownloader()
            with self.assertRaisesRegex(ModelArtifactDownloadError, "consent"):
                await service.download(
                    repo_id="org/model", revision=REVISION, filename="model.gguf",
                    expected_sha256=DIGEST, model_store_root=temp, consent_granted=False,
                )
            with self.assertRaises(ModelArtifactDownloadError):
                await service.download(
                    repo_id="org/model", revision=REVISION, filename="model.gguf",
                    expected_sha256="bad", model_store_root=temp, consent_granted=True,
                )

    async def test_digest_mismatch_removes_partial_file(self):
        with tempfile.TemporaryDirectory() as temp:
            _, manager = self._client_manager([_response(200, body=BODY)])
            with patch("agent.inference.model_artifact_downloader.httpx.AsyncClient", return_value=manager):
                with self.assertRaisesRegex(ModelArtifactDownloadError, "digest_mismatch"):
                    await HuggingFaceModelArtifactDownloader().download(
                        repo_id="org/model", revision=REVISION, filename="model.gguf",
                        expected_sha256="b" * 64, model_store_root=temp, consent_granted=True,
                    )
            self.assertFalse((Path(temp) / "model.gguf").exists())
            self.assertEqual(list(Path(temp).glob("*.partial")), [])

    async def test_rejects_untrusted_redirect_host(self):
        with tempfile.TemporaryDirectory() as temp:
            response = _response(
                302,
                headers={"location": "https://attacker.example/model.gguf"},
            )
            _, manager = self._client_manager([response])
            with patch("agent.inference.model_artifact_downloader.httpx.AsyncClient", return_value=manager):
                with self.assertRaisesRegex(ModelArtifactDownloadError, "redirect_host_rejected:attacker\\.example"):
                    await HuggingFaceModelArtifactDownloader().download(
                        repo_id="org/model", revision=REVISION, filename="model.gguf",
                        expected_sha256=DIGEST, model_store_root=temp, consent_granted=True,
                    )
            self.assertFalse((Path(temp) / "model.gguf").exists())

    async def test_accepts_https_hugging_face_cdn_redirect(self):
        redirect = _response(
            302,
            headers={"location": "https://us.aws.cdn.hf.co/xet-bridge/signed-artifact"},
        )
        final = _response(
            200,
            body=BODY,
            headers={"content-length": str(len(BODY))},
            url="https://us.aws.cdn.hf.co/xet-bridge/signed-artifact",
        )
        _, manager = self._client_manager([redirect, final])
        with tempfile.TemporaryDirectory() as temp:
            with patch("agent.inference.model_artifact_downloader.httpx.AsyncClient", return_value=manager):
                result = await HuggingFaceModelArtifactDownloader().download(
                    repo_id="org/model", revision=REVISION, filename="model.gguf",
                    expected_sha256=DIGEST, model_store_root=temp, consent_granted=True,
                )
            self.assertEqual(result["sha256"], DIGEST)
            self.assertEqual((Path(temp) / "model.gguf").read_bytes(), BODY)

    async def test_concurrent_destination_creation_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            destination = root / "model.gguf"
            _, manager = self._client_manager([_response(200, body=BODY)])
            real_link = os.link

            def create_destination_then_link(source, target):
                destination.write_bytes(b"created by concurrent process")
                return real_link(source, target)

            with (
                patch("agent.inference.model_artifact_downloader.httpx.AsyncClient", return_value=manager),
                patch("agent.inference.model_artifact_downloader.os.link", side_effect=create_destination_then_link),
            ):
                with self.assertRaisesRegex(ModelArtifactDownloadError, "destination_changed"):
                    await HuggingFaceModelArtifactDownloader().download(
                        repo_id="org/model", revision=REVISION, filename="model.gguf",
                        expected_sha256=DIGEST, model_store_root=root, consent_granted=True,
                    )

            self.assertEqual(destination.read_bytes(), b"created by concurrent process")
            self.assertEqual(list(root.glob(".myagent-model-*.partial")), [])

    async def test_rejects_existing_destination_and_path_injection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "model.gguf").write_bytes(b"existing")
            service = HuggingFaceModelArtifactDownloader()
            with self.assertRaises(ModelArtifactDownloadError):
                await service.download(
                    repo_id="org/model", revision=REVISION, filename="model.gguf",
                    expected_sha256=DIGEST, model_store_root=root, consent_granted=True,
                )
            with self.assertRaises(ModelArtifactDownloadError):
                await service.download(
                    repo_id="org/model", revision=REVISION, filename="../model.gguf",
                    expected_sha256=DIGEST, model_store_root=root, consent_granted=True,
                )


if __name__ == "__main__":
    unittest.main()
