"""Validated runtime package metadata and host capability selection.

This module deliberately does not download or install packages. A valid SHA-256
in an unsigned remote manifest is not an authenticity guarantee; installation
must remain disabled until the caller verifies a trusted signature.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable
from urllib.parse import urlparse


class RuntimeManifestError(ValueError):
    """A runtime package manifest is malformed or violates policy."""


@dataclass(frozen=True, slots=True)
class PlatformTarget:
    os_name: str
    architecture: str

    def __post_init__(self) -> None:
        os_name = self.os_name.strip().lower()
        architecture = self.architecture.strip().lower()
        if os_name not in {"windows", "darwin"}:
            raise ValueError("unsupported runtime operating system")
        if architecture not in {"x86_64", "arm64"}:
            raise ValueError("unsupported runtime architecture")
        object.__setattr__(self, "os_name", os_name)
        object.__setattr__(self, "architecture", architecture)


@dataclass(frozen=True, slots=True)
class CapabilityEvidence:
    """One locally observed capability; UNKNOWN never means available."""

    name: str
    status: str
    source: str
    detail: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("capability name must be non-empty")
        if self.name != self.name.strip() or self.name.lower() != self.name:
            raise ValueError("capability name must be normalized lowercase")
        if self.status not in {"available", "unavailable", "unknown"}:
            raise ValueError("capability status must be available, unavailable, or unknown")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("capability evidence source must be non-empty")
        if self.detail is not None and not isinstance(self.detail, str):
            raise ValueError("capability detail must be a string or None")


@dataclass(frozen=True, slots=True)
class HostCapabilityProfile:
    """Evidence-bearing host profile; it does not infer accelerator support."""

    target: PlatformTarget
    capabilities: tuple[CapabilityEvidence, ...] = ()
    os_version: str | None = None
    total_ram_bytes: int | None = None
    available_ram_bytes: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.target, PlatformTarget):
            raise ValueError("target must be a PlatformTarget")
        if self.os_version is not None and (
            not isinstance(self.os_version, str) or not self.os_version.strip()
        ):
            raise ValueError("os_version must be a non-empty string or None")
        names: set[str] = set()
        for evidence in self.capabilities:
            if not isinstance(evidence, CapabilityEvidence):
                raise ValueError("capabilities must contain CapabilityEvidence values")
            if evidence.name in names:
                raise ValueError("duplicate capability evidence is ambiguous")
            names.add(evidence.name)
        for field_name in ("total_ram_bytes", "available_ram_bytes"):
            value = getattr(self, field_name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 0
            ):
                raise ValueError(f"{field_name} must be a non-negative integer or None")
        if (
            self.total_ram_bytes is not None
            and self.available_ram_bytes is not None
            and self.available_ram_bytes > self.total_ram_bytes
        ):
            raise ValueError("available RAM cannot exceed total RAM")

    def capability_status(self, name: str) -> str:
        """Return explicit evidence state; absent observations remain unknown."""
        for evidence in self.capabilities:
            if evidence.name == name:
                return evidence.status
        return "unknown"


@dataclass(frozen=True, slots=True)
class RuntimePackage:
    runtime_id: str
    version: str
    os_name: str
    architecture: str
    url: str
    sha256: str
    size_bytes: int
    minimum_app_version: str | None = None

    @property
    def target(self) -> PlatformTarget:
        return PlatformTarget(self.os_name, self.architecture)


@dataclass(frozen=True, slots=True)
class RuntimePackageManifest:
    schema_version: int
    packages: tuple[RuntimePackage, ...]

    @classmethod
    def from_dict(
        cls,
        payload: Any,
        *,
        allowed_hosts: Iterable[str],
        max_package_bytes: int = 2 * 1024**3,
    ) -> "RuntimePackageManifest":
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise RuntimeManifestError("unsupported or malformed manifest schema")
        raw_packages = payload.get("packages")
        if not isinstance(raw_packages, list) or not raw_packages:
            raise RuntimeManifestError("manifest packages must be a non-empty list")
        if isinstance(max_package_bytes, bool) or not isinstance(max_package_bytes, int) or max_package_bytes <= 0:
            raise ValueError("max_package_bytes must be a positive integer")

        hosts = {host.strip().lower().rstrip(".") for host in allowed_hosts if isinstance(host, str) and host.strip()}
        if not hosts:
            raise ValueError("at least one trusted download host is required")

        packages: list[RuntimePackage] = []
        seen: set[tuple[str, str, str, str]] = set()
        for item in raw_packages:
            if not isinstance(item, dict):
                raise RuntimeManifestError("each package entry must be an object")
            runtime_id = item.get("runtime_id")
            version = item.get("version")
            os_name = item.get("os")
            architecture = item.get("architecture")
            url = item.get("url")
            digest = item.get("sha256")
            size = item.get("size_bytes")
            if not all(isinstance(value, str) and value.strip() for value in
                       (runtime_id, version, os_name, architecture, url, digest)):
                raise RuntimeManifestError("required package fields are missing")
            try:
                target = PlatformTarget(os_name, architecture)
            except ValueError as exc:
                raise RuntimeManifestError(str(exc)) from exc
            parsed_url = urlparse(url)
            host = (parsed_url.hostname or "").lower().rstrip(".")
            if parsed_url.scheme != "https" or not host or host not in hosts or parsed_url.username or parsed_url.password:
                raise RuntimeManifestError("package URL must use HTTPS on an explicitly allowed host")
            if parsed_url.port not in (None, 443):
                raise RuntimeManifestError("non-standard package URL ports are forbidden")
            if len(digest) != 64 or any(char not in "0123456789abcdefABCDEF" for char in digest):
                raise RuntimeManifestError("sha256 must contain exactly 64 hexadecimal characters")
            if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= max_package_bytes:
                raise RuntimeManifestError("package size is outside the permitted bound")
            key = (runtime_id.strip(), version.strip(), target.os_name, target.architecture)
            if key in seen:
                raise RuntimeManifestError("duplicate runtime package target/version")
            seen.add(key)
            minimum = item.get("minimum_app_version")
            if minimum is not None and (not isinstance(minimum, str) or not minimum.strip()):
                raise RuntimeManifestError("minimum_app_version must be a non-empty string")
            packages.append(RuntimePackage(
                runtime_id=runtime_id.strip(),
                version=version.strip(),
                os_name=target.os_name,
                architecture=target.architecture,
                url=url,
                sha256=digest.lower(),
                size_bytes=size,
                minimum_app_version=minimum.strip() if isinstance(minimum, str) else None,
            ))
        return cls(schema_version=1, packages=tuple(packages))

    def select(self, runtime_id: str, target: PlatformTarget) -> RuntimePackage | None:
        matches = [
            package for package in self.packages
            if package.runtime_id == runtime_id
            and package.os_name == target.os_name
            and package.architecture == target.architecture
        ]
        if not matches:
            return None
        # Version ordering is intentionally not guessed; manifests must provide
        # at most one candidate per runtime/platform until a version policy exists.
        if len(matches) != 1:
            raise RuntimeManifestError("manifest contains ambiguous versions for runtime target")
        return matches[0]


class PlatformCapabilityDetector:
    """Normalize host OS/architecture without inferring accelerator support."""

    @staticmethod
    def detect(*, system: str, machine: str) -> PlatformTarget:
        normalized_os = system.strip().lower()
        os_map = {"windows": "windows", "darwin": "darwin", "macos": "darwin"}
        normalized_machine = machine.strip().lower()
        arch_map = {
            "amd64": "x86_64", "x86_64": "x86_64", "x64": "x86_64",
            "aarch64": "arm64", "arm64": "arm64",
        }
        if normalized_os not in os_map:
            raise ValueError("unsupported runtime operating system")
        if normalized_machine not in arch_map:
            raise ValueError("unsupported runtime architecture")
        return PlatformTarget(os_map[normalized_os], arch_map[normalized_machine])
