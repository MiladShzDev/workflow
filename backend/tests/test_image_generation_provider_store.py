from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.image_generation_provider_store import (
    ImageGenerationProviderStore,
    ImageGenerationProviderStoreError,
)


class ImageGenerationProviderStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = ImageGenerationProviderStore(self.root)
        self.record = {
            "provider_id": "mlxgen-image-" + "a" * 24,
            "display_name": "FLUX.2 Klein",
            "runtime_id": "mlxgen_mlx",
            "model_id": "model-" + "a" * 24,
            "repo_id": "black-forest-labs/FLUX.2-klein",
            "revision": "b" * 40,
            "runtime_fingerprint": "c" * 64,
            "model_fingerprint": "d" * 64,
            "enabled": False,
        }

    def tearDown(self):
        self.temporary.cleanup()

    def test_add_persists_opaque_provider_identity_without_model_paths(self):
        result = self.store.add(self.record)
        self.assertEqual(result, self.record)
        persisted = json.loads((self.root / self.store.FILE_NAME).read_text())
        self.assertEqual(persisted["providers"], [self.record])
        self.assertNotIn("path", persisted["providers"][0])

    def test_add_rejects_duplicate_provider_id(self):
        self.store.add(self.record)
        with self.assertRaisesRegex(ImageGenerationProviderStoreError, "already_exists"):
            self.store.add(self.record)

    def test_enable_and_remove_only_mutate_provider_metadata(self):
        self.store.add(self.record)
        enabled = self.store.set_enabled(self.record["provider_id"], True)
        self.assertTrue(enabled["enabled"])
        self.assertTrue(self.store.remove(self.record["provider_id"]))
        self.assertEqual(self.store.list(), [])

    def test_rejects_non_mlx_runtime_and_unpinned_revision(self):
        for key, value in (("runtime_id", "ollama"), ("revision", "latest")):
            invalid = {**self.record, key: value}
            with self.subTest(key=key), self.assertRaises(ImageGenerationProviderStoreError):
                self.store.add(invalid)

    def test_rejects_symlinked_registry_file(self):
        target = self.root / "target.json"
        target.write_text("{}")
        registry = self.root / self.store.FILE_NAME
        registry.symlink_to(target)
        with self.assertRaisesRegex(ImageGenerationProviderStoreError, "unsafe_image_provider_registry"):
            self.store.list()


if __name__ == "__main__":
    unittest.main()
