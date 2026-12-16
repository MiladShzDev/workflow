from __future__ import annotations

import asyncio
import errno
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from agent.inference.model_package_downloader import (
    HuggingFaceModelPackageDownloader,
    ModelPackageDownloadError,
    _http_error_code,
    _storage_error_code,
    _validate_file,
    _validate_model_metadata,
)


class ModelPackageDownloaderContractTests(unittest.TestCase):
    def test_model_directory_is_revision_scoped_and_inside_storage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = HuggingFaceModelPackageDownloader.model_directory(root, "org/model", "a" * 40)
            same = HuggingFaceModelPackageDownloader.model_directory(root, "org/model", "a" * 40)
            other = HuggingFaceModelPackageDownloader.model_directory(root, "org/model", "b" * 40)
            self.assertEqual(first, same)
            self.assertNotEqual(first, other)
            self.assertEqual(first.parent, root.resolve())

    def test_rejects_path_traversal_and_invalid_hash(self):
        digest = hashlib.sha256(b"x").hexdigest()
        with self.assertRaises(ModelPackageDownloadError):
            _validate_file({"filename": "../model.gguf", "sha256": digest})
        with self.assertRaises(ModelPackageDownloadError):
            _validate_file({"filename": "model.gguf", "sha256": "not-a-digest"})

    def test_accepts_single_gguf_artifact_larger_than_8_gib_within_package_limit(self):
        digest = hashlib.sha256(b"x").hexdigest()
        size = 8 * 1024**3 + 1
        filename, actual_digest, accepted_size = _validate_file({
            "filename": "model.gguf",
            "sha256": digest,
            "size_bytes": size,
        })
        self.assertEqual(filename, "model.gguf")
        self.assertEqual(actual_digest, digest)
        self.assertEqual(accepted_size, size)

    def test_rejects_single_artifact_larger_than_64_gib_package_limit(self):
        digest = hashlib.sha256(b"x").hexdigest()
        with self.assertRaises(ModelPackageDownloadError):
            _validate_file({
                "filename": "model.gguf",
                "sha256": digest,
                "size_bytes": 64 * 1024**3 + 1,
            })

    def test_rejects_symlinked_model_store(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            real = base / "real"
            real.mkdir()
            link = base / "link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ModelPackageDownloadError):
                HuggingFaceModelPackageDownloader.model_directory(link, "org/model", "a" * 40)




    def test_hugging_face_http_failures_have_actionable_error_codes(self):
        self.assertEqual(_http_error_code(401), "hugging_face_authentication_required")
        self.assertEqual(_http_error_code(403), "hugging_face_access_denied")
        self.assertEqual(_http_error_code(429), "hugging_face_rate_limited")
        self.assertEqual(_http_error_code(503), "hugging_face_service_unavailable")

    def test_disk_full_error_has_a_distinct_category(self):
        self.assertEqual(_storage_error_code(OSError(errno.ENOSPC, "disk full")), "insufficient_disk_space")

    def test_rejects_malformed_hugging_face_token_before_download(self):
        with tempfile.TemporaryDirectory() as temp:
            downloader = HuggingFaceModelPackageDownloader()
            with self.assertRaisesRegex(ModelPackageDownloadError, "invalid_hugging_face_token"):
                asyncio.run(downloader.download(
                    repo_id="org/model", revision="a" * 40,
                    files=[{"filename": "model.gguf", "sha256": hashlib.sha256(b"x").hexdigest(), "size_bytes": 1}],
                    model_store_root=Path(temp), consent_granted=True, hf_token="not-a-token",
                ))

    def test_bearer_token_is_sent_to_hugging_face_origin(self):
        seen = []
        async def handler(request):
            seen.append(request.headers.get("authorization"))
            return httpx.Response(403, request=request)
        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(transport=httpx.MockTransport(handler))
            with self.assertRaisesRegex(ModelPackageDownloadError, "hugging_face_access_denied"):
                await downloader.download(
                    repo_id="org/model", revision="e" * 40,
                    files=[{"filename": "model.gguf", "sha256": hashlib.sha256(b"x").hexdigest(), "size_bytes": 1}],
                    model_store_root=root, consent_granted=True, hf_token="hf_oauth_" + "a" * 564,
                )
        with tempfile.TemporaryDirectory() as temp:
            asyncio.run(run(Path(temp)))
        self.assertEqual(seen, ["Bearer " + "hf_oauth_" + "a" * 564])

    def test_bearer_token_is_stripped_before_signed_cdn_redirect(self):
        seen = []
        async def handler(request):
            seen.append((request.url.host, request.headers.get("authorization")))
            if request.url.host == "huggingface.co":
                return httpx.Response(302, headers={"location": "https://cdn.huggingface.co/signed-file"}, request=request)
            return httpx.Response(403, request=request)
        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(transport=httpx.MockTransport(handler))
            with self.assertRaisesRegex(ModelPackageDownloadError, "hugging_face_access_denied"):
                await downloader.download(
                    repo_id="org/model", revision="f" * 40,
                    files=[{"filename": "model.gguf", "sha256": hashlib.sha256(b"x").hexdigest(), "size_bytes": 1}],
                    model_store_root=root, consent_granted=True, hf_token="hf_abcdefghij123456",
                )
        with tempfile.TemporaryDirectory() as temp:
            asyncio.run(run(Path(temp)))
        self.assertEqual(seen[0], ("huggingface.co", "Bearer hf_abcdefghij123456"))
        self.assertEqual(seen[1], ("cdn.huggingface.co", None))

    def test_insufficient_disk_space_fails_before_network_request(self):
        async def handler(request):
            raise AssertionError("network must not be contacted when disk preflight fails")
        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(transport=httpx.MockTransport(handler))
            with patch("agent.inference.model_package_downloader.shutil.disk_usage") as disk_usage:
                disk_usage.return_value = type("Usage", (), {"free": 0})()
                with self.assertRaisesRegex(ModelPackageDownloadError, "insufficient_disk_space"):
                    await downloader.download(
                        repo_id="org/model", revision="1" * 40,
                        files=[{"filename": "model.gguf", "sha256": hashlib.sha256(b"x").hexdigest(), "size_bytes": 1}],
                        model_store_root=root, consent_granted=True,
                    )
        with tempfile.TemporaryDirectory() as temp:
            asyncio.run(run(Path(temp)))


    def test_mlx_image_package_uses_same_verified_downloader_without_gguf_parser(self):

        payload = b'{"_class_name":"StableDiffusionPipeline"}'
        digest = hashlib.sha256(payload).hexdigest()

        async def handler(request):
            self.assertEqual(request.url.host, "huggingface.co")
            return httpx.Response(200, content=payload, request=request)

        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(transport=httpx.MockTransport(handler))
            return await downloader.download(
                repo_id="org/image-model", revision="c" * 40,
                files=[{"filename": "model_index.json", "sha256": digest, "size_bytes": len(payload)}],
                model_store_root=root, consent_granted=True, package_type="mlx_image",
            )

        with tempfile.TemporaryDirectory() as temporary:
            result = asyncio.run(run(Path(temporary)))
            self.assertEqual(result["status"], "downloaded_and_digest_verified")
            self.assertEqual(result["package_type"], "mlx_image")
            marker = json.loads((Path(result["model_directory"]) / ".myagent-package-complete.json").read_text("utf-8"))
            self.assertEqual(marker["package_type"], "mlx_image")
            self.assertEqual(marker["files"][0]["sha256"], digest)

    def test_generic_model_package_persists_source_task_metadata(self):

        payload = b"opaque-weight-bytes"
        digest = hashlib.sha256(payload).hexdigest()
        metadata = {
            "pipeline_tag": "video_generation",
            "architectures": ["VideoTransformerV2"],
            "model_type": "video_transformer",
            "library_name": "transformers",
            "tags": ["video-generation"],
            "metadata_source": "hugging_face_pinned_revision",
        }

        async def handler(request):
            return httpx.Response(200, content=payload, request=request)

        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(
                transport=httpx.MockTransport(handler)
            )
            return await downloader.download(
                repo_id="org/video-model",
                revision="9" * 40,
                files=[{
                    "filename": "model.safetensors",
                    "sha256": digest,
                    "size_bytes": len(payload),
                }],
                model_store_root=root,
                consent_granted=True,
                package_type="model_package",
                model_metadata=metadata,
            )

        with tempfile.TemporaryDirectory() as temporary:
            result = asyncio.run(run(Path(temporary)))
            self.assertEqual(result["package_type"], "model_package")
            marker = json.loads(
                (Path(result["model_directory"]) / ".myagent-package-complete.json")
                .read_text("utf-8")
            )
            self.assertEqual(marker["model_metadata"]["pipeline_tag"], "video_generation")
            self.assertEqual(marker["model_metadata"]["architectures"], ["VideoTransformerV2"])

    def test_rejects_invalid_model_task_metadata(self):

        with self.assertRaisesRegex(ModelPackageDownloadError, "invalid_model_metadata"):
            _validate_model_metadata({"pipeline_tag": "Video Generation"})

    def test_rejects_unknown_package_type(self):
        with tempfile.TemporaryDirectory() as temporary:
            downloader = HuggingFaceModelPackageDownloader()
            with self.assertRaisesRegex(ModelPackageDownloadError, "unsupported_model_package_type"):
                asyncio.run(downloader.download(
                    repo_id="org/model", revision="d" * 40,
                    files=[{"filename": "model.gguf", "sha256": hashlib.sha256(b"x").hexdigest(), "size_bytes": 1}],
                    model_store_root=Path(temporary), consent_granted=True, package_type="unknown",
                ))


    def test_accepts_nested_non_lfs_files_pinned_by_git_blob_sha1(self):

        payload = b'{"model_type":"diffusion"}'
        git_sha1 = hashlib.sha1(f"blob {len(payload)}\0".encode("ascii") + payload).hexdigest()
        filename = "transformer/config/model_config.json"

        async def handler(request):
            return httpx.Response(200, content=payload, request=request)

        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(transport=httpx.MockTransport(handler))
            return await downloader.download(
                repo_id="org/image-model", revision="e" * 40,
                files=[{
                    "filename": filename, "git_sha1": git_sha1, "size_bytes": len(payload),
                }],
                model_store_root=root, consent_granted=True, package_type="mlx_image",
            )

        with tempfile.TemporaryDirectory() as temporary:
            result = asyncio.run(run(Path(temporary)))
            self.assertEqual(result["status"], "downloaded_and_digest_verified")
            artifact = Path(result["model_directory"]) / filename
            self.assertEqual(artifact.read_bytes(), payload)
            self.assertEqual(result["files"][0]["git_sha1"], git_sha1)
            self.assertEqual(result["files"][0]["sha256"], hashlib.sha256(payload).hexdigest())

    def test_git_blob_sha1_digest_requires_safe_relative_path(self):

        git_sha1 = "a" * 40
        self.assertEqual(
            _validate_file({
                "filename": "unet/config.json", "git_sha1": git_sha1, "size_bytes": 12,
            })[1],
            "git-sha1:" + git_sha1,
        )
        with self.assertRaises(ModelPackageDownloadError):
            _validate_file({
                "filename": "../outside.json", "git_sha1": git_sha1, "size_bytes": 12,
            })


    def test_complete_download_extends_verified_subset_manifest(self):
        existing_payload = b'{"model_type":"test"}'
        missing_payload = b'{"tokenizer":"test"}'
        existing_sha = hashlib.sha256(existing_payload).hexdigest()
        missing_sha = hashlib.sha256(missing_payload).hexdigest()

        async def handler(request):
            self.assertTrue(request.url.path.endswith("/tokenizer_config.json"))
            return httpx.Response(200, content=missing_payload, request=request)

        async def run(root):
            downloader = HuggingFaceModelPackageDownloader(
                transport=httpx.MockTransport(handler)
            )
            folder = downloader.model_directory(root, "org/model", "a" * 40)
            (folder / "config.json").write_bytes(existing_payload)
            old_manifest = {
                "repo_id": "org/model",
                "revision": "a" * 40,
                "package_type": "model_package",
                "model_metadata": {},
                "files": [{
                    "filename": "config.json",
                    "sha256": existing_sha,
                    "git_sha1": None,
                    "size_bytes": len(existing_payload),
                }],
            }
            (folder / ".myagent-package.json").write_text(
                json.dumps(old_manifest), encoding="utf-8"
            )
            result = await downloader.download(
                repo_id="org/model",
                revision="a" * 40,
                files=[
                    {"filename": "config.json", "sha256": existing_sha, "size_bytes": len(existing_payload)},
                    {"filename": "tokenizer_config.json", "sha256": missing_sha, "size_bytes": len(missing_payload)},
                ],
                model_store_root=root,
                consent_granted=True,
                package_type="model_package",
            )
            return result, folder

        with tempfile.TemporaryDirectory() as temporary:
            result, folder = asyncio.run(run(Path(temporary)))
            self.assertEqual(result["status"], "downloaded_and_digest_verified")
            self.assertEqual((folder / "config.json").read_bytes(), existing_payload)
            self.assertEqual((folder / "tokenizer_config.json").read_bytes(), missing_payload)
            marker = json.loads(
                (folder / ".myagent-package-complete.json").read_text("utf-8")
            )
            self.assertTrue(marker["package_complete"])
            self.assertEqual(
                {item["filename"] for item in marker["files"]},
                {"config.json", "tokenizer_config.json"},
            )

if __name__ == "__main__":
    unittest.main()
