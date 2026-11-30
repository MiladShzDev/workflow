"""Read-only, bounded PyPI wheel resolution for Diffusers on macOS arm64.

PyPI metadata is untrusted release metadata. This module does not download,
install, or authorize packages; its complete dependency graph remains metadata-
only and is not evidence of publisher trust or downloaded-byte integrity.
"""
from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx
from packaging.markers import default_environment
from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.tags import compatible_tags, cpython_tags, mac_platforms
from packaging.utils import (
    InvalidWheelFilename,
    canonicalize_name,
    parse_wheel_filename,
)
from packaging.version import InvalidVersion, Version

from agent.inference.diffusers_wheelhouse_contract import (
    DiffusersWheelhouseContract,
    DiffusersWheelhouseContractError,
    DiffusersWheelhousePackage,
)

DIFFUSERS_PYPI_VERSIONS = {
    "torch": "2.15.0",
    "diffusers": "0.43.0",
    "transformers": "5.24.1",
    "accelerate": "1.16.0",
}
_SUPPORTED_PYTHON = frozenset({"3.11", "3.12", "3.13", "3.14"})
_MAX_METADATA_BYTES = 8 * 1024 * 1024
_MAX_SIMPLE_INDEX_METADATA_BYTES = 16 * 1024 * 1024
_MAX_WHEEL_BYTES = 256 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_MAX_DEPENDENCY_PACKAGES = 128
_MAX_METADATA_REQUESTS = 512
_MAX_RELEASE_CANDIDATES = 32
_MAX_RELEASE_VERSIONS = 2048
_MAX_SIMPLE_INDEX_FILES = 16384
_MAX_DEPENDENCY_RESOLUTION_SECONDS = 120



def _compatible_wheel_tag_ranks(python_version: str) -> dict[object, int]:
    """Return deterministic macOS arm64 wheel-tag preference for one CPython."""
    platforms = list(mac_platforms(version=(14, 0), arch="arm64"))
    python_tuple = tuple(int(part) for part in python_version.split("."))
    interpreter = f"cp{python_version.replace('.', '')}"
    ordered_tags = list(
        cpython_tags(
            python_version=python_tuple,
            abis=[interpreter],
            platforms=platforms,
        )
    )
    ordered_tags.extend(
        compatible_tags(
            python_version=python_tuple,
            interpreter=interpreter,
            platforms=platforms,
        )
    )
    return {tag: index for index, tag in enumerate(ordered_tags)}


class DiffusersPyPiResolutionError(RuntimeError):
    """Pinned Diffusers PyPI release metadata is invalid or unavailable."""

    def __init__(
        self,
        code: str,
        *,
        project: str | None = None,
        observed_bytes: int | None = None,
        limit_bytes: int | None = None,
    ) -> None:
        super().__init__(code)
        self.project = project
        self.observed_bytes = observed_bytes
        self.limit_bytes = limit_bytes


@dataclass(frozen=True, slots=True)
class DiffusersPyPiWheel:
    project: str
    version: str
    filename: str
    url: str
    size_bytes: int
    sha256: str
    requires_python: str | None
    requires_dist: tuple[str, ...]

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
class DiffusersPyPiReleaseSet:
    python_version: str
    wheels: tuple[DiffusersPyPiWheel, ...]
    wheelhouse_fingerprint: str

    @property
    def trust_status(self) -> str:
        return "pypi_release_metadata_only"

    @property
    def installable(self) -> bool:
        return False

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": "myagent.diffusers-pypi-release-set.v1",
            "runtime_id": "diffusers",
            "target": {
                "os": "darwin",
                "architecture": "arm64",
                "backend": "metal",
            },
            "python_implementation": "cpython",
            "python_version": self.python_version,
            "packages": [wheel.to_dict() for wheel in self.wheels],
            "wheelhouse_fingerprint": self.wheelhouse_fingerprint,
            "trust_status": self.trust_status,
            "installable": False,
            "dependency_closure_complete": True,
            "installation_status": "not_installed",
        }


