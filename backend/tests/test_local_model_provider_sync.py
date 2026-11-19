from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.local_model_provider_sync import reconcile_managed_models
from agent.providers.models import ProviderType
from agent.providers.registry import ProviderRegistry


class LocalModelProviderSyncTests(unittest.TestCase):
    def test_discovers_flux_specialty_and_registers_disabled_local_provider(self):
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary) / "FLUX.2-klein-4B"
            model.mkdir()
            (model / "config.json").write_text(
                '{"model_type":"flux"}', encoding="utf-8"
            )
            registry = ProviderRegistry()
            artifact = {
                "model_id": "local-folder:FLUX.2-klein-4B",
                "display_name": "FLUX.2-klein-4B",
                "path": str(model),
                "source_kind": "managed_model_folder",
                "artifact_type": "local_folder",
            }
            with patch("agent.inference.local_model_provider_sync.container") as container:
                container.provider_registry = registry
                self.assertEqual(reconcile_managed_models([artifact]), 1)
                self.assertEqual(reconcile_managed_models([artifact]), 0)

            providers = registry.list()
            self.assertEqual(len(providers), 1)
            provider = providers[0]
            self.assertEqual(provider.provider_type, ProviderType.LOCAL)
            self.assertFalse(provider.enabled)
            self.assertEqual(provider.capabilities, ("image-generation",))
            self.assertTrue(provider.configuration["managed_model"])
            self.assertEqual(provider.configuration["runtime_state"], "unverified")
            self.assertEqual(artifact["detected_capabilities"], ["image-generation"])

    def test_unknown_model_is_registered_without_invented_capabilities(self):
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary) / "unknown-model"
            model.mkdir()
            (model / "weights.bin").write_bytes(b"weights")
            registry = ProviderRegistry()
            artifact = {
                "model_id": "local-folder:unknown-model",
                "display_name": "unknown-model",
                "path": str(model),
            }
            with patch("agent.inference.local_model_provider_sync.container") as container:
                container.provider_registry = registry
                self.assertEqual(reconcile_managed_models([artifact]), 1)

            provider = registry.list()[0]
            self.assertEqual(provider.capabilities, ())
            self.assertEqual(provider.configuration["capability_state"], "unknown")
            self.assertFalse(provider.enabled)

    def test_rejects_symlinked_model_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            model = root / "model"
            model.mkdir()
            alias = root / "alias"
            alias.symlink_to(model, target_is_directory=True)
            registry = ProviderRegistry()
            with patch("agent.inference.local_model_provider_sync.container") as container:
                container.provider_registry = registry
                self.assertEqual(
                    reconcile_managed_models([{
                        "model_id": "local-folder:alias",
                        "display_name": "alias",
                        "path": str(alias),
                    }]),
                    0,
                )
            self.assertEqual(registry.list(), ())


if __name__ == "__main__":
    unittest.main()
