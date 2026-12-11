"""Canonical, versioned video model-package and capability manifest contract."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from agent.inference.video_generation_execution_contract import (
    VideoModelArtifact,
    VideoModelIdentity,
)

_SCHEMA_VERSION = 1
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,255}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_PARAMETER_TYPES = frozenset({"integer", "number", "string", "boolean"})
_CAPABILITY_STATES = frozenset({"known", "unknown", "unsupported"})
_MAX_MANIFEST_BYTES = 1024 * 1024


class VideoModelPackageError(ValueError):
    """Stable, non-sensitive failure raised while parsing or verifying a package."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _token(value: object, field: str) -> None:
    if not isinstance(value, str) or value != value.strip() or not _TOKEN.fullmatch(value):
        raise VideoModelPackageError(f"VIDEO_MODEL_{field.upper()}_INVALID")


def _unique_tokens(values: tuple[str, ...], field: str) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise VideoModelPackageError(f"VIDEO_MODEL_{field.upper()}_INVALID")
    for value in values:
        _token(value, field)
    if len(set(values)) != len(values):
        raise VideoModelPackageError(f"VIDEO_MODEL_{field.upper()}_DUPLICATE")
    return tuple(sorted(values))


def _finite_number(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


@dataclass(frozen=True, slots=True)
class VideoArtifactManifestEntry:
    """Exact package-relative artifact declaration; never an executable instruction."""

    role: str
    relative_path: str
    size_bytes: int
    sha256: str
    required: bool

    def __post_init__(self) -> None:
        _token(self.role, "artifact_role")
        raw_path = self.relative_path
        if (
            not isinstance(raw_path, str)
            or not raw_path
            or raw_path != raw_path.strip()
            or "\x00" in raw_path
            or "\\" in raw_path
        ):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_PATH_INVALID")
        path = PurePosixPath(raw_path)
        if (
            path.is_absolute()
            or not path.parts
            or path.as_posix() != raw_path
            or any(part in ("", ".", "..") for part in path.parts)
            or re.match(r"^[A-Za-z]:", path.parts[0]) is not None
        ):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_PATH_INVALID")
        if (
            type(self.size_bytes) is not int
            or self.size_bytes <= 0
            or not isinstance(self.sha256, str)
            or not _SHA256.fullmatch(self.sha256)
            or type(self.required) is not bool
        ):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_METADATA_INVALID")

    def resolve(self, package_root: Path) -> VideoModelArtifact:
        """Verify a declared file and return an absolute-path execution input."""
        root = Path(package_root)
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_ROOT_INVALID")
        try:
            resolved_root = root.resolve(strict=True)
            candidate = resolved_root
            for part in PurePosixPath(self.relative_path).parts:
                candidate = candidate / part
                if candidate.is_symlink():
                    raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_SYMLINK_REJECTED")
            resolved = candidate.resolve(strict=True)
        except FileNotFoundError as exc:
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_MISSING") from exc
        except (OSError, RuntimeError) as exc:
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_PATH_INVALID") from exc
        if (
            not resolved.is_relative_to(resolved_root)
            or resolved == resolved_root
            or not resolved.is_file()
            or resolved.is_symlink()
        ):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_PATH_INVALID")
        try:
            if resolved.stat().st_size != self.size_bytes:
                raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_SIZE_MISMATCH")
            digest = hashlib.sha256()
            with resolved.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
        except OSError as exc:
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_UNREADABLE") from exc
        if digest.hexdigest() != self.sha256:
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_DIGEST_MISMATCH")
        return VideoModelArtifact(
            self.role, resolved, self.size_bytes, self.sha256, resolved_root
        )


@dataclass(frozen=True, slots=True)
class VideoIntegerBounds:
    minimum: int
    maximum: int
    step: int | None = None

    def __post_init__(self) -> None:
        if (
            type(self.minimum) is not int
            or type(self.maximum) is not int
            or self.minimum < 0
            or self.maximum < self.minimum
            or (self.step is not None and (type(self.step) is not int or self.step <= 0))
        ):
            raise VideoModelPackageError("VIDEO_MODEL_INTEGER_BOUNDS_INVALID")


@dataclass(frozen=True, slots=True)
class VideoNumberBounds:
    minimum: int | float
    maximum: int | float
    step: int | float | None = None

    def __post_init__(self) -> None:
        if (
            not _finite_number(self.minimum)
            or not _finite_number(self.maximum)
            or float(self.minimum) < 0
            or float(self.maximum) < float(self.minimum)
            or (
                self.step is not None
                and (not _finite_number(self.step) or float(self.step) <= 0)
            )
        ):
            raise VideoModelPackageError("VIDEO_MODEL_NUMBER_BOUNDS_INVALID")


@dataclass(frozen=True, slots=True)
class VideoParameterCapability:
    """A bounded scalar parameter accepted by one model capability descriptor."""

    name: str
    value_type: str
    required: bool
    minimum: int | float | None = None
    maximum: int | float | None = None
    allowed_values: tuple[str | int | float | bool, ...] = ()

    def __post_init__(self) -> None:
        _token(self.name, "parameter_name")
        if (
            not isinstance(self.value_type, str)
            or self.value_type not in _PARAMETER_TYPES
            or type(self.required) is not bool
            or not isinstance(self.allowed_values, tuple)
        ):
            raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_SCHEMA_INVALID")
        if self.value_type in ("integer", "number"):
            valid_bound = (
                (lambda value: type(value) is int)
                if self.value_type == "integer"
                else _finite_number
            )
            if (
                (self.minimum is not None and not valid_bound(self.minimum))
                or (self.maximum is not None and not valid_bound(self.maximum))
                or (
                    self.minimum is not None
                    and self.maximum is not None
                    and self.minimum > self.maximum
                )
            ):
                raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_BOUNDS_INVALID")
        elif self.minimum is not None or self.maximum is not None:
            raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_BOUNDS_INVALID")

        def value_matches(value: object) -> bool:
            if self.value_type == "integer":
                return type(value) is int
            if self.value_type == "number":
                return _finite_number(value)
            if self.value_type == "string":
                return isinstance(value, str)
            return type(value) is bool

        if (
            any(not value_matches(value) for value in self.allowed_values)
            or len(set(self.allowed_values)) != len(self.allowed_values)
            or any(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and (
                    (self.minimum is not None and value < self.minimum)
                    or (self.maximum is not None and value > self.maximum)
                )
                for value in self.allowed_values
            )
        ):
            raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_ENUM_INVALID")


@dataclass(frozen=True, slots=True)
class VideoCapabilityDescriptor:
    """Family-neutral capability data; unknown is distinct from unsupported."""

    schema_version: int
    state: str
    modes: tuple[str, ...] = ()
    input_requirements: tuple[str, ...] = ()
    parameters: tuple[VideoParameterCapability, ...] = ()
    width: VideoIntegerBounds | None = None
    height: VideoIntegerBounds | None = None
    frame_count: VideoIntegerBounds | None = None
    fps: VideoNumberBounds | None = None
    output_formats: tuple[str, ...] = ()
    optional_features: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != _SCHEMA_VERSION:
            raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_SCHEMA_UNSUPPORTED")
        if not isinstance(self.state, str) or self.state not in _CAPABILITY_STATES:
            raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_STATE_INVALID")
        for field in ("modes", "input_requirements", "output_formats", "optional_features"):
            object.__setattr__(self, field, _unique_tokens(getattr(self, field), field))
        if (
            not isinstance(self.parameters, tuple)
            or any(not isinstance(item, VideoParameterCapability) for item in self.parameters)
            or (self.width is not None and not isinstance(self.width, VideoIntegerBounds))
            or (self.height is not None and not isinstance(self.height, VideoIntegerBounds))
            or (
                self.frame_count is not None
                and not isinstance(self.frame_count, VideoIntegerBounds)
            )
            or (self.fps is not None and not isinstance(self.fps, VideoNumberBounds))
        ):
            raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_FIELDS_INVALID")
        names = [item.name for item in self.parameters]
        if len(set(names)) != len(names):
            raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_DUPLICATE")
        object.__setattr__(
            self, "parameters", tuple(sorted(self.parameters, key=lambda item: item.name))
        )
        if any(
            bounds is not None and bounds.minimum < 1
            for bounds in (self.width, self.height, self.frame_count)
        ) or (self.fps is not None and self.fps.minimum <= 0):
            raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_BOUNDS_INVALID")
        if self.state == "known":
            if not self.modes or not self.output_formats:
                raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_INCOMPLETE")
        elif (
            self.modes or self.input_requirements or self.parameters
            or self.width is not None or self.height is not None
            or self.frame_count is not None or self.fps is not None
            or self.output_formats or self.optional_features
        ):
            raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_STATE_CONFLICT")


@dataclass(frozen=True, slots=True)
class VideoModelPackageManifest:
    """Strict, immutable package identity, artifact manifest and capability descriptor."""

    schema_version: int
    model: VideoModelIdentity
    artifacts: tuple[VideoArtifactManifestEntry, ...]
    capabilities: VideoCapabilityDescriptor

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != _SCHEMA_VERSION:
            raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_SCHEMA_UNSUPPORTED")
        if not isinstance(self.model, VideoModelIdentity):
            raise VideoModelPackageError("VIDEO_MODEL_IDENTITY_INVALID")
        if (
            not isinstance(self.artifacts, tuple)
            or not self.artifacts
            or any(not isinstance(item, VideoArtifactManifestEntry) for item in self.artifacts)
            or not any(item.required for item in self.artifacts)
            or not isinstance(self.capabilities, VideoCapabilityDescriptor)
        ):
            raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_MANIFEST_INVALID")
        roles = [item.role for item in self.artifacts]
        if len(set(roles)) != len(roles):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_ROLE_DUPLICATE")
        object.__setattr__(
            self, "artifacts", tuple(sorted(self.artifacts, key=lambda item: item.role))
        )

    def resolve_artifacts(self, package_root: Path) -> tuple[VideoModelArtifact, ...]:
        """Resolve required files; absent optional files are omitted, never guessed."""
        resolved: list[VideoModelArtifact] = []
        for entry in self.artifacts:
            try:
                resolved.append(entry.resolve(package_root))
            except VideoModelPackageError as exc:
                if exc.code == "VIDEO_MODEL_ARTIFACT_MISSING" and not entry.required:
                    continue
                raise
        return tuple(resolved)

    def to_mapping(self) -> dict[str, Any]:
        capabilities = self.capabilities
        return {
            "schema_version": self.schema_version,
            "model": {
                "model_id": self.model.model_id,
                "revision": self.model.revision,
                "architecture": self.model.architecture,
                "task": self.model.task,
                "artifact_format": self.model.artifact_format,
                "fingerprint": self.model.fingerprint,
            },
            "artifacts": [
                {
                    "role": item.role,
                    "relative_path": item.relative_path,
                    "size_bytes": item.size_bytes,
                    "sha256": item.sha256,
                    "required": item.required,
                }
                for item in self.artifacts
            ],
            "capabilities": {
                "schema_version": capabilities.schema_version,
                "state": capabilities.state,
                "modes": list(capabilities.modes),
                "input_requirements": list(capabilities.input_requirements),
                "parameters": [
                    {
                        "name": item.name,
                        "value_type": item.value_type,
                        "required": item.required,
                        "minimum": item.minimum,
                        "maximum": item.maximum,
                        "allowed_values": list(item.allowed_values),
                    }
                    for item in capabilities.parameters
                ],
                "width": _bounds_mapping(capabilities.width),
                "height": _bounds_mapping(capabilities.height),
                "frame_count": _bounds_mapping(capabilities.frame_count),
                "fps": _bounds_mapping(capabilities.fps),
                "output_formats": list(capabilities.output_formats),
                "optional_features": list(capabilities.optional_features),
            },
        }

    @property
    def manifest_fingerprint(self) -> str:
        canonical = json.dumps(
            self.to_mapping(),
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any]) -> VideoModelPackageManifest:
        _exact_keys(
            payload,
            {"schema_version", "model", "artifacts", "capabilities"},
            "VIDEO_MODEL_PACKAGE_MANIFEST_FIELDS_INVALID",
        )
        model_data = payload["model"]
        _exact_keys(
            model_data,
            {"model_id", "revision", "architecture", "task", "artifact_format", "fingerprint"},
            "VIDEO_MODEL_IDENTITY_FIELDS_INVALID",
        )
        model = VideoModelIdentity(**dict(model_data))
        raw_artifacts = payload["artifacts"]
        if not isinstance(raw_artifacts, list):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_MANIFEST_INVALID")
        artifacts: list[VideoArtifactManifestEntry] = []
        for item in raw_artifacts:
            _exact_keys(
                item,
                {"role", "relative_path", "size_bytes", "sha256", "required"},
                "VIDEO_MODEL_ARTIFACT_FIELDS_INVALID",
            )
            artifacts.append(VideoArtifactManifestEntry(**dict(item)))
        return cls(
            schema_version=payload["schema_version"],
            model=model,
            artifacts=tuple(artifacts),
            capabilities=_parse_capabilities(payload["capabilities"]),
        )


