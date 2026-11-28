"""Read-only OpenVINO package update checks against official PyPI metadata."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version


OPENVINO_PYPI_PROJECTS = (
    "openvino",
    "openvino-genai",
    "openvino-tokenizers",
)
_MAX_METADATA_BYTES = 2 * 1024 * 1024
_MAX_RELEASE_FILES = 512


class OpenVinoPyPiUpdateError(RuntimeError):
    """Official PyPI update metadata is unavailable or malformed."""


@dataclass(frozen=True, slots=True)
class OpenVinoPackageUpdate:
    project: str
    installed_version: str | None
    latest_version: str
    latest_release_date: str | None
    update_available: bool | None
    comparison_status: str

    def to_dict(self) -> dict[str, object]:
        return {
            "project": self.project,
            "installed_version": self.installed_version,
            "latest_version": self.latest_version,
            "latest_release_date": self.latest_release_date,
            "update_available": self.update_available,
            "comparison_status": self.comparison_status,
        }


class OpenVinoPyPiUpdateChecker:
    """Compare managed installed versions with the latest stable PyPI versions."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 15.0,
        max_metadata_bytes: int = _MAX_METADATA_BYTES,
    ) -> None:
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 0 < timeout_seconds <= 60
        ):
            raise ValueError("openvino_pypi_update_timeout_invalid")
        if (
            isinstance(max_metadata_bytes, bool)
            or not isinstance(max_metadata_bytes, int)
            or not 1 <= max_metadata_bytes <= _MAX_METADATA_BYTES
        ):
            raise ValueError("openvino_pypi_update_metadata_limit_invalid")
        self._client = client
        self._timeout = float(timeout_seconds)
        self._max_metadata_bytes = max_metadata_bytes

    async def check(
        self,
        *,
        installed_versions: dict[str, str | None],
    ) -> dict[str, object]:
        if not isinstance(installed_versions, dict) or set(installed_versions) != set(
            OPENVINO_PYPI_PROJECTS
        ):
            raise ValueError("openvino_pypi_installed_versions_invalid")
        if any(
            value is not None
            and (
                not isinstance(value, str)
                or not value
                or value != value.strip()
                or len(value) > 128
            )
            for value in installed_versions.values()
        ):
            raise ValueError("openvino_pypi_installed_version_invalid")

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
            trust_env=False,
            headers={
                "Accept": "application/json",
                "User-Agent": "MYAGENT-OpenVINO-PyPI-Update-Checker",
            },
        )
        try:
            async with asyncio.timeout(60):
                packages = []
                for project in OPENVINO_PYPI_PROJECTS:
                    metadata = await self._fetch_project(client, project)
                    latest_version, release_date = self._latest_release(metadata, project)
                    installed_version = installed_versions[project]
                    available: bool | None = None
                    status = "installed_version_unknown"
                    if installed_version is not None:
                        try:
                            installed = Version(installed_version)
                        except InvalidVersion:
                            status = "installed_version_invalid"
                        else:
                            available = Version(latest_version) > installed
                            status = "update_available" if available else "up_to_date"
                    packages.append(OpenVinoPackageUpdate(
                        project=project,
                        installed_version=installed_version,
                        latest_version=latest_version,
                        latest_release_date=release_date,
                        update_available=available,
                        comparison_status=status,
                    ))
        except TimeoutError as exc:
            raise OpenVinoPyPiUpdateError("openvino_pypi_update_check_timeout") from exc
        finally:
            if owns_client:
                await client.aclose()

        flags = [item.update_available for item in packages]
        overall: bool | None
        if any(flag is True for flag in flags):
            overall = True
        elif all(flag is False for flag in flags):
            overall = False
        else:
            overall = None
        return {
            "schema": "myagent.openvino-pypi-update-check.v1",
            "source": "pypi.org",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "update_available": overall,
            "packages": [item.to_dict() for item in packages],
            "policy": {
                "read_only": True,
                "release_date_is_informational": True,
                "version_ordering": "pep440",
                "downloaded": False,
                "installed": False,
                "activated": False,
            },
        }

    async def _fetch_project(
        self,
        client: httpx.AsyncClient,
        project: str,
    ) -> dict[str, object]:
        url = f"https://pypi.org/pypi/{project}/json"
        try:
            async with client.stream("GET", url) as response:
                if (
                    response.status_code != 200
                    or str(response.url) != url
                    or response.history
                ):
                    raise OpenVinoPyPiUpdateError(
                        "openvino_pypi_update_metadata_unavailable"
                    )
                length = response.headers.get("Content-Length")
                if length is not None and (
                    not length.isdigit() or int(length) > self._max_metadata_bytes
                ):
                    raise OpenVinoPyPiUpdateError(
                        "openvino_pypi_update_metadata_size_limit"
                    )
                chunks: list[bytes] = []
                received = 0
                async for chunk in response.aiter_bytes():
                    received += len(chunk)
                    if received > self._max_metadata_bytes:
                        raise OpenVinoPyPiUpdateError(
                            "openvino_pypi_update_metadata_size_limit"
                        )
                    chunks.append(chunk)
            payload = json.loads(
                b"".join(chunks).decode("utf-8", errors="strict"),
                object_pairs_hook=self._reject_duplicate_keys,
            )
        except OpenVinoPyPiUpdateError:
            raise
        except (
            httpx.HTTPError,
            UnicodeError,
            json.JSONDecodeError,
            ValueError,
            TypeError,
            RecursionError,
        ) as exc:
            raise OpenVinoPyPiUpdateError(
                "openvino_pypi_update_metadata_invalid"
            ) from exc
        if not isinstance(payload, dict):
            raise OpenVinoPyPiUpdateError("openvino_pypi_update_metadata_invalid")
        return payload

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_pypi_metadata_key")
            result[key] = value
        return result

    @staticmethod
    def _latest_release(
        payload: dict[str, object],
        project: str,
    ) -> tuple[str, str | None]:
        info = payload.get("info")
        urls = payload.get("urls")
        if (
            not isinstance(info, dict)
            or not isinstance(info.get("name"), str)
            or canonicalize_name(info["name"]) != project
            or not isinstance(info.get("version"), str)
            or not isinstance(urls, list)
            or len(urls) > _MAX_RELEASE_FILES
        ):
            raise OpenVinoPyPiUpdateError("openvino_pypi_update_release_invalid")
        try:
            version = Version(info["version"])
        except InvalidVersion as exc:
            raise OpenVinoPyPiUpdateError(
                "openvino_pypi_update_version_invalid"
            ) from exc
        if version.is_prerelease or version.is_devrelease:
            raise OpenVinoPyPiUpdateError(
                "openvino_pypi_update_stable_release_missing"
            )

        timestamps: list[datetime] = []
        for item in urls:
            if not isinstance(item, dict):
                continue
            raw = item.get("upload_time_iso_8601")
            if not isinstance(raw, str):
                continue
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                continue
            if parsed.tzinfo is not None and parsed.utcoffset() is not None:
                timestamps.append(parsed.astimezone(timezone.utc))
        release_date = min(timestamps).isoformat() if timestamps else None
        return str(version), release_date
