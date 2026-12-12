"""Focused tests for exact managed CogVideoX package resolution."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.cogvideox_video_model import (
    CogVideoXModelPackageError,
    resolve_cogvideox_video_model,
)


class CogVideoXVideoModelResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "models"
        self.root.mkdir()
        self.package = self.root / "org--cogvideox"
        self.package.mkdir()
        self.revision = "a" * 40
        self.repo_id = "org/cogvideox"
        self.model_id = f"{self.repo_id}@{self.revision}"
        self.metadata = {
            "pipeline_tag": "text-to-video",
            "architectures": ["CogVideoXTransformer3DModel"],
            "model_type": "cogvideox",
            "library_name": "diffusers",
            "tags": [],
            "metadata_source": "hugging_face_pinned_revision",
        }
        self.files = {
            "model_index.json": json.dumps({
                "_class_name": "CogVideoXPipeline",
                "_diffusers_version": "0.0.0",
            }).encode(),
            "transformer/diffusion_pytorch_model.safetensors": b"verified-cogvideox-weights",
        }
        for name, data in self.files.items():
            path = self.package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self._write_markers()
        self.entry = {
            "model_id": self.model_id,
            "source": {
                "kind": "hugging_face",
                "model_id": self.repo_id,
                "revision": self.revision,
                "artifact_id": "transformer/diffusion_pytorch_model.safetensors",
            },
            "package_id": self.package.name,
            "primary_artifact": "transformer/diffusion_pytorch_model.safetensors",
            "path": str(
                self.package / "transformer/diffusion_pytorch_model.safetensors"
            ),
            "format": "safetensors",
        }

    def _write_markers(self) -> None:
        records = []
        completed = []
        for name, data in self.files.items():
            digest = hashlib.sha256(data).hexdigest()
            records.append({
                "filename": name,
                "sha256": digest,
                "git_sha1": None,
                "size_bytes": len(data),
            })
            completed.append({
                "filename": name,
                "path": str(self.package / name),
                "sha256": digest,
                "git_sha1": None,
                "size_bytes": len(data),
            })
        source = {
            "repo_id": self.repo_id,
            "revision": self.revision,
            "package_type": "model_package",
            "model_metadata": self.metadata,
            "files": records,
        }
        completion = {
            **source,
            "status": "downloaded_and_digest_verified",
            "package_complete": True,
            "files": completed,
        }
        (self.package / ".myagent-package.json").write_text(
            json.dumps(source), encoding="utf-8"
        )
        (self.package / ".myagent-package-complete.json").write_text(
            json.dumps(completion), encoding="utf-8"
        )

    def test_resolves_exact_pinned_cogvideox_t2v_package(self) -> None:
        result = resolve_cogvideox_video_model(self.entry, self.root)
        self.assertTrue(result.ready)
        self.assertEqual(result.model.model_id, self.model_id)
        self.assertEqual(result.model.revision, self.revision)
        self.assertEqual(result.model.architecture, "cogvideox_t2v")
        self.assertEqual(result.model.task, "video_generation")
        self.assertEqual(result.model.artifact_format, "safetensors")
        self.assertEqual(len(result.artifacts), 1)
        self.assertEqual(result.artifacts[0].role, "primary_model")
        self.assertEqual(result.artifacts[0].package_root, self.package.resolve())
        self.assertEqual(
            result.capabilities.modes,
            ("text_to_video",),
        )

    def test_rejects_inventory_revision_drift(self) -> None:
        entry = dict(self.entry)
        entry["model_id"] = f"{self.repo_id}@{'b' * 40}"
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_MODEL_IDENTITY_UNVERIFIED"
        ):
            resolve_cogvideox_video_model(entry, self.root)

    def test_rejects_non_cogvideox_source_architecture(self) -> None:
        self.metadata["architectures"] = ["OtherVideoTransformer"]
        self._write_markers()
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_MODEL_ARCHITECTURE_UNVERIFIED"
        ):
            resolve_cogvideox_video_model(self.entry, self.root)

    def test_rejects_ambiguous_multiple_safetensors_artifacts(self) -> None:
        extra = self.package / "text_encoder/model.safetensors"
        extra.parent.mkdir(parents=True)
        extra.write_bytes(b"second-weight-file")
        self.files["text_encoder/model.safetensors"] = extra.read_bytes()
        self._write_markers()
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_PRIMARY_ARTIFACT_AMBIGUOUS"
        ):
            resolve_cogvideox_video_model(self.entry, self.root)

    def test_rejects_digest_drift_before_resolution(self) -> None:
        (self.package / "transformer/diffusion_pytorch_model.safetensors").write_bytes(
            b"tampered-weight-file"
        )
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_MODEL_PACKAGE_DIGEST_MISMATCH"
        ):
            resolve_cogvideox_video_model(self.entry, self.root)

    def test_rejects_unlisted_package_file(self) -> None:
        (self.package / "unexpected.bin").write_bytes(b"unlisted")
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_MODEL_PACKAGE_FILE_SET_MISMATCH"
        ):
            resolve_cogvideox_video_model(self.entry, self.root)

    def test_rejects_completion_record_path_drift(self) -> None:
        completion_path = self.package / ".myagent-package-complete.json"
        completion = json.loads(completion_path.read_text(encoding="utf-8"))
        completion["files"][0]["path"] = str(
            self.package / ".myagent-package.json"
        )
        completion_path.write_text(json.dumps(completion), encoding="utf-8")
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_MODEL_PACKAGE_FILE_INVALID"
        ):
            resolve_cogvideox_video_model(self.entry, self.root)

    def test_rejects_pipeline_index_for_another_diffusers_class(self) -> None:
        index = self.package / "model_index.json"
        index.write_text(json.dumps({"_class_name": "DiffusionPipeline"}), encoding="utf-8")
        self.files["model_index.json"] = index.read_bytes()
        self._write_markers()
        with self.assertRaisesRegex(
            CogVideoXModelPackageError, "COGVIDEOX_DIFFUSERS_PIPELINE_UNSUPPORTED"
        ):
            resolve_cogvideox_video_model(self.entry, self.root)


if __name__ == "__main__":
    unittest.main()
