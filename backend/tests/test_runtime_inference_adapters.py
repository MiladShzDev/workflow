import unittest

from agent.inference.runtime_inference_adapters import (
    GGUFManagedRuntimeInferenceAdapter,
    ManagedRuntimeInferenceAdapterRegistry,
    RuntimeInferenceHostTarget,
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
        # The existing adapter has no explicit ABI/backend matrix yet. Do not
        # infer one from the OS allowlist or upstream repository metadata.
        self.assertEqual(descriptor.supported_host_targets, ())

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

    def test_host_resolution_requires_exact_declared_target(self):
        class TestAdapter:
            runtime_id = "runtime.test"
            runtime_capabilities = ("test-inference",)
            supported_formats = ("onnx",)
            supported_tasks = ("image_classification",)
            supported_host_targets = (
                RuntimeInferenceHostTarget("windows", "x86_64", "msvc", "cpu"),
                RuntimeInferenceHostTarget("darwin", "arm64", "macos", "cpu"),
            )

            def supports(self, *, model_format, task):
                return model_format in self.supported_formats and task in self.supported_tasks

            async def generate(self, **kwargs):
                return {"response": "test"}

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = TestAdapter()
        registry.register(adapter)

        common = {
            "runtime_id": "runtime.test",
            "model_format": "onnx",
            "task": "image_classification",
        }
        self.assertIs(
            registry.resolve_for_host(
                **common,
                os_name="windows",
                architecture="x86_64",
                abi="msvc",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                **common,
                os_name="darwin",
                architecture="arm64",
                abi="macos",
                backend="cpu",
            ),
            adapter,
        )
        for host in (
            {"os_name": "linux", "architecture": "x86_64", "abi": "glibc", "backend": "cpu"},
            {"os_name": "windows", "architecture": "arm64", "abi": "msvc", "backend": "cpu"},
            {"os_name": "windows", "architecture": "x86_64", "abi": "msvc", "backend": "cuda"},
        ):
            with self.subTest(host=host):
                self.assertIsNone(registry.resolve_for_host(**common, **host))

    def test_host_resolution_fails_closed_when_adapter_has_no_host_matrix(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(GGUFManagedRuntimeInferenceAdapter())
        self.assertIsNone(
            registry.resolve_for_host(
                "llama.cpp-cli",
                model_format="gguf",
                task="text_generation",
                os_name="windows",
                architecture="x86_64",
                abi="msvc",
                backend="cpu",
            )
        )

    def test_rejects_malformed_or_duplicate_host_target_declarations(self):
        with self.assertRaisesRegex(ValueError, "runtime_inference_host_target_invalid"):
            RuntimeInferenceHostTarget("Windows", "x86_64", "msvc", "cpu")

        class InvalidAdapter:
            runtime_id = "runtime.invalid"
            runtime_capabilities = ("test-inference",)
            supported_host_targets = (
                RuntimeInferenceHostTarget("windows", "x86_64", "msvc", "cpu"),
                RuntimeInferenceHostTarget("windows", "x86_64", "msvc", "cpu"),
            )

            def supports(self, *, model_format, task):
                return True

            async def generate(self, **kwargs):
                return {}

        with self.assertRaisesRegex(
            ValueError, "managed_runtime_inference_adapter_invalid_or_duplicate"
        ):
            ManagedRuntimeInferenceAdapterRegistry().register(InvalidAdapter())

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


class RuntimeProtocolDispatchRegistryTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispatches_only_through_explicitly_registered_protocol(self):
        class Dispatcher:
            async def dispatch(self, **kwargs):
                self.received = kwargs
                return b"ok"

        registry = ManagedRuntimeInferenceAdapterRegistry()
        dispatcher = Dispatcher()
        registry.register_protocol_dispatcher("extension", dispatcher)
        self.assertEqual(registry.protocol_ids, ("extension",))
        self.assertEqual(
            await registry.dispatch_protocol(
                "extension", runtime_id="runtime.test", protocol_id="custom.protocol"
            ),
            b"ok",
        )
        self.assertEqual(
            dispatcher.received,
            {"runtime_id": "runtime.test", "protocol_id": "custom.protocol"},
        )

    async def test_rejects_unregistered_protocol_and_duplicate_dispatcher(self):
        class Dispatcher:
            async def dispatch(self, **kwargs):
                return b"ok"

        registry = ManagedRuntimeInferenceAdapterRegistry()
        with self.assertRaisesRegex(LookupError, "runtime_protocol_dispatcher_not_registered"):
            await registry.dispatch_protocol("extension")
        registry.register_protocol_dispatcher("extension", Dispatcher())
        with self.assertRaisesRegex(ValueError, "runtime_protocol_dispatcher_invalid_or_duplicate"):
            registry.register_protocol_dispatcher("extension", Dispatcher())

    async def test_rejects_non_bytes_protocol_result(self):
        class Dispatcher:
            async def dispatch(self, **kwargs):
                return "not-bytes"

        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register_protocol_dispatcher("extension", Dispatcher())
        with self.assertRaisesRegex(TypeError, "runtime_protocol_dispatch_result_invalid"):
            await registry.dispatch_protocol("extension")


if __name__ == "__main__":
    unittest.main()
