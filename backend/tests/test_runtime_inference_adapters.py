import unittest

from agent.inference.runtime_inference_adapters import (
    GGUFManagedRuntimeInferenceAdapter,
    ManagedRuntimeInferenceAdapterRegistry,
)


class RuntimeInferenceAdapterRegistryTests(unittest.TestCase):
    def test_runtime_capabilities_are_derived_from_registered_adapters(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        self.assertEqual(registry.runtime_capabilities, ())
        registry.register(GGUFManagedRuntimeInferenceAdapter())
        self.assertEqual(registry.runtime_capabilities, ("gguf-inference",))

    def test_descriptor_reports_only_declared_execution_capabilities(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(GGUFManagedRuntimeInferenceAdapter())
        self.assertEqual(len(registry.descriptors), 1)
        descriptor = registry.descriptors[0]
        self.assertEqual(descriptor.runtime_id, "llama.cpp-cli")
        self.assertEqual(descriptor.supported_formats, ("gguf",))
        self.assertEqual(descriptor.supported_tasks, ("text_generation",))
        self.assertEqual(descriptor.capabilities, ("gguf-inference",))

    def test_resolution_requires_exact_runtime_format_and_task(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = GGUFManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "llama.cpp-cli",
                model_format="gguf",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve(
                "llama.cpp-cli",
                model_format="safetensors",
                task="text_generation",
            )
        )
        self.assertIsNone(
            registry.resolve(
                "llama.cpp-cli",
                model_format="gguf",
                task="video_generation",
            )
        )

    def test_model_metadata_cannot_register_an_inference_adapter(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()

        class InvalidAdapter:
            runtime_id = "runtime.invalid"

            def supports(self, *, model_format, task):
                return True

            async def generate(self, **kwargs):
                return {}

        with self.assertRaises(ValueError):
            registry.register(InvalidAdapter())


if __name__ == "__main__":
    unittest.main()
