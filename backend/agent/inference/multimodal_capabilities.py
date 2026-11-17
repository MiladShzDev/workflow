"""Local-only, manually selected multimodal capability contracts.

This module is a deterministic policy boundary. It does not discover models,
load runtimes, infer capabilities from model names, or dispatch inference.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


_IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,127}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class MultimodalTask(str, Enum):
    TEXT_GENERATION = "text_generation"
    IMAGE_UNDERSTANDING = "image_understanding"
    IMAGE_GENERATION = "image_generation"
    IMAGE_EDITING = "image_editing"


class ExecutionScope(str, Enum):
    LOCAL = "local"
    REMOTE = "remote"


class RoutingMode(str, Enum):
    MANUAL = "manual"


class QualityTarget(str, Enum):
    HIGHEST = "highest"


class CapabilityEvidenceState(str, Enum):
    DECLARED = "declared"
    VERIFIED = "verified"


@dataclass(frozen=True, slots=True)
class LocalModelRef:
    """Opaque, stable identity for one installed local model/runtime pair."""

    runtime_id: str
    model_id: str
    runtime_fingerprint: str
    model_fingerprint: str
    scope: ExecutionScope = ExecutionScope.LOCAL

    def __post_init__(self) -> None:
        if (
            not isinstance(self.runtime_id, str)
            or not _IDENTIFIER.fullmatch(self.runtime_id)
        ):
            raise ValueError("invalid_runtime_id")
        if (
            not isinstance(self.model_id, str)
            or not _IDENTIFIER.fullmatch(self.model_id)
        ):
            raise ValueError("invalid_model_id")
        for field_name in ("runtime_fingerprint", "model_fingerprint"):
            value = getattr(self, field_name)
            if (
                not isinstance(value, str)
                or not _SHA256.fullmatch(value)
            ):
                raise ValueError(f"invalid_{field_name}")
        if not isinstance(self.scope, ExecutionScope):
            raise ValueError("invalid_execution_scope")  # noqa: TRY004 - stable validation contract


@dataclass(frozen=True, slots=True)
class CapabilityEvidence:
    task: MultimodalTask
    state: CapabilityEvidenceState
    source: str
    evidence_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.task, MultimodalTask):
            raise ValueError("invalid_capability_task")  # noqa: TRY004 - stable validation contract
        if not isinstance(self.state, CapabilityEvidenceState):
            raise ValueError("invalid_capability_evidence_state")  # noqa: TRY004 - stable validation contract
        for field_name in ("source", "evidence_id"):
            value = getattr(self, field_name)
            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value) > 160
                or "\x00" in value
            ):
                raise ValueError(f"invalid_{field_name}")


@dataclass(frozen=True, slots=True)
class LocalModelCapabilityProfile:
    model: LocalModelRef
    evidence: tuple[CapabilityEvidence, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.model, LocalModelRef):
            raise ValueError("invalid_model_reference")  # noqa: TRY004 - stable validation contract
        if self.model.scope is not ExecutionScope.LOCAL:
            raise ValueError("remote_execution_forbidden")
        if not isinstance(self.evidence, tuple):
            raise ValueError("capability_evidence_must_be_tuple")  # noqa: TRY004 - stable validation contract
        if any(not isinstance(item, CapabilityEvidence) for item in self.evidence):
            raise ValueError("invalid_capability_evidence")
        tasks = [item.task for item in self.evidence]
        if len(tasks) != len(set(tasks)):
            raise ValueError("duplicate_capability_evidence")


@dataclass(frozen=True, slots=True)
class ManualCapabilitySelection:
    """The exact model chosen by the user for one capability/task."""

    model: LocalModelRef
    task: MultimodalTask

    def __post_init__(self) -> None:
        if not isinstance(self.model, LocalModelRef):
            raise ValueError("invalid_model_reference")  # noqa: TRY004 - stable validation contract
        if not isinstance(self.task, MultimodalTask):
            raise ValueError("invalid_capability_task")  # noqa: TRY004 - stable validation contract
        if self.model.scope is not ExecutionScope.LOCAL:
            raise ValueError("remote_execution_forbidden")


@dataclass(frozen=True, slots=True)
class MultimodalExecutionPolicy:
    """The accepted MYAGENT policy for this chat capability."""

    scope: ExecutionScope = ExecutionScope.LOCAL
    routing: RoutingMode = RoutingMode.MANUAL
    quality: QualityTarget = QualityTarget.HIGHEST
    allow_fallback: bool = False
    allow_remote: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.allow_remote, bool) or not isinstance(self.allow_fallback, bool):
            raise ValueError("invalid_execution_policy_flag")  # noqa: TRY004 - stable validation contract
        if self.scope is not ExecutionScope.LOCAL or self.allow_remote:
            raise ValueError("remote_execution_forbidden")
        if self.routing is not RoutingMode.MANUAL:
            raise ValueError("automatic_routing_forbidden")
        if self.quality is not QualityTarget.HIGHEST:
            raise ValueError("highest_quality_required")
        if self.allow_fallback:
            raise ValueError("model_fallback_forbidden")


class CapabilityResolutionError(ValueError):
    """Stable fail-closed capability selection error."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class MultimodalCapabilityRegistry:
    """Resolve only the exact user-selected local model and verified task."""

    def __init__(self) -> None:
        self._profiles: dict[
            tuple[str, str, str, str], LocalModelCapabilityProfile
        ] = {}

    def register(self, profile: LocalModelCapabilityProfile) -> None:
        if not isinstance(profile, LocalModelCapabilityProfile):
            raise ValueError("invalid_capability_profile")  # noqa: TRY004 - stable validation contract
        key = (
            profile.model.runtime_id,
            profile.model.model_id,
            profile.model.runtime_fingerprint,
            profile.model.model_fingerprint,
        )
        existing = self._profiles.get(key)
        if existing is None:
            self._profiles[key] = profile
            return
        if not profile.evidence:
            raise ValueError("capability_profile_already_registered")
        merged = {item.task: item for item in existing.evidence}
        for item in profile.evidence:
            if item.task in merged:
                raise ValueError("capability_profile_already_registered")
            merged[item.task] = item
        self._profiles[key] = LocalModelCapabilityProfile(
            profile.model, tuple(merged[task] for task in sorted(merged, key=lambda item: item.value)),
        )

    def resolve(self, selection: ManualCapabilitySelection) -> CapabilityEvidence:
        if not isinstance(selection, ManualCapabilitySelection):
            raise CapabilityResolutionError("invalid_manual_selection")
        if selection.model.scope is not ExecutionScope.LOCAL:
            raise CapabilityResolutionError("remote_execution_forbidden")

        profile = self._profiles.get((
            selection.model.runtime_id,
            selection.model.model_id,
            selection.model.runtime_fingerprint,
            selection.model.model_fingerprint,
        ))
        if profile is None:
            raise CapabilityResolutionError("selected_model_not_registered")

        evidence = next(
            (item for item in profile.evidence if item.task is selection.task),
            None,
        )
        if evidence is None:
            raise CapabilityResolutionError("selected_model_lacks_capability")
        if evidence.state is not CapabilityEvidenceState.VERIFIED:
            raise CapabilityResolutionError("selected_model_capability_not_verified")
        return evidence

    def contains(self, model: LocalModelRef) -> bool:
        if not isinstance(model, LocalModelRef) or model.scope is not ExecutionScope.LOCAL:
            return False
        key = (
            model.runtime_id,
            model.model_id,
            model.runtime_fingerprint,
            model.model_fingerprint,
        )
        return key in self._profiles
