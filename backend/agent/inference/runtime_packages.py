"""Validated runtime package metadata and exact host-target selection.

This module deliberately does not download or install packages. A valid SHA-256
in an unsigned remote manifest is not an authenticity guarantee; installation
must remain disabled until the caller verifies a trusted signature.
"""
from __future__ import annotations

import platform as host_platform
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse


class RuntimeManifestError(ValueError):
    """A runtime package manifest is malformed or violates policy."""


def _optional_https_metadata_url(value: Any, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value or value != value.strip():
        raise RuntimeManifestError(f"{field} must be a non-empty HTTPS URL")
    try:
        parsed = urlparse(value)
        port = parsed.port
    except ValueError as exc:
        raise RuntimeManifestError(f"{field} must be a non-empty HTTPS URL") from exc
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or port not in (None, 443)
    ):
        raise RuntimeManifestError(f"{field} must be a non-empty HTTPS URL")
    return value


@dataclass(frozen=True, slots=True)
class PlatformTarget:
    """Exact install target for an OS/CPU/backend/ABI family.

    Hardware product names and generation numbers are intentionally excluded:
    compatible devices such as Apple Silicon M1 through M4 share the same
    target when their upstream package and dependency ABI is identical.
    """

    os_name: str
    architecture: str
    backend: str = "cpu"
    abi: str = "generic"

    def __post_init__(self) -> None:
        os_name = self.os_name.strip().lower()
        architecture = self.architecture.strip().lower()
        backend = self.backend.strip().lower()
        abi = self.abi.strip().lower()
        if os_name not in {"windows", "darwin", "linux"}:
            raise ValueError("unsupported runtime operating system")
        if architecture not in {"x86_64", "arm64"}:
            raise ValueError("unsupported runtime architecture")
        if backend not in {"cpu", "metal", "cuda", "vulkan"}:
            raise ValueError("unsupported runtime backend")
        if not abi or len(abi) > 64 or any(not (c.isalnum() or c in "._+-") for c in abi):
            raise ValueError("invalid runtime ABI identifier")
        if backend == "metal" and os_name != "darwin":
            raise ValueError("Metal backend is supported only on macOS targets")
        if backend == "cuda" and os_name not in {"linux", "windows"}:
            raise ValueError("CUDA backend is supported only on Linux and Windows targets")
        object.__setattr__(self, "os_name", os_name)
        object.__setattr__(self, "architecture", architecture)
        object.__setattr__(self, "backend", backend)
        object.__setattr__(self, "abi", abi)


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
    backend: str = "cpu"
    abi: str = "generic"
    license_id: str | None = None
    source_url: str | None = None
    provenance_url: str | None = None
    source_revision: str | None = None

    @property
    def target(self) -> PlatformTarget:
        return PlatformTarget(self.os_name, self.architecture, self.backend, self.abi)

    @property
    def has_review_metadata(self) -> bool:
        """Whether signed manifest metadata has enough fields for human review."""
        return all((self.license_id, self.source_url, self.provenance_url, self.source_revision))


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
    ) -> RuntimePackageManifest:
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
        seen: set[tuple[str, str, str, str, str, str]] = set()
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
            backend = item.get("backend", "cpu")
            abi = item.get("abi", "generic")
            if not all(isinstance(value, str) and value.strip() for value in
                       (runtime_id, version, os_name, architecture, url, digest, backend, abi)):
                raise RuntimeManifestError("required package fields are missing or invalid")
            try:
                target = PlatformTarget(os_name, architecture, backend, abi)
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
            key = (runtime_id.strip(), version.strip(), target.os_name, target.architecture, target.backend, target.abi)
            if key in seen:
                raise RuntimeManifestError("duplicate runtime package target/version")
            seen.add(key)
            minimum = item.get("minimum_app_version")
            if minimum is not None and (not isinstance(minimum, str) or not minimum.strip()):
                raise RuntimeManifestError("minimum_app_version must be a non-empty string")
            license_id = item.get("license_id")
            source_revision = item.get("source_revision")
            for field, value in (("license_id", license_id), ("source_revision", source_revision)):
                if value is not None and (
                    not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > 256
                ):
                    raise RuntimeManifestError(f"{field} must be a trimmed non-empty string")
            source_url = _optional_https_metadata_url(item.get("source_url"), "source_url")
            provenance_url = _optional_https_metadata_url(item.get("provenance_url"), "provenance_url")
            packages.append(RuntimePackage(
                runtime_id=runtime_id.strip(),
                version=version.strip(),
                os_name=target.os_name,
                architecture=target.architecture,
                url=url,
                sha256=digest.lower(),
                size_bytes=size,
                minimum_app_version=minimum.strip() if isinstance(minimum, str) else None,
                backend=target.backend,
                abi=target.abi,
                license_id=license_id,
                source_url=source_url,
                provenance_url=provenance_url,
                source_revision=source_revision,
            ))
        return cls(schema_version=1, packages=tuple(packages))

    def select(self, runtime_id: str, target: PlatformTarget) -> RuntimePackage | None:
        matches = [
            package for package in self.packages
            if package.runtime_id == runtime_id
            and package.os_name == target.os_name
            and package.architecture == target.architecture
            and package.backend == target.backend
            and package.abi == target.abi
        ]
        if not matches:
            return None
        # Version ordering is intentionally not guessed; manifests must provide
        # at most one candidate per exact runtime target until a version policy exists.
        if len(matches) != 1:
            raise RuntimeManifestError("manifest contains ambiguous versions for runtime target")
        return matches[0]


