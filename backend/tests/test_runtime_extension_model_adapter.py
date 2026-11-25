from __future__ import annotations

import unittest

from agent.inference.runtime_extension_host import RuntimeExtensionError
from agent.inference.runtime_extension_model_adapter import (
    _decode_guest_json,
    _validate_prepared,
)


class RuntimeExtensionModelAdapterContractTests(unittest.TestCase):
    def test_prepare_accepts_prompt_transform_and_only_reduces_options(self):
        prompt, options = _validate_prepared(
            {
                "prompt": "transformed prompt",
                "options": {"max_tokens": 128, "gpu_layers": 0},
            },
            "original prompt",
            {
                "max_tokens": 256,
                "threads": 4,
                "gpu_layers": 16,
                "context_size": 4096,
            },
        )
        self.assertEqual(prompt, "transformed prompt")
        self.assertEqual(options, {
            "max_tokens": 128,
            "threads": 4,
            "gpu_layers": 0,
            "context_size": 4096,
        })

    def test_prepare_rejects_generation_option_escalation(self):
        with self.assertRaisesRegex(
            RuntimeExtensionError, "model_adapter_generation_option_escalation"
        ):
            _validate_prepared(
                {"prompt": "prompt", "options": {"max_tokens": 1024}},
                "prompt",
                {"max_tokens": 256, "threads": 4, "gpu_layers": 0, "context_size": 4096},
            )

    def test_prepare_rejects_unknown_fields_and_non_integer_options(self):
        with self.assertRaisesRegex(RuntimeExtensionError, "model_adapter_prepare_output_invalid"):
            _validate_prepared(
                {"prompt": "prompt", "options": {"model_path": "/tmp/model.gguf"}},
                "prompt",
                {"max_tokens": 256},
            )
        with self.assertRaisesRegex(
            RuntimeExtensionError, "model_adapter_generation_option_escalation"
        ):
            _validate_prepared(
                {"prompt": "prompt", "options": {"max_tokens": True}},
                "prompt",
                {"max_tokens": 256},
            )

    def test_guest_json_rejects_duplicate_keys_and_non_finite_values(self):
        with self.assertRaisesRegex(RuntimeExtensionError, "model_adapter_guest_output_invalid"):
            _decode_guest_json(b'{"response":"first","response":"second"}')
        with self.assertRaisesRegex(RuntimeExtensionError, "model_adapter_guest_output_invalid"):
            _decode_guest_json(b'{"response":NaN}')

    def test_guest_json_requires_a_bounded_object(self):
        with self.assertRaisesRegex(RuntimeExtensionError, "model_adapter_guest_output_invalid"):
            _decode_guest_json(b'["not-an-object"]')
        with self.assertRaisesRegex(RuntimeExtensionError, "model_adapter_guest_output_size_invalid"):
            _decode_guest_json(b"")


if __name__ == "__main__":
    unittest.main()
