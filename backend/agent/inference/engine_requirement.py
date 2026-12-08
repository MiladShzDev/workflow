"""Decide which bundled inference engine a downloaded model needs.

The decision is read-only and advisory: it selects the engine card the Desktop
shows and never claims compatibility, installation or readiness. Evidence is
taken from the files themselves first, then from pinned source metadata. When the
evidence is insufficient the result is ``None``; no engine is guessed.

To support a new model family, extend the tables in this module.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from agent.inference.gguf_parser import GGUFMetadataParser, GGUFParseError

_MAX_FILES = 2000
_MAX_JSON_BYTES = 2 * 1024 * 1024

_TASK_ALIASES = {
    "text_generation": "text_generation",
    "text2text_generation": "text_generation",
    "conversational": "text_generation",
    "translation": "text_generation",
    "summarization": "text_generation",
    "image_text_to_text": "vision",
    "visual_question_answering": "vision",
    "vision": "vision",
    "feature_extraction": "embeddings",
    "sentence_similarity": "embeddings",
    "embeddings": "embeddings",
    "text_to_video": "video_generation",
    "image_to_video": "video_generation",
    "image_text_to_video": "video_generation",
    "text_image_to_video": "video_generation",
    "video_to_video": "video_generation",
    "video_generation": "video_generation",
    "text_to_image": "image_generation",
    "image_to_image": "image_generation",
    "image_generation": "image_generation",
    "inpainting": "image_generation",
    "text_to_audio": "audio_generation",
    "audio_generation": "audio_generation",
    "text_to_speech": "text_to_speech",
    "automatic_speech_recognition": "automatic_speech_recognition",
    "speech_to_text": "automatic_speech_recognition",
    "text_classification": "text_classification",
    "token_classification": "text_classification",
    "image_classification": "image_classification",
    "image_to_text": "image_to_text",
    "audio_classification": "audio_classification",
    "object_detection": "object_detection",
    "pose_estimation": "pose_estimation",
    "speaker_recognition": "speaker_recognition",
}
_DIFFUSION_TASKS = {"image_generation", "video_generation"}
_LANGUAGE_TASKS = {"text_generation", "vision", "embeddings"}

# GGUF ``general.architecture`` values of diffusion models.
_GGUF_DIFFUSION_ARCHITECTURES = {
    "wan", "flux", "sd1", "sd2", "sdxl", "sd3", "ltxv", "qwen_image", "chroma",
}
# Video/image GGUF families without an admitted bundled engine.
_GGUF_UNSERVED_ARCHITECTURES = {"hyvid", "cogvideo", "mochi", "whisper"}
_GGUF_LANGUAGE_ARCHITECTURES = (
    "llama", "mistral", "mixtral", "qwen", "gemma", "phi", "falcon", "gpt",
    "mamba", "deepseek", "command", "starcoder", "bert", "nomic-bert", "glm",
    "granite", "olmo",
)
# Last resort for diffusion GGUF files that declare no architecture.
_DIFFUSION_NAME = re.compile(
    r"(?<![a-z0-9])(?:wan[-_ ]?2[._p]\d|flux[-_.]?\d|sdxl|sd3|"
    r"stable[-_ ]?diffusion|qwen[-_ ]?image|ltx[-_ ]?video)"
)
_VIDEO_NAME = re.compile(
    r"(?<![a-z0-9])(?:wan[-_ ]?2[._p]\d|ltx[-_ ]?video|t2v|i2v|ti2v)(?![a-z0-9])"
)


def _normalize(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\s-]+", "_", value.strip().lower())


def _list_files(root: Path) -> list[Path]:
    if root.is_symlink():
        return []
    if root.is_file():
        return [root]
    found: list[Path] = []
    for current, directories, filenames in os.walk(root, followlinks=False):
        directories.sort()
        for name in sorted(filenames):
            candidate = Path(current) / name
            if not candidate.is_symlink():
                found.append(candidate)
            if len(found) >= _MAX_FILES:
                return found
    return found


def _read_json(files: list[Path], name: str) -> dict[str, Any]:
    matches = sorted(
        (item for item in files if item.name == name), key=lambda item: len(item.parts)
    )
    for candidate in matches[:8]:
        try:
            if candidate.stat().st_size > _MAX_JSON_BYTES:
                continue
            value = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(value, dict):
            return value
    return {}


def _detect_format(
    files: list[Path], declared: str, library: str, tags: set[str]
) -> str | None:
    names = {item.name.lower() for item in files}
    suffixes = {item.suffix.lower() for item in files}
    if declared == "ollama":
        return "ollama"
    if ".gguf" in suffixes:
        return "gguf"
    if library == "mlx" or "mlx" in tags:
        return "mlx"
    if "mlc-chat-config.json" in names:
        return "mlc"
    if "model_index.json" in names:
        return "diffusers"
    if "genai_config.json" in names:
        return "onnx-genai"
    if library == "ctranslate2" or (
        "model.bin" in names and names & {"vocabulary.json", "vocabulary.txt"}
    ):
        return "ctranslate2"
    if any(name.startswith("ggml-") and name.endswith(".bin") for name in names):
        return "whisper"
    if "openvino_model.xml" in names or library == "openvino":
        return "openvino"
    for suffix, model_format in (
        (".safetensors", "safetensors"),
        (".nemo", "nemo"),
        (".pte", "executorch"),
        (".tflite", "tflite"),
        (".pdmodel", "paddle"),
        (".pdiparams", "paddle"),
        (".onnx", "onnx"),
        (".pt", "pytorch"),
        (".pth", "pytorch"),
        (".engine", "tensorrt"),
        (".plan", "tensorrt"),
    ):
        if suffix in suffixes:
            return model_format
    if "saved_model.pb" in names:
        return "saved_model"
    if any(name.startswith("pytorch_model") and name.endswith(".bin") for name in names):
        return "pytorch"
    return declared if declared in {"gguf", "safetensors", "onnx", "mlx"} else None


def _detect_task(
    entry: Mapping[str, Any],
    metadata: Mapping[str, Any],
    tags: set[str],
    files: list[Path],
    model_format: str | None,
) -> str | None:
    for value in (entry.get("task"), entry.get("pipeline_tag"), metadata.get("pipeline_tag")):
        task = _TASK_ALIASES.get(_normalize(value))
        if task:
            return task
    tagged = {_TASK_ALIASES[tag] for tag in tags if tag in _TASK_ALIASES}
    if len(tagged) == 1:
        return tagged.pop()

    pipeline = str(_read_json(files, "model_index.json").get("_class_name", "")).lower()
    if pipeline:
        if any(marker in pipeline for marker in ("video", "wan", "ltx")):
            return "video_generation"
        if "audio" in pipeline:
            return "audio_generation"
        return "image_generation"

    config = _read_json(files, "config.json")
    architectures = metadata.get("architectures") or config.get("architectures")
    joined = " ".join(
        str(item) for item in architectures if isinstance(item, str)
    ).lower() if isinstance(architectures, list) else ""
    for marker, task in (
        ("whisper", "automatic_speech_recognition"),
        ("forcausallm", "text_generation"),
        ("forsequenceclassification", "text_classification"),
        ("forimageclassification", "image_classification"),
    ):
        if marker in joined:
            return task

    return {
        "ctranslate2": "automatic_speech_recognition",
        "whisper": "automatic_speech_recognition",
        "nemo": "automatic_speech_recognition",
        "mlc": "text_generation",
        "onnx-genai": "text_generation",
    }.get(model_format or "")


@lru_cache(maxsize=256)
def _gguf_header(path: Path, size: int, modified_ns: int) -> tuple[str, bool] | None:
    """Cache (architecture, has_tokenizer) so inventory refreshes stay fast."""
    del size, modified_ns  # Part of the cache key: a replaced file is re-read.
    try:
        header = GGUFMetadataParser().parse(path)
    except (GGUFParseError, OSError, RuntimeError, ValueError):
        return None
    return (header.architecture or "").lower(), bool(header.tokenizer_model)


def _gguf_engine(files: list[Path], task: str | None, names: str) -> str | None:
    weights = [
        item for item in files
        if item.suffix.lower() == ".gguf" and "mmproj" not in item.name.lower()
    ]
    header = None
    if weights:
        first = min(weights)
        info = first.stat()
        header = _gguf_header(first, info.st_size, info.st_mtime_ns)
    architecture, has_tokenizer = header or ("", False)

    # The file's own header outranks repository labels.
    if architecture in _GGUF_UNSERVED_ARCHITECTURES:
        return None
    if architecture in _GGUF_DIFFUSION_ARCHITECTURES:
        return "stable-diffusion.cpp"
    if has_tokenizer:
        return "llama.cpp-cli"
    if task in _DIFFUSION_TASKS:
        return "stable-diffusion.cpp"
    if task in _LANGUAGE_TASKS:
        return "llama.cpp-cli"
    if task is not None:
        return None
    if _DIFFUSION_NAME.search(names):
        return "stable-diffusion.cpp"
    if architecture.startswith(_GGUF_LANGUAGE_ARCHITECTURES):
        return "llama.cpp-cli"
    return None


def _engine_for(model_format: str, task: str | None, library: str) -> str | None:
    # Formats and libraries that belong to exactly one engine.
    if library in {"speechbrain", "espnet", "paddlenlp"}:
        return library
    if library == "nemo" or model_format == "nemo":
        return "nemo-speech"
    single = {
        "ollama": "ollama",
        "mlc": "mlc-llm",
        "onnx-genai": "onnxruntime-genai",
        "openvino": "openvino",
        "executorch": "executorch",
        "saved_model": "tensorflow",
        "tensorrt": "tensorrt",
        "whisper": "whisper.cpp",
        "ctranslate2": "faster-whisper",
    }.get(model_format)
    if single:
        return single
    if model_format == "diffusers":
        return "diffusers"
    if task is None:
        return None
    if model_format == "mlx":
        return "mlx-lm" if task == "text_generation" else None
    if model_format == "paddle":
        return "paddlenlp" if task in {"text_classification", "embeddings"} else "paddlepaddle"
    if model_format == "tflite":
        return "mediapipe" if task in {
            "embeddings", "vision", "object_detection", "pose_estimation",
        } else "tensorflow"
    if model_format == "onnx":
        return "piper" if task == "text_to_speech" else "onnxruntime"
    if model_format in {"safetensors", "pytorch"}:
        if model_format == "safetensors" and task in _DIFFUSION_TASKS | {"audio_generation"}:
            return "diffusers"
        if task in {
            "text_generation", "vision", "text_classification",
            "image_classification", "image_to_text", "automatic_speech_recognition",
        }:
            return "transformers"
        if task in {"embeddings", "audio_classification", "object_detection"}:
            return "pytorch"
    return None


def required_engine_id(
    entry: Mapping[str, Any], *, files_root: Path | None = None
) -> str | None:
    """Return the managed engine id one inventory entry needs, or ``None``."""
    metadata = entry.get("model_metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    raw_tags = metadata.get("tags")
    tags = {_normalize(tag) for tag in raw_tags} if isinstance(raw_tags, list) else set()
    library = _normalize(metadata.get("library_name"))

    path = entry.get("path")
    root = files_root or (Path(path) if isinstance(path, str) and path else None)
    files = _list_files(root) if root is not None and root.is_absolute() else []

    model_format = _detect_format(files, _normalize(entry.get("format")), library, tags)
    if model_format is None:
        return None
    task = _detect_task(entry, metadata, tags, files, model_format)
    if model_format == "gguf":
        source = entry.get("source")
        names = " ".join(
            str(value) for value in (
                entry.get("model_id"),
                entry.get("display_name"),
                source.get("model_id") if isinstance(source, Mapping) else None,
                *(item.name for item in files[:32]),
            ) if value
        ).lower()
        return _gguf_engine(files, task, names)
    return _engine_for(model_format, task, library)


def _generation_capability(
    entry: Mapping[str, Any], engine: str | None, files_root: Path | None
) -> str | None:
    """Return the image or video specialty of a GGUF diffusion model."""
    # A GGUF served by the language engine is never a generation model.
    if _normalize(entry.get("format")) != "gguf" or engine == "llama.cpp-cli":
        return None
    metadata = entry.get("model_metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    raw_tags = metadata.get("tags")
    tags = {_normalize(tag) for tag in raw_tags} if isinstance(raw_tags, list) else set()
    path = entry.get("path")
    root = files_root or (Path(path) if isinstance(path, str) and path else None)
    files = _list_files(root) if root is not None and root.is_absolute() else []
    task = _detect_task(entry, metadata, tags, files, "gguf")
    if task in _DIFFUSION_TASKS:
        return task.replace("_", "-")
    if engine != "stable-diffusion.cpp":
        return None
    names = " ".join(
        str(value) for value in (entry.get("model_id"), *(item.name for item in files[:32]))
        if value
    ).lower()
    return "video-generation" if _VIDEO_NAME.search(names) else "image-generation"


def annotate_required_engines(
    entries: list[dict[str, Any]], *, model_root: Path
) -> None:
    """Set ``required_engine_id`` on every model inventory entry."""
    for entry in entries:
        files_root = None
        package_id = entry.get("package_id")
        # A downloaded package keeps its config files beside the primary weight.
        if (
            entry.get("source_kind") == "managed_model_package"
            and isinstance(package_id, str)
            and Path(package_id).name == package_id
        ):
            files_root = model_root / package_id
        try:
            engine = required_engine_id(entry, files_root=files_root)
            entry["required_engine_id"] = engine
            capability = _generation_capability(entry, engine, files_root)
            if capability is not None:
                entry["detected_capabilities"] = [capability]
                entry["capability_state"] = "architecture_declared"
        except (OSError, RuntimeError, ValueError, TypeError):
            entry["required_engine_id"] = None
