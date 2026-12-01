"""Versioned, offline-first contract for a transferable Diffusers release bundle.

This module validates manifest metadata only. It does not read archives, hash
wheel bytes, fetch package metadata, establish publisher trust, or install code.
Archive/member and byte verification belong to the builder/installer boundaries.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import compatible_tags, cpython_tags, mac_platforms
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version

DIFFUSERS_OFFLINE_BUNDLE_SCHEMA = "myagent.diffusers-offline-release.v1"
DIFFUSERS_OFFLINE_BUNDLE_FORMAT_VERSION = 1
DIFFUSERS_OFFLINE_BUNDLE_LAYOUT = (
    "manifest.json",
    "requirements.lock.txt",
    "wheels/",
)
DIFFUSERS_OFFLINE_TARGET = {
    "os": "darwin",
    "architecture": "arm64",
    "backend": "metal",
    "macos_min_version": "15.0",
}
DIFFUSERS_OFFLINE_PYTHON = {
    "implementation": "cpython",
    "version": "3.14",
    "abi": "cp314",
}
DIFFUSERS_OFFLINE_ROOTS = {
    "torch": "2.15.0",
    "diffusers": "0.43.0",
    "transformers": "5.24.1",
    "accelerate": "1.16.0",
}
MAX_OFFLINE_BUNDLE_WHEELS = 128
MAX_OFFLINE_BUNDLE_WHEEL_BYTES = 256 * 1024 * 1024
MAX_OFFLINE_BUNDLE_TOTAL_BYTES = 1024 * 1024 * 1024
MAX_OFFLINE_LOCK_BYTES = 8 * 1024 * 1024
MAX_OFFLINE_REQUIREMENTS = 256
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_MACOS_VERSION = re.compile(r"^(?:1[5-9]|[2-9][0-9])\.\d{1,2}$")


class DiffusersOfflineBundleContractError(ValueError):
    """An offline Diffusers release manifest is invalid or incompatible."""


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_manifest_duplicate_json_key"
            )
        result[key] = value
    return result


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def _target_tags() -> set[str]:
    python_version = tuple(int(part) for part in DIFFUSERS_OFFLINE_PYTHON["version"].split("."))
    platforms = set(mac_platforms(version=(15, 0), arch="arm64"))
    interpreter = DIFFUSERS_OFFLINE_PYTHON["abi"]
    tags = set(cpython_tags(
        python_version=python_version,
        abis=[interpreter],
        platforms=platforms,
    ))
    tags.update(compatible_tags(
        python_version=python_version,
        interpreter=interpreter,
        platforms=platforms,
    ))
    return {str(tag) for tag in tags}


@dataclass(frozen=True, slots=True)
class DiffusersOfflineWheel:
    project: str
    version: str
    filename: str
    size_bytes: int
    sha256: str
    tags: tuple[str, ...]
    requires_python: str | None
    requires_dist: tuple[str, ...]

    @classmethod
    def from_mapping(cls, value: object) -> DiffusersOfflineWheel:
        required = {
            "project", "version", "filename", "size_bytes", "sha256",
            "tags", "requires_python", "requires_dist",
        }
        if not isinstance(value, dict) or set(value) != required:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_fields_invalid"
            )
        project = value["project"]
        version = value["version"]
        filename = value["filename"]
        size = value["size_bytes"]
        digest = value["sha256"]
        tags = value["tags"]
        requires_python = value["requires_python"]
        requires_dist = value["requires_dist"]
        if (
            not isinstance(project, str)
            or not project
            or len(project) > 128
            or canonicalize_name(project) != project
            or not isinstance(version, str)
            or not version
            or len(version) > 128
            or not isinstance(filename, str)
            or not filename
            or len(filename) > 255
            or "/" in filename
            or "\\" in filename
            or filename in {".", ".."}
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= MAX_OFFLINE_BUNDLE_WHEEL_BYTES
            or not isinstance(digest, str)
            or not _SHA256.fullmatch(digest)
            or not isinstance(tags, list)
            or not tags
            or len(tags) > 64
            or any(not isinstance(tag, str) or not tag or len(tag) > 128 for tag in tags)
            or len(set(tags)) != len(tags)
            or tags != sorted(tags)
            or (
                requires_python is not None
                and (
                    not isinstance(requires_python, str)
                    or not requires_python
                    or len(requires_python) > 256
                )
            )
            or not isinstance(requires_dist, list)
            or len(requires_dist) > MAX_OFFLINE_REQUIREMENTS
            or any(
                not isinstance(item, str) or not item or len(item) > 512
                for item in requires_dist
            )
        ):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_invalid"
            )
        try:
            wheel_name, wheel_version, _build, parsed_tags = parse_wheel_filename(filename)
            parsed_version = Version(version)
            if requires_python is not None:
                SpecifierSet(requires_python)
        except (InvalidVersion, ValueError) as exc:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_identity_invalid"
            ) from exc
        if (
            canonicalize_name(str(wheel_name)) != project
            or wheel_version != parsed_version
            or set(tags) != {str(tag) for tag in parsed_tags}
            or not parsed_tags.intersection(
                {tag for tag in parsed_tags if str(tag) in _target_tags()}
            )
        ):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_identity_or_tag_mismatch"
            )
        if requires_python is not None and not SpecifierSet(requires_python).contains(
            Version("3.14.0"), prereleases=True
        ):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_python_requirement_mismatch"
            )
        return cls(
            project=project,
            version=version,
            filename=filename,
            size_bytes=size,
            sha256=digest,
            tags=tuple(tags),
            requires_python=requires_python,
            requires_dist=tuple(requires_dist),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "project": self.project,
            "version": self.version,
            "filename": self.filename,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "tags": list(self.tags),
            "requires_python": self.requires_python,
            "requires_dist": list(self.requires_dist),
        }


@dataclass(frozen=True, slots=True)
class DiffusersOfflineReleaseManifest:
    wheels: tuple[DiffusersOfflineWheel, ...]
    lock_filename: str
    lock_size_bytes: int
    lock_sha256: str
    bundle_fingerprint: str

    @classmethod
    def from_json(cls, payload: str | bytes) -> DiffusersOfflineReleaseManifest:
        if isinstance(payload, bytes):
            try:
                payload = payload.decode("utf-8", errors="strict")
            except UnicodeError as exc:
                raise DiffusersOfflineBundleContractError(
                    "diffusers_offline_manifest_encoding_invalid"
                ) from exc
        if not isinstance(payload, str) or len(payload.encode("utf-8")) > 2 * 1024 * 1024:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_manifest_size_invalid"
            )
        try:
            value = json.loads(
                payload,
                object_pairs_hook=_unique_object,
                parse_constant=lambda _item: (_ for _ in ()).throw(
                    ValueError("non_finite_json")
                ),
            )
        except DiffusersOfflineBundleContractError:
            raise
        except (json.JSONDecodeError, ValueError, TypeError, RecursionError) as exc:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_manifest_json_invalid"
            ) from exc
        return cls.from_mapping(value)

    @classmethod
    def from_mapping(cls, value: object) -> DiffusersOfflineReleaseManifest:
        required = {
            "schema", "bundle_format_version", "runtime_id", "target",
            "python", "roots", "lock", "wheels", "bundle_fingerprint",
        }
        if not isinstance(value, dict) or set(value) != required:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_manifest_fields_invalid"
            )
        if (
            value.get("schema") != DIFFUSERS_OFFLINE_BUNDLE_SCHEMA
            or value.get("bundle_format_version") != DIFFUSERS_OFFLINE_BUNDLE_FORMAT_VERSION
            or isinstance(value.get("bundle_format_version"), bool)
            or value.get("runtime_id") != "diffusers"
            or value.get("target") != DIFFUSERS_OFFLINE_TARGET
            or value.get("python") != DIFFUSERS_OFFLINE_PYTHON
            or value.get("roots") != DIFFUSERS_OFFLINE_ROOTS
        ):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_manifest_target_or_schema_unsupported"
            )
        lock = value["lock"]
        if (
            not isinstance(lock, dict)
            or set(lock) != {"filename", "size_bytes", "sha256"}
            or lock.get("filename") != "requirements.lock.txt"
            or isinstance(lock.get("size_bytes"), bool)
            or not isinstance(lock.get("size_bytes"), int)
            or not 1 <= lock["size_bytes"] <= MAX_OFFLINE_LOCK_BYTES
            or not isinstance(lock.get("sha256"), str)
            or not _SHA256.fullmatch(lock["sha256"])
        ):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_lock_identity_invalid"
            )
        raw_wheels = value["wheels"]
        if (
            not isinstance(raw_wheels, list)
            or not 1 <= len(raw_wheels) <= MAX_OFFLINE_BUNDLE_WHEELS
        ):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_count_invalid"
            )
        wheels = tuple(DiffusersOfflineWheel.from_mapping(item) for item in raw_wheels)
        names = [wheel.project for wheel in wheels]
        filenames = [wheel.filename for wheel in wheels]
        if len(set(names)) != len(names):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_distribution_duplicate"
            )
        if len(set(filenames)) != len(filenames):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_filename_duplicate"
            )
        if names != sorted(names):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheel_inventory_not_canonical"
            )
        total_bytes = sum(wheel.size_bytes for wheel in wheels)
        if total_bytes > MAX_OFFLINE_BUNDLE_TOTAL_BYTES:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_wheelhouse_size_limit"
            )
        by_name = {wheel.project: wheel for wheel in wheels}
        for root, expected_version in DIFFUSERS_OFFLINE_ROOTS.items():
            item = by_name.get(root)
            if item is None or item.version != expected_version:
                raise DiffusersOfflineBundleContractError(
                    "diffusers_offline_root_package_missing_or_mismatched"
                )
        environment = default_environment()
        environment.update({
            "implementation_name": "cpython",
            "implementation_version": "3.14.0",
            "python_full_version": "3.14.0",
            "python_version": "3.14",
            "sys_platform": "darwin",
            "platform_system": "Darwin",
            "platform_machine": "arm64",
            "os_name": "posix",
        })
        edges: dict[str, set[str]] = {name: set() for name in by_name}
        for name, wheel in by_name.items():
            for raw in wheel.requires_dist:
                try:
                    requirement = Requirement(raw)
                except (InvalidVersion, ValueError) as exc:
                    raise DiffusersOfflineBundleContractError(
                        "diffusers_offline_requirement_invalid"
                    ) from exc
                if requirement.marker is not None and not requirement.marker.evaluate(environment):
                    continue
                if requirement.url or requirement.extras:
                    raise DiffusersOfflineBundleContractError(
                        "diffusers_offline_requirement_form_unsupported"
                    )
                dependency_name = canonicalize_name(requirement.name)
                dependency = by_name.get(dependency_name)
                if dependency is None:
                    raise DiffusersOfflineBundleContractError(
                        "diffusers_offline_dependency_missing"
                    )
                if requirement.specifier and not requirement.specifier.contains(
                    Version(dependency.version), prereleases=True
                ):
                    raise DiffusersOfflineBundleContractError(
                        "diffusers_offline_dependency_version_mismatch"
                    )
                edges[name].add(dependency_name)
        reachable: set[str] = set()
        pending = list(DIFFUSERS_OFFLINE_ROOTS)
        while pending:
            name = pending.pop()
            if name in reachable:
                continue
            reachable.add(name)
            pending.extend(edges[name] - reachable)
        if reachable != set(by_name):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_unreferenced_distribution"
            )
        fingerprint = value["bundle_fingerprint"]
        if not isinstance(fingerprint, str) or not _SHA256.fullmatch(fingerprint):
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_bundle_fingerprint_invalid"
            )
        canonical = dict(value)
        canonical.pop("bundle_fingerprint")
        expected_fingerprint = hashlib.sha256(_canonical_json(canonical)).hexdigest()
        if fingerprint != expected_fingerprint:
            raise DiffusersOfflineBundleContractError(
                "diffusers_offline_bundle_fingerprint_mismatch"
            )
        return cls(
            wheels=wheels,
            lock_filename=lock["filename"],
            lock_size_bytes=lock["size_bytes"],
            lock_sha256=lock["sha256"],
            bundle_fingerprint=fingerprint,
        )

    @classmethod
    def build_mapping(
        cls,
        *,
        wheels: list[dict[str, Any]],
        lock_size_bytes: int,
        lock_sha256: str,
    ) -> dict[str, object]:
        """Build a canonical manifest mapping and calculate its fingerprint."""
        value: dict[str, object] = {
            "schema": DIFFUSERS_OFFLINE_BUNDLE_SCHEMA,
            "bundle_format_version": DIFFUSERS_OFFLINE_BUNDLE_FORMAT_VERSION,
            "runtime_id": "diffusers",
            "target": dict(DIFFUSERS_OFFLINE_TARGET),
            "python": dict(DIFFUSERS_OFFLINE_PYTHON),
            "roots": dict(DIFFUSERS_OFFLINE_ROOTS),
            "lock": {
                "filename": "requirements.lock.txt",
                "size_bytes": lock_size_bytes,
                "sha256": lock_sha256,
            },
            "wheels": sorted(wheels, key=lambda item: item.get("project", "")),
        }
        value["bundle_fingerprint"] = hashlib.sha256(_canonical_json(value)).hexdigest()
        return value

    def candidate_identity(self) -> dict[str, object]:
        """Return a local, deterministic identity; this does not authorize install."""
        packages = [
            {
                "project": wheel.project,
                "version": wheel.version,
                "filename": wheel.filename,
                "size_bytes": wheel.size_bytes,
                "sha256": wheel.sha256,
            }
            for wheel in self.wheels
        ]
        identity = {
            "schema": "myagent.diffusers-offline-candidate.v1",
            "runtime_id": "diffusers",
            "target": dict(DIFFUSERS_OFFLINE_TARGET),
            "python": dict(DIFFUSERS_OFFLINE_PYTHON),
            "bundle_fingerprint": self.bundle_fingerprint,
            "packages": packages,
        }
        identity["candidate_fingerprint"] = hashlib.sha256(
            _canonical_json(identity)
        ).hexdigest()
        return identity

    def to_mapping(self) -> dict[str, object]:
        return {
            "schema": DIFFUSERS_OFFLINE_BUNDLE_SCHEMA,
            "bundle_format_version": DIFFUSERS_OFFLINE_BUNDLE_FORMAT_VERSION,
            "runtime_id": "diffusers",
            "target": dict(DIFFUSERS_OFFLINE_TARGET),
            "python": dict(DIFFUSERS_OFFLINE_PYTHON),
            "roots": dict(DIFFUSERS_OFFLINE_ROOTS),
            "lock": {
                "filename": self.lock_filename,
                "size_bytes": self.lock_size_bytes,
                "sha256": self.lock_sha256,
            },
            "wheels": [wheel.to_dict() for wheel in self.wheels],
            "bundle_fingerprint": self.bundle_fingerprint,
        }
