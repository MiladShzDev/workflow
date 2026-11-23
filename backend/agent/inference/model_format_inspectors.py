"""Trusted, bounded metadata inspectors for model formats beyond GGUF.

These adapters inspect inert metadata only. They never import model code, load
weights, create an inference session, or launch a runtime.
"""
from __future__ import annotations

import json
import re
import struct
from itertools import pairwise
from pathlib import Path

from agent.inference.model_runtime_compatibility import (
    CapabilityRequirement,
    ModelCapabilityRequirements,
    ModelRuntimeInspection,
    ModelTask,
    UnsupportedModelState,
)
from agent.inference.models import ModelFormat, ModelInspection


class SafeTensorsModelFormatInspector:
    """Validate a Safetensors header and derive architecture from adjacent config.json."""

    format_id = "safetensors"
    _MAX_HEADER_BYTES = 16 * 1024 * 1024
    _MAX_CONFIG_BYTES = 1024 * 1024
    _MAX_TENSORS = 1_000_000
    _IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}")

    @classmethod
    def _architecture(cls, artifact: Path) -> str | None:
        package_parent = artifact.parent.parent
        marker = package_parent / ".myagent-package-complete.json"
        search_parents = (artifact.parent, package_parent) if marker.is_file() and not marker.is_symlink() else (artifact.parent,)
        for parent in search_parents:
            config = parent / "config.json"
            if config.is_symlink() or not config.is_file():
                continue
            try:
                if config.stat().st_size > cls._MAX_CONFIG_BYTES:
                    return None
                value = json.loads(config.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError):
                return None
            if not isinstance(value, dict):
                return None
            architectures = value.get("architectures")
            if (
                not isinstance(architectures, list)
                or len(architectures) != 1
                or not isinstance(architectures[0], str)
                or not cls._IDENTIFIER.fullmatch(architectures[0])
            ):
                return None
            return architectures[0]
        return None

    @classmethod
    def _validate_header(cls, artifact: Path) -> bool:
        try:
            size = artifact.stat().st_size
            with artifact.open("rb") as stream:
                raw_length = stream.read(8)
                if len(raw_length) != 8:
                    return False
                header_length = struct.unpack("<Q", raw_length)[0]
                if (
                    header_length < 2
                    or header_length > cls._MAX_HEADER_BYTES
                    or 8 + header_length > size
                ):
                    return False
                header = json.loads(stream.read(header_length).decode("utf-8"))
        except (OSError, UnicodeDecodeError, ValueError, struct.error):
            return False
        if not isinstance(header, dict) or len(header) == 0 or len(header) > cls._MAX_TENSORS + 1:
            return False
        data_size = size - 8 - header_length
        intervals = []
        tensor_count = 0
        for name, descriptor in header.items():
            if name == "__metadata__":
                if not isinstance(descriptor, dict) or len(descriptor) > 4096:
                    return False
                continue
            shape = descriptor.get("shape") if isinstance(descriptor, dict) else None
            dtype = descriptor.get("dtype") if isinstance(descriptor, dict) else None
            if (
                not isinstance(name, str)
                or not name
                or len(name) > 512
                or not isinstance(descriptor, dict)
                or not isinstance(dtype, str)
                or not re.fullmatch(r"[A-Z0-9_]{1,32}", dtype)
                or not isinstance(shape, list)
                or len(shape) > 32
                or any(isinstance(dim, bool) or not isinstance(dim, int) or dim < 0 for dim in shape)
                or not isinstance(descriptor.get("data_offsets"), list)
                or len(descriptor["data_offsets"]) != 2
            ):
                return False
            start, end = descriptor["data_offsets"]
            if (
                any(isinstance(item, bool) or not isinstance(item, int) for item in (start, end))
                or start < 0
                or end < start
                or end > data_size
            ):
                return False
            intervals.append((start, end))
            tensor_count += 1
            if tensor_count > cls._MAX_TENSORS:
                return False
        if tensor_count == 0:
            return False
        intervals.sort()
        return all(left[1] <= right[0] for left, right in pairwise(intervals))

    def inspect(
        self,
        path: str,
        inspection: ModelInspection,
        *,
        task: ModelTask | None,
    ) -> ModelRuntimeInspection:
        artifact = Path(path)
        if (
            inspection.format != ModelFormat.SAFETENSORS
            or not inspection.supported_for_inspection
            or artifact.is_symlink()
            or not artifact.is_file()
            or not self._validate_header(artifact)
        ):
            return ModelRuntimeInspection(
                inspection, None, None, UnsupportedModelState.INVALID_METADATA,
                "SAFETENSORS_HEADER_INVALID",
            )
        architecture = self._architecture(artifact)
        if architecture is None:
            return ModelRuntimeInspection(
                inspection, None, None, None, "MODEL_ARCHITECTURE_UNDECLARED"
            )
        if task is None:
            return ModelRuntimeInspection(
                inspection, architecture, None, None, "MODEL_TASK_UNDECLARED"
            )
        requirements = ModelCapabilityRequirements(
            model_format=ModelFormat.SAFETENSORS,
            architecture=architecture,
            task=task,
            capabilities=(
                CapabilityRequirement("model.format.safetensors"),
                CapabilityRequirement(f"model.task.{task.value}"),
            ),
        )
        return ModelRuntimeInspection(
            inspection, architecture, requirements, None, "MODEL_REQUIREMENTS_RESOLVED"
        )
