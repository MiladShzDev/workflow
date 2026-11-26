import asyncio
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.model_package_downloader import (
    HuggingFaceModelPackageDownloader,
    ModelPackageDownloadError,
)
from api.native_inference import list_managed_whisper_models


class WhisperCppModelPackageTests(unittest.TestCase):
    def test_downloader_requires_official_repo_and_asr_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            downloader = HuggingFaceModelPackageDownloader()
            with self.assertRaisesRegex(
                ModelPackageDownloadError, "invalid_whisper_cpp_model_package"
            ):
                asyncio.run(downloader.download(
                    repo_id="untrusted/fork",
                    revision="a" * 40,
                    files=[{
                        "filename": "ggml-base.bin",
                        "sha256": hashlib.sha256(b"model").hexdigest(),
                        "size_bytes": 5,
                    }],
                    model_store_root=temporary,
                    consent_granted=True,
                    package_type="whisper_cpp",
                    model_metadata={"pipeline_tag": "automatic-speech-recognition"},
                ))

    def test_downloader_rejects_non_whisper_artifact_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            downloader = HuggingFaceModelPackageDownloader()
            with self.assertRaisesRegex(
                ModelPackageDownloadError, "invalid_whisper_cpp_model_package"
            ):
                asyncio.run(downloader.download(
                    repo_id="ggerganov/whisper.cpp",
                    revision="a" * 40,
                    files=[{
                        "filename": "README.md",
                        "sha256": hashlib.sha256(b"model").hexdigest(),
                        "size_bytes": 5,
                    }],
                    model_store_root=temporary,
                    consent_granted=True,
                    package_type="whisper_cpp",
                    model_metadata={"pipeline_tag": "automatic-speech-recognition"},
                ))

    def test_inventory_exposes_only_completed_source_pinned_model_packages(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "whisper-package"
            package.mkdir()
            model = package / "ggml-base.bin"
            model.write_bytes(b"model-bytes")
            digest = hashlib.sha256(model.read_bytes()).hexdigest()
            marker = {
                "repo_id": "ggerganov/whisper.cpp",
                "revision": "b" * 40,
                "package_type": "whisper_cpp",
                "status": "downloaded_and_digest_verified",
                "model_metadata": {"pipeline_tag": "automatic-speech-recognition"},
                "files": [{
                    "filename": "ggml-base.bin",
                    "sha256": digest,
                    "size_bytes": model.stat().st_size,
                }],
            }
            (package / ".myagent-package-complete.json").write_text(
                json.dumps(marker), encoding="utf-8"
            )
            with patch(
                "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                return_value=SimpleNamespace(model_root=root),
            ):
                result = asyncio.run(list_managed_whisper_models())

        self.assertEqual(len(result["models"]), 1)
        self.assertEqual(
            result["models"][0]["model_id"],
            "ggerganov/whisper.cpp@" + "b" * 40 + "#ggml-base.bin",
        )
        self.assertEqual(result["models"][0]["sha256"], digest)
        self.assertEqual(result["models"][0]["format"], "whisper")


if __name__ == "__main__":
    unittest.main()
