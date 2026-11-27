import json
import unittest
from pathlib import Path

from agent.inference.bundled_runtime_inference_adapters import (
    BUNDLED_RUNTIME_ADAPTERS,
    RuntimeInferenceAdapterUnavailableError,
    build_bundled_runtime_inference_adapters,
)
from agent.inference.runtime_inference_adapters import (
    GGUFManagedRuntimeInferenceAdapter,
    ManagedRuntimeInferenceAdapterRegistry,
)


class BundledRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def test_all_29_non_llama_projects_have_an_explicit_driver_or_declaration(self):
        adapters = build_bundled_runtime_inference_adapters()
        self.assertEqual(len(adapters), 29)
        self.assertEqual(
            len({adapter.runtime_id for adapter in adapters}),
            29,
        )
        self.assertNotIn("llama.cpp-cli", {adapter.runtime_id for adapter in adapters})
        self.assertTrue(all(adapter.source_repository for adapter in adapters))

    def test_desktop_catalog_maps_exactly_to_backend_adapter_ids(self):
        catalog_path = (
            Path(__file__).resolve().parents[2]
            / "desktop/assets/inference_engines/runtime_engine_catalog.json"
        )
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        mapped_ids = {
            runtime_id
            for source in catalog["sources"]
            if source["repository"] != "ggml-org/llama.cpp"
            for runtime_id in source["managed_runtime_ids"]
        }
        adapter_ids = {adapter.runtime_id for adapter in BUNDLED_RUNTIME_ADAPTERS}
        self.assertEqual(mapped_ids, adapter_ids | {"ollama"})
        self.assertEqual(len(catalog["sources"]), 30)

    def test_registry_contains_30_descriptors_with_five_drivers_ready(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(GGUFManagedRuntimeInferenceAdapter())
        for adapter in build_bundled_runtime_inference_adapters():
            registry.register(adapter)

        descriptors = registry.descriptors
        self.assertEqual(len(descriptors), 30)
        by_id = {descriptor.runtime_id: descriptor for descriptor in descriptors}
        self.assertEqual(by_id["llama.cpp-cli"].execution_state, "ready")
        self.assertEqual(by_id["llama.cpp-cli"].adapter_state, "implemented")
        self.assertEqual(by_id["ollama"].execution_state, "ready")
        self.assertEqual(by_id["ollama"].adapter_state, "implemented")
        self.assertEqual(by_id["ollama"].supported_formats, ("ollama",))
        self.assertEqual(by_id["ollama"].supported_tasks, ("text_generation",))
        self.assertEqual(by_id["mlx-lm"].execution_state, "ready")
        self.assertEqual(by_id["mlx-lm"].adapter_state, "implemented")
        self.assertEqual(by_id["mlx-lm"].supported_formats, ("mlx",))
        self.assertEqual(by_id["mlx-lm"].supported_tasks, ("text_generation",))
        self.assertEqual(
            by_id["mlx-lm"].supported_host_targets[0].architecture, "arm64"
        )
        self.assertEqual(by_id["openvino"].execution_state, "ready")
        self.assertEqual(by_id["openvino"].adapter_state, "implemented")
        self.assertEqual(by_id["openvino"].supported_formats, ("openvino",))
        self.assertEqual(by_id["openvino"].supported_tasks, ("text_generation",))
        self.assertEqual(by_id["openvino"].supported_host_targets[0].backend, "cpu")
        self.assertEqual(
            sum(
                descriptor.execution_state == "requires_installation_and_driver"
                for descriptor in descriptors
            ),
            25,
        )
        deferred = [
            descriptor for descriptor in descriptors
            if descriptor.adapter_state == "deferred"
        ]
        self.assertEqual(len(deferred), 25)
        self.assertTrue(all(
            descriptor.execution_state == "adapter_not_implemented"
            and descriptor.deferred_reason
            == "source_specific_inference_driver_not_implemented"
            and descriptor.supported_formats == ()
            and descriptor.supported_tasks == ()
            and descriptor.supported_host_targets == ()
            for descriptor in deferred
        ))
        self.assertTrue(all(
            "installation" not in descriptor.execution_state
            for descriptor in deferred
        ))
        self.assertEqual(
            by_id["whisper.cpp"].supported_formats,
            ("whisper",),
        )
        self.assertEqual(
            by_id["whisper.cpp"].supported_tasks,
            ("automatic_speech_recognition",),
        )
        self.assertEqual(by_id["whisper.cpp"].execution_state, "ready")
        self.assertEqual(by_id["whisper.cpp"].adapter_state, "implemented")
        self.assertEqual(
            RuntimeInferenceAdapterUnavailableError.code,
            "ADAPTER_NOT_IMPLEMENTED",
        )
        self.assertEqual(
            by_id["vllm"].deferred_reason,
            "source_specific_inference_driver_not_implemented",
        )

    def test_whisper_driver_is_registered_for_authenticated_asr_dispatch(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        from agent.inference.whisper_cpp_runtime_adapter import (
            WhisperCppManagedRuntimeInferenceAdapter,
        )

        adapter = WhisperCppManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertTrue(adapter.supports(
            model_format="whisper",
            task="automatic_speech_recognition",
        ))
        self.assertEqual(adapter.declared_formats, ("whisper",))
        self.assertEqual(adapter.declared_tasks, ("automatic_speech_recognition",))
        self.assertIs(registry.resolve(
            "whisper.cpp",
            model_format="whisper",
            task="automatic_speech_recognition",
        ), adapter)

    async def test_whisper_generic_text_generate_rejects_missing_audio_input(self):
        from agent.inference.whisper_cpp_runtime_adapter import (
            WhisperCppManagedRuntimeInferenceAdapter,
            WhisperCppRuntimeError,
        )

        adapter = WhisperCppManagedRuntimeInferenceAdapter()
        with self.assertRaisesRegex(
            WhisperCppRuntimeError, "whisper_cpp_audio_input_required"
        ):
            await adapter.generate(
                executable=Path("/not-installed/whisper.cpp"),
                model_path=Path("/not-installed/model"),
                prompt="hello",
                options={},
            )

    def test_mlx_lm_driver_is_registered_for_exact_apple_silicon_target(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        from agent.inference.mlx_lm_runtime_adapter import (
            MlxLmManagedRuntimeInferenceAdapter,
        )

        adapter = MlxLmManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("mlx-lm", model_format="mlx", task="text_generation"),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "mlx-lm", model_format="mlx", task="text_generation",
                os_name="darwin", architecture="x86_64",
                abi="macos-x86_64", backend="cpu",
            )
        )

    def test_openvino_driver_is_registered_for_apple_silicon_cpu(self):
        from agent.inference.openvino_runtime_adapter import (
            OpenVinoManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = OpenVinoManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "openvino", model_format="openvino", task="text_generation"
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "openvino", model_format="openvino", task="text_generation",
                os_name="darwin", architecture="arm64",
                abi="macos-arm64", backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "openvino", model_format="openvino", task="text_generation",
                os_name="darwin", architecture="arm64",
                abi="macos-arm64", backend="metal",
            )
        )

    async def test_deferred_driver_fails_with_phase_one_specific_code(self):
        adapter = next(
            item for item in build_bundled_runtime_inference_adapters()
            if item.runtime_id == "vllm"
        )
        with self.assertRaises(RuntimeInferenceAdapterUnavailableError) as raised:
            await adapter.generate(
                executable=Path("/not-used"),
                model_path=Path("/not-used"),
                prompt="hello",
                options={},
            )
        self.assertEqual(raised.exception.code, "ADAPTER_NOT_IMPLEMENTED")

        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(adapter)
        resolved, reason = registry.resolve_with_reason(
            "vllm",
            model_format="safetensors",
            task="text_generation",
        )
        self.assertIsNone(resolved)
        self.assertEqual(reason, "ADAPTER_NOT_IMPLEMENTED")

    def test_empty_catalog_support_declarations_remain_fail_closed(self):
        adapter = next(
            item for item in BUNDLED_RUNTIME_ADAPTERS
            if item.runtime_id == "vllm"
        )
        self.assertFalse(adapter.supports(
            model_format="safetensors",
            task="text_generation",
        ))
        self.assertEqual(adapter.declared_formats, ())
        self.assertEqual(adapter.declared_tasks, ("text_generation",))
        self.assertEqual(adapter.supported_host_targets, ())
        self.assertEqual(
            adapter.deferred_reason,
            "source_specific_inference_driver_not_implemented",
        )


if __name__ == "__main__":
    unittest.main()