def _exact_keys(value: object, expected: set[str], code: str) -> None:
    if not isinstance(value, Mapping) or set(value) != expected:
        raise VideoModelPackageError(code)


def _bounds_mapping(
    value: VideoIntegerBounds | VideoNumberBounds | None,
) -> dict[str, int | float | None] | None:
    if value is None:
        return None
    return {"minimum": value.minimum, "maximum": value.maximum, "step": value.step}


def _parse_bounds(value: object, *, integer: bool) -> VideoIntegerBounds | VideoNumberBounds | None:
    if value is None:
        return None
    _exact_keys(value, {"minimum", "maximum", "step"}, "VIDEO_MODEL_BOUNDS_FIELDS_INVALID")
    return (
        VideoIntegerBounds(**dict(value))
        if integer
        else VideoNumberBounds(**dict(value))
    )


def _parse_capabilities(value: object) -> VideoCapabilityDescriptor:
    _exact_keys(
        value,
        {
            "schema_version", "state", "modes", "input_requirements", "parameters",
            "width", "height", "frame_count", "fps", "output_formats", "optional_features",
        },
        "VIDEO_MODEL_CAPABILITY_FIELDS_INVALID",
    )
    raw_parameters = value["parameters"]
    if not isinstance(raw_parameters, list):
        raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_SCHEMA_INVALID")
    parameters: list[VideoParameterCapability] = []
    for item in raw_parameters:
        _exact_keys(
            item,
            {"name", "value_type", "required", "minimum", "maximum", "allowed_values"},
            "VIDEO_MODEL_PARAMETER_FIELDS_INVALID",
        )
        allowed = item["allowed_values"]
        if not isinstance(allowed, list):
            raise VideoModelPackageError("VIDEO_MODEL_PARAMETER_ENUM_INVALID")
        parameters.append(VideoParameterCapability(
            name=item["name"],
            value_type=item["value_type"],
            required=item["required"],
            minimum=item["minimum"],
            maximum=item["maximum"],
            allowed_values=tuple(allowed),
        ))

    def string_tuple(name: str) -> tuple[str, ...]:
        raw = value[name]
        if not isinstance(raw, list):
            raise VideoModelPackageError("VIDEO_MODEL_CAPABILITY_FIELDS_INVALID")
        return tuple(raw)

    return VideoCapabilityDescriptor(
        schema_version=value["schema_version"],
        state=value["state"],
        modes=string_tuple("modes"),
        input_requirements=string_tuple("input_requirements"),
        parameters=tuple(parameters),
        width=_parse_bounds(value["width"], integer=True),
        height=_parse_bounds(value["height"], integer=True),
        frame_count=_parse_bounds(value["frame_count"], integer=True),
        fps=_parse_bounds(value["fps"], integer=False),
        output_formats=string_tuple("output_formats"),
        optional_features=string_tuple("optional_features"),
    )


