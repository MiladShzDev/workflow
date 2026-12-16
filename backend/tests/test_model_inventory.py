import unittest

from agent.inference.model_inventory import (
    ModelInventoryContractError,
    build_unified_model_inventory,
    normalize_model_inventory_item,
)


class UnifiedModelInventoryContractTests(unittest.TestCase):
    def test_normalizes_hugging_face_package_with_immutable_source_identity(self):
        revision = "a" * 40
        result = normalize_model_inventory_item({
            "model_id": f"org/model@{revision}",
            "source": {
                "kind": "hugging_face",
                "model_id": "org/model",
                "revision": revision,
                "artifact_id": "model.safetensors",
                "trust_tier": "user_supplied",
            },
            "source_kind": "managed_model_package",
            "path": "/managed/models/model.safetensors",
            "size_bytes": 123,
            "format": "safetensors",
            "model_metadata": {
                "pipeline_tag": "text_generation",
                "architectures": ["LlamaForCausalLM"],
            },
        })
        payload = result.to_dict()
        self.assertEqual(payload["inventory_id"], f"hugging_face:org/model@{revision}#model.safetensors")
        self.assertEqual(payload["source"]["kind"], "hugging_face")
        self.assertEqual(payload["source"]["revision"], revision)
        self.assertEqual(payload["storage"]["kind"], "managed_model_store")
        self.assertEqual(payload["model"]["task"], "text_generation")
        self.assertEqual(payload["model"]["architecture"], "LlamaForCausalLM")
        self.assertEqual(payload["inspection"]["status"], "not_inspected")
        self.assertFalse(payload["lifecycle"]["ready"])

    def test_ambiguous_hugging_face_architecture_list_remains_unknown(self):
        payload = normalize_model_inventory_item({
            "model_id": "org/model",
            "source": {
                "kind": "hugging_face",
                "model_id": "org/model",
                "revision": "e" * 40,
            },
            "model_metadata": {
                "architectures": ["LlamaForCausalLM", "MistralForCausalLM"],
            },
        }).to_dict()
        self.assertIsNone(payload["model"]["architecture"])

    def test_normalizes_ollama_daemon_model_without_inventing_task_or_architecture(self):
        result = normalize_model_inventory_item({
            "model_id": "llama3.2:latest",
            "source_kind": "ollama",
            "size_bytes": 1234,
            "digest": "sha256:provider-reported",
            "details": {
                "format": "gguf",
                "family": "llama",
                "parameter_size": "3B",
                "quantization_level": "Q4_K_M",
            },
        })
        payload = result.to_dict()
        self.assertEqual(payload["inventory_id"], "ollama:llama3.2:latest")
        self.assertEqual(payload["storage"]["kind"], "ollama_daemon")
        self.assertEqual(payload["storage"]["artifact"]["kind"], "ollama_daemon_model")
        self.assertEqual(payload["model"]["format"], "gguf")
        self.assertIsNone(payload["model"]["architecture"])
        self.assertIsNone(payload["model"]["task"])
        self.assertEqual(payload["inspection"]["reason_code"], "OLLAMA_SOURCE_METADATA_ONLY")
        self.assertFalse(payload["lifecycle"]["generation_enabled"])

    def test_valid_ollama_digest_is_used_as_revision_and_identity(self):
        digest = "sha256:" + "d" * 64
        payload = normalize_model_inventory_item({
            "model_id": "qwen3:latest",
            "source_kind": "ollama",
            "digest": digest,
        }).to_dict()
        self.assertEqual(payload["source"]["revision"], digest)
        self.assertEqual(payload["inventory_id"], f"ollama:qwen3:latest@{digest}")

    def test_combines_hugging_face_and_ollama_without_identity_collision(self):
        revision = "b" * 40
        inventory = build_unified_model_inventory(
            [{
                "model_id": f"org/llama@{revision}",
                "source": {
                    "kind": "hugging_face",
                    "model_id": "org/llama",
                    "revision": revision,
                },
                "path": "/managed/models/llama.gguf",
                "format": "gguf",
            }],
            [{"model_id": "org/llama:latest", "source_kind": "ollama"}],
            ollama_available=True,
        )
        self.assertEqual(inventory["schema_version"], 1)
        self.assertEqual(len(inventory["models"]), 2)
        self.assertEqual(
            {item["source"]["kind"] for item in inventory["models"]},
            {"hugging_face", "ollama"},
        )
        self.assertEqual(inventory["providers"]["ollama"]["status"], "available")
        self.assertFalse(inventory["generation_enabled"])

    def test_ollama_unavailability_does_not_hide_managed_models(self):
        inventory = build_unified_model_inventory(
            [{"model_id": "local-model.gguf", "path": "/managed/local-model.gguf", "format": "gguf"}],
            [],
            ollama_available=False,
        )
        self.assertEqual(len(inventory["models"]), 1)
        self.assertEqual(inventory["providers"]["ollama"]["status"], "unavailable")
        self.assertEqual(
            inventory["providers"]["ollama"]["reason_code"],
            "OLLAMA_DISCOVERY_UNAVAILABLE",
        )

    def test_hugging_face_requires_a_pinned_revision(self):
        with self.assertRaises(ModelInventoryContractError):
            normalize_model_inventory_item({
                "model_id": "org/model",
                "source": {"kind": "hugging_face", "model_id": "org/model"},
            })

    def test_duplicate_source_identity_is_rejected(self):
        record = {"model_id": "llama3.2:latest", "source_kind": "ollama"}
        with self.assertRaises(ModelInventoryContractError):
            build_unified_model_inventory([], [record, record], ollama_available=True)


if __name__ == "__main__":
    unittest.main()
