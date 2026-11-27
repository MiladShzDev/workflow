"""Read-only, pinned PyPI wheel resolution for OpenVINO GenAI on macOS arm64.

PyPI metadata is treated as untrusted release metadata. This module deliberately
does not download, install, or authorize any package and does not claim that the
three listed wheels form a complete transitive dependency closure.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx

OPENVINO_PYPI_VERSIONS = {
    "openvino": "2026.4.1",
    "openvino-genai": "2026.4.1.0",
    "openvino-tokenizers": "2026.4.1.0",
}
_SUPPORTED_PYTHON = frozenset({"3.11", "3.12", "3.13", "3.14"})
_MAX_METADATA_BYTES = 2 * 1024 * 1024
_MAX_WHEEL_BYTES = 256 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_FILENAME = re.compile(r"^[A-Za-z0-9_.+-]{1,256}$")


class OpenVinoPyPiResolutionError(RuntimeError):
    """Pinned OpenVINO PyPI release metadata is invalid or unavailable."""


@dataclass(frozen=True, slots=True)
class OpenVinoPyPiWheel:
    project: str
    version: str
    filename: str
    url: str
    size_bytes: int
    sha256: str
    requires_python: str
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
            "digest_source": "pypi_release_metadata",
        }


@dataclass(frozen=True, slots=True)
class OpenVinoPyPiReleaseSet:
    python_version: str
    wheels: tuple[OpenVinoPyPiWheel, ...]

    @property
    def trust_status(self) -> str:
        return "pypi_release_metadata_only"

    @property
    def installable(self) -> bool:
        return False

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": "myagent.openvino-pypi-release-set.v1",
            "runtime_id": "openvino",
            "target": {
                "os": "darwin",
                "architecture": "arm64",
                "backend": "cpu",
            },
            "python_implementation": "cpython",
            "python_version": self.python_version,
            "packages": [wheel.to_dict() for wheel in self.wheels],
            "trust_status": self.trust_status,
            "installable": False,
            "dependency_closure_complete": False,
            "installation_status": "not_installed",
        }


class OpenVinoPyPiReleaseResolver:
    """Resolve exact official PyPI wheels; never performs package installation."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 20.0,
        max_metadata_bytes: int = _MAX_METADATA_BYTES,
    ) -> None:
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0 < timeout_seconds <= 120:
            raise ValueError("openvino_pypi_timeout_invalid")
        if isinstance(max_metadata_bytes, bool) or not isinstance(max_metadata_bytes, int) or not 1 <= max_metadata_bytes <= _MAX_METADATA_BYTES:
            raise ValueError("openvino_pypi_metadata_limit_invalid")
        self._client = client
        self._timeout = float(timeout_seconds)
        self._max_metadata_bytes = max_metadata_bytes

    async def resolve(
        self,
        *,
        os_name: str,
        architecture: str,
        python_version: str,
    ) -> OpenVinoPyPiReleaseSet:
        if (os_name, architecture) != ("darwin", "arm64"):
            raise OpenVinoPyPiResolutionError("openvino_pypi_target_unsupported")
        if python_version not in _SUPPORTED_PYTHON:
            raise OpenVinoPyPiResolutionError("openvino_pypi_python_version_unsupported")

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
            trust_env=False,
            headers={"Accept": "application/json", "User-Agent": "MYAGENT-OpenVINO-PyPI-Resolver"},
        )
        try:
            wheels = []
            for project, version in (
                ("openvino", OPENVINO_PYPI_VERSIONS["openvino"]),
                ("openvino-tokenizers", OPENVINO_PYPI_VERSIONS["openvino-tokenizers"]),
                ("openvino-genai", OPENVINO_PYPI_VERSIONS["openvino-genai"]),
            ):
                wheels.append(await self._resolve_wheel(
                    client, project=project, version=version, python_version=python_version
                ))
            return OpenVinoPyPiReleaseSet(python_version, tuple(wheels))
        finally:
            if owns_client:
                await client.aclose()

    async def _resolve_wheel(
        self,
        client: httpx.AsyncClient,
        *,
        project: str,
        version: str,
        python_version: str,
    ) -> OpenVinoPyPiWheel:
        url = f"https://pypi.org/pypi/{project}/{version}/json"
        try:
            async with client.stream("GET", url) as response:
                if response.status_code != 200 or str(response.url) != url or response.history:
                    raise OpenVinoPyPiResolutionError("openvino_pypi_metadata_unavailable")
                declared_length = response.headers.get("Content-Length")
                if declared_length is not None and (
                    not declared_length.isdigit() or int(declared_length) > self._max_metadata_bytes
                ):
                    raise OpenVinoPyPiResolutionError("openvino_pypi_metadata_size_limit")
                chunks: list[bytes] = []
                received = 0
                async for chunk in response.aiter_bytes():
                    received += len(chunk)
                    if received > self._max_metadata_bytes:
                        raise OpenVinoPyPiResolutionError("openvino_pypi_metadata_size_limit")
                    chunks.append(chunk)
            payload = json.loads(
                b"".join(chunks).decode("utf-8", errors="strict"),
                object_pairs_hook=self._reject_duplicate_keys,
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("non_finite_json")),
            )
        except OpenVinoPyPiResolutionError:
            raise
        except (httpx.HTTPError, UnicodeError, json.JSONDecodeError, ValueError, TypeError, RecursionError) as exc:
            raise OpenVinoPyPiResolutionError("openvino_pypi_metadata_invalid") from exc

        if not isinstance(payload, dict):
            raise OpenVinoPyPiResolutionError("openvino_pypi_metadata_invalid")
        info = payload.get("info")
        files = payload.get("urls")
        if (
            not isinstance(info, dict)
            or info.get("name") != project
            or info.get("version") != version
            or not isinstance(info.get("requires_python"), str)
            or not info["requires_python"]
            or len(info["requires_python"]) > 256
            or not isinstance(info.get("requires_dist", []), list)
            or len(info.get("requires_dist", [])) > 256
            or any(not isinstance(item, str) or not item or len(item) > 512 for item in info.get("requires_dist", []))
            or not isinstance(files, list)
            or len(files) > 512
        ):
            raise OpenVinoPyPiResolutionError("openvino_pypi_release_identity_invalid")

        compact = python_version.replace(".", "")
        expected_suffix = (
            f"-cp{compact}-cp{compact}-macosx_11_0_arm64.whl"
            if project in {"openvino", "openvino-genai"}
            else "-py3-none-macosx_11_0_arm64.whl"
        )
        prefix = {
            "openvino": "openvino-2026.4.1-",
            "openvino-genai": "openvino_genai-2026.4.1.0-",
            "openvino-tokenizers": "openvino_tokenizers-2026.4.1.0",
        }[project]
        matches = []
        for item in files:
            if not isinstance(item, dict):
                continue
            filename = item.get("filename")
            if (
                not isinstance(filename, str)
                or not _FILENAME.fullmatch(filename)
                or not filename.startswith(prefix)
                or not filename.endswith(expected_suffix)
                or item.get("packagetype") != "bdist_wheel"
                or item.get("yanked") is True
            ):
                continue
            matches.append(item)
        if len(matches) != 1:
            raise OpenVinoPyPiResolutionError(
                "openvino_pypi_wheel_not_found" if not matches else "openvino_pypi_wheel_ambiguous"
            )

        item = matches[0]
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
            or parsed.path.rsplit("/", 1)[-1] != item["filename"]
            or parsed.query
            or parsed.fragment
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
            or not isinstance(digests, dict)
            or not isinstance(digests.get("sha256"), str)
            or not _SHA256.fullmatch(digests["sha256"])
        ):
            raise OpenVinoPyPiResolutionError("openvino_pypi_wheel_metadata_invalid")

        return OpenVinoPyPiWheel(
            project=project,
            version=version,
            filename=item["filename"],
            url=download_url,
            size_bytes=size,
            sha256=digests["sha256"],
            requires_python=info["requires_python"],
            requires_dist=tuple(info.get("requires_dist", [])),
        )

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_json_key")
            result[key] = value
        return result
