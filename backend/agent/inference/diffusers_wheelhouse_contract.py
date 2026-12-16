"""Immutable, fail-closed contract for an offline Diffusers Python wheelhouse.

This module validates a resolver-produced dependency graph. It does not fetch
wheel bytes, establish publisher trust, create environments, or install packages.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import compatible_tags, cpython_tags, mac_platforms
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version

DIFFUSERS_WHEELHOUSE_ROOTS = {
    "torch": "2.15.0",
    "diffusers": "0.43.0",
    "transformers": "5.24.1",
    "accelerate": "1.16.0",
}
MAX_WHEELHOUSE_PACKAGES = 128
MAX_WHEELHOUSE_BYTES = 1024 * 1024 * 1024
MAX_WHEEL_BYTES = 256 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_PYTHON_VERSION = re.compile(r"^3\.(?:11|12|13|14)$")


class DiffusersWheelhouseContractError(ValueError):
    """The proposed offline wheelhouse is incomplete or unsafe."""


@dataclass(frozen=True, slots=True)
class DiffusersWheelhousePackage:
    project: str
    version: str
    filename: str
    url: str
    size_bytes: int
    sha256: str
    requires_python: str | None
    requires_dist: tuple[str, ...]

    @classmethod
    def from_mapping(cls, value: object) -> DiffusersWheelhousePackage:
        if not isinstance(value, dict):
            raise DiffusersWheelhouseContractError("wheelhouse_package_invalid")
        required = {
            "project", "version", "filename", "url", "size_bytes",
            "sha256", "requires_python", "requires_dist",
        }
        if set(value) != required:
            raise DiffusersWheelhouseContractError("wheelhouse_package_fields_invalid")
        project = value["project"]
        version = value["version"]
        filename = value["filename"]
        url = value["url"]
        size = value["size_bytes"]
        digest = value["sha256"]
        requires_python = value["requires_python"]
        requires_dist = value["requires_dist"]
        if (
            not isinstance(project, str) or not project or len(project) > 128
            or canonicalize_name(project) != project
            or not isinstance(version, str) or not version or len(version) > 128
            or not isinstance(filename, str) or not filename or len(filename) > 255
            or not isinstance(url, str) or len(url) > 2048
            or isinstance(size, bool) or not isinstance(size, int)
            or not 1 <= size <= MAX_WHEEL_BYTES
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or (
                requires_python is not None
                and (
                    not isinstance(requires_python, str)
                    or not requires_python
                    or len(requires_python) > 256
                )
            )
            or not isinstance(requires_dist, list) or len(requires_dist) > 256
            or any(not isinstance(item, str) or not item or len(item) > 512 for item in requires_dist)
        ):
            raise DiffusersWheelhouseContractError("wheelhouse_package_invalid")
        try:
            parsed_url = urlsplit(url)
            port = parsed_url.port
            wheel_name, wheel_version, _build, _tags = parse_wheel_filename(filename)
            parsed_version = Version(version)
        except (ValueError, InvalidVersion) as exc:
            raise DiffusersWheelhouseContractError("wheelhouse_package_invalid") from exc
        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != "files.pythonhosted.org"
            or parsed_url.username is not None
            or parsed_url.password is not None
            or port not in (None, 443)
            or not parsed_url.path.startswith("/packages/")
            or parsed_url.path.rsplit("/", 1)[-1] != filename
            or parsed_url.query or parsed_url.fragment
            or canonicalize_name(str(wheel_name)) != project
            or wheel_version != parsed_version
        ):
            raise DiffusersWheelhouseContractError("wheelhouse_artifact_identity_invalid")
        return cls(
            project=project,
            version=version,
            filename=filename,
            url=url,
            size_bytes=size,
            sha256=digest,
            requires_python=requires_python,
            requires_dist=tuple(requires_dist),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "project": self.project,
            "version": self.version,
            "filename": self.filename,
            "url": self.url,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "requires_python": self.requires_python,
            "requires_dist": list(self.requires_dist),
            "digest_source": "pypi_release_metadata_unverified",
        }


@dataclass(frozen=True, slots=True)
class DiffusersWheelhouseContract:
    python_version: str
    packages: tuple[DiffusersWheelhousePackage, ...]
    dependency_closure_complete: bool
    wheelhouse_fingerprint: str

    @classmethod
    def validate(
        cls,
        *,
        python_version: str,
        packages: tuple[DiffusersWheelhousePackage, ...],
    ) -> DiffusersWheelhouseContract:
        if not isinstance(python_version, str) or not _PYTHON_VERSION.fullmatch(python_version):
            raise DiffusersWheelhouseContractError("wheelhouse_python_version_unsupported")
        if not isinstance(packages, tuple) or not 1 <= len(packages) <= MAX_WHEELHOUSE_PACKAGES:
            raise DiffusersWheelhouseContractError("wheelhouse_package_count_invalid")

        by_name: dict[str, DiffusersWheelhousePackage] = {}
        total_bytes = 0
        platform_tags = set(mac_platforms(version=(14, 0), arch="arm64"))
        interpreter = f"cp{python_version.replace('.', '')}"
        target_tags = set(cpython_tags(
            python_version=tuple(int(part) for part in python_version.split(".")),
            abis=[interpreter],
            platforms=platform_tags,
        ))
        target_tags.update(compatible_tags(
            python_version=tuple(int(part) for part in python_version.split(".")),
            interpreter=interpreter,
            platforms=platform_tags,
        ))
        environment = default_environment()
        environment.update({
            "implementation_name": "cpython",
            "implementation_version": f"{python_version}.0",
            "python_full_version": f"{python_version}.0",
            "python_version": python_version,
            "sys_platform": "darwin",
            "platform_system": "Darwin",
            "platform_machine": "arm64",
            "os_name": "posix",
        })

        for package in packages:
            if not isinstance(package, DiffusersWheelhousePackage):
                raise DiffusersWheelhouseContractError("wheelhouse_package_invalid")
            name = canonicalize_name(package.project)
            if name in by_name:
                raise DiffusersWheelhouseContractError("wheelhouse_package_duplicate")
            try:
                _name, _version, _build, wheel_tags = parse_wheel_filename(package.filename)
                python_requirement_matches = (
                    package.requires_python is None
                    or SpecifierSet(package.requires_python).contains(
                        Version(f"{python_version}.0"), prereleases=True
                    )
                )
            except (InvalidVersion, ValueError) as exc:
                raise DiffusersWheelhouseContractError("wheelhouse_metadata_invalid") from exc
            if not python_requirement_matches:
                raise DiffusersWheelhouseContractError("wheelhouse_python_requirement_mismatch")
            if not wheel_tags.intersection(target_tags):
                raise DiffusersWheelhouseContractError("wheelhouse_wheel_tag_incompatible")
            by_name[name] = package
            total_bytes += package.size_bytes
            if total_bytes > MAX_WHEELHOUSE_BYTES:
                raise DiffusersWheelhouseContractError("wheelhouse_total_size_limit")

        for root, expected_version in DIFFUSERS_WHEELHOUSE_ROOTS.items():
            package = by_name.get(root)
            if package is None or package.version != expected_version:
                raise DiffusersWheelhouseContractError("wheelhouse_root_package_missing_or_mismatched")

        required_edges: dict[str, set[str]] = {name: set() for name in by_name}
        for name, package in by_name.items():
            for raw_requirement in package.requires_dist:
                try:
                    requirement = Requirement(raw_requirement)
                except (InvalidVersion, ValueError) as exc:
                    raise DiffusersWheelhouseContractError("wheelhouse_requirement_invalid") from exc
                # Ignore requirements guarded by inactive extras before checking
                # forms that are unsupported for the selected base installation.
                if requirement.marker is not None and not requirement.marker.evaluate(environment):
                    continue
                if requirement.url or requirement.extras:
                    raise DiffusersWheelhouseContractError("wheelhouse_requirement_form_unsupported")
                dependency_name = canonicalize_name(requirement.name)
                dependency = by_name.get(dependency_name)
                if dependency is None:
                    raise DiffusersWheelhouseContractError("wheelhouse_dependency_missing")
                if requirement.specifier and not requirement.specifier.contains(
                    Version(dependency.version), prereleases=True
                ):
                    raise DiffusersWheelhouseContractError("wheelhouse_dependency_version_mismatch")
                required_edges[name].add(dependency_name)

        reachable: set[str] = set()
        pending = list(DIFFUSERS_WHEELHOUSE_ROOTS)
        while pending:
            name = pending.pop()
            if name in reachable:
                continue
            reachable.add(name)
            pending.extend(required_edges[name] - reachable)
        if reachable != set(by_name):
            raise DiffusersWheelhouseContractError("wheelhouse_contains_unreferenced_package")

        canonical = {
            "schema": "myagent.diffusers-wheelhouse.v1",
            "target": {"os": "darwin", "architecture": "arm64", "backend": "metal"},
            "python_implementation": "cpython",
            "python_version": python_version,
            "roots": dict(sorted(DIFFUSERS_WHEELHOUSE_ROOTS.items())),
            "packages": [by_name[name].to_dict() for name in sorted(by_name)],
            "dependency_edges": {
                name: sorted(required_edges[name]) for name in sorted(required_edges)
            },
        }
        encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        fingerprint = hashlib.sha256(encoded).hexdigest()
        return cls(
            python_version=python_version,
            packages=tuple(by_name[name] for name in sorted(by_name)),
            dependency_closure_complete=True,
            wheelhouse_fingerprint=fingerprint,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": "myagent.diffusers-wheelhouse.v1",
            "runtime_id": "diffusers",
            "target": {"os": "darwin", "architecture": "arm64", "backend": "metal"},
            "python_implementation": "cpython",
            "python_version": self.python_version,
            "packages": [package.to_dict() for package in self.packages],
            "dependency_closure_complete": self.dependency_closure_complete,
            "wheelhouse_fingerprint": self.wheelhouse_fingerprint,
            "trust_status": "pypi_release_metadata_only",
            "installable": False,
            "installation_status": "not_installed",
        }
