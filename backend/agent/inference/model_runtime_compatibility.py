"""Engine-neutral model requirements and exact runtime compatibility resolution.

This module only inspects bounded model metadata and compares declarative
capability profiles. It never imports, downloads, installs, activates, or runs a
model runtime.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from agent.inference.gguf_parser import GGUFMetadataParser, GGUFParseError
from agent.inference.inspector import ModelInspector
from agent.inference.models import ModelFormat, ModelInspection
from agent.inference.runtime_packages import PlatformTarget


class ModelTask(str, Enum):
    """Open task identifier namespace; built-ins are not a product allowlist."""

    TEXT_GENERATION = "text_generation"
    IMAGE_GENERATION = "image_generation"
    SPEECH_TO_TEXT = "speech_to_text"
    EMBEDDINGS = "embeddings"
    VISION = "vision"

    @classmethod
    def _missing_(cls, value):
        if (
            isinstance(value, str)
            and value == value.strip()
            and 1 <= len(value) <= 128
            and re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value) is not None
        ):
            member = str.__new__(cls, value)
            member._name_ = f"CUSTOM_{value.upper().replace('-', '_').replace('.', '_')}"
            member._value_ = value
            return member
        return None


class UnsupportedModelState(str, Enum):
    INSPECTION_REJECTED = "inspection_rejected"
    UNSUPPORTED_FORMAT = "unsupported_format"
    INVALID_METADATA = "invalid_metadata"
    ARCHITECTURE_UNDECLARED = "architecture_undeclared"
    INVALID_ARCHITECTURE = "invalid_architecture"


class CompatibilityStatus(str, Enum):
    COMPATIBLE = "compatible"
    UNSUPPORTED_MODEL = "unsupported_model"
    REQUIREMENTS_INCOMPLETE = "requirements_incomplete"
    NO_COMPATIBLE_RUNTIME = "no_compatible_runtime"


class ModelRuntimeCompatibilityError(ValueError):
    """A model requirement or runtime capability profile is invalid."""


_CAPABILITY_ID = re.compile(r"[a-z][a-z0-9._-]{0,127}\Z")
_ARCHITECTURE_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,127}\Z")


@dataclass(frozen=True, slots=True)
class CapabilityRequirement:
    capability_id: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.capability_id, str)
            or not _CAPABILITY_ID.fullmatch(self.capability_id)
        ):
            raise ModelRuntimeCompatibilityError("invalid_capability_requirement")


@dataclass(frozen=True, slots=True)
class ModelCapabilityRequirements:
    model_format: ModelFormat
    architecture: str
    task: ModelTask
    capabilities: tuple[CapabilityRequirement, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.model_format, ModelFormat):
            try:
                object.__setattr__(self, "model_format", ModelFormat(self.model_format))
            except (TypeError, ValueError) as exc:
                raise ModelRuntimeCompatibilityError("invalid_model_format") from exc
        if (
            not isinstance(self.architecture, str)
            or not _ARCHITECTURE_ID.fullmatch(self.architecture)
        ):
            raise ModelRuntimeCompatibilityError("invalid_model_architecture")
        if not isinstance(self.task, ModelTask):
            raise ModelRuntimeCompatibilityError("invalid_model_task")
        if (
            not isinstance(self.capabilities, tuple)
            or any(not isinstance(item, CapabilityRequirement) for item in self.capabilities)
            or len({item.capability_id for item in self.capabilities}) != len(self.capabilities)
        ):
            raise ModelRuntimeCompatibilityError("invalid_model_capability_requirements")


@dataclass(frozen=True, slots=True)
class ModelRuntimeInspection:
    inspection: ModelInspection
    metadata_architecture: str | None
    requirements: ModelCapabilityRequirements | None
    unsupported_state: UnsupportedModelState | None
    reason_code: str

    @property
    def requirements_complete(self) -> bool:
        return self.requirements is not None and self.unsupported_state is None


@dataclass(frozen=True, slots=True)
class RuntimeCapabilityProfile:
    """Declarative adapter/catalog capability; it is not proof the runtime is installed."""

    runtime_id: str
    target: PlatformTarget
    supported_formats: frozenset[ModelFormat]
    supported_architectures: frozenset[str]
    supported_tasks: frozenset[ModelTask]
    capabilities: frozenset[str]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.runtime_id, str)
            or not _CAPABILITY_ID.fullmatch(self.runtime_id)
            or not isinstance(self.target, PlatformTarget)
        ):
            raise ModelRuntimeCompatibilityError("invalid_runtime_profile_identity")
        if (
            not isinstance(self.supported_formats, frozenset)
            or not self.supported_formats
            or any(not isinstance(item, ModelFormat) for item in self.supported_formats)
        ):
            raise ModelRuntimeCompatibilityError("invalid_runtime_supported_formats")
        if (
            not isinstance(self.supported_architectures, frozenset)
            or any(
                not isinstance(item, str) or not _ARCHITECTURE_ID.fullmatch(item)
                for item in self.supported_architectures
            )
        ):
            raise ModelRuntimeCompatibilityError("invalid_runtime_architectures")
        if (
            not isinstance(self.supported_tasks, frozenset)
            or not self.supported_tasks
            or any(not isinstance(item, ModelTask) for item in self.supported_tasks)
        ):
            raise ModelRuntimeCompatibilityError("invalid_runtime_tasks")
        if (
            not isinstance(self.capabilities, frozenset)
            or any(
                not isinstance(item, str) or not _CAPABILITY_ID.fullmatch(item)
                for item in self.capabilities
            )
        ):
            raise ModelRuntimeCompatibilityError("invalid_runtime_capabilities")


@dataclass(frozen=True, slots=True)
class RuntimeCompatibilityRejection:
    runtime_id: str
    reason_codes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RuntimeCompatibilityResolution:
    status: CompatibilityStatus
    compatible_profiles: tuple[RuntimeCapabilityProfile, ...]
    rejected_profiles: tuple[RuntimeCompatibilityRejection, ...]
    reason_code: str


class ModelFormatInspector(Protocol):
    """Trusted, bounded format adapter supplied by application composition.

    Adapters must inspect metadata without importing or executing the target
    runtime and must return incomplete/unsupported requirements when evidence
    is insufficient. The central resolver does not infer a task or engine.
    """

    format_id: str

    def inspect(
        self,
        path: str,
        inspection: ModelInspection,
        *,
        task: ModelTask | None,
    ) -> ModelRuntimeInspection: ...


class ModelRuntimeInspector:
    """Inspect an approved model artifact and derive explicit runtime requirements.

    GGUF is the only format with a bounded metadata parser in this implementation.
    The requested task is an explicit caller input: it is never guessed from a
    filename or architecture label.
    """

    def __init__(
        self,
        inspector: ModelInspector,
        parser: GGUFMetadataParser | None = None,
        format_inspectors: Iterable[ModelFormatInspector] = (),
    ) -> None:
        self._inspector = inspector
        self._parser = parser or GGUFMetadataParser()
        adapters = tuple(format_inspectors)
        adapter_ids = [getattr(adapter, "format_id", None) for adapter in adapters]
        if (
            any(
                not isinstance(value, str)
                or not re.fullmatch(r"[a-z0-9][a-z0-9._+-]{0,127}", value)
                for value in adapter_ids
            )
            or len(set(adapter_ids)) != len(adapter_ids)
        ):
            raise ModelRuntimeCompatibilityError("invalid_model_format_inspectors")
        self._format_inspectors = adapters

    def inspect(
        self,
        path: str,
        *,
        task: ModelTask | str | None,
    ) -> ModelRuntimeInspection:
        inspection = self._inspector.inspect_model(path)
        if not inspection.supported_for_inspection:
            return self._unsupported(
                inspection, UnsupportedModelState.INSPECTION_REJECTED,
                inspection.reason_code,
            )
        if inspection.format is not ModelFormat.GGUF:
            adapter = next(
                (
                    item for item in self._format_inspectors
                    if item.format_id == inspection.format.value
                ),
                None,
            )
            if adapter is None:
                return self._unsupported(
                    inspection, UnsupportedModelState.UNSUPPORTED_FORMAT,
                    "MODEL_FORMAT_NOT_INSPECTABLE",
                )
            try:
                resolved_task = task if isinstance(task, ModelTask) else (
                    ModelTask(task) if task is not None else None
                )
            except (TypeError, ValueError):
                return ModelRuntimeInspection(
                    inspection, None, None, None, "MODEL_TASK_UNDECLARED"
                )
            result = adapter.inspect(
                inspection.path, inspection, task=resolved_task
            )
            if (
                not isinstance(result, ModelRuntimeInspection)
                or result.inspection != inspection
                or (
                    result.requirements is not None
                    and result.requirements.model_format != inspection.format
                )
                or (
                    result.requirements is not None
                    and result.requirements.task != resolved_task
                )
            ):
                raise ModelRuntimeCompatibilityError("model_format_inspector_result_invalid")
            return result
        if not inspection.runnable_candidate:
            return self._unsupported(
                inspection, UnsupportedModelState.UNSUPPORTED_FORMAT,
                "MODEL_FORMAT_NOT_INSPECTABLE",
            )
        try:
            metadata = self._parser.parse(inspection.path)
        except (GGUFParseError, OSError, ValueError):
            return self._unsupported(
                inspection, UnsupportedModelState.INVALID_METADATA,
                "MODEL_METADATA_INVALID",
            )
        architecture = metadata.architecture
        if not architecture:
            return self._unsupported(
                inspection, UnsupportedModelState.ARCHITECTURE_UNDECLARED,
                "MODEL_ARCHITECTURE_UNDECLARED",
            )
        if not _ARCHITECTURE_ID.fullmatch(architecture):
            return self._unsupported(
                inspection, UnsupportedModelState.INVALID_ARCHITECTURE,
                "MODEL_ARCHITECTURE_INVALID",
            )
        try:
            resolved_task = task if isinstance(task, ModelTask) else ModelTask(task)
        except (TypeError, ValueError):
            return ModelRuntimeInspection(
                inspection, architecture, None, None, "MODEL_TASK_UNDECLARED"
            )
        requirements = ModelCapabilityRequirements(
            model_format=ModelFormat.GGUF,
            architecture=architecture,
            task=resolved_task,
            capabilities=(
                CapabilityRequirement("model.format.gguf"),
                CapabilityRequirement(f"model.task.{resolved_task.value}"),
            ),
        )
        return ModelRuntimeInspection(
            inspection, architecture, requirements, None, "MODEL_REQUIREMENTS_RESOLVED"
        )

    @staticmethod
    def _unsupported(
        inspection: ModelInspection,
        state: UnsupportedModelState,
        reason_code: str,
    ) -> ModelRuntimeInspection:
        return ModelRuntimeInspection(
            inspection, None, None, state, reason_code
        )


class RuntimeCompatibilityResolver:
    """Resolve exact platform and declarative model capability matches.

    A compatible result is a set of candidates, not an installation/activation
    decision. Runtime profiles must come from a separately trusted owner.
    """

    def resolve(
        self,
        model: ModelRuntimeInspection,
        *,
        host_target: PlatformTarget,
        runtime_profiles: Iterable[RuntimeCapabilityProfile],
    ) -> RuntimeCompatibilityResolution:
        if not isinstance(model, ModelRuntimeInspection):
            raise ModelRuntimeCompatibilityError("invalid_model_inspection")
        if not isinstance(host_target, PlatformTarget):
            raise ModelRuntimeCompatibilityError("invalid_host_target")
        if model.unsupported_state is not None:
            return RuntimeCompatibilityResolution(
                CompatibilityStatus.UNSUPPORTED_MODEL, (), (),
                model.reason_code,
            )
        if model.requirements is None:
            return RuntimeCompatibilityResolution(
                CompatibilityStatus.REQUIREMENTS_INCOMPLETE, (), (),
                model.reason_code if model.reason_code else "MODEL_REQUIREMENTS_INCOMPLETE",
            )

        profiles = tuple(runtime_profiles)
        if any(not isinstance(item, RuntimeCapabilityProfile) for item in profiles):
            raise ModelRuntimeCompatibilityError("invalid_runtime_profiles")
        compatible: list[RuntimeCapabilityProfile] = []
        rejected: list[RuntimeCompatibilityRejection] = []
        requirements = model.requirements
        required_capabilities = {item.capability_id for item in requirements.capabilities}

        for profile in profiles:
            reasons: list[str] = []
            if profile.target != host_target:
                reasons.append("PLATFORM_ARCHITECTURE_ABI_MISMATCH")
            else:
                if requirements.model_format not in profile.supported_formats:
                    reasons.append("MODEL_FORMAT_UNSUPPORTED")
                if requirements.architecture not in profile.supported_architectures:
                    reasons.append("MODEL_ARCHITECTURE_UNSUPPORTED")
                if requirements.task not in profile.supported_tasks:
                    reasons.append("MODEL_TASK_UNSUPPORTED")
                if not required_capabilities.issubset(profile.capabilities):
                    reasons.append("REQUIRED_CAPABILITY_MISSING")
            if reasons:
                rejected.append(RuntimeCompatibilityRejection(profile.runtime_id, tuple(reasons)))
            else:
                compatible.append(profile)

        if compatible:
            return RuntimeCompatibilityResolution(
                CompatibilityStatus.COMPATIBLE, tuple(compatible), tuple(rejected),
                "COMPATIBLE_RUNTIME_CANDIDATES_FOUND",
            )
        reason = (
            "NO_RUNTIME_CANDIDATES"
            if not profiles else
            "NO_RUNTIME_MATCHES_HOST_TARGET"
            if all(profile.target != host_target for profile in profiles) else
            "NO_RUNTIME_SATISFIES_MODEL_REQUIREMENTS"
        )
        return RuntimeCompatibilityResolution(
            CompatibilityStatus.NO_COMPATIBLE_RUNTIME, (), tuple(rejected), reason
        )
