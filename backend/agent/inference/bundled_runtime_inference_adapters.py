"""App-owned source-specific drivers and fail-closed bundled project declarations."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)


class RuntimeInferenceAdapterUnavailableError(RuntimeInferenceError):
    """A catalogued project has no implemented native inference driver."""

    code = RuntimeInferenceFailureCode.ADAPTER_NOT_IMPLEMENTED.value

    def __init__(self) -> None:
        super().__init__(RuntimeInferenceFailureCode.ADAPTER_NOT_IMPLEMENTED)


@dataclass(frozen=True, slots=True)
class BundledRuntimeInferenceAdapter:
    """Fail-closed adapter declaration for one official bundled runtime project."""

    runtime_id: str
    source_repository: str
    declared_formats: tuple[str, ...]
    declared_tasks: tuple[str, ...]
    runtime_capabilities: tuple[str, ...] = ()
    supported_host_targets: tuple[RuntimeInferenceHostTarget, ...] = ()
    execution_ready: bool = False
    deferred_reason: str = "source_specific_inference_driver_not_implemented"

    def supports(self, *, model_format: str, task: str) -> bool:
        # Project metadata alone is not proof of an implemented native driver.
        del model_format, task
        return False

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise RuntimeInferenceAdapterUnavailableError()


# Catalog metadata remains available for traceability. Source-specific drivers
# replace their matching declarations at composition; all remaining entries
# stay fail-closed. No unsupported host target is inferred.
BUNDLED_RUNTIME_ADAPTERS: tuple[BundledRuntimeInferenceAdapter, ...] = (
    BundledRuntimeInferenceAdapter("mlx-lm", "ml-explore/mlx-lm", ("mlx",), ("text_generation",)),
    BundledRuntimeInferenceAdapter("mlc-llm", "mlc-ai/mlc-llm", ("mlc",), ("text_generation",)),
    BundledRuntimeInferenceAdapter("whisper.cpp", "ggml-org/whisper.cpp", ("whisper",), ("automatic_speech_recognition",)),
    BundledRuntimeInferenceAdapter("vllm", "vllm-project/vllm", (), ("text_generation",)),
    BundledRuntimeInferenceAdapter("openvino", "openvinotoolkit/openvino", ("onnx", "openvino"), ()),
    BundledRuntimeInferenceAdapter(
        "tensorrt-llm", "NVIDIA/TensorRT-LLM", ("safetensors",), ("text_generation",)
    ),
    BundledRuntimeInferenceAdapter("sglang", "sgl-project/sglang", (), ("text_generation",)),
    BundledRuntimeInferenceAdapter("transformers", "huggingface/transformers", ("safetensors", "pytorch"), ("text_generation", "text_classification", "image_classification", "image_to_text", "automatic_speech_recognition")),
    BundledRuntimeInferenceAdapter("onnxruntime", "microsoft/onnxruntime", ("onnx",), ("text_generation", "image_classification", "object_detection", "embeddings", "automatic_speech_recognition")),
    BundledRuntimeInferenceAdapter("diffusers", "huggingface/diffusers", ("safetensors", "diffusers"), ("text_to_image", "image_to_image", "video_generation", "audio_generation")),
    BundledRuntimeInferenceAdapter("comfyui", "Comfy-Org/ComfyUI", ("safetensors", "diffusers"), ("text_to_image", "image_to_image", "video_generation"), deferred_reason="comfyui_workflow_and_custom_node_execution_not_admitted"),
    BundledRuntimeInferenceAdapter("faster-whisper", "SYSTRAN/faster-whisper", ("ctranslate2",), ("automatic_speech_recognition",)),
    BundledRuntimeInferenceAdapter("piper", "OHF-Voice/piper1-gpl", ("onnx",), ("text_to_speech",)),
    BundledRuntimeInferenceAdapter("pytorch", "pytorch/pytorch", ("pytorch", "safetensors"), ("text_generation", "image_classification", "object_detection", "audio_classification", "training")),
    BundledRuntimeInferenceAdapter("tensorflow", "tensorflow/tensorflow", ("saved_model", "tflite"), ("text_generation", "image_classification", "object_detection", "audio_classification", "training", "embeddings")),
    BundledRuntimeInferenceAdapter("executorch", "pytorch/executorch", ("executorch",), ("text_generation", "image_classification", "audio_classification", "vision")),
    BundledRuntimeInferenceAdapter("deepspeed", "deepspeedai/DeepSpeed", ("pytorch", "safetensors"), ("text_generation", "training")),
    BundledRuntimeInferenceAdapter("nemo-speech", "NVIDIA-NeMo/Speech", ("nemo",), ("automatic_speech_recognition", "text_to_speech", "speaker_recognition")),
    BundledRuntimeInferenceAdapter("speechbrain", "speechbrain/speechbrain", ("pytorch",), ("automatic_speech_recognition", "text_to_speech", "speaker_recognition", "audio_classification"), deferred_reason="speechbrain_hyperpyyaml_dynamic_import_execution_not_admitted"),
    BundledRuntimeInferenceAdapter("espnet", "espnet/espnet", ("pytorch",), ("automatic_speech_recognition", "text_to_speech", "speech_translation"), deferred_reason="espnet_model_config_and_python_class_execution_not_admitted"),
    BundledRuntimeInferenceAdapter("paddlepaddle", "PaddlePaddle/Paddle", ("paddle",), ("text_generation", "image_classification", "object_detection", "training")),
    BundledRuntimeInferenceAdapter("paddlenlp", "PaddlePaddle/PaddleNLP", ("paddle",), ("text_generation", "text_classification", "embeddings", "automatic_speech_recognition")),
    BundledRuntimeInferenceAdapter("tensorrt", "NVIDIA/TensorRT", ("onnx", "tensorrt"), ("text_generation", "image_classification", "object_detection")),
    BundledRuntimeInferenceAdapter("onnxruntime-genai", "microsoft/onnxruntime-genai", ("onnx",), ("text_generation", "vision", "automatic_speech_recognition")),
    BundledRuntimeInferenceAdapter("triton-inference-server", "triton-inference-server/server", ("onnx", "tensorrt", "pytorch", "tensorflow"), ("text_generation", "image_classification", "object_detection", "embeddings"), deferred_reason="triton_backend_and_model_repository_execution_not_admitted"),
    BundledRuntimeInferenceAdapter("mediapipe", "google-ai-edge/mediapipe", ("tflite",), ("vision", "object_detection", "pose_estimation", "audio_classification", "embeddings")),
    BundledRuntimeInferenceAdapter("bentoml", "bentoml/BentoML", ("pytorch", "onnx", "tensorflow", "safetensors"), ("text_generation", "image_classification", "embeddings"), deferred_reason="bentoml_user_service_import_and_server_execution_not_admitted"),
    BundledRuntimeInferenceAdapter("ray", "ray-project/ray", ("pytorch", "tensorflow"), ("text_generation", "training", "distributed_inference"), deferred_reason="ray_remote_worker_and_actor_code_execution_not_admitted"),
)


def build_bundled_runtime_inference_adapters() -> tuple[object, ...]:
    """Compose approved source-specific drivers and fail-closed declarations."""
    from agent.inference.bentoml_runtime_adapter import (
        BentoMLManagedInferenceAdapter,
    )
    from agent.inference.comfyui_runtime_adapter import (
        ComfyUIManagedInferenceAdapter,
    )
    from agent.inference.deepspeed_runtime_adapter import (
        DeepSpeedManagedRuntimeInferenceAdapter,
    )
    from agent.inference.diffusers_video_runtime_adapter import (
        DiffusersVideoGenerationAdapter,
    )
    from agent.inference.executorch_runtime_adapter import (
        ExecuTorchManagedRuntimeInferenceAdapter,
    )
    from agent.inference.faster_whisper_runtime_adapter import (
        FasterWhisperManagedRuntimeInferenceAdapter,
    )
    from agent.inference.mediapipe_runtime_adapter import (
        MediaPipeManagedInferenceAdapter,
    )
    from agent.inference.mlc_llm_runtime_adapter import (
        MlcLlmManagedRuntimeInferenceAdapter,
    )
    from agent.inference.mlx_lm_runtime_adapter import (
        MlxLmManagedRuntimeInferenceAdapter,
    )
    from agent.inference.nemo_speech_runtime_adapter import (
        NemoSpeechManagedInferenceAdapter,
    )
    from agent.inference.ollama_runtime_adapter import (
        OllamaManagedRuntimeInferenceAdapter,
    )
    from agent.inference.onnxruntime_genai_runtime_adapter import (
        OnnxRuntimeGenAiManagedInferenceAdapter,
    )
    from agent.inference.onnxruntime_runtime_adapter import (
        OnnxRuntimeManagedInferenceAdapter,
    )
    from agent.inference.openvino_runtime_adapter import (
        OpenVinoManagedRuntimeInferenceAdapter,
    )
    from agent.inference.paddlenlp_runtime_adapter import (
        PaddleNlpManagedInferenceAdapter,
    )
    from agent.inference.paddlepaddle_runtime_adapter import (
        PaddlePaddleManagedInferenceAdapter,
    )
    from agent.inference.piper_runtime_adapter import (
        PiperManagedRuntimeInferenceAdapter,
    )
    from agent.inference.pytorch_runtime_adapter import (
        PyTorchManagedInferenceAdapter,
    )
    from agent.inference.ray_runtime_adapter import RayManagedInferenceAdapter
    from agent.inference.sglang_runtime_adapter import (
        SglangManagedRuntimeInferenceAdapter,
    )
    from agent.inference.tensorflow_runtime_adapter import (
        TensorFlowLiteManagedInferenceAdapter,
    )
    from agent.inference.tensorrt_llm_runtime_adapter import (
        TensorRtLlmManagedRuntimeInferenceAdapter,
    )
    from agent.inference.tensorrt_runtime_adapter import (
        TensorRTManagedInferenceAdapter,
    )
    from agent.inference.transformers_runtime_adapter import (
        TransformersManagedRuntimeInferenceAdapter,
    )
    from agent.inference.triton_runtime_adapter import (
        TritonManagedInferenceAdapter,
    )
    from agent.inference.vllm_runtime_adapter import (
        VllmManagedRuntimeInferenceAdapter,
    )
    from agent.inference.whisper_cpp_runtime_adapter import (
        WhisperCppManagedRuntimeInferenceAdapter,
    )

    deferred = tuple(
        BundledRuntimeInferenceAdapter(
            runtime_id=adapter.runtime_id,
            source_repository=adapter.source_repository,
            declared_formats=adapter.declared_formats,
            declared_tasks=adapter.declared_tasks,
            deferred_reason=adapter.deferred_reason,
        )
        for adapter in BUNDLED_RUNTIME_ADAPTERS
        if adapter.runtime_id != "ollama"
    )
    remaining = tuple(
        adapter for adapter in deferred
        if adapter.runtime_id not in {
            "whisper.cpp", "faster-whisper", "mlx-lm", "openvino",
            "onnxruntime-genai", "piper", "mlc-llm", "transformers", "vllm",
            "sglang", "tensorrt-llm", "deepspeed", "executorch", "onnxruntime",
            "mediapipe", "tensorflow", "pytorch", "diffusers", "paddlenlp",
            "paddlepaddle", "nemo-speech", "tensorrt", "comfyui",
            "triton-inference-server", "ray", "bentoml"
        }
    )
    return (
        DiffusersVideoGenerationAdapter(),
        OllamaManagedRuntimeInferenceAdapter(),
        WhisperCppManagedRuntimeInferenceAdapter(),
        FasterWhisperManagedRuntimeInferenceAdapter(),
        MlxLmManagedRuntimeInferenceAdapter(),
        OpenVinoManagedRuntimeInferenceAdapter(),
        OnnxRuntimeGenAiManagedInferenceAdapter(),
        PiperManagedRuntimeInferenceAdapter(),
        PyTorchManagedInferenceAdapter(),
        MlcLlmManagedRuntimeInferenceAdapter(),
        MediaPipeManagedInferenceAdapter(),
        TransformersManagedRuntimeInferenceAdapter(),
        VllmManagedRuntimeInferenceAdapter(),
        SglangManagedRuntimeInferenceAdapter(),
        TensorRtLlmManagedRuntimeInferenceAdapter(),
        DeepSpeedManagedRuntimeInferenceAdapter(),
        ExecuTorchManagedRuntimeInferenceAdapter(),
        OnnxRuntimeManagedInferenceAdapter(),
        TensorFlowLiteManagedInferenceAdapter(),
        PaddleNlpManagedInferenceAdapter(),
        PaddlePaddleManagedInferenceAdapter(),
        NemoSpeechManagedInferenceAdapter(),
        TensorRTManagedInferenceAdapter(),
        ComfyUIManagedInferenceAdapter(),
        TritonManagedInferenceAdapter(),
        RayManagedInferenceAdapter(),
        BentoMLManagedInferenceAdapter(),
        *remaining,
    )
