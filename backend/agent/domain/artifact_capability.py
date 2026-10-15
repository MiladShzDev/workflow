"""Extensible, fail-closed artifact format and validation contracts.

This module deliberately does not write to Workspace or execute producers. It
only describes requirements, registers trusted adapters, checks eligibility,
and validates candidate bytes before a caller binds accepted text to the
canonical ActionProtocol/ActionExecutor path.
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import PurePosixPath
from typing import Callable


MAX_ARTIFACT_PATH_LENGTH = 512
MAX_ARTIFACT_ID_LENGTH = 128
MAX_FORMAT_ID_LENGTH = 64
DEFAULT_MAX_ARTIFACT_BYTES = 8 * 1024 * 1024
MAX_REQUIRED_MODULES = 32
_MODULE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
_FORMAT_ID = re.compile(r"^[a-z][a-z0-9_.-]*$")


class ArtifactContentKind(StrEnum):
    TEXT = "text"
    BINARY = "binary"


class ArtifactCapabilityError(ValueError):
    """A deterministic, user-actionable artifact capability failure."""


class ArtifactDependencyUnavailable(ArtifactCapabilityError):
    """A required trusted runtime dependency or tool is unavailable."""


ArtifactValidator = Callable[[bytes], None]
AvailabilityProbe = Callable[[], bool]


def _validate_nonempty_text(value: object, name: str, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ArtifactCapabilityError(f"{name} must not be empty")
    value = value.strip()
    if len(value) > maximum:
        raise ArtifactCapabilityError(f"{name} exceeds maximum length")
    return value


def _utf8(payload: bytes) -> str:
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ArtifactCapabilityError("artifact must be valid UTF-8") from exc


def validate_text(payload: bytes) -> None:
    text = _utf8(payload)
    if not text.strip():
        raise ArtifactCapabilityError("text artifact must not be empty")


def validate_markdown(payload: bytes) -> None:
    text = _utf8(payload)
    if not text.strip():
        raise ArtifactCapabilityError("Markdown artifact must not be empty")
    # Markdown permits plain paragraphs; reject provider explanations that
    # contain no document body only when empty, not based on one syntax style.


def validate_json(payload: bytes) -> None:
    text = _utf8(payload)
    try:
        json.loads(text)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ArtifactCapabilityError("artifact is not valid JSON") from exc


def validate_csv(payload: bytes) -> None:
    text = _utf8(payload)
    if not text.strip():
        raise ArtifactCapabilityError("CSV artifact must not be empty")
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except (csv.Error, UnicodeError) as exc:
        raise ArtifactCapabilityError("artifact is not valid CSV") from exc
    if not rows or not any(cell.strip() for row in rows for cell in row):
        raise ArtifactCapabilityError("CSV artifact contains no values")


def validate_zip_container(payload: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(payload), "r") as archive:
            members = archive.infolist()
            if len(members) > 10_000:
                raise ArtifactCapabilityError("ZIP artifact contains too many entries")
            if sum(member.file_size for member in members) > 64 * 1024 * 1024:
                raise ArtifactCapabilityError("ZIP artifact expands beyond the validation limit")
            bad_member = archive.testzip()
            if bad_member is not None:
                raise ArtifactCapabilityError("ZIP artifact contains a corrupt member")
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        raise ArtifactCapabilityError("artifact is not a valid ZIP container") from exc


@dataclass(frozen=True, slots=True)
class ArtifactRequirement:
    task_id: str
    artifact_id: str
    relative_path: str
    format_id: str
    max_bytes: int = DEFAULT_MAX_ARTIFACT_BYTES
    acceptance_checks: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        task_id = _validate_nonempty_text(self.task_id, "task_id", MAX_ARTIFACT_ID_LENGTH)
        artifact_id = _validate_nonempty_text(self.artifact_id, "artifact_id", MAX_ARTIFACT_ID_LENGTH)
        path = _validate_nonempty_text(self.relative_path, "relative_path", MAX_ARTIFACT_PATH_LENGTH)
        normalized = path.replace("\\", "/")
        if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":") or normalized.endswith("/") or "\x00" in normalized or any(part == ".." for part in normalized.split("/")):
            raise ArtifactCapabilityError("relative_path must remain workspace-relative")
        if PurePosixPath(normalized).suffix == "" and not normalized.endswith("/"):
            raise ArtifactCapabilityError("relative_path must include a file extension")
        format_id = _validate_nonempty_text(self.format_id, "format_id", MAX_FORMAT_ID_LENGTH).lower()
        if not _FORMAT_ID.fullmatch(format_id):
            raise ArtifactCapabilityError("format_id has invalid syntax")
        if isinstance(self.max_bytes, bool) or not isinstance(self.max_bytes, int) or not 1 <= self.max_bytes <= 64 * 1024 * 1024:
            raise ArtifactCapabilityError("max_bytes must be between 1 and 67108864")
        checks = tuple(_validate_nonempty_text(item, "acceptance_check", 256) for item in self.acceptance_checks)
        if len(checks) > 32 or len(set(checks)) != len(checks):
            raise ArtifactCapabilityError("acceptance_checks must be unique and bounded")
        object.__setattr__(self, "task_id", task_id)
        object.__setattr__(self, "artifact_id", artifact_id)
        object.__setattr__(self, "relative_path", normalized)
        object.__setattr__(self, "format_id", format_id)
        object.__setattr__(self, "acceptance_checks", checks)


@dataclass(frozen=True, slots=True)
class ArtifactCapability:
    format_id: str
    extensions: tuple[str, ...]
    media_type: str
    content_kind: ArtifactContentKind
    validator: ArtifactValidator
    max_bytes: int = DEFAULT_MAX_ARTIFACT_BYTES
    required_modules: tuple[str, ...] = ()
    availability_probe: AvailabilityProbe | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        format_id = _validate_nonempty_text(self.format_id, "format_id", MAX_FORMAT_ID_LENGTH).lower()
        if not _FORMAT_ID.fullmatch(format_id):
            raise ArtifactCapabilityError("format_id has invalid syntax")
        extensions = tuple(item.lower() for item in self.extensions)
        if not extensions or any(not re.fullmatch(r"\.[a-z0-9][a-z0-9._+-]*", item) for item in extensions):
            raise ArtifactCapabilityError("extensions must be explicit dotted suffixes")
        if len(set(extensions)) != len(extensions):
            raise ArtifactCapabilityError("extensions must be unique")
        media_type = _validate_nonempty_text(self.media_type, "media_type", 128).lower()
        if "/" not in media_type or any(char.isspace() for char in media_type):
            raise ArtifactCapabilityError("media_type must be a valid type/subtype label")
        if not isinstance(self.content_kind, ArtifactContentKind):
            raise ArtifactCapabilityError("content_kind must be ArtifactContentKind")
        if not callable(self.validator):
            raise ArtifactCapabilityError("validator must be callable")
        if isinstance(self.max_bytes, bool) or not isinstance(self.max_bytes, int) or not 1 <= self.max_bytes <= 64 * 1024 * 1024:
            raise ArtifactCapabilityError("max_bytes must be between 1 and 67108864")
        modules = tuple(self.required_modules)
        if len(modules) > MAX_REQUIRED_MODULES or any(not isinstance(item, str) or not _MODULE_NAME.fullmatch(item) for item in modules):
            raise ArtifactCapabilityError("required_modules contains an invalid module name")
        if len(set(modules)) != len(modules):
            raise ArtifactCapabilityError("required_modules must be unique")
        if self.availability_probe is not None and not callable(self.availability_probe):
            raise ArtifactCapabilityError("availability_probe must be callable")
        object.__setattr__(self, "format_id", format_id)
        object.__setattr__(self, "extensions", extensions)
        object.__setattr__(self, "media_type", media_type)
        object.__setattr__(self, "required_modules", modules)


@dataclass(frozen=True, slots=True)
class ArtifactValidationResult:
    format_id: str
    media_type: str
    content_kind: ArtifactContentKind
    size_bytes: int


class ArtifactCapabilityRegistry:
    """Explicit registry; no implicit extension-to-text fallback is allowed."""

    def __init__(self, capabilities: tuple[ArtifactCapability, ...] = ()) -> None:
        self._capabilities: dict[str, ArtifactCapability] = {}
        self._extension_index: dict[str, str] = {}
        for capability in capabilities:
            self.register(capability)

    def register(self, capability: ArtifactCapability) -> None:
        if not isinstance(capability, ArtifactCapability):
            raise TypeError("capability must be ArtifactCapability")
        if capability.format_id in self._capabilities:
            raise ArtifactCapabilityError(f"artifact format already registered: {capability.format_id}")
        collisions = [ext for ext in capability.extensions if ext in self._extension_index]
        if collisions:
            raise ArtifactCapabilityError(f"artifact extension already registered: {collisions[0]}")
        self._capabilities[capability.format_id] = capability
        for extension in capability.extensions:
            self._extension_index[extension] = capability.format_id

    def infer_format(self, relative_path: str) -> str | None:
        """Return the registered format for a known extension, if any.

        Unknown extensions deliberately return None so legacy source-code
        outputs keep their existing path; callers that declare a format still
        go through strict resolve() and cannot bypass mismatch checks.
        """
        if not isinstance(relative_path, str) or not relative_path.strip():
            return None
        normalized_path = relative_path.replace("\\\\", "/")
        suffix = PurePosixPath(normalized_path).suffix.lower()
        return self._extension_index.get(suffix)

    def resolve(self, format_id: str, relative_path: str) -> ArtifactCapability:
        if not isinstance(format_id, str) or not format_id.strip():
            raise ArtifactCapabilityError("format_id is required")
        capability = self._capabilities.get(format_id.strip().lower())
        if capability is None:
            raise ArtifactCapabilityError(f"unsupported artifact format: {format_id}")
        suffix = PurePosixPath(relative_path.replace("\\", "/")).suffix.lower() if isinstance(relative_path, str) else ""
        if self._extension_index.get(suffix) != capability.format_id:
            raise ArtifactCapabilityError("artifact extension does not match registered format")
        return capability

    def ensure_available(self, capability: ArtifactCapability) -> None:
        if not isinstance(capability, ArtifactCapability) or self._capabilities.get(capability.format_id) is not capability:
            raise ArtifactCapabilityError("capability is not registered in this registry")
        for module_name in capability.required_modules:
            try:
                available = importlib.util.find_spec(module_name) is not None
            except (ImportError, ValueError, ModuleNotFoundError):
                available = False
            if not available:
                raise ArtifactDependencyUnavailable(f"required dependency is unavailable: {module_name}")
        if capability.availability_probe is not None:
            try:
                available = capability.availability_probe()
            except Exception as exc:
                raise ArtifactDependencyUnavailable(f"availability probe failed for {capability.format_id}") from exc
            if available is not True:
                raise ArtifactDependencyUnavailable(f"required tool is unavailable for {capability.format_id}")

    def validate(self, requirement: ArtifactRequirement, payload: str | bytes) -> ArtifactValidationResult:
        if not isinstance(requirement, ArtifactRequirement):
            raise TypeError("requirement must be ArtifactRequirement")
        capability = self.resolve(requirement.format_id, requirement.relative_path)
        self.ensure_available(capability)
        if isinstance(payload, str):
            if capability.content_kind is ArtifactContentKind.BINARY:
                raise ArtifactCapabilityError("binary artifact requires bytes, not text")
            try:
                encoded = payload.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ArtifactCapabilityError("artifact cannot be encoded as UTF-8") from exc
        elif isinstance(payload, bytes):
            encoded = payload
        else:
            raise ArtifactCapabilityError("artifact payload must be text or bytes")
        limit = min(requirement.max_bytes, capability.max_bytes)
        if len(encoded) > limit:
            raise ArtifactCapabilityError(f"artifact exceeds maximum size of {limit} bytes")
        if capability.content_kind is ArtifactContentKind.TEXT:
            _utf8(encoded)
        capability.validator(encoded)
        return ArtifactValidationResult(
            format_id=capability.format_id,
            media_type=capability.media_type,
            content_kind=capability.content_kind,
            size_bytes=len(encoded),
        )


def default_text_artifact_registry() -> ArtifactCapabilityRegistry:
    """Create a registry with stdlib-only text formats and a ZIP validator.

    ZIP is validated as a binary container only; it is not a claim that MYAGENT
    can yet produce arbitrary binary files or Office/PDF media end-to-end.
    """
    return ArtifactCapabilityRegistry((
        ArtifactCapability("text", (".txt",), "text/plain", ArtifactContentKind.TEXT, validate_text),
        ArtifactCapability("markdown", (".md", ".markdown"), "text/markdown", ArtifactContentKind.TEXT, validate_markdown),
        ArtifactCapability("json", (".json",), "application/json", ArtifactContentKind.TEXT, validate_json),
        ArtifactCapability("csv", (".csv",), "text/csv", ArtifactContentKind.TEXT, validate_csv),
        ArtifactCapability("zip-container", (".zip",), "application/zip", ArtifactContentKind.BINARY, validate_zip_container),
    ))
