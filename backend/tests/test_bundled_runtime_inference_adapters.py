import json
import unittest
from pathlib import Path

from agent.inference.bundled_runtime_inference_adapters import (
    BUNDLED_RUNTIME_ADAPTERS,
    BundledRuntimeInferenceAdapter,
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
            # llama.cpp and stable-diffusion.cpp have dedicated (non-bundled-adapter)
            # backends; they are intentionally absent from BUNDLED_RUNTIME_ADAPTERS.
            if source["repository"] not in {"ggml-org/llama.cpp", "leejet/stable-diffusion.cpp"}
            for runtime_id in source["managed_runtime_ids"]
        }
        adapter_ids = {adapter.runtime_id for adapter in BUNDLED_RUNTIME_ADAPTERS}
        self.assertEqual(mapped_ids, adapter_ids | {"ollama"})
        tensorrt_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "NVIDIA/TensorRT-LLM"
        )
        self.assertEqual(tensorrt_source["formats"], ["safetensors"])
        deepspeed_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "deepspeedai/DeepSpeed"
        )
        self.assertEqual(deepspeed_source["formats"], ["pytorch", "safetensors"])
        mediapipe_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "google-ai-edge/mediapipe"
        )
        self.assertIn("embeddings", mediapipe_source["tasks"])
        tensorflow_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "tensorflow/tensorflow"
        )
        self.assertIn("embeddings", tensorflow_source["tasks"])
        pytorch_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "pytorch/pytorch"
        )
        self.assertIn("embeddings", pytorch_source["tasks"])
        paddlenlp_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "PaddlePaddle/PaddleNLP"
        )
        self.assertIn("paddle", paddlenlp_source["formats"])
        self.assertIn("embeddings", paddlenlp_source["tasks"])
        paddle_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "PaddlePaddle/Paddle"
        )
        self.assertIn("image_classification", paddle_source["tasks"])
        self.assertEqual(paddle_source["formats"], ["paddle"])
        nemo_source = next(
            source for source in catalog["sources"]
            if source["repository"] == "NVIDIA-NeMo/Speech"
        )
        self.assertEqual(nemo_source["formats"], ["nemo"])
        self.assertIn("automatic_speech_recognition", nemo_source["tasks"])
        self.assertEqual(len(catalog["sources"]), 31)

    def test_registry_contains_30_descriptors_with_twenty_eight_drivers_ready(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(GGUFManagedRuntimeInferenceAdapter())
        for adapter in build_bundled_runtime_inference_adapters():
            registry.register(adapter)

        descriptors = registry.descriptors
        self.assertEqual(len(descriptors), 30)
        by_id = {descriptor.runtime_id: descriptor for descriptor in descriptors}
        self.assertEqual(by_id["comfyui"].adapter_state, "implemented")
        self.assertEqual(by_id["comfyui"].supported_formats, ("safetensors",))
        self.assertEqual(by_id["comfyui"].supported_tasks, ("text_to_image",))
        self.assertEqual(
            (
                by_id["comfyui"].supported_host_targets[0].os_name,
                by_id["comfyui"].supported_host_targets[0].architecture,
                by_id["comfyui"].supported_host_targets[0].abi,
                by_id["comfyui"].supported_host_targets[0].backend,
            ),
            ("linux", "x86_64", "generic", "cuda"),
        )
        self.assertEqual(
            sum(item.adapter_state == "implemented" for item in descriptors), 28
        )
        self.assertEqual(by_id["bentoml"].adapter_state, "implemented")
        self.assertEqual(by_id["bentoml"].supported_formats, ("pytorch",))
        self.assertEqual(by_id["bentoml"].supported_tasks, ("embeddings",))
        self.assertEqual(
            (
                by_id["bentoml"].supported_host_targets[0].os_name,
                by_id["bentoml"].supported_host_targets[0].architecture,
                by_id["bentoml"].supported_host_targets[0].abi,
                by_id["bentoml"].supported_host_targets[0].backend,
            ),
            ("linux", "x86_64", "generic", "cpu"),
        )
        self.assertEqual(by_id["ray"].adapter_state, "implemented")
        self.assertEqual(by_id["ray"].supported_formats, ("pytorch",))
        self.assertEqual(by_id["ray"].supported_tasks, ("embeddings",))
        self.assertEqual(by_id["ray"].declared_formats, ("pytorch", "tensorflow"))
        self.assertEqual(
            (
                by_id["ray"].supported_host_targets[0].os_name,
                by_id["ray"].supported_host_targets[0].architecture,
                by_id["ray"].supported_host_targets[0].abi,
                by_id["ray"].supported_host_targets[0].backend,
            ),
            ("linux", "x86_64", "generic", "cpu"),
        )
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
        self.assertEqual(
            by_id["onnxruntime-genai"].supported_formats, ("onnx-genai",)
        )
        self.assertEqual(
            by_id["onnxruntime-genai"].supported_tasks, ("text_generation",)
        )
        self.assertEqual(
            by_id["onnxruntime-genai"].supported_host_targets[0].backend, "cpu"
        )
        self.assertEqual(by_id["onnxruntime-genai"].adapter_state, "implemented")
        self.assertEqual(by_id["onnxruntime"].adapter_state, "implemented")
        self.assertEqual(by_id["onnxruntime"].supported_formats, ("onnx",))
        self.assertEqual(
            by_id["onnxruntime"].supported_tasks,
            ("embeddings", "feature_extraction"),
        )
        self.assertEqual(
            by_id["onnxruntime"].supported_host_targets[0].backend, "cpu"
        )
        self.assertEqual(by_id["mediapipe"].adapter_state, "implemented")
        self.assertEqual(by_id["mediapipe"].supported_formats, ("tflite",))
        self.assertEqual(by_id["mediapipe"].supported_tasks, ("embeddings",))
        self.assertEqual(
            (
                by_id["mediapipe"].supported_host_targets[0].os_name,
                by_id["mediapipe"].supported_host_targets[0].architecture,
                by_id["mediapipe"].supported_host_targets[0].abi,
                by_id["mediapipe"].supported_host_targets[0].backend,
            ),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )
        self.assertEqual(by_id["tensorflow"].adapter_state, "implemented")
        self.assertEqual(by_id["tensorflow"].supported_formats, ("tflite",))
        self.assertEqual(by_id["tensorflow"].supported_tasks, ("embeddings",))
        self.assertEqual(
            (
                by_id["tensorflow"].supported_host_targets[0].os_name,
                by_id["tensorflow"].supported_host_targets[0].architecture,
                by_id["tensorflow"].supported_host_targets[0].abi,
                by_id["tensorflow"].supported_host_targets[0].backend,
            ),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )
        self.assertEqual(by_id["openvino"].supported_host_targets[0].backend, "cpu")
        self.assertEqual(by_id["pytorch"].adapter_state, "implemented")
        self.assertEqual(by_id["pytorch"].execution_state, "ready")
        self.assertEqual(by_id["pytorch"].supported_formats, ("pytorch",))
        self.assertEqual(by_id["pytorch"].supported_tasks, ("embeddings",))
        self.assertEqual(by_id["paddlenlp"].adapter_state, "implemented")
        self.assertEqual(by_id["paddlenlp"].execution_state, "ready")
        self.assertEqual(by_id["paddlenlp"].supported_formats, ("paddle",))
        self.assertEqual(by_id["paddlenlp"].supported_tasks, ("embeddings",))
        self.assertEqual(
            (
                by_id["paddlenlp"].supported_host_targets[0].os_name,
                by_id["paddlenlp"].supported_host_targets[0].architecture,
                by_id["paddlenlp"].supported_host_targets[0].abi,
                by_id["paddlenlp"].supported_host_targets[0].backend,
            ),
            ("linux", "x86_64", "generic", "cpu"),
        )
        self.assertEqual(by_id["paddlepaddle"].adapter_state, "implemented")
        self.assertEqual(by_id["paddlepaddle"].execution_state, "ready")
        self.assertEqual(by_id["paddlepaddle"].supported_formats, ("paddle",))
        self.assertEqual(
            by_id["paddlepaddle"].supported_tasks, ("image_classification",)
        )
        self.assertEqual(
            (
                by_id["paddlepaddle"].supported_host_targets[0].os_name,
                by_id["paddlepaddle"].supported_host_targets[0].architecture,
                by_id["paddlepaddle"].supported_host_targets[0].abi,
                by_id["paddlepaddle"].supported_host_targets[0].backend,
            ),
            ("linux", "x86_64", "generic", "cpu"),
        )
        self.assertEqual(
            (
                by_id["pytorch"].supported_host_targets[0].os_name,
                by_id["pytorch"].supported_host_targets[0].architecture,
                by_id["pytorch"].supported_host_targets[0].abi,
                by_id["pytorch"].supported_host_targets[0].backend,
            ),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )
        self.assertEqual(by_id["piper"].adapter_state, "implemented")
        self.assertEqual(by_id["piper"].execution_state, "ready")
        self.assertEqual(by_id["piper"].supported_formats, ("onnx",))
        self.assertEqual(by_id["piper"].supported_tasks, ("text_to_speech",))
        self.assertEqual(by_id["piper"].supported_host_targets[0].os_name, "linux")
        self.assertEqual(
            by_id["piper"].supported_host_targets[0].architecture, "x86_64"
        )
        self.assertEqual(by_id["mlc-llm"].adapter_state, "implemented")
        self.assertEqual(by_id["mlc-llm"].execution_state, "ready")
        self.assertEqual(by_id["mlc-llm"].supported_formats, ("mlc",))
        self.assertEqual(by_id["mlc-llm"].supported_tasks, ("text_generation",))
        self.assertEqual(
            by_id["mlc-llm"].supported_host_targets[0].os_name, "linux"
        )
        self.assertEqual(
            by_id["mlc-llm"].supported_host_targets[0].architecture, "x86_64"
        )
        self.assertEqual(by_id["deepspeed"].adapter_state, "implemented")
        self.assertEqual(by_id["deepspeed"].supported_formats, ("safetensors",))
        self.assertEqual(by_id["deepspeed"].supported_tasks, ("text_generation",))
        self.assertEqual(by_id["transformers"].adapter_state, "implemented")
        self.assertEqual(by_id["transformers"].execution_state, "ready")
        self.assertEqual(by_id["transformers"].supported_formats, ("safetensors",))
        self.assertEqual(
            by_id["transformers"].supported_tasks, ("text_generation",)
        )
        self.assertEqual(
            by_id["transformers"].supported_host_targets[0].os_name, "linux"
        )
        self.assertEqual(
            by_id["transformers"].supported_host_targets[0].architecture,
            "x86_64",
        )
        self.assertEqual(by_id["vllm"].adapter_state, "implemented")
        self.assertEqual(by_id["vllm"].execution_state, "ready")
        self.assertEqual(by_id["vllm"].supported_formats, ("safetensors",))
        self.assertEqual(by_id["vllm"].supported_tasks, ("text_generation",))
        self.assertEqual(
            by_id["vllm"].supported_host_targets[0].backend, "cuda"
        )
        self.assertEqual(by_id["sglang"].adapter_state, "implemented")
        self.assertEqual(by_id["sglang"].execution_state, "ready")
        self.assertEqual(by_id["sglang"].supported_formats, ("safetensors",))
        self.assertEqual(by_id["sglang"].supported_tasks, ("text_generation",))
        self.assertEqual(
            by_id["sglang"].supported_host_targets[0].backend, "cuda"
        )
        deferred = [
            descriptor for descriptor in descriptors
            if descriptor.adapter_state == "deferred"
        ]
        self.assertEqual(len(deferred), 2)
        self.assertEqual(
            {
                item.runtime_id: item.deferred_reason
                for item in deferred
            },
            {
                "speechbrain": "speechbrain_hyperpyyaml_dynamic_import_execution_not_admitted",
                "espnet": "espnet_model_config_and_python_class_execution_not_admitted",
            },
        )
        self.assertTrue(all(
            descriptor.execution_state == "adapter_not_implemented"
            and descriptor.deferred_reason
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
        self.assertEqual(by_id["faster-whisper"].execution_state, "ready")
        self.assertEqual(by_id["faster-whisper"].adapter_state, "implemented")
        self.assertEqual(by_id["faster-whisper"].supported_formats, ("ctranslate2",))
        self.assertEqual(
            by_id["faster-whisper"].supported_tasks,
            ("automatic_speech_recognition",),
        )
        self.assertEqual(
            by_id["faster-whisper"].supported_host_targets[0].backend,
            "cpu",
        )
        self.assertEqual(
            RuntimeInferenceAdapterUnavailableError.code,
            "ADAPTER_NOT_IMPLEMENTED",
        )
        self.assertEqual(by_id["tensorrt-llm"].adapter_state, "implemented")
        self.assertEqual(by_id["tensorrt-llm"].execution_state, "ready")
        self.assertEqual(
            by_id["tensorrt-llm"].supported_formats, ("safetensors",)
        )
        self.assertEqual(
            by_id["tensorrt-llm"].supported_tasks, ("text_generation",)
        )
        self.assertEqual(
            by_id["tensorrt-llm"].supported_host_targets[0].backend, "cuda"
        )
        self.assertEqual(by_id["triton-inference-server"].adapter_state, "implemented")
        self.assertEqual(by_id["triton-inference-server"].supported_formats, ("onnx",))
        self.assertEqual(by_id["triton-inference-server"].supported_tasks, ("embeddings",))
        self.assertEqual(
            (
                by_id["triton-inference-server"].supported_host_targets[0].os_name,
                by_id["triton-inference-server"].supported_host_targets[0].architecture,
                by_id["triton-inference-server"].supported_host_targets[0].abi,
                by_id["triton-inference-server"].supported_host_targets[0].backend,
            ),
            ("linux", "x86_64", "generic", "cpu"),
        )
        self.assertEqual(by_id["executorch"].adapter_state, "implemented")
        self.assertEqual(by_id["executorch"].execution_state, "ready")
        self.assertEqual(by_id["executorch"].supported_formats, ("executorch",))
        self.assertEqual(
            by_id["executorch"].supported_tasks, ("text_generation",)
        )
        self.assertEqual(
            by_id["executorch"].supported_host_targets[0].backend, "cpu"
        )

    def test_tensorflow_driver_is_registered_for_macos_arm64_cpu_embeddings(self):
        from agent.inference.tensorflow_runtime_adapter import (
            TensorFlowLiteManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = TensorFlowLiteManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "tensorflow",
                model_format="tflite",
                task="embeddings",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "tensorflow",
                model_format="tflite",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "tensorflow",
                model_format="tflite",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="metal",
            )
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

    def test_vllm_driver_is_registered_for_linux_x86_64_cuda(self):
        from agent.inference.vllm_runtime_adapter import (
            VllmManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = VllmManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "vllm",
                model_format="safetensors",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "vllm",
                model_format="safetensors",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "vllm",
                model_format="safetensors",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            )
        )

    def test_sglang_driver_is_registered_for_linux_x86_64_cuda(self):
        from agent.inference.sglang_runtime_adapter import (
            SglangManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = SglangManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("sglang", model_format="safetensors", task="text_generation"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "sglang", model_format="safetensors", task="text_generation",
                os_name="linux", architecture="x86_64",
                abi="generic", backend="cuda",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "sglang", model_format="safetensors", task="text_generation",
                os_name="linux", architecture="x86_64",
                abi="generic", backend="cpu",
            )
        )

    def test_tensorrt_llm_driver_is_registered_for_linux_x86_64_cuda(self):
        from agent.inference.tensorrt_llm_runtime_adapter import (
            TensorRtLlmManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = TensorRtLlmManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "tensorrt-llm",
                model_format="safetensors",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "tensorrt-llm",
                model_format="safetensors",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "tensorrt-llm",
                model_format="safetensors",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="metal",
            )
        )

    def test_deepspeed_driver_is_registered_for_linux_x86_64_cuda(self):
        from agent.inference.deepspeed_runtime_adapter import (
            DeepSpeedManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = DeepSpeedManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "deepspeed",
                model_format="safetensors",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "deepspeed",
                model_format="safetensors",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "deepspeed",
                model_format="safetensors",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            )
        )

    def test_transformers_driver_is_registered_for_linux_x86_64_cpu(self):
        from agent.inference.transformers_runtime_adapter import (
            TransformersManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = TransformersManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "transformers",
                model_format="safetensors",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "transformers",
                model_format="safetensors",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "transformers",
                model_format="safetensors",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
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

    def test_faster_whisper_driver_is_registered_for_macos_arm64_cpu(self):
        from agent.inference.faster_whisper_runtime_adapter import (
            FasterWhisperManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = FasterWhisperManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "faster-whisper",
                model_format="ctranslate2",
                task="automatic_speech_recognition",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "faster-whisper",
                model_format="ctranslate2",
                task="automatic_speech_recognition",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "faster-whisper",
                model_format="ctranslate2",
                task="automatic_speech_recognition",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="metal",
            )
        )

    def test_onnxruntime_genai_driver_is_registered_for_apple_silicon_cpu(self):
        from agent.inference.onnxruntime_genai_runtime_adapter import (
            OnnxRuntimeGenAiManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = OnnxRuntimeGenAiManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "onnxruntime-genai",
                model_format="onnx-genai",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "onnxruntime-genai",
                model_format="onnx-genai",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "onnxruntime-genai",
                model_format="onnx-genai",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="metal",
            )
        )

    def test_mediapipe_driver_is_registered_for_macos_arm64_cpu_embeddings(self):
        from agent.inference.mediapipe_runtime_adapter import (
            MediaPipeManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = MediaPipeManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("mediapipe", model_format="tflite", task="embeddings"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "mediapipe",
                model_format="tflite",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "mediapipe",
                model_format="tflite",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="metal",
            )
        )

    def test_onnxruntime_driver_is_registered_for_linux_cpu_embeddings(self):
        from agent.inference.onnxruntime_runtime_adapter import (
            OnnxRuntimeManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = OnnxRuntimeManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "onnxruntime", model_format="onnx", task="embeddings"
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve(
                "onnxruntime", model_format="onnx", task="feature_extraction"
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "onnxruntime",
                model_format="onnx",
                task="embeddings",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "onnxruntime",
                model_format="onnx",
                task="embeddings",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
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

    def test_piper_driver_is_registered_for_linux_x86_64_cpu(self):
        from agent.inference.piper_runtime_adapter import (
            PiperManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = PiperManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("piper", model_format="onnx", task="text_to_speech"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "piper", model_format="onnx", task="text_to_speech",
                os_name="linux", architecture="x86_64",
                abi="generic", backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "piper", model_format="onnx", task="text_to_speech",
                os_name="darwin", architecture="arm64",
                abi="macos-arm64", backend="cpu",
            )
        )

    def test_mlc_llm_driver_is_registered_for_linux_x86_64_cpu(self):
        from agent.inference.mlc_llm_runtime_adapter import (
            MlcLlmManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = MlcLlmManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("mlc-llm", model_format="mlc", task="text_generation"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "mlc-llm", model_format="mlc", task="text_generation",
                os_name="linux", architecture="x86_64",
                abi="generic", backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "mlc-llm", model_format="mlc", task="text_generation",
                os_name="darwin", architecture="arm64",
                abi="macos-arm64", backend="metal",
            )
        )

    async def test_deferred_driver_fails_with_phase_one_specific_code(self):
        adapter = next(
            item for item in build_bundled_runtime_inference_adapters()
            if item.runtime_id == "speechbrain"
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
            "speechbrain",
            model_format="pytorch",
            task="automatic_speech_recognition",
        )
        self.assertIsNone(resolved)
        self.assertEqual(reason, "ADAPTER_NOT_IMPLEMENTED")

    def test_registry_rejects_invalid_adapter_implementation_metadata(self):
        class Adapter:
            runtime_id = "invalid-adapter"
            runtime_capabilities = ()
            supported_formats = ()
            supported_tasks = ()
            supported_host_targets = ()

            def supports(self, *, model_format, task):
                del model_format, task
                return False

            async def generate(self, *, executable, model_path, prompt, options):
                del executable, model_path, prompt, options
                return {}

        invalid_adapters = []
        invalid_ready = Adapter()
        invalid_ready.execution_ready = 1
        invalid_adapters.append(invalid_ready)

        missing_reason = Adapter()
        missing_reason.execution_ready = False
        invalid_adapters.append(missing_reason)

        malformed_reason = Adapter()
        malformed_reason.execution_ready = False
        malformed_reason.deferred_reason = "Needs Driver"
        invalid_adapters.append(malformed_reason)

        malformed_formats = Adapter()
        malformed_formats.supported_formats = ([],)
        invalid_adapters.append(malformed_formats)

        duplicate_capabilities = Adapter()
        duplicate_capabilities.runtime_capabilities = ("cpu", "cpu")
        invalid_adapters.append(duplicate_capabilities)

        deferred_with_support = Adapter()
        deferred_with_support.execution_ready = False
        deferred_with_support.deferred_reason = "driver_not_implemented"
        deferred_with_support.supported_formats = ("gguf",)
        invalid_adapters.append(deferred_with_support)

        for adapter in invalid_adapters:
            with (
                self.subTest(adapter=adapter),
                self.assertRaisesRegex(
                    ValueError,
                    "managed_runtime_inference_adapter_invalid_or_duplicate",
                ),
            ):
                ManagedRuntimeInferenceAdapterRegistry().register(adapter)

    def test_registry_accepts_well_formed_deferred_declaration(self):
        adapter = BundledRuntimeInferenceAdapter(
            runtime_id="test-deferred",
            source_repository="example/test-deferred",
            declared_formats=("safetensors",),
            declared_tasks=("text_generation",),
        )
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(adapter)
        descriptor = next(
            item for item in registry.descriptors
            if item.runtime_id == "test-deferred"
        )
        self.assertEqual(descriptor.adapter_state, "deferred")
        self.assertEqual(
            descriptor.deferred_reason,
            "source_specific_inference_driver_not_implemented",
        )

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


    def test_bentoml_driver_is_registered_only_for_linux_x86_64_cpu_embeddings(self):
        from agent.inference.bentoml_runtime_adapter import (
            BentoMLManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = BentoMLManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("bentoml", model_format="pytorch", task="embeddings"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "bentoml",
                model_format="pytorch",
                task="embeddings",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "bentoml",
                model_format="pytorch",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
        )

    def test_ray_driver_is_registered_only_for_linux_x86_64_cpu_embeddings(self):
        from agent.inference.ray_runtime_adapter import RayManagedInferenceAdapter

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = RayManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("ray", model_format="pytorch", task="embeddings"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "ray",
                model_format="pytorch",
                task="embeddings",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "ray",
                model_format="pytorch",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
        )

    def test_tensorrt_driver_is_registered_for_linux_x86_64_cuda_classification(self):
        from agent.inference.tensorrt_runtime_adapter import (
            TensorRTManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = TensorRTManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "tensorrt",
                model_format="tensorrt",
                task="image_classification",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "tensorrt",
                model_format="tensorrt",
                task="image_classification",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "tensorrt",
                model_format="tensorrt",
                task="image_classification",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="mps",
            )
        )

    def test_executorch_driver_is_registered_for_linux_x86_64_cpu(self):
        from agent.inference.executorch_runtime_adapter import (
            ExecuTorchManagedRuntimeInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = ExecuTorchManagedRuntimeInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "executorch",
                model_format="executorch",
                task="text_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "executorch",
                model_format="executorch",
                task="text_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "executorch",
                model_format="executorch",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
        )


    def test_diffusers_video_driver_is_registered_for_linux_x86_64_cuda(self):
        from agent.inference.diffusers_video_runtime_adapter import (
            DiffusersVideoGenerationAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = DiffusersVideoGenerationAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "diffusers",
                model_format="diffusers",
                task="video_generation",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "diffusers",
                model_format="diffusers",
                task="video_generation",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "diffusers",
                model_format="diffusers",
                task="video_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="mps",
            )
        )

    def test_diffusers_video_options_are_strictly_bounded(self):
        from agent.inference.diffusers_video_runtime_adapter import (
            DiffusersVideoGenerationAdapter,
            DiffusersVideoRuntimeError,
        )

        adapter = DiffusersVideoGenerationAdapter()
        request = adapter._validate_options(
            "a short cinematic scene",
            {"num_frames": 49, "num_inference_steps": 25, "fps": 8, "seed": 42},
        )
        self.assertEqual(request["num_frames"], 49)
        self.assertEqual(request["seed"], 42)
        for options in (
            {"num_frames": 50},
            {"num_frames": 10},
            {"num_inference_steps": 51},
            {"guidance_scale": float("nan")},
            {"fps": 0},
            {"seed": -1},
            {"device": "cpu"},
        ):
            with self.subTest(options=options), self.assertRaises(
                DiffusersVideoRuntimeError
            ):
                adapter._validate_options("prompt", options)

    async def test_diffusers_generic_text_generation_entrypoint_fails_closed(self):
        from agent.inference.diffusers_video_runtime_adapter import (
            DiffusersVideoGenerationAdapter,
            DiffusersVideoRuntimeError,
        )

        with self.assertRaises(DiffusersVideoRuntimeError):
            await DiffusersVideoGenerationAdapter().generate(
                executable=Path("/python"),
                model_path=Path("/model"),
                prompt="video prompt",
                options={},
            )


    def test_paddlenlp_driver_is_registered_for_linux_x86_64_cpu_embeddings(self):
        from agent.inference.paddlenlp_runtime_adapter import (
            PaddleNlpManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = PaddleNlpManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve("paddlenlp", model_format="paddle", task="embeddings"),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "paddlenlp",
                model_format="paddle",
                task="embeddings",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "paddlenlp",
                model_format="paddle",
                task="embeddings",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
        )

    def test_paddlenlp_requires_local_model_and_tokenizer_artifacts(self):
        import tempfile

        from agent.inference.paddlenlp_runtime_adapter import (
            PaddleNlpManagedInferenceAdapter,
            PaddleNlpRuntimeError,
        )

        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary)
            (model / "model_config.json").write_text(
                json.dumps({"model_type": "bert", "hidden_size": 4}),
                encoding="utf-8",
            )
            (model / "model_state.pdparams").write_bytes(b"weights")
            (model / "tokenizer_config.json").write_text("{}", encoding="utf-8")
            (model / "vocab.txt").write_text("[PAD]\n[UNK]\n", encoding="utf-8")
            self.assertEqual(
                PaddleNlpManagedInferenceAdapter._model_directory(model),
                model.resolve(),
            )
            (model / "model_state.pdparams").unlink()
            with self.assertRaisesRegex(
                PaddleNlpRuntimeError, "paddlenlp_model_artifacts_invalid"
            ):
                PaddleNlpManagedInferenceAdapter._model_directory(model)

    async def test_paddlenlp_rejects_generation_only_controls(self):
        from agent.inference.paddlenlp_runtime_adapter import (
            PaddleNlpManagedInferenceAdapter,
            PaddleNlpRuntimeError,
        )

        with self.assertRaisesRegex(
            PaddleNlpRuntimeError, "paddlenlp_options_unsupported"
        ):
            await PaddleNlpManagedInferenceAdapter().generate(
                executable=Path("/not-installed/python"),
                model_path=Path("/not-installed/model"),
                prompt="embedding input",
                options={"max_tokens": 32},
            )



    def test_paddlepaddle_driver_is_registered_for_linux_x86_64_cpu_classification(self):
        from agent.inference.paddlepaddle_runtime_adapter import (
            PaddlePaddleManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = PaddlePaddleManagedInferenceAdapter()
        registry.register(adapter)
        self.assertIs(
            registry.resolve(
                "paddlepaddle",
                model_format="paddle",
                task="image_classification",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "paddlepaddle",
                model_format="paddle",
                task="image_classification",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "paddlepaddle",
                model_format="paddle",
                task="image_classification",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
        )
        self.assertIsNone(
            registry.resolve(
                "paddlepaddle",
                model_format="paddle",
                task="text_generation",
            )
        )

    def test_paddlepaddle_requires_combined_model_and_preprocessing_manifest(self):
        import tempfile

        from agent.inference.paddlepaddle_runtime_adapter import (
            PaddlePaddleManagedInferenceAdapter,
            PaddlePaddleRuntimeError,
        )

        manifest = {
            "input_name": "image",
            "output_name": "softmax",
            "input_width": 224,
            "input_height": 224,
            "mean": [0.485, 0.456, 0.406],
            "std": [0.229, 0.224, 0.225],
            "scale": 255.0,
            "channel_order": "RGB",
            "output_activation": "probabilities",
            "labels": ["cat", "dog"],
        }
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary)
            (model / "inference.pdmodel").write_bytes(b"program")
            (model / "inference.pdiparams").write_bytes(b"parameters")
            (model / "myagent-paddle-inference.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            resolved, parsed = PaddlePaddleManagedInferenceAdapter._model_directory(
                model
            )
            self.assertEqual(resolved, model.resolve())
            self.assertEqual(parsed["input_width"], 224)
            (model / "inference.pdiparams").unlink()
            with self.assertRaisesRegex(
                PaddlePaddleRuntimeError,
                "paddlepaddle_model_artifacts_invalid",
            ):
                PaddlePaddleManagedInferenceAdapter._model_directory(model)

    def test_paddlepaddle_manifest_rejects_invalid_preprocessing_contracts(self):
        import tempfile

        from agent.inference.paddlepaddle_runtime_adapter import (
            PaddlePaddleManagedInferenceAdapter,
            PaddlePaddleRuntimeError,
        )

        manifest = {
            "input_name": "image",
            "output_name": "softmax",
            "input_width": 224,
            "input_height": 224,
            "mean": [0.485, 0.456, 0.406],
            "std": [0.229, 0.224, 0.225],
            "scale": 255.0,
            "channel_order": "RGB",
            "output_activation": "probabilities",
        }
        invalid = (
            {"input_width": 0},
            {"std": [0.0, 0.2, 0.3]},
            {"channel_order": "RGBA"},
            {"output_activation": "sigmoid"},
            {"scale": float("nan")},
            {"unexpected": True},
        )
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "manifest.json"
            for override in invalid:
                payload = {**manifest, **override}
                path.write_text(json.dumps(payload), encoding="utf-8")
                with self.subTest(override=override), self.assertRaises(
                    PaddlePaddleRuntimeError
                ):
                    PaddlePaddleManagedInferenceAdapter._manifest(path)

    async def test_paddlepaddle_generic_generate_fails_closed(self):
        from agent.inference.paddlepaddle_runtime_adapter import (
            PaddlePaddleManagedInferenceAdapter,
            PaddlePaddleRuntimeError,
        )

        with self.assertRaisesRegex(
            PaddlePaddleRuntimeError, "paddlepaddle_image_input_required"
        ):
            await PaddlePaddleManagedInferenceAdapter().generate(
                executable=Path("/not-installed/python"),
                model_path=Path("/not-installed/model"),
                prompt="not an image",
                options={},
            )


    def test_nemo_speech_driver_is_registered_for_linux_x86_64_cpu_asr(self):
        from agent.inference.nemo_speech_runtime_adapter import (
            NemoSpeechManagedInferenceAdapter,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter = NemoSpeechManagedInferenceAdapter()
        registry.register(adapter)
        descriptor = next(
            item for item in registry.descriptors
            if item.runtime_id == "nemo-speech"
        )
        self.assertEqual(
            descriptor.supported_tasks, ("automatic_speech_recognition",)
        )
        self.assertEqual(
            descriptor.declared_tasks,
            (
                "automatic_speech_recognition",
                "text_to_speech",
                "speaker_recognition",
            ),
        )
        self.assertIs(
            registry.resolve(
                "nemo-speech",
                model_format="nemo",
                task="automatic_speech_recognition",
            ),
            adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "nemo-speech",
                model_format="nemo",
                task="automatic_speech_recognition",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cpu",
            ),
            adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "nemo-speech",
                model_format="nemo",
                task="automatic_speech_recognition",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            )
        )
        self.assertIsNone(
            registry.resolve(
                "nemo-speech", model_format="pytorch",
                task="automatic_speech_recognition",
            )
        )

    def test_nemo_speech_requires_safe_local_nemo_archive(self):
        import io
        import tarfile
        import tempfile

        from agent.inference.nemo_speech_runtime_adapter import (
            NemoSpeechManagedInferenceAdapter,
            NemoSpeechRuntimeError,
        )

        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary) / "asr.nemo"
            with tarfile.open(model, "w:gz") as archive:
                for name, data in (
                    ("model_config.yaml", b"model: {}"),
                    ("model_weights.ckpt", b"weights"),
                ):
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            self.assertEqual(
                NemoSpeechManagedInferenceAdapter._model_file(model),
                model.resolve(),
            )
            bad_model = Path(temporary) / "unsafe.nemo"
            with tarfile.open(bad_model, "w:gz") as archive:
                info = tarfile.TarInfo("../escape")
                info.size = 1
                archive.addfile(info, io.BytesIO(b"x"))
            with self.assertRaisesRegex(
                NemoSpeechRuntimeError, "nemo_speech_model_archive_invalid"
            ):
                NemoSpeechManagedInferenceAdapter._model_file(bad_model)

    def test_nemo_speech_requires_16khz_mono_pcm_wav(self):
        import tempfile
        import wave

        from agent.inference.nemo_speech_runtime_adapter import (
            NemoSpeechManagedInferenceAdapter,
            NemoSpeechRuntimeError,
        )

        with tempfile.TemporaryDirectory() as temporary:
            audio = Path(temporary) / "audio.wav"
            with wave.open(str(audio), "wb") as stream:
                stream.setnchannels(1)
                stream.setsampwidth(2)
                stream.setframerate(16000)
                stream.writeframes(bytes(320))
            self.assertEqual(
                NemoSpeechManagedInferenceAdapter._audio_file(audio),
                audio.resolve(),
            )
            invalid = Path(temporary) / "stereo.wav"
            with wave.open(str(invalid), "wb") as stream:
                stream.setnchannels(2)
                stream.setsampwidth(2)
                stream.setframerate(16000)
                stream.writeframes(bytes(640))
            with self.assertRaisesRegex(
                NemoSpeechRuntimeError, "nemo_speech_audio_contract_unsupported"
            ):
                NemoSpeechManagedInferenceAdapter._audio_file(invalid)

    async def test_nemo_speech_generic_generate_fails_closed(self):
        from agent.inference.nemo_speech_runtime_adapter import (
            NemoSpeechManagedInferenceAdapter,
            NemoSpeechRuntimeError,
        )

        with self.assertRaisesRegex(
            NemoSpeechRuntimeError, "nemo_speech_audio_input_required"
        ):
            await NemoSpeechManagedInferenceAdapter().generate(
                executable=Path("/not-installed/python"),
                model_path=Path("/not-installed/model.nemo"),
                prompt="not audio",
                options={},
            )



    async def test_nemo_speech_transcribe_dispatches_local_cpu_checkpoint(self):
        import io
        import tarfile
        import tempfile
        import wave
        from unittest.mock import patch

        from agent.inference.nemo_speech_runtime_adapter import (
            NemoSpeechManagedInferenceAdapter,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            executable = root / "venv" / "bin" / "python3"
            executable.parent.mkdir(parents=True)
            executable.write_bytes(b"python")
            executable.chmod(0o755)
            (executable.parent.parent / "pyvenv.cfg").write_text(
                "home = /usr/bin", encoding="utf-8"
            )
            model = root / "asr.nemo"
            with tarfile.open(model, "w:gz") as archive:
                for name, data in (
                    ("model_config.yaml", b"model: {}"),
                    ("model_weights.ckpt", b"weights"),
                ):
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            audio = root / "input.wav"
            with wave.open(str(audio), "wb") as stream:
                stream.setnchannels(1)
                stream.setsampwidth(2)
                stream.setframerate(16000)
                stream.writeframes(bytes(320))

            adapter = NemoSpeechManagedInferenceAdapter()
            captured = {}

            async def fake_run(argv, *, executable, timeout_seconds):
                captured["argv"] = argv
                captured["timeout"] = timeout_seconds
                captured["environment"] = adapter._environment(executable)
                return b'{"text":"hello from NeMo"}'

            with (
                patch(
                    "agent.inference.nemo_speech_runtime_adapter.platform.system",
                    return_value="Linux",
                ),
                patch(
                    "agent.inference.nemo_speech_runtime_adapter.platform.machine",
                    return_value="x86_64",
                ),
                patch.object(adapter, "_run", new=fake_run),
            ):
                result = await adapter.transcribe(
                    executable=executable,
                    model_path=model,
                    audio_path=audio,
                    cpu_threads=3,
                    timeout_seconds=45,
                )

            self.assertEqual(result["text"], "hello from NeMo")
            self.assertEqual(result["task"], "automatic_speech_recognition")
            self.assertEqual(result["runtime_id"], "nemo-speech")
            self.assertEqual(captured["timeout"], 45.0)
            self.assertEqual(captured["argv"][0], str(executable.resolve()))
            self.assertIn(adapter._TRANSCRIBE_SCRIPT, captured["argv"])
            self.assertIn("torch.inference_mode()", adapter._TRANSCRIBE_SCRIPT)
            self.assertIn("map_location='cpu'", adapter._TRANSCRIBE_SCRIPT)
            self.assertEqual(captured["environment"]["CUDA_VISIBLE_DEVICES"], "")
            self.assertEqual(captured["environment"]["HF_HUB_OFFLINE"], "1")



if __name__ == "__main__":
    unittest.main()