class DiffusersPyPiReleaseResolver:
    """Resolve exact official PyPI wheels; never performs package installation."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 20.0,
        max_metadata_bytes: int = _MAX_METADATA_BYTES,
        max_simple_index_metadata_bytes: int = _MAX_SIMPLE_INDEX_METADATA_BYTES,
    ) -> None:
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0 < timeout_seconds <= 120:
            raise ValueError("diffusers_pypi_timeout_invalid")
        if isinstance(max_metadata_bytes, bool) or not isinstance(max_metadata_bytes, int) or not 1 <= max_metadata_bytes <= _MAX_METADATA_BYTES:
            raise ValueError("diffusers_pypi_metadata_limit_invalid")
        if (
            isinstance(max_simple_index_metadata_bytes, bool)
            or not isinstance(max_simple_index_metadata_bytes, int)
            or not 1 <= max_simple_index_metadata_bytes <= _MAX_SIMPLE_INDEX_METADATA_BYTES
        ):
            raise ValueError("diffusers_pypi_simple_index_metadata_limit_invalid")
        self._client = client
        self._timeout = float(timeout_seconds)
        self._max_metadata_bytes = max_metadata_bytes
        self._max_simple_index_metadata_bytes = max_simple_index_metadata_bytes

    async def resolve(
        self,
        *,
        os_name: str,
        architecture: str,
        python_version: str,
        python_implementation: str = "cpython",
    ) -> DiffusersPyPiReleaseSet:
        if python_implementation != "cpython":
            raise DiffusersPyPiResolutionError(
                "diffusers_pypi_python_implementation_unsupported"
            )
        if (os_name, architecture) != ("darwin", "arm64"):
            raise DiffusersPyPiResolutionError("diffusers_pypi_target_unsupported")
        if python_version not in _SUPPORTED_PYTHON:
            raise DiffusersPyPiResolutionError("diffusers_pypi_python_version_unsupported")

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
            trust_env=False,
            headers={"Accept": "application/json", "User-Agent": "MYAGENT-Diffusers-PyPI-Resolver"},
        )
        try:
            root_wheels: list[DiffusersPyPiWheel] = []
            for project, version in DIFFUSERS_PYPI_VERSIONS.items():
                root_wheels.append(await self._resolve_wheel(
                    client, project=project, version=version, python_version=python_version
                ))
            try:
                async with asyncio.timeout(_MAX_DEPENDENCY_RESOLUTION_SECONDS):
                    wheels = await self._resolve_dependency_closure(
                        client, roots=tuple(root_wheels), python_version=python_version
                    )
            except TimeoutError as exc:
                raise DiffusersPyPiResolutionError(
                    "diffusers_pypi_dependency_resolution_timeout"
                ) from exc
            try:
                contract = DiffusersWheelhouseContract.validate(
                    python_version=python_version,
                    packages=tuple(
                        DiffusersWheelhousePackage.from_mapping({
                            "project": wheel.project,
                            "version": wheel.version,
                            "filename": wheel.filename,
                            "url": wheel.url,
                            "size_bytes": wheel.size_bytes,
                            "sha256": wheel.sha256,
                            "requires_python": wheel.requires_python,
                            "requires_dist": list(wheel.requires_dist),
                        })
                        for wheel in wheels
                    ),
                )
            except DiffusersWheelhouseContractError as exc:
                raise DiffusersPyPiResolutionError(
                    "diffusers_pypi_wheelhouse_contract_invalid"
                ) from exc
            return DiffusersPyPiReleaseSet(
                python_version, wheels, contract.wheelhouse_fingerprint
            )
        finally:
            if owns_client:
                await client.aclose()

    async def _resolve_dependency_closure(
        self,
        client: httpx.AsyncClient,
        *,
        roots: tuple[DiffusersPyPiWheel, ...],
        python_version: str,
    ) -> tuple[DiffusersPyPiWheel, ...]:
        """Resolve active PEP 508 dependencies from pinned roots, failing closed.

        Uses a bounded deterministic highest-compatible candidate policy. It
        does not backtrack: a later constraint conflict rejects the resolution.
        """
        selected = {canonicalize_name(item.project): item for item in roots}
        constraints: dict[str, list[str]] = {}
        pending: set[str] = set()
        request_count = [len(roots)]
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

        def add_requirements(package: DiffusersPyPiWheel) -> None:
            for raw in package.requires_dist:
                try:
                    requirement = Requirement(raw)
                except (InvalidRequirement, ValueError) as exc:
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_requirement_invalid"
                    ) from exc
                # Evaluate environment markers before rejecting unsupported
                # requirement forms. Optional extras are inactive for this base install.
                if requirement.marker is not None and not requirement.marker.evaluate(environment):
                    continue
                if requirement.url or requirement.extras:
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_requirement_form_unsupported"
                    )
                name = canonicalize_name(requirement.name)
                constraints.setdefault(name, []).append(str(requirement.specifier))
                pending.add(name)
                existing = selected.get(name)
                if existing is not None and not self._matches_constraints(
                    existing.version, constraints[name]
                ):
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_dependency_version_conflict"
                    )

        for root in roots:
            add_requirements(root)

        while pending:
            unresolved = sorted(pending.difference(selected))
            if not unresolved:
                break
            if len(selected) >= _MAX_DEPENDENCY_PACKAGES:
                raise DiffusersPyPiResolutionError(
                    "diffusers_pypi_dependency_package_limit"
                )
            name = unresolved[0]
            dependency = await self._resolve_dependency(
                client,
                project=name,
                constraints=tuple(constraints.get(name, [])),
                python_version=python_version,
                request_count=request_count,
            )
            selected[name] = dependency
            add_requirements(dependency)
            pending.discard(name)

        for name, package in selected.items():
            if name in constraints and not self._matches_constraints(
                package.version, constraints[name]
            ):
                raise DiffusersPyPiResolutionError(
                    "diffusers_pypi_dependency_version_conflict"
                )
        if pending.difference(selected):
            raise DiffusersPyPiResolutionError(
                "diffusers_pypi_dependency_closure_incomplete"
            )
        root_names = {canonicalize_name(root.project) for root in roots}
        return (*roots, *(selected[name] for name in sorted(set(selected).difference(root_names))))

    @staticmethod
    def _matches_constraints(version: str, constraints: list[str]) -> bool:
        try:
            parsed = Version(version)
            return all(
                not specifier or SpecifierSet(specifier).contains(parsed, prereleases=True)
                for specifier in constraints
            )
        except (InvalidVersion, InvalidSpecifier) as exc:
            raise DiffusersPyPiResolutionError(
                "diffusers_pypi_dependency_constraint_invalid"
            ) from exc

    async def _fetch_json(
        self, client: httpx.AsyncClient, *, url: str,
        accept: str = "application/json",
        size_limit_code: str = "diffusers_pypi_metadata_size_limit",
        diagnostic_project: str | None = None,
        max_response_bytes: int | None = None,
    ) -> dict[str, object]:
        response_limit = (
            self._max_metadata_bytes
            if max_response_bytes is None
            else max_response_bytes
        )
        if (
            isinstance(response_limit, bool)
            or not isinstance(response_limit, int)
            or not 1 <= response_limit <= _MAX_SIMPLE_INDEX_METADATA_BYTES
        ):
            raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_limit_invalid")
        try:
            async with client.stream("GET", url, headers={"Accept": accept}) as response:
                if response.status_code != 200 or str(response.url) != url or response.history:
                    raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_unavailable")
                declared_length = response.headers.get("Content-Length")
                if declared_length is not None and (
                    not declared_length.isdigit()
                    or int(declared_length) > response_limit
                ):
                    raise DiffusersPyPiResolutionError(
                        size_limit_code,
                        project=diagnostic_project,
                        observed_bytes=(
                            int(declared_length)
                            if declared_length.isdigit()
                            else None
                        ),
                        limit_bytes=response_limit,
                    )
                chunks: list[bytes] = []
                received = 0
                async for chunk in response.aiter_bytes():
                    received += len(chunk)
                    if received > response_limit:
                        raise DiffusersPyPiResolutionError(
                            size_limit_code,
                            project=diagnostic_project,
                            observed_bytes=received,
                            limit_bytes=response_limit,
                        )
                    chunks.append(chunk)
            payload = json.loads(
                b"".join(chunks).decode("utf-8", errors="strict"),
                object_pairs_hook=self._reject_duplicate_keys,
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("non_finite_json")),
            )
        except DiffusersPyPiResolutionError:
            raise
        except (
            httpx.HTTPError, UnicodeError, json.JSONDecodeError,
            ValueError, TypeError, RecursionError,
        ) as exc:
            raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_invalid") from exc
        if not isinstance(payload, dict):
            raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_invalid")
        return payload

    async def _resolve_dependency(
        self,
        client: httpx.AsyncClient,
        *,
        project: str,
        constraints: tuple[str, ...],
        python_version: str,
        request_count: list[int],
    ) -> DiffusersPyPiWheel:
        request_count[0] += 1
        if request_count[0] > _MAX_METADATA_REQUESTS:
            raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_request_limit")
        # The project-level PyPI JSON endpoint returns the complete release
        # history, which grows without bound for popular projects (for example
        # transformers). Use the bounded PEP 691 Simple API to enumerate wheel
        # versions, then fetch metadata only for the bounded candidate releases.
        index = await self._fetch_json(
            client,
            url=f"https://pypi.org/simple/{project}/",
            accept="application/vnd.pypi.simple.v1+json",
            size_limit_code="diffusers_pypi_simple_index_metadata_size_limit",
            diagnostic_project=project,
            max_response_bytes=self._max_simple_index_metadata_bytes,
        )
        index_name = index.get("name")
        files = index.get("files")
        if (
            not isinstance(index_name, str)
            or canonicalize_name(index_name) != project
            or not isinstance(files, list)
            or len(files) > _MAX_SIMPLE_INDEX_FILES
        ):
            raise DiffusersPyPiResolutionError("diffusers_pypi_project_index_invalid")
        try:
            specifiers = tuple(SpecifierSet(value) for value in constraints if value)
        except (InvalidSpecifier, TypeError) as exc:
            raise DiffusersPyPiResolutionError(
                "diffusers_pypi_dependency_constraint_invalid"
            ) from exc

        candidates: set[Version] = set()
        for item in files:
            if not isinstance(item, dict):
                continue
            filename = item.get("filename")
            if (
                not isinstance(filename, str)
                or item.get("yanked", False) is not False
            ):
                continue
            try:
                wheel_name, candidate, _build, _tags = parse_wheel_filename(filename)
            except (InvalidWheelFilename, ValueError):
                continue
            if (
                canonicalize_name(str(wheel_name)) != project
                or candidate.is_prerelease
                or candidate.is_devrelease
            ):
                continue
            if all(
                specifier.contains(candidate, prereleases=False)
                for specifier in specifiers
            ):
                candidates.add(candidate)
        versions = sorted(candidates, reverse=True)
        if len(versions) > _MAX_RELEASE_VERSIONS:
            raise DiffusersPyPiResolutionError("diffusers_pypi_project_index_invalid")
        tried = 0
        for version in versions:
            if tried >= _MAX_RELEASE_CANDIDATES:
                break
            tried += 1
            request_count[0] += 1
            if request_count[0] > _MAX_METADATA_REQUESTS:
                raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_request_limit")
            metadata = await self._fetch_json(
                client,
                url=f"https://pypi.org/pypi/{project}/{version}/json",
                size_limit_code="diffusers_pypi_dependency_release_metadata_size_limit",
            )
            try:
                wheel = self._select_dependency_wheel(
                    metadata, project=project, version=str(version),
                    python_version=python_version,
                )
            except DiffusersPyPiResolutionError as exc:
                if str(exc) == "diffusers_pypi_wheel_not_found":
                    continue
                raise
            if self._matches_constraints(wheel.version, list(constraints)):
                return wheel
        raise DiffusersPyPiResolutionError(
            "diffusers_pypi_dependency_candidate_unavailable"
        )

    def _select_dependency_wheel(
        self,
        payload: dict[str, object],
        *,
        project: str,
        version: str,
        python_version: str,
    ) -> DiffusersPyPiWheel:
        info = payload.get("info")
        files = payload.get("urls")
        if (
            not isinstance(info, dict)
            or not isinstance(info.get("name"), str)
            or canonicalize_name(info["name"]) != project
            or info.get("version") != version
            or (
                info.get("requires_python") is not None
                and (
                    not isinstance(info["requires_python"], str)
                    or not info["requires_python"]
                    or len(info["requires_python"]) > 256
                )
            )
            or ("requires_dist" not in info or (info["requires_dist"] is not None and not isinstance(info["requires_dist"], list)))
            or (info["requires_dist"] is not None and len(info["requires_dist"]) > 256)
            or any(
                not isinstance(item, str) or not item or len(item) > 512
                for item in (info["requires_dist"] or [])
            )
            or not isinstance(files, list)
            or len(files) > 512
        ):
            raise DiffusersPyPiResolutionError("diffusers_pypi_release_identity_invalid")
        if info.get("requires_python") is not None:
            try:
                if not SpecifierSet(info["requires_python"]).contains(
                    Version(f"{python_version}.0"), prereleases=True
                ):
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_python_requirement_mismatch"
                    )
            except (InvalidSpecifier, InvalidVersion) as exc:
                raise DiffusersPyPiResolutionError(
                    "diffusers_pypi_python_requirement_invalid"
                ) from exc

        tag_rank = _compatible_wheel_tag_ranks(python_version)
        matches: list[tuple[int, dict[str, object], str | None]] = []
        for item in files:
            if not isinstance(item, dict):
                continue
            filename = item.get("filename")
            if (
                not isinstance(filename, str)
                or item.get("packagetype") != "bdist_wheel"
                or item.get("yanked") is not False
            ):
                continue
            try:
                wheel_name, wheel_version, _build, wheel_tags = parse_wheel_filename(filename)
            except (InvalidWheelFilename, ValueError):
                continue
            if (
                canonicalize_name(str(wheel_name)) != project
                or wheel_version != Version(version)
            ):
                continue
            file_requires_python = item.get("requires_python")
            if file_requires_python is None:
                file_requires_python = info.get("requires_python")
            if file_requires_python is not None:
                if (
                    not isinstance(file_requires_python, str)
                    or not file_requires_python
                    or len(file_requires_python) > 256
                ):
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_wheel_python_metadata_invalid"
                    )
                try:
                    if not SpecifierSet(file_requires_python).contains(
                        Version(f"{python_version}.0"), prereleases=True
                    ):
                        continue
                except (InvalidSpecifier, InvalidVersion) as exc:
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_wheel_python_metadata_invalid"
                    ) from exc
            ranks = [tag_rank[tag] for tag in wheel_tags if tag in tag_rank]
            if ranks:
                matches.append((min(ranks), item, file_requires_python))
        if not matches:
            raise DiffusersPyPiResolutionError("diffusers_pypi_wheel_not_found")
        best_rank = min(rank for rank, _item, _requires_python in matches)
        best = [
            (item, requires_python)
            for rank, item, requires_python in matches
            if rank == best_rank
        ]
        if len(best) != 1:
            raise DiffusersPyPiResolutionError("diffusers_pypi_wheel_ambiguous")
        item, selected_requires_python = best[0]
        filename = item["filename"]
        download_url = item.get("url")
        size = item.get("size")
        digests = item.get("digests")
        parsed = urlsplit(download_url) if isinstance(download_url, str) else None
        if (
            parsed is None
            or parsed.scheme != "https"
            or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
            or not parsed.path.startswith("/packages/")
            or parsed.path.rsplit("/", 1)[-1] != filename
            or parsed.query or parsed.fragment
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
            or not isinstance(digests, dict)
            or not isinstance(digests.get("sha256"), str)
            or not _SHA256.fullmatch(digests["sha256"])
        ):
            raise DiffusersPyPiResolutionError("diffusers_pypi_wheel_metadata_invalid")
        return DiffusersPyPiWheel(
            project=project, version=version, filename=filename, url=download_url,
            size_bytes=size, sha256=digests["sha256"],
            requires_python=selected_requires_python,
            requires_dist=tuple(info["requires_dist"] or []),
        )

    async def _resolve_wheel(
        self,
        client: httpx.AsyncClient,
        *,
        project: str,
        version: str,
        python_version: str,
    ) -> DiffusersPyPiWheel:
        url = f"https://pypi.org/pypi/{project}/{version}/json"
        try:
            async with client.stream("GET", url) as response:
                if response.status_code != 200 or str(response.url) != url or response.history:
                    raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_unavailable")
                declared_length = response.headers.get("Content-Length")
                if declared_length is not None and (
                    not declared_length.isdigit() or int(declared_length) > self._max_metadata_bytes
                ):
                    raise DiffusersPyPiResolutionError("diffusers_pypi_root_release_metadata_size_limit")
                chunks: list[bytes] = []
                received = 0
                async for chunk in response.aiter_bytes():
                    received += len(chunk)
                    if received > self._max_metadata_bytes:
                        raise DiffusersPyPiResolutionError("diffusers_pypi_root_release_metadata_size_limit")
                    chunks.append(chunk)
            payload = json.loads(
                b"".join(chunks).decode("utf-8", errors="strict"),
                object_pairs_hook=self._reject_duplicate_keys,
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("non_finite_json")),
            )
        except DiffusersPyPiResolutionError:
            raise
        except (httpx.HTTPError, UnicodeError, json.JSONDecodeError, ValueError, TypeError, RecursionError) as exc:
            raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_invalid") from exc

        if not isinstance(payload, dict):
            raise DiffusersPyPiResolutionError("diffusers_pypi_metadata_invalid")
        info = payload.get("info")
        files = payload.get("urls")
        if (
            not isinstance(info, dict)
            or not isinstance(info.get("name"), str)
            or canonicalize_name(info["name"]) != canonicalize_name(project)
            or info.get("version") != version
            or (
                info.get("requires_python") is not None
                and (
                    not isinstance(info["requires_python"], str)
                    or not info["requires_python"]
                    or len(info["requires_python"]) > 256
                )
            )
            or (
                "requires_dist" not in info
                or (info["requires_dist"] is not None and not isinstance(info["requires_dist"], list))
            )
            or (info["requires_dist"] is not None and len(info["requires_dist"]) > 256)
            or any(
                not isinstance(item, str) or not item or len(item) > 512
                for item in (info["requires_dist"] or [])
            )
            or not isinstance(files, list)
            or len(files) > 512
        ):
            raise DiffusersPyPiResolutionError("diffusers_pypi_release_identity_invalid")

        if info.get("requires_python") is not None:
            try:
                if not SpecifierSet(info["requires_python"]).contains(
                    Version(f"{python_version}.0"), prereleases=True
                ):
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_python_requirement_mismatch"
                    )
            except (InvalidSpecifier, InvalidVersion) as exc:
                raise DiffusersPyPiResolutionError(
                    "diffusers_pypi_python_requirement_invalid"
                ) from exc

        tag_rank = _compatible_wheel_tag_ranks(python_version)
        matches: list[tuple[int, dict[str, object], str | None]] = []
        for item in files:
            if not isinstance(item, dict):
                continue
            filename = item.get("filename")
            if (
                not isinstance(filename, str)
                or item.get("packagetype") != "bdist_wheel"
                or item.get("yanked") is not False
            ):
                continue
            try:
                wheel_name, wheel_version, _build, wheel_tags = parse_wheel_filename(filename)
            except (InvalidWheelFilename, ValueError):
                continue
            if (
                canonicalize_name(str(wheel_name)) != canonicalize_name(project)
                or wheel_version != Version(version)
            ):
                continue
            file_requires_python = item.get("requires_python")
            if file_requires_python is None:
                file_requires_python = info.get("requires_python")
            if file_requires_python is not None:
                if (
                    not isinstance(file_requires_python, str)
                    or not file_requires_python
                    or len(file_requires_python) > 256
                ):
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_wheel_python_metadata_invalid"
                    )
                try:
                    if not SpecifierSet(file_requires_python).contains(
                        Version(f"{python_version}.0"), prereleases=True
                    ):
                        continue
                except (InvalidSpecifier, InvalidVersion) as exc:
                    raise DiffusersPyPiResolutionError(
                        "diffusers_pypi_wheel_python_metadata_invalid"
                    ) from exc
            ranks = [tag_rank[tag] for tag in wheel_tags if tag in tag_rank]
            if ranks:
                matches.append((min(ranks), item, file_requires_python))
        if not matches:
            raise DiffusersPyPiResolutionError("diffusers_pypi_wheel_not_found")
        best_rank = min(rank for rank, _item, _requires_python in matches)
        best = [
            (item, requires_python)
            for rank, item, requires_python in matches
            if rank == best_rank
        ]
        if len(best) != 1:
            raise DiffusersPyPiResolutionError("diffusers_pypi_wheel_ambiguous")
        item, selected_requires_python = best[0]
        filename = item["filename"]
        download_url = item.get("url")
        size = item.get("size")
        digests = item.get("digests")
        parsed = urlsplit(download_url) if isinstance(download_url, str) else None
        if (
            parsed is None
            or parsed.scheme != "https"
            or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
            or not parsed.path.startswith("/packages/")
            or parsed.path.rsplit("/", 1)[-1] != filename
            or parsed.query
            or parsed.fragment
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
            or not isinstance(digests, dict)
            or not isinstance(digests.get("sha256"), str)
            or not _SHA256.fullmatch(digests["sha256"])
        ):
            raise DiffusersPyPiResolutionError("diffusers_pypi_wheel_metadata_invalid")

        return DiffusersPyPiWheel(
            project=canonicalize_name(project),
            version=version,
            filename=filename,
            url=download_url,
            size_bytes=size,
            sha256=digests["sha256"],
            requires_python=selected_requires_python,
            requires_dist=tuple(info["requires_dist"] or []),
        )

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_json_key")
            result[key] = value
        return result
