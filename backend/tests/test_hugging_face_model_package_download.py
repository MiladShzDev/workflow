from __future__ import annotations

import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.inference.model_package_downloader import (
    HuggingFaceModelPackageDownloader,
    ModelPackageDownloadError,
    _validate_file,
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


if __name__ == "__main__":
    unittest.main()
