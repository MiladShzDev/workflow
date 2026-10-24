"""Opt-in live Hugging Face download smoke test.

This downloads one small, pinned artifact to a temporary directory, verifies it
against the Hub's LFS SHA-256 metadata, and deletes it when the process exits.
It never loads or executes the artifact. It is deliberately not part of unittest
discovery because it requires network access and explicit user consent.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

import httpx

from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService
from agent.inference.model_artifact_downloader import HuggingFaceModelArtifactDownloader


_HF_API_ROOT = "https://huggingface.co/api/models"
_MAX_METADATA_BYTES = 2 * 1024 * 1024
_MAX_SMOKE_ARTIFACT_BYTES = 16 * 1024 * 1024


async def _resolve_current_revision(repo_id: str) -> str:
    url = f"{_HF_API_ROOT}/{repo_id}"
    async with httpx.AsyncClient(timeout=10.0, trust_env=False, follow_redirects=False) as client:
        async with client.stream("GET", url, headers={"Accept": "application/json"}) as response:
            response.raise_for_status()
            declared_length = response.headers.get("content-length")
            if declared_length is not None and int(declared_length) > _MAX_METADATA_BYTES:
                raise RuntimeError("Hub metadata response exceeded size limit")
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > _MAX_METADATA_BYTES:
                    raise RuntimeError("Hub metadata response exceeded size limit")
                body.extend(chunk)
    payload = json.loads(body.decode("utf-8"))
    revision = payload.get("sha") if isinstance(payload, dict) else None
    if not isinstance(revision, str) or len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise RuntimeError("Hub did not return an immutable commit SHA")
    return revision


async def main() -> int:
    if os.environ.get("MYAGENT_HF_LIVE_DOWNLOAD_CONSENT") != "YES":
        print("Refusing live network download: set MYAGENT_HF_LIVE_DOWNLOAD_CONSENT=YES after reviewing the target.")
        return 2

    repo_id = os.environ.get("MYAGENT_HF_REPO_ID", "tensorblock/tiny-mistral-test-GGUF").strip()
    filename = os.environ.get("MYAGENT_HF_FILENAME", "tiny-mistral-test-Q2_K.gguf").strip()
    try:
        revision = await _resolve_current_revision(repo_id)
        review = await HuggingFaceMetadataReviewService().review(repo_id, revision, filename)
        expected_sha256 = review.get("expected_sha256")
        if review.get("review_metadata_complete") is not True or not isinstance(expected_sha256, str):
            raise RuntimeError("Selected artifact has no usable SHA-256 in Hub metadata; refusing download")

        with tempfile.TemporaryDirectory(prefix="myagent-hf-live-smoke-") as temp:
            result = await HuggingFaceModelArtifactDownloader(
                max_artifact_bytes=_MAX_SMOKE_ARTIFACT_BYTES
            ).download(
                repo_id=repo_id,
                revision=revision,
                filename=filename,
                expected_sha256=expected_sha256,
                model_store_root=Path(temp),
                consent_granted=True,
            )
            downloaded_path = Path(str(result["path"]))
            if downloaded_path.stat().st_size != result["size_bytes"]:
                raise RuntimeError("Downloaded artifact size did not match the reported size")
            print(json.dumps({
                "status": result["status"],
                "repo_id": repo_id,
                "revision": revision,
                "filename": filename,
                "size_bytes": result["size_bytes"],
                "sha256": result["sha256"],
                "digest_matches_review_metadata": result["sha256"] == expected_sha256,
                "generation_enabled": result["generation_enabled"],
                "model_loaded": result["model_loaded"],
                "artifact_removed_on_exit": True,
            }, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        print(f"Live Hugging Face smoke test failed closed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
