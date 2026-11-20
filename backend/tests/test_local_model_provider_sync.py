from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.inference.local_model_provider_sync import annotate_managed_models


class LocalModelInventoryAnnotationTests(unittest.TestCase):
    def test_flux_specialty_is_annotated_without_registering_a_provider(self):
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary) / "FLUX.2-klein-4B"
            model.mkdir()
            (model / "config.json").write_text(
                '{"model_type":"flux"}', encoding="utf-8"
            )
            artifact = {
                "model_id": "local-folder:FLUX.2-klein-4B",
                "display_name": "FLUX.2-klein-4B",
                "path": str(model),
                "source_kind": "managed_model_folder",
                "artifact_type": "local_folder",
            }
            self.assertEqual(annotate_managed_models([artifact]), 1)
            self.assertEqual(artifact["detected_capabilities"], ["image-generation"])
            self.assertEqual(artifact["capability_state"], "architecture_declared")
            self.assertEqual(artifact["runtime_state"], "unverified")
            self.assertNotIn("provider_id", artifact)

    def test_unknown_model_has_no_invented_specialty(self):
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary) / "unknown-model"
            model.mkdir()
            (model / "weights.bin").write_bytes(b"weights")
            artifact = {
                "model_id": "local-folder:unknown-model",
                "display_name": "unknown-model",
                "path": str(model),
            }
            self.assertEqual(annotate_managed_models([artifact]), 1)
            self.assertEqual(artifact["detected_capabilities"], [])
            self.assertEqual(artifact["capability_state"], "unknown")
            self.assertNotIn("provider_id", artifact)

    def test_rejects_symlinked_model_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            model = root / "model"
            model.mkdir()
            alias = root / "alias"
            alias.symlink_to(model, target_is_directory=True)
            artifact = {
                "model_id": "local-folder:alias",
                "display_name": "alias",
                "path": str(alias),
            }
            self.assertEqual(annotate_managed_models([artifact]), 0)
            self.assertNotIn("detected_capabilities", artifact)


if __name__ == "__main__":
    unittest.main()
