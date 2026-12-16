"""Decide which bundled inference engine a downloaded model needs.

The decision is read-only and advisory: it selects the engine card the Desktop
shows and never claims compatibility, installation or readiness. Evidence is
taken from the files themselves first, then from the inventory's inspection
envelope and pinned source metadata. When the evidence is insufficient no engine
is guessed; instead the result carries a stable ``reason_code`` and the evidence
that was found, so the Desktop can explain exactly why nothing matched.

To support a new model family, extend the tables in this module.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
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
# Formats an inventory may declare when the files themselves are not listable.
_DECLARED_FORMATS = {
    "gguf": "gguf", "safetensors": "safetensors", "onnx": "onnx", "mlx": "mlx",
    "ollama": "ollama", "pytorch": "pytorch", "diffusers": "diffusers",
    "tflite": "tflite", "openvino": "openvino", "ctranslate2": "ctranslate2",
    "whisper": "whisper", "nemo": "nemo", "executorch": "executorch",
    "paddle": "paddle", "tensorrt": "tensorrt", "saved_model": "saved_model",
    "mlc": "mlc", "onnx_genai": "onnx-genai",
}
# Hugging Face ``architectures`` markers, most specific first.
_ARCHITECTURE_TASK_MARKERS = (
    ("whisper", "automatic_speech_recognition"),
    ("forspeechseq2seq", "automatic_speech_recognition"),
    ("forctc", "automatic_speech_recognition"),
    ("forimagetexttotext", "vision"),
    ("forvision2seq", "vision"),
    ("forcausallm", "text_generation"),
    ("lmheadmodel", "text_generation"),
    ("forconditionalgeneration", "text_generation"),
    ("forsequenceclassification", "text_classification"),
    ("fortokenclassification", "text_classification"),
    ("formaskedlm", "text_classification"),
    ("forquestionanswering", "text_classification"),
    ("forimageclassification", "image_classification"),
    ("forobjectdetection", "object_detection"),
    ("foraudioclassification", "audio_classification"),
)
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
    r"(?<![a-z0-9])(?:wan[-_ ]?2[._p]\d|ltx[-_ ]?video|ltx[-_ ]?\d|t2v|i2v|ti2v)(?![a-z0-9])"
)


def _normalize(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\s-]+", "_", value.strip().lower())


_MESSAGES = {
    "ENGINE_RESOLVED": "Bundled inference engine resolved from model metadata.",
    "MODEL_PATH_UNAVAILABLE": (
        "The model files could not be listed and the inventory declares no usable format."
    ),
    "MODEL_FORMAT_UNDETECTED": (
        "No known model file format (GGUF, safetensors, ONNX, ...) was found in the "
        "model files or its inventory metadata."
    ),
    "MODEL_TASK_UNDETERMINED": (
        "The {format} format is known, but the task (text generation, image generation, "
        "speech, ...) could not be determined from pipeline_tag, tags, config.json or "
        "model_index.json."
    ),
    "GGUF_METADATA_INSUFFICIENT": (
        "The GGUF header could not be read or declares no architecture, and no task "
        "metadata or recognizable model name was provided."
    ),
    "GGUF_ARCHITECTURE_NOT_SERVED": (
        "The GGUF header declares architecture '{architecture}', which no bundled engine serves."
    ),
    "GGUF_ARCHITECTURE_UNRECOGNIZED": (
        "The GGUF declares architecture '{architecture}' with no tokenizer and no task "
        "metadata, so it cannot be assigned to a GGUF engine safely."
    ),
    "GGUF_TASK_NOT_SERVED": "The GGUF task '{task}' is not served by a bundled GGUF engine.",
    "NO_BUNDLED_ENGINE_FOR_FORMAT_TASK": (
        "No bundled engine serves format '{format}' with task '{task}'."
    ),
    "ENGINE_RESOLUTION_FAILED": "The model metadata could not be inspected.",
}


@dataclass(frozen=True, slots=True)
class EngineResolution:
    """Outcome of one engine decision, with the evidence it was based on."""

    engine_id: str | None
    reason_code: str
    evidence: dict[str, Any] = field(default_factory=dict)

    @property
    def resolved(self) -> bool:
        return self.engine_id is not None

    def to_payload(self) -> dict[str, Any]:
        values = {
            "format": self.evidence.get("format") or "unknown",
            "task": self.evidence.get("task") or "unknown",
            "architecture": self.evidence.get("architecture") or "unknown",
        }
        template = _MESSAGES.get(self.reason_code, self.reason_code)
        return {
            "status": "resolved" if self.resolved else "unresolved",
            "engine_id": self.engine_id,
            "reason_code": self.reason_code,
            "message": template.format(**values),
            "evidence": dict(self.evidence),
        }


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
    return _DECLARED_FORMATS.get(declared)


_TAG_FORMATS = (
    ("gguf", "gguf"), ("safetensors", "safetensors"), ("onnx", "onnx"),
    ("tflite", "tflite"), ("openvino", "openvino"), ("ctranslate2", "ctranslate2"),
    ("mlx", "mlx"), ("diffusers", "diffusers"), ("pytorch", "pytorch"),
)
_LIBRARY_FORMATS = {
    "transformers": "pytorch", "sentence_transformers": "pytorch", "sentence-transformers": "pytorch",
    "timm": "pytorch", "peft": "pytorch", "diffusers": "diffusers", "onnx": "onnx",
    "gguf": "gguf", "tflite": "tflite", "keras": "saved_model", "tf_keras": "saved_model",
}
_EXTRA_SUFFIX_FORMATS = {
    ".ckpt": "pytorch", ".bin": "pytorch", ".h5": "saved_model", ".keras": "saved_model",
    ".task": "tflite", ".litertlm": "tflite",
}


_SNIFF_MAX_FILES = 64


def _sniff_format(path: Path) -> str | None:
    """Identify a weight file by its first bytes, whatever its name or suffix."""
    try:
        with path.open("rb") as handle:
            head = handle.read(16)
    except OSError:
        return None
    if head[:4] == b"GGUF":
        return "gguf"
    if head[4:8] == b"TFL3":
        return "tflite"
    if head[:4] == b"\x89HDF":
        return "saved_model"
    if head[:4] == b"PK\x03\x04" or head[:1] == b"\x80":
        return "pytorch"
    if len(head) >= 9 and head[8:9] == b"{":
        header_size = int.from_bytes(head[:8], "little")
        if 2 <= header_size <= 100 * 1024 * 1024:
            return "safetensors"
    return None


def _sniff_files(files: list[Path]) -> str | None:
    known = {".json", ".txt", ".md", ".py", ".yaml", ".yml", ".model", ".jinja", ".lock"}
    checked = 0
    for item in files:
        if item.suffix.lower() in known or not item.is_absolute():
            continue
        try:
            if not item.is_file() or item.stat().st_size < 64:
                continue
        except OSError:
            continue
        found = _sniff_format(item)
        if found:
            return found
        checked += 1
        if checked >= _SNIFF_MAX_FILES:
            break
    return None


def _fallback_format(files: list[Path], library: str, tags: set[str]) -> str | None:
    """Last-resort format guess, used only when no primary marker was found.

    Order: unusual weight suffixes, a Transformers-style ``config.json`` next to
    unrecognized weights, then Hub tags and library name.
    """
    names = {item.name.lower() for item in files}
    sniffed = _sniff_files(files)
    if sniffed:
        return sniffed
    for item in files:
        found = _EXTRA_SUFFIX_FORMATS.get(item.suffix.lower())
        if found == "pytorch" and item.suffix.lower() == ".bin" and "config.json" not in names:
            continue
        if found:
            return found
    for tag, model_format in _TAG_FORMATS:
        if tag in tags:
            return model_format
    return _LIBRARY_FORMATS.get(library)


_MAX_SAFETENSORS_HEADER = 8 * 1024 * 1024
# Tensor-name markers read from a safetensors header, most specific first.
_TENSOR_TASK_MARKERS = (
    (("model.encoder.conv1", "encoder.conv1.weight"), "automatic_speech_recognition"),
    (("down_blocks.", "double_blocks.", "single_blocks.", "conv_in.", "time_embed",
      "diffusion_model.", "transformer_blocks."), "image_generation"),
    (("lm_head", "embed_tokens", "tok_embeddings", "wte.", "word_embeddings.weight",
      ".self_attn.q_proj", ".attention.wq", "attn.c_attn"), "text_generation"),
    (("encoder.layer.", "pooler.dense"), "embeddings"),
)


def _safetensors_tensor_names(files: list[Path]) -> list[str]:
    """Read tensor names from the first safetensors header (bounded, read-only)."""
    for item in files:
        if not item.is_absolute():
            continue
        if item.suffix.lower() != ".safetensors" and _sniff_format(item) != "safetensors":
            continue
        try:
            with item.open("rb") as handle:
                size = int.from_bytes(handle.read(8), "little")
                if not 2 <= size <= _MAX_SAFETENSORS_HEADER:
                    continue
                header = json.loads(handle.read(size).decode("utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(header, dict):
            return [name for name in list(header)[:4000] if isinstance(name, str)]
    return []


def _task_from_tensors(files: list[Path]) -> str | None:
    names = _safetensors_tensor_names(files)
    if not names:
        return None
    joined = "\n".join(names).lower()
    for markers, task in _TENSOR_TASK_MARKERS:
        if any(marker in joined for marker in markers):
            return task
    return None


def _detect_task(
    entry: Mapping[str, Any],
    metadata: Mapping[str, Any],
    tags: set[str],
    files: list[Path],
    model_format: str | None,
) -> str | None:
    inspection = entry.get("inspection")
    inspection = inspection if isinstance(inspection, Mapping) else {}
    for value in (
        entry.get("task"),
        entry.get("pipeline_tag"),
        entry.get("task_label"),
        metadata.get("pipeline_tag"),
        metadata.get("task"),
        inspection.get("task"),
    ):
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
    for marker, task in _ARCHITECTURE_TASK_MARKERS:
        if marker in joined:
            return task
    model_type = str(metadata.get("model_type") or config.get("model_type") or "").lower()
    if model_type.startswith(_GGUF_LANGUAGE_ARCHITECTURES):
        return "text_generation"
    # Sentence-Transformers packages ship these files instead of a task label.
    if {item.name for item in files} & {"modules.json", "sentence_bert_config.json"}:
        return "embeddings"

    if model_format in {"safetensors", "pytorch"}:
        from_tensors = _task_from_tensors(files)
        if from_tensors:
            return from_tensors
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


def _gguf_engine(
    files: list[Path], task: str | None, names: str, declared_architecture: str = ""
) -> tuple[str | None, str, str]:
    """Return ``(engine, reason_code, architecture)`` for a GGUF model."""
    weights = [
        item for item in files
        if item.suffix.lower() == ".gguf" and "mmproj" not in item.name.lower()
    ]
    header = None
    if weights:
        first = min(weights)
        try:
            info = first.stat()
        except OSError:
            # A listed-but-absent file (remote listing) carries no header.
            header = None
        else:
            header = _gguf_header(first, info.st_size, info.st_mtime_ns)
    architecture, has_tokenizer = header or (declared_architecture, False)
    resolved = "ENGINE_RESOLVED"

    # The file's own header outranks repository labels.
    if architecture in _GGUF_UNSERVED_ARCHITECTURES:
        return None, "GGUF_ARCHITECTURE_NOT_SERVED", architecture
    if architecture in _GGUF_DIFFUSION_ARCHITECTURES:
        return "stable-diffusion.cpp", resolved, architecture
    if has_tokenizer:
        return "llama.cpp-cli", resolved, architecture
    if task in _DIFFUSION_TASKS:
        return "stable-diffusion.cpp", resolved, architecture
    if task in _LANGUAGE_TASKS:
        return "llama.cpp-cli", resolved, architecture
    if task is not None:
        return None, "GGUF_TASK_NOT_SERVED", architecture
    if _DIFFUSION_NAME.search(names):
        return "stable-diffusion.cpp", resolved, architecture
    if architecture.startswith(_GGUF_LANGUAGE_ARCHITECTURES):
        return "llama.cpp-cli", resolved, architecture
    if architecture:
        return None, "GGUF_ARCHITECTURE_UNRECOGNIZED", architecture
    return None, "GGUF_METADATA_INSUFFICIENT", architecture


def _engine_for(
    model_format: str, task: str | None, library: str
) -> tuple[str | None, str]:
    """Return ``(engine, reason_code)``; the reason explains a ``None`` engine."""
    engine = _match_engine(model_format, task, library)
    if engine is not None:
        return engine, "ENGINE_RESOLVED"
    return None, "MODEL_TASK_UNDETERMINED" if task is None else "NO_BUNDLED_ENGINE_FOR_FORMAT_TASK"


def _match_engine(model_format: str, task: str | None, library: str) -> str | None:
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


def _with_remote_metadata(
    metadata: Mapping[str, Any], remote: Mapping[str, Any]
) -> dict[str, Any]:
    """Fill gaps in local metadata from online evidence; local values always win."""
    merged = dict(metadata)
    for key in ("pipeline_tag", "library_name", "model_type"):
        if not merged.get(key) and isinstance(remote.get(key), str):
            merged[key] = remote[key]
    if not merged.get("architectures") and isinstance(remote.get("architectures"), list):
        merged["architectures"] = list(remote["architectures"])
    local_tags = merged.get("tags")
    remote_tags = remote.get("tags")
    if isinstance(remote_tags, list):
        merged["tags"] = [
            *(local_tags if isinstance(local_tags, list) else []),
            *(tag for tag in remote_tags if isinstance(tag, str)),
        ]
    return merged


def resolve_required_engine(
    entry: Mapping[str, Any],
    *,
    files_root: Path | None = None,
    remote: Mapping[str, Any] | None = None,
) -> EngineResolution:
    """Decide the managed engine one inventory entry needs, with its evidence.

    ``remote`` is optional, untrusted online evidence (pinned-repository or base
    model metadata). It only fills gaps in local evidence and is recorded in the
    result so the decision stays explainable.
    """
    metadata = entry.get("model_metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    remote = remote if isinstance(remote, Mapping) else {}
    if remote:
        metadata = _with_remote_metadata(metadata, remote)
    inspection = entry.get("inspection")
    inspection = inspection if isinstance(inspection, Mapping) else {}
    raw_tags = metadata.get("tags")
    tags = {_normalize(tag) for tag in raw_tags} if isinstance(raw_tags, list) else set()
    library = _normalize(metadata.get("library_name"))

    path = entry.get("path")
    root = files_root or (Path(path) if isinstance(path, str) and path else None)
    files = _list_files(root) if root is not None and root.is_absolute() else []
    remote_names = remote.get("file_names")
    if not files and isinstance(remote_names, list):
        # Names from the repository listing: usable for format/task markers only.
        files = [Path(name) for name in remote_names[:_MAX_FILES] if isinstance(name, str)]

    # Inventory format first, then the inspection envelope's own format.
    declared = _normalize(entry.get("format"))
    if declared not in _DECLARED_FORMATS:
        declared = _normalize(inspection.get("format"))
    model_format = _detect_format(files, declared, library, tags)
    if model_format is None:
        model_format = _fallback_format(files, library, tags)
    if model_format is None and files and isinstance(remote_names, list):
        # Local files carry no known marker (renamed or partial package): the
        # repository listing may still name the format. Local files stay first.
        listed = [Path(name) for name in remote_names[:_MAX_FILES] if isinstance(name, str)]
        model_format = _detect_format(listed, declared, library, tags)
        model_format = model_format or _fallback_format(listed, library, tags)
        if model_format is not None:
            files = [*files, *listed]
    evidence: dict[str, Any] = {
        "format": model_format,
        "declared_format": declared or None,
        "library": library or None,
        "file_count": len(files),
    }
    if remote:
        evidence["online_source"] = remote.get("source") or "online"
    if model_format is None:
        reason = "MODEL_FORMAT_UNDETECTED" if files or declared else "MODEL_PATH_UNAVAILABLE"
        return EngineResolution(None, reason, evidence)

    task = _detect_task(entry, metadata, tags, files, model_format)
    if task == "image_generation" and model_format != "gguf":
        # Tensor names cannot tell image from video; the model's own name can.
        label = " ".join(str(v) for v in (
            entry.get("model_id"), entry.get("display_name"),
            (entry.get("source") or {}).get("model_id") if isinstance(entry.get("source"), Mapping) else None,
        ) if v).lower()
        if _VIDEO_NAME.search(label):
            task = "video_generation"
    evidence["task"] = task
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
        declared_architecture = inspection.get("architecture")
        engine, reason, architecture = _gguf_engine(
            files, task, names,
            declared_architecture.strip().lower()
            if isinstance(declared_architecture, str) else "",
        )
        evidence["architecture"] = architecture or None
        return EngineResolution(engine, reason, evidence)
    engine, reason = _engine_for(model_format, task, library)
    return EngineResolution(engine, reason, evidence)


def required_engine_id(
    entry: Mapping[str, Any], *, files_root: Path | None = None
) -> str | None:
    """Return the managed engine id one inventory entry needs, or ``None``."""
    return resolve_required_engine(entry, files_root=files_root).engine_id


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


def _package_files_root(entry: Mapping[str, Any], model_root: Path) -> Path | None:
    package_id = entry.get("package_id")
    # A downloaded package keeps its config files beside the primary weight.
    if (
        entry.get("source_kind") == "managed_model_package"
        and isinstance(package_id, str)
        and Path(package_id).name == package_id
    ):
        return model_root / package_id
    return None


def resolve_entry_engine(
    entry: Mapping[str, Any],
    *,
    model_root: Path,
    remote: Mapping[str, Any] | None = None,
) -> EngineResolution:
    """Resolve one inventory entry exactly as the inventory annotation does."""
    return resolve_required_engine(
        entry, files_root=_package_files_root(entry, model_root), remote=remote
    )


def annotate_required_engines(
    entries: list[dict[str, Any]], *, model_root: Path
) -> None:
    """Set ``required_engine_id`` on every model inventory entry."""
    for entry in entries:
        files_root = _package_files_root(entry, model_root)
        try:
            resolution = resolve_required_engine(entry, files_root=files_root)
            engine = resolution.engine_id
            entry["required_engine_id"] = engine
            entry["engine_resolution"] = resolution.to_payload()
            capability = _generation_capability(entry, engine, files_root)
            if capability is not None:
                entry["detected_capabilities"] = [capability]
                entry["capability_state"] = "architecture_declared"
        except (OSError, RuntimeError, ValueError, TypeError):
            entry["required_engine_id"] = None
            entry["engine_resolution"] = EngineResolution(
                None, "ENGINE_RESOLUTION_FAILED"
            ).to_payload()
