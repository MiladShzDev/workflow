from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_artifact_resolver import (
    ComfyUIArtifactError,
    ComfyUIManagedArtifactRecord,
    ComfyUIManagedArtifactResolver,
    ComfyUIManagedReference,
)


class ComfyUIManagedArtifactResolverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "comfyui"
        for relative in ("models/checkpoints", "input", "output"):
            (self.root / relative).mkdir(parents=True, exist_ok=True)
        self.resolver = ComfyUIManagedArtifactResolver(self.root)
        self.payload = b"trusted managed image"
        (self.root / "input" / "image.png").write_bytes(self.payload)
        self.reference = ComfyUIManagedReference("input_asset", "asset-1")
        self.record = self._record("image.png", self.payload)

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def _key(reference: ComfyUIManagedReference) -> str:
        return f"{reference.kind}:{reference.reference_id}"

    def _record(
        self, path: str, payload: bytes, *, reference: ComfyUIManagedReference | None = None
    ) -> ComfyUIManagedArtifactRecord:
        return ComfyUIManagedArtifactRecord(
            reference=reference or self.reference,
            relative_path=path,
            size_bytes=len(payload),
            sha256=hashlib.sha256(payload).hexdigest(),
        )

    def test_resolves_exact_input_and_returns_immutable_typed_mapping(self) -> None:
        resolved = self.resolver.resolve(
            references=(self.reference,),
            records={self._key(self.reference): self.record},
        )
        self.assertEqual(resolved.paths[self._key(self.reference)], "image.png")
        self.assertEqual(len(resolved.fingerprint), 64)
        with self.assertRaises(TypeError):
            resolved.paths[self._key(self.reference)] = "outside.png"

    def test_resolves_model_relative_to_allowlisted_category(self) -> None:
        payload = b"model weights"
        (self.root / "models" / "checkpoints" / "model.safetensors").write_bytes(payload)
        reference = ComfyUIManagedReference("model", "model-1")
        record = ComfyUIManagedArtifactRecord(
            reference, "model.safetensors", len(payload),
            hashlib.sha256(payload).hexdigest(), "checkpoints",
        )
        resolved = self.resolver.resolve(
            references=(reference,), records={self._key(reference): record}
        )
        self.assertEqual(resolved.paths[self._key(reference)], "model.safetensors")

    def test_output_prefix_requires_empty_managed_output_namespace(self) -> None:
        reference = ComfyUIManagedReference("output_prefix", "request-1")
        record = ComfyUIManagedArtifactRecord(reference, "request-1", None, None)
        resolved = self.resolver.resolve(
            references=(reference,), records={self._key(reference): record}
        )
        self.assertEqual(resolved.paths[self._key(reference)], "request-1")
        (self.root / "output" / "unexpected.png").write_bytes(b"x")
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(reference,), records={self._key(reference): record}
            )
        self.assertEqual(raised.exception.code, "COMFYUI_OUTPUT_NAMESPACE_NOT_EMPTY")

    def test_missing_or_mismatched_inventory_record_is_rejected(self) -> None:
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(references=(self.reference,), records={})
        self.assertEqual(raised.exception.code, "COMFYUI_MANAGED_REFERENCE_UNRESOLVED")
        other = ComfyUIManagedReference("input_asset", "other")
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self._record(
                    "image.png", self.payload, reference=other
                )},
            )
        self.assertEqual(raised.exception.code, "COMFYUI_MANAGED_REFERENCE_UNRESOLVED")

        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={
                    self._key(self.reference): self.record,
                    self._key(other): self._record(
                        "image.png", self.payload, reference=other
                    ),
                },
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_REFERENCE_SET_INVALID"
        )

    def test_traversal_and_noncanonical_paths_are_rejected(self) -> None:
        for path in ("../outside.png", "/etc/passwd", "nested/../outside.png",
                     "a//b.png", r"..\outside.png"):
            with self.subTest(path=path), self.assertRaises(ComfyUIArtifactError):
                self._record(path, b"x")

    def test_symlinked_file_and_parent_directory_are_rejected(self) -> None:
        outside = Path(self.temp.name) / "outside.png"
        outside.write_bytes(self.payload)
        linked_file = self.root / "input" / "linked.png"
        linked_file.symlink_to(outside)
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self._record("linked.png", self.payload)},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
        )

        outside_dir = Path(self.temp.name) / "outside"
        outside_dir.mkdir()
        (outside_dir / "image.png").write_bytes(self.payload)
        (self.root / "input" / "linked-dir").symlink_to(outside_dir, target_is_directory=True)
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self._record(
                    "linked-dir/image.png", self.payload
                )},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
        )

    def test_symlinked_namespace_is_rejected(self) -> None:
        input_root = self.root / "input"
        input_root.rename(self.root / "input-original")
        outside = Path(self.temp.name) / "outside-input"
        outside.mkdir()
        (outside / "image.png").write_bytes(self.payload)
        input_root.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self.record},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
        )

    def test_digest_size_and_regular_file_checks_are_enforced(self) -> None:
        wrong_digest = ComfyUIManagedArtifactRecord(
            self.reference, "image.png", len(self.payload), "b" * 64
        )
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): wrong_digest},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_DIGEST_MISMATCH"
        )

        wrong_size = ComfyUIManagedArtifactRecord(
            self.reference, "image.png", len(self.payload) + 1,
            hashlib.sha256(self.payload).hexdigest(),
        )
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): wrong_size},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_SIZE_MISMATCH"
        )

        folder = self.root / "input" / "folder"
        folder.mkdir()
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self._record("folder", self.payload)},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_NOT_REGULAR"
        )

    def test_hard_linked_artifact_is_rejected(self) -> None:
        alias = self.root / "input" / "image-alias.png"
        os.link(self.root / "input" / "image.png", alias)
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self.record},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_LINK_COUNT_INVALID"
        )

    def test_size_limit_and_duplicate_reference_set_are_enforced(self) -> None:
        resolver = ComfyUIManagedArtifactResolver(self.root, max_artifact_bytes=4)
        with self.assertRaises(ComfyUIArtifactError) as raised:
            resolver.resolve(
                references=(self.reference,),
                records={self._key(self.reference): self.record},
            )
        self.assertEqual(raised.exception.code, "COMFYUI_MANAGED_ARTIFACT_SIZE_LIMIT")
        with self.assertRaises(ComfyUIArtifactError) as raised:
            self.resolver.resolve(
                references=(self.reference, self.reference),
                records={self._key(self.reference): self.record},
            )
        self.assertEqual(raised.exception.code, "COMFYUI_MANAGED_REFERENCE_SET_INVALID")

    def test_model_capability_metadata_must_be_complete_and_tokenized(self) -> None:
        reference = ComfyUIManagedReference("model", "model-main")
        with self.assertRaises(ComfyUIArtifactError) as raised:
            ComfyUIManagedArtifactRecord(
                reference=reference,
                relative_path="model.safetensors",
                size_bytes=10,
                sha256="a" * 64,
                model_category="checkpoints",
                model_architecture="diffusion-transformer",
            )
        self.assertEqual(raised.exception.code, "COMFYUI_MODEL_CAPABILITY_INVALID")
        record = ComfyUIManagedArtifactRecord(
            reference=reference,
            relative_path="model.safetensors",
            size_bytes=10,
            sha256="a" * 64,
            model_category="checkpoints",
            model_architecture="diffusion-transformer",
            artifact_format="safetensors",
        )
        self.assertEqual(record.model_architecture, "diffusion-transformer")

    def test_invalid_model_capability_identifiers_are_rejected(self) -> None:
        reference = ComfyUIManagedReference("model", "model-main")
        for architecture, artifact_format in (
            ("invalid architecture", "safetensors"),
            ("diffusion-transformer", "invalid format"),
            ("", "safetensors"),
            ("diffusion-transformer", None),
        ):
            with self.subTest(
                architecture=architecture, artifact_format=artifact_format
            ), self.assertRaises(ComfyUIArtifactError) as raised:
                ComfyUIManagedArtifactRecord(
                    reference=reference,
                    relative_path="model.safetensors",
                    size_bytes=10,
                    sha256="a" * 64,
                    model_category="checkpoints",
                    model_architecture=architecture,
                    artifact_format=artifact_format,
                )
            self.assertEqual(
                raised.exception.code, "COMFYUI_MODEL_CAPABILITY_INVALID"
            )

    def test_non_model_records_reject_model_capability_metadata(self) -> None:
        reference = ComfyUIManagedReference("output_prefix", "request-1")
        with self.assertRaises(ComfyUIArtifactError) as raised:
            ComfyUIManagedArtifactRecord(
                reference=reference,
                relative_path="request-1",
                size_bytes=None,
                sha256=None,
                model_architecture="diffusion-transformer",
                artifact_format="safetensors",
            )
        self.assertEqual(raised.exception.code, "COMFYUI_OUTPUT_PREFIX_INVALID")

    def test_unsupported_model_category_is_rejected(self) -> None:
        reference = ComfyUIManagedReference("model", "model-1")
        with self.assertRaises(ComfyUIArtifactError) as raised:
            ComfyUIManagedArtifactRecord(
                reference, "model.safetensors", 1, "a" * 64, "../outside"
            )
        self.assertEqual(raised.exception.code, "COMFYUI_MODEL_CATEGORY_UNSUPPORTED")


if __name__ == "__main__":
    unittest.main()
