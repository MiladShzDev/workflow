"""Acceptance matrix for the currently evidenced managed inference vertical.

This is a source-level capability contract, not a substitute for the opt-in
real-model E2E test or signed-artifact installation acceptance.
"""
import unittest

from agent.inference.runtime_inference_adapters import (
    GGUFManagedRuntimeInferenceAdapter,
    ManagedRuntimeInferenceAdapterRegistry,
)


class ManagedInferenceVerticalAcceptanceTests(unittest.TestCase):
    def test_only_the_evidenced_gguf_text_generation_vertical_is_dispatchable(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(GGUFManagedRuntimeInferenceAdapter())

        matrix = {
            ("gguf", "text_generation"): True,
            ("gguf", "video_generation"): False,
            ("safetensors", "text_generation"): False,
            ("onnx", "text_generation"): False,
        }
        for (model_format, task), expected in matrix.items():
            with self.subTest(model_format=model_format, task=task):
                adapter = registry.resolve(
                    "llama.cpp-cli",
                    model_format=model_format,
                    task=task,
                )
                self.assertEqual(adapter is not None, expected)

        self.assertEqual(
            registry.descriptors,
            (
                registry.descriptors[0],
            ),
        )
        descriptor = registry.descriptors[0]
        self.assertEqual(descriptor.runtime_id, "llama.cpp-cli")
        self.assertEqual(descriptor.supported_formats, ("gguf",))
        self.assertEqual(descriptor.supported_tasks, ("text_generation",))


if __name__ == "__main__":
    unittest.main()
