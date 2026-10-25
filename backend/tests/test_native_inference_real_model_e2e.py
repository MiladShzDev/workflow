"""Opt-in real download-to-local-generation smoke test.

This test contacts Hugging Face and downloads a real, immutable GGUF artifact.
It never downloads or installs llama.cpp. Enable it only on a developer machine
with an explicitly configured, compatible llama.cpp CLI and sufficient disk/RAM.
"""
from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime import RuntimeRegistry
from api.native_inference import router


_RUN_REAL_E2E = os.environ.get("MYAGENT_RUN_REAL_MODEL_E2E") == "1"


@unittest.skipUnless(
    _RUN_REAL_E2E,
    "set MYAGENT_RUN_REAL_MODEL_E2E=1 to enable the network/model/runtime E2E test",
)
class RealModelDownloadToGenerationE2ETests(unittest.TestCase):
    """Prove the pinned HF download can be loaded and generate a real response."""

    def test_pinned_download_to_local_gguf_generation(self) -> None:
        repo_id = os.environ.get("MYAGENT_E2E_HF_REPO_ID", "").strip()
        revision = os.environ.get("MYAGENT_E2E_HF_REVISION", "").strip()
        filename = os.environ.get("MYAGENT_E2E_HF_FILENAME", "").strip()
        executable_raw = os.environ.get("MYAGENT_LLAMA_CPP_EXECUTABLE", "").strip()

        self.assertTrue(repo_id, "MYAGENT_E2E_HF_REPO_ID is required")
        self.assertRegex(revision, r"^[0-9a-f]{40}$", "use an immutable 40-char commit SHA")
        self.assertTrue(filename.lower().endswith(".gguf"), "select one exact GGUF filename")
        self.assertTrue(executable_raw, "MYAGENT_LLAMA_CPP_EXECUTABLE is required")
        executable = Path(executable_raw).expanduser()
        self.assertTrue(executable.is_absolute(), "llama.cpp executable path must be absolute")
        self.assertTrue(executable.is_file(), "configured llama.cpp executable must exist")
        self.assertTrue(os.access(executable, os.X_OK), "configured llama.cpp executable must be executable")

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry(executable)
        app.include_router(router)

        with tempfile.TemporaryDirectory(prefix="myagent-real-model-e2e-") as state_root:
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": state_root}, clear=False):
                with TestClient(app) as client:
                    setup = client.post("/api/v1/native-inference/storage/setup")
                    self.assertEqual(setup.status_code, 200, setup.text)
                    self.assertTrue(setup.json()["model_root_ready"])

                    review = client.get(
                        "/api/v1/native-inference/hugging-face/review",
                        params={"repo_id": repo_id, "revision": revision, "filename": filename},
                    )
                    self.assertEqual(review.status_code, 200, review.text)
                    reviewed = review.json()
                    self.assertTrue(reviewed.get("review_metadata_complete"))
                    digest = reviewed.get("expected_sha256")
                    self.assertIsInstance(digest, str)
                    self.assertRegex(digest, r"^[0-9a-f]{64}$")

                    download = client.post(
                        "/api/v1/native-inference/hugging-face/download",
                        json={
                            "repo_id": repo_id,
                            "revision": revision,
                            "filename": filename,
                            "expected_sha256": digest,
                            "consent_granted": True,
                        },
                    )
                    self.assertEqual(download.status_code, 200, download.text)
                    downloaded = download.json()
                    self.assertEqual(downloaded.get("status"), "downloaded_and_digest_verified")
                    self.assertEqual(downloaded.get("sha256"), digest)
                    model_path = downloaded.get("path")
                    self.assertIsInstance(model_path, str)
                    self.assertTrue(Path(model_path).is_file())

                    generation = client.post(
                        "/api/v1/native-inference/gguf/generate",
                        json={
                            "model_path": model_path,
                            "prompt": "Reply with a brief greeting.",
                            "max_tokens": 16,
                        },
                    )
                    self.assertEqual(generation.status_code, 200, generation.text)
                    result = generation.json()
                    self.assertEqual(result.get("status"), "completed")
                    self.assertTrue(result.get("model_loaded"))
                    self.assertTrue(result.get("generation_enabled"))
                    self.assertIsInstance(result.get("response"), str)
                    self.assertTrue(result["response"].strip(), "real model returned an empty response")
                    self.assertFalse(result.get("runtime_acquisition_enabled", True))


if __name__ == "__main__":
    unittest.main()
