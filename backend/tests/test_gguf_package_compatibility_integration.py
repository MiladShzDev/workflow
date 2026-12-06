from __future__ import annotations

import asyncio
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

import httpx

from agent.inference.model_package_downloader import (
    HuggingFaceModelPackageDownloader,
    ModelPackageDownloadError,
)


def _gguf_string(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack("<Q", len(encoded)) + encoded


def _gguf_tensor(name: str, offset: int) -> bytes:
    return _gguf_string(name) + struct.pack("<IQQIQ", 2, 4, 4, 0, offset)


def _gguf_fixture(
    *, duplicate_tensor_names: bool = False, architecture: str = "llama"
) -> bytes:
    metadata = (
        _gguf_string("general.architecture")
        + struct.pack("<I", 8)
        + _gguf_string(architecture)
    )
    if architecture == "gemma3":
        metadata += (
            _gguf_string("gemma3.block_count") + struct.pack("<I", 4)
            + struct.pack("<I", 26)
            + _gguf_string("gemma3.context_length") + struct.pack("<I", 4)
            + struct.pack("<I", 32768)
        )
    tensors = [_gguf_tensor("token_embd.weight", 0)]
    if duplicate_tensor_names:
        tensors.append(_gguf_tensor("token_embd.weight", 32))
    metadata_count = 3 if architecture == "gemma3" else 1
    header = b"GGUF" + struct.pack("<IQQ", 3, len(tensors), metadata_count) + metadata
    descriptors = b"".join(tensors)
    unaligned = len(header) + len(descriptors)
    data_offset = (unaligned + 31) // 32 * 32
    return header + descriptors + b"\x00" * (data_offset - unaligned) + b"\x00" * 64


class GGUFPackageCompatibilityIntegrationTests(unittest.TestCase):
    def _download(self, payload: bytes, root: Path):
        digest = hashlib.sha256(payload).hexdigest()

        async def handler(request):
            return httpx.Response(200, content=payload, request=request)

        async def run():
            downloader = HuggingFaceModelPackageDownloader(
                transport=httpx.MockTransport(handler)
            )
            return await downloader.download(
                repo_id="org/gguf-model",
                revision="a" * 40,
                files=[{
                    "filename": "model.gguf",
                    "sha256": digest,
                    "size_bytes": len(payload),
                }],
                model_store_root=root,
                consent_granted=True,
            )

        return asyncio.run(run())

    def test_gguf_package_persists_bounded_compatibility_inventory(self):
        payload = _gguf_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            result = self._download(payload, Path(temporary))
            self.assertFalse(result["ready"])
            self.assertFalse(result["generation_enabled"])
            report = result["gguf_metadata"][0]["compatibility_inventory"]
            self.assertEqual(report["architecture"], "llama")
            self.assertEqual(report["tensor_count"], 1)
            self.assertEqual(report["tensors"][0]["name"], "token_embd.weight")
            self.assertEqual(report["tensors"][0]["type_label"], "F32")
            self.assertEqual(report["tensor_type_counts"][0]["type_label"], "F32")
            self.assertTrue(report["tensor_payload_layout_complete"])
            self.assertEqual(
                report["ggml_layout_source_revision"],
                "c8abb2d842ab729f9a5fb819f6348fd0d62518ef",
            )
            self.assertEqual(report["tensor_payload_unknown_type_codes"], [])
            self.assertEqual(report["tensors"][0]["storage_size_bytes"], 64)
            marker_path = (
                Path(result["model_directory"]) / ".myagent-package-complete.json"
            )
            marker = json.loads(marker_path.read_text("utf-8"))
            self.assertEqual(
                marker["gguf_metadata"][0]["compatibility_inventory"],
                report,
            )
            self.assertEqual(
                marker["status"],
                "downloaded_digest_verified_and_gguf_validated",
            )

    def test_gemma3_architecture_metadata_is_persisted_in_completion_marker(self):
        payload = _gguf_fixture(architecture="gemma3")
        with tempfile.TemporaryDirectory() as temporary:
            result = self._download(payload, Path(temporary))
            report = result["gguf_metadata"][0]["compatibility_inventory"]
            self.assertEqual(report["architecture"], "gemma3")
            self.assertEqual(report["architecture_metadata"]["gemma3.block_count"], 26)
            self.assertEqual(
                report["architecture_metadata"]["gemma3.context_length"], 32768
            )
            self.assertEqual(
                report["architecture_metadata_source_revision"],
                "c8abb2d842ab729f9a5fb819f6348fd0d62518ef",
            )
            marker_path = (
                Path(result["model_directory"]) / ".myagent-package-complete.json"
            )
            marker = json.loads(marker_path.read_text("utf-8"))
            self.assertEqual(
                marker["gguf_metadata"][0]["compatibility_inventory"],
                report,
            )

    def test_duplicate_tensor_names_fail_before_completion_marker_publication(self):
        payload = _gguf_fixture(duplicate_tensor_names=True)
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(
                ModelPackageDownloadError,
                "model_package_gguf_compatibility_inspection_failed",
            ):
                self._download(payload, Path(temporary))
            package_dirs = list(Path(temporary).iterdir())
            self.assertEqual(len(package_dirs), 1)
            self.assertFalse(
                (package_dirs[0] / ".myagent-package-complete.json").exists()
            )


if __name__ == "__main__":
    unittest.main()