class PlatformCapabilityDetector:
    """Normalize host OS/architecture without guessing accelerator or ABI."""

    @staticmethod
    def detect_host() -> PlatformTarget:
        """Detect the current host OS and CPU architecture; default to CPU/generic.

        Accelerator backends and ABI labels are never inferred from OS/CPU alone.
        Metal requires the explicit macOS probe. CUDA requires a Linux x86_64
        profile containing NVIDIA device memory and driver facts from the
        SystemProfiler's fixed-path, root-owned nvidia-smi probe.
        """
        return PlatformCapabilityDetector.detect(
            system=host_platform.system(), machine=host_platform.machine()
        )

    @staticmethod
    def detect_profile(
        profile: object,
        *,
        backend: str | None = None,
        abi: str | None = None,
        metal_supported: bool | None = None,
    ) -> PlatformTarget:
        """Build a reusable host-family target from measured facts.

        Device model/generation is deliberately not part of target selection.
        Metal requires the explicit platform-owned macOS probe. CUDA requires
        Linux x86_64 plus the SystemProfiler's root-owned nvidia-smi report of
        NVIDIA device memory and driver version; OS or GPU name alone is not
        evidence. The ABI label is a MYAGENT package contract, not a claim
        about arbitrary third-party binary compatibility.
        """
        system = getattr(profile, "os_name", None)
        machine = getattr(profile, "architecture", None)
        if not isinstance(system, str) or not isinstance(machine, str):
            raise TypeError("invalid system profile for runtime target")
        normalized_os = system.strip().lower()
        normalized_machine = machine.strip().lower()
        if backend is None:
            accelerator = getattr(profile, "accelerator", None)
            accelerator_memory = getattr(profile, "accelerator_memory_bytes", None)
            explicit_nvidia = (
                isinstance(accelerator, str)
                and accelerator.strip().casefold().startswith("nvidia ")
                and "(driver " in accelerator.casefold()
                and accelerator.strip().endswith(")")
                and isinstance(accelerator_memory, int)
                and not isinstance(accelerator_memory, bool)
                and accelerator_memory > 0
            )
            if (
                normalized_os in {"darwin", "macos"}
                and normalized_machine in {"arm64", "aarch64"}
                and metal_supported is True
            ):
                backend = "metal"
            elif (
                normalized_os == "linux"
                and normalized_machine in {"x86_64", "amd64"}
                and explicit_nvidia
            ):
                backend = "cuda"
            else:
                backend = "cpu"
        if abi is None:
            abi = "macos-arm64" if backend == "metal" else "generic"
        return PlatformCapabilityDetector.detect(
            system=system, machine=machine, backend=backend, abi=abi
        )

    @staticmethod
    def detect(
        *, system: str, machine: str, backend: str = "cpu", abi: str = "generic"
    ) -> PlatformTarget:
        normalized_os = system.strip().lower()
        os_map = {"windows": "windows", "darwin": "darwin", "macos": "darwin", "linux": "linux"}
        normalized_machine = machine.strip().lower()
        arch_map = {
            "amd64": "x86_64", "x86_64": "x86_64", "x64": "x86_64",
            "aarch64": "arm64", "arm64": "arm64",
        }
        if normalized_os not in os_map:
            raise ValueError("unsupported runtime operating system")
        if normalized_machine not in arch_map:
            raise ValueError("unsupported runtime architecture")
        return PlatformTarget(os_map[normalized_os], arch_map[normalized_machine], backend, abi)