def parse_video_model_package_manifest(
    source: str | bytes | Mapping[str, Any],
) -> VideoModelPackageManifest:
    """Parse the versioned JSON contract with duplicate-key and unknown-field rejection."""
    if isinstance(source, Mapping):
        payload: object = source
    elif isinstance(source, (str, bytes)):
        encoded_size = len(source.encode("utf-8")) if isinstance(source, str) else len(source)
        if encoded_size > _MAX_MANIFEST_BYTES:
            raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_MANIFEST_TOO_LARGE")

        def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            result: dict[str, Any] = {}
            for key, value in pairs:
                if key in result:
                    raise VideoModelPackageError("VIDEO_MODEL_MANIFEST_DUPLICATE_KEY")
                result[key] = value
            return result

        def reject_constant(_: str) -> None:
            raise VideoModelPackageError("VIDEO_MODEL_MANIFEST_NON_FINITE_NUMBER")

        try:
            text = source.decode("utf-8") if isinstance(source, bytes) else source
            payload = json.loads(
                text,
                object_pairs_hook=unique_object,
                parse_constant=reject_constant,
            )
        except VideoModelPackageError:
            raise
        except (UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise VideoModelPackageError("VIDEO_MODEL_MANIFEST_JSON_INVALID") from exc
    else:
        raise VideoModelPackageError("VIDEO_MODEL_MANIFEST_SOURCE_INVALID")
    if not isinstance(payload, Mapping):
        raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_MANIFEST_INVALID")
    return VideoModelPackageManifest.from_mapping(payload)

def revalidate_video_model_artifacts(
    artifacts: tuple[VideoModelArtifact, ...],
) -> None:
    """Re-hash package-bound artifacts immediately before Driver dispatch.

    Artifacts created by the canonical resolver retain their approved package
    root. Reconstructing the manifest entry ensures the exact relative path,
    regular-file, symlink, size and digest checks are repeated at dispatch.
    Legacy absolute-path artifacts without a package root are intentionally
    left to their existing caller contract until their route is migrated.
    """
    if not isinstance(artifacts, tuple) or not artifacts:
        raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_MANIFEST_INVALID")
    for artifact in artifacts:
        if not isinstance(artifact, VideoModelArtifact):
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_METADATA_INVALID")
        if artifact.package_root is None:
            continue
        try:
            current_root = artifact.package_root.resolve(strict=True)
            if current_root != artifact.package_root:
                raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_ROOT_INVALID")
            relative = artifact.path.relative_to(artifact.package_root)
        except VideoModelPackageError:
            raise
        except FileNotFoundError as exc:
            raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_ROOT_INVALID") from exc
        except ValueError as exc:
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_PATH_INVALID") from exc
        except (OSError, RuntimeError) as exc:
            raise VideoModelPackageError("VIDEO_MODEL_PACKAGE_ROOT_INVALID") from exc
        entry = VideoArtifactManifestEntry(
            role=artifact.role,
            relative_path=relative.as_posix(),
            size_bytes=artifact.size_bytes,
            sha256=artifact.sha256,
            required=True,
        )
        verified = entry.resolve(artifact.package_root)
        if verified.path != artifact.path:
            raise VideoModelPackageError("VIDEO_MODEL_ARTIFACT_PATH_INVALID")

