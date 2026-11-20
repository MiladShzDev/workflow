import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from agent.inference.image_generation_mlx import MlxGenError
from agent.inference.local_image_folder import (
    ManagedFolderMlxGenImageGenerationAdapter,
    discover_local_image_folders,
)


class LocalImageFolderTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "models"
        self.root.mkdir()
        self.folder = self.root / "FLUX.2-klein-4B"
        self.folder.mkdir()
        (self.folder / "config.json").write_text(
            json.dumps({"model_type": "flux", "architectures": ["FluxTransformer2DModel"]}),
            encoding="utf-8",
        )
        (self.folder / "model.safetensors").write_bytes(b"safe-tensors-placeholder")
        self.storage = SimpleNamespace(model_root=self.root)
        self.adapter = ManagedFolderMlxGenImageGenerationAdapter(self.storage)

    def tearDown(self):
        self.temporary.cleanup()

    def test_discovers_direct_local_image_folder_without_enabling_generation(self):
        candidates = discover_local_image_folders(self.root)
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["folder_id"], self.folder.name)
        self.assertEqual(candidate["path"], str(self.folder.resolve()))
        self.assertEqual(candidate["source_kind"], "managed_model_folder")
        self.assertEqual(candidate["status"], "discovered_unverified")
        self.assertFalse(candidate["runtime_verified"])
        self.assertFalse(candidate["generation_enabled"])
        self.assertTrue(candidate["revision"].isalnum())
        resolved, manifest, model_id, stat_fingerprint = self.adapter._resolve_model(
            candidate["repo_id"], candidate["revision"], verify_hashes=True,
        )
        self.assertEqual(resolved, self.folder.resolve())
        self.assertEqual(model_id, candidate["model_id"])
        self.assertEqual(len(manifest["files"]), 2)
        self.assertEqual(len(stat_fingerprint), 64)

    def test_discovers_and_resolves_flux2_klein_diffusers_layout(self):
        (self.folder / "config.json").unlink()
        transformer = self.folder / "transformer"
        transformer.mkdir()
        (self.folder / "model_index.json").write_text(
            json.dumps({
                "_class_name": "Flux2KleinPipeline",
                "transformer": ["diffusers", "Flux2Transformer2DModel"],
            }),
            encoding="utf-8",
        )
        (transformer / "config.json").write_text(
            json.dumps({"_class_name": "Flux2Transformer2DModel"}),
            encoding="utf-8",
        )

        candidates = discover_local_image_folders(self.root)
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["folder_id"], self.folder.name)
        self.assertEqual(candidate["status"], "discovered_unverified")
        self.assertFalse(candidate["runtime_verified"])
        self.assertFalse(candidate["generation_enabled"])

        resolved, manifest, model_id, _fingerprint = self.adapter._resolve_model(
            candidate["repo_id"], candidate["revision"], verify_hashes=True,
        )
        self.assertEqual(resolved, self.folder.resolve())
        self.assertEqual(model_id, candidate["model_id"])
        self.assertEqual(
            {entry["filename"] for entry in manifest["files"]},
            {"model_index.json", "model.safetensors", "transformer/config.json"},
        )

    def test_rejects_unknown_diffusers_pipeline_layout(self):
        (self.folder / "config.json").unlink()
        transformer = self.folder / "transformer"
        transformer.mkdir()
        (self.folder / "model_index.json").write_text(
            json.dumps({"_class_name": "SomeOtherPipeline"}),
            encoding="utf-8",
        )
        (transformer / "config.json").write_text(
            json.dumps({"_class_name": "SomeOtherTransformer"}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(MlxGenError, "IMAGE_MODEL_FOLDER_INCOMPLETE"):
            self.adapter._resolve_model(
                "local-folder:" + self.folder.name,
                hashlib.sha1(self.folder.name.encode()).hexdigest(),
            )

    def test_discovers_and_resolves_through_macos_canonical_path_alias(self):
        with tempfile.TemporaryDirectory() as alias_temporary:
            parent_alias = Path(alias_temporary) / "parent-alias"
            parent_alias.symlink_to(self.root.parent, target_is_directory=True)
            alias = parent_alias / self.root.name
            candidates = discover_local_image_folders(alias)
            self.assertEqual([item["folder_id"] for item in candidates], [self.folder.name])
            candidate = candidates[0]
            resolved, _manifest, _model_id, _fingerprint = self.adapter._resolve_model(
                candidate["repo_id"], candidate["revision"],
            )
            self.assertEqual(resolved, self.folder.resolve())

    def test_rejects_traversal_and_mismatched_folder_revision(self):
        for repo_id, revision in (
            ("local-folder:../outside", "0" * 40),
            ("local-folder:" + self.folder.name, "0" * 40),
        ):
            with self.subTest(repo_id=repo_id), self.assertRaises(MlxGenError):
                self.adapter._resolve_model(repo_id, revision)

    def test_ignores_hidden_reserved_and_hugging_face_package_directories(self):
        hidden = self.root / ".hidden-model"
        hidden.mkdir()
        reserved = self.root / "local-packages"
        reserved.mkdir()
        completed = self.root / "hf-package"
        completed.mkdir()
        (completed / ".myagent-package-complete.json").write_text("{}", encoding="utf-8")
        self.assertEqual(
            [item["folder_id"] for item in discover_local_image_folders(self.root)],
            [self.folder.name],
        )

    def test_rejects_missing_config_or_safetensors(self):
        (self.folder / "config.json").unlink()
        with self.assertRaisesRegex(MlxGenError, "IMAGE_MODEL_FOLDER_INCOMPLETE"):
            self.adapter._resolve_model(
                "local-folder:" + self.folder.name,
                hashlib.sha1(self.folder.name.encode()).hexdigest(),
            )

    def test_rejects_symlinked_model_files_and_directories(self):
        outside = Path(self.temporary.name) / "outside.safetensors"
        outside.write_bytes(b"not-in-model-root")
        (self.folder / "weights-link.safetensors").symlink_to(outside)
        with self.assertRaisesRegex(MlxGenError, "IMAGE_MODEL_FOLDER_UNSAFE"):
            self.adapter._resolve_model(
                "local-folder:" + self.folder.name,
                hashlib.sha1(self.folder.name.encode()).hexdigest(),
            )

    def test_does_not_follow_symlinked_model_folder(self):
        outside = Path(self.temporary.name) / "outside-model"
        outside.mkdir()
        (outside / "config.json").write_text("{}", encoding="utf-8")
        (outside / "weights.safetensors").write_bytes(b"weights")
        link = self.root / "linked-model"
        link.symlink_to(outside, target_is_directory=True)
        self.assertNotIn("linked-model", {
            item["folder_id"] for item in discover_local_image_folders(self.root)
        })


    def test_invalid_config_json_is_rejected(self):
        (self.folder / "config.json").write_text("{not-json", encoding="utf-8")
        with self.assertRaisesRegex(MlxGenError, "IMAGE_MODEL_FOLDER_INVALID"):
            self.adapter._resolve_model(
                "local-folder:" + self.folder.name,
                hashlib.sha1(self.folder.name.encode()).hexdigest(),
            )

    def test_changed_file_inventory_produces_a_stale_activation_fingerprint(self):
        repo_id = "local-folder:" + self.folder.name
        revision = hashlib.sha1(self.folder.name.encode()).hexdigest()
        _path, _manifest, _model_id, before = self.adapter._resolve_model(
            repo_id, revision, verify_hashes=True,
        )
        weights = self.folder / "model.safetensors"
        weights.write_bytes(b"changed-model-weights-with-a-different-length")
        _path, _manifest, _model_id, after = self.adapter._resolve_model(
            repo_id, revision, verify_hashes=False,
        )
        self.assertNotEqual(before, after)

    def test_folder_without_weights_is_not_discovered(self):
        (self.folder / "model.safetensors").unlink()
        self.assertEqual(discover_local_image_folders(self.root), [])


if __name__ == "__main__":
    unittest.main()
