"""Read-only discovery of upstream inference runtime projects.

Upstream discovery is deliberately separate from the signed UMRMP catalog:
discovering a repository never authorizes download, installation or execution.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

_GITHUB_API = "https://api.github.com"
_QUERY_PATTERN = re.compile(r"^[^\x00-\x1f]{0,100}$")
_CATALOG_PATH = Path(__file__).with_name("runtime_discovery_catalog.json")


def _load_official_projects() -> tuple[dict[str, Any], ...]:
    try:
        raw = _CATALOG_PATH.read_bytes()
        if len(raw) > 128 * 1024:
            raise ValueError("catalog_too_large")
        catalog = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError("runtime_discovery_catalog_invalid") from exc
    if (
        not isinstance(catalog, dict)
        or catalog.get("schema_version") != 1
        or catalog.get("catalog_id") != "myagent.native-runtime-discovery"
        or catalog.get("distribution_policy") != "native_host_packages_only"
    ):
        raise RuntimeError("runtime_discovery_catalog_policy_rejected")
    sources = catalog.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 100:
        raise RuntimeError("runtime_discovery_catalog_invalid")
    projects: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source in sources:
        if not isinstance(source, dict):
            raise TypeError("runtime_discovery_catalog_invalid")
        repository = source.get("repository")
        if (
            not isinstance(repository, str)
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", repository)
            or repository.casefold() in seen
            or not isinstance(source.get("name"), str)
            or not source["name"].strip()
            or not isinstance(source.get("vendor"), str)
            or not source["vendor"].strip()
            or not isinstance(source.get("description"), str)
            or not isinstance(source.get("formats"), list)
            or not all(isinstance(item, str) and item for item in source["formats"])
            or not isinstance(source.get("tasks"), list)
            or not all(isinstance(item, str) and item for item in source["tasks"])
        ):
            raise RuntimeError("runtime_discovery_catalog_invalid")
        seen.add(repository.casefold())
        projects.append({
            "repository": repository,
            "name": source["name"],
            "vendor": source["vendor"],
            "description": source["description"],
            "formats": list(source["formats"]),
            "tasks": list(source["tasks"]),
        })
    return tuple(projects)


_OFFICIAL_PROJECTS = _load_official_projects()
_OFFICIAL_BY_REPOSITORY = {
    item["repository"].casefold(): item for item in _OFFICIAL_PROJECTS
}


class RuntimeDiscoveryError(RuntimeError):
    """An upstream discovery source could not be queried safely."""


@dataclass(frozen=True)
class RuntimeDiscoveryResult:
    results: tuple[dict[str, Any], ...]
    source_status: dict[str, str]


class RuntimeDiscoveryService:
    """Search official upstream project identities and public GitHub repositories."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 8.0,
    ) -> None:
        if timeout_seconds <= 0 or timeout_seconds > 20:
            raise ValueError("runtime_discovery_timeout_invalid")
        self._client = client
        self._timeout = timeout_seconds

    @staticmethod
    def _validate_query(query: str, limit: int) -> str:
        if (
            not isinstance(query, str)
            or not _QUERY_PATTERN.fullmatch(query)
            or len(query.strip()) > 100
            or not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit < 1
            or limit > 50
        ):
            raise ValueError("runtime_discovery_query_invalid")
        return query.strip()

    @staticmethod
    def _official_result(project: dict[str, Any]) -> dict[str, Any]:
        repository = project["repository"]
        return {
            "runtime_id": f"github:{repository.casefold()}",
            "name": project["name"],
            "vendor": project["vendor"],
            "description": project["description"],
            "source": "github",
            "source_label": "Official upstream repository",
            "source_url": f"https://github.com/{repository}",
            "repository": repository,
            "source_verified": True,
            "verification_basis": "exact_official_repository_allowlist",
            "acquisition_supported": repository in {"ggml-org/llama.cpp", "leejet/stable-diffusion.cpp"},
            "formats": list(project["formats"]),
            "tasks": list(project["tasks"]),
            "version": None,
            "installable": False,
            "installability_reason_code": "RUNTIME_MANAGED_INSTALL_ADAPTER_NOT_REGISTERED",
            "compatibility": "not_assessed",
            "archived": False,
        }

    @staticmethod
    def _community_result(item: dict[str, Any]) -> dict[str, Any] | None:
        repository = item.get("full_name")
        html_url = item.get("html_url")
        if (
            not isinstance(repository, str)
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", repository)
            or not isinstance(html_url, str)
            or html_url != f"https://github.com/{repository}"
        ):
            return None
        official = _OFFICIAL_BY_REPOSITORY.get(repository.casefold())
        if official is not None:
            result = RuntimeDiscoveryService._official_result(official)
            result["stars"] = item.get("stargazers_count") if isinstance(item.get("stargazers_count"), int) else None
            result["language"] = item.get("language") if isinstance(item.get("language"), str) else None
            result["archived"] = item.get("archived") is True
            return result
        owner = item.get("owner")
        owner_name = owner.get("login") if isinstance(owner, dict) else None
        return {
            "runtime_id": f"github:{repository.casefold()}",
            "name": repository.rsplit("/", 1)[-1],
            "vendor": owner_name if isinstance(owner_name, str) else "Unknown publisher",
            "description": item.get("description") if isinstance(item.get("description"), str) else "",
            "source": "github",
            "source_label": "Community repository — publisher not verified",
            "source_url": html_url,
            "repository": repository,
            "source_verified": False,
            "verification_basis": "not_verified",
            "formats": [],
            "tasks": [],
            "version": None,
            "installable": False,
            "installability_reason_code": "UPSTREAM_PUBLISHER_NOT_VERIFIED",
            "compatibility": "not_assessed",
            "stars": item.get("stargazers_count") if isinstance(item.get("stargazers_count"), int) else None,
            "language": item.get("language") if isinstance(item.get("language"), str) else None,
            "archived": item.get("archived") is True,
        }

    async def search(self, query: str = "", *, limit: int = 50) -> RuntimeDiscoveryResult:
        normalized = self._validate_query(query, limit)
        results: dict[str, dict[str, Any]] = {}
        needle = normalized.casefold()
        for project in _OFFICIAL_PROJECTS:
            result = self._official_result(project)
            searchable = " ".join(
                (
                    project["repository"],
                    project["name"],
                    project["vendor"],
                    project["description"],
                    *project["formats"],
                    *project["tasks"],
                )
            ).casefold()
            if not needle or needle in searchable:
                results[result["runtime_id"]] = result

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            headers={
                "Accept": "application/vnd.github+json, application/json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "MYAGENT-Runtime-Discovery",
            },
            follow_redirects=False,
        )
        source_status: dict[str, str] = {"github_official_projects": "available"}
        try:
            if normalized:
                try:
                    response = await client.get(
                        f"{_GITHUB_API}/search/repositories",
                        params={
                            "q": f"{normalized} fork:false archived:false",
                            "sort": "stars",
                            "order": "desc",
                            "per_page": limit,
                        },
                    )
                    if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
                        source_status["github_public_search"] = "rate_limited"
                    elif response.status_code != 200:
                        source_status["github_public_search"] = f"http_{response.status_code}"
                    else:
                        payload = response.json()
                        items = payload.get("items") if isinstance(payload, dict) else None
                        if not isinstance(items, list):
                            source_status["github_public_search"] = "invalid_response"
                        else:
                            for item in items[:limit]:
                                if not isinstance(item, dict):
                                    continue
                                result = self._community_result(item)
                                if result is not None:
                                    results[result["runtime_id"]] = result
                            source_status["github_public_search"] = "available"
                except (httpx.HTTPError, ValueError):
                    source_status["github_public_search"] = "unavailable"
            else:
                source_status["github_public_search"] = "not_requested"
        finally:
            if owns_client:
                await client.aclose()

        ordered = sorted(
            results.values(),
            key=lambda item: (
                not item["source_verified"],
                item["name"].casefold(),
                item["runtime_id"],
            ),
        )[:limit]
        return RuntimeDiscoveryResult(tuple(ordered), source_status)


    async def latest_release(self, repository: str) -> dict[str, Any]:
        """Read the latest stable release for one exact official upstream."""
        if (
            not isinstance(repository, str)
            or repository.casefold() not in _OFFICIAL_BY_REPOSITORY
            or repository != _OFFICIAL_BY_REPOSITORY[repository.casefold()]["repository"]
        ):
            raise ValueError("runtime_discovery_repository_invalid")

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            headers={
                "Accept": "application/vnd.github+json, application/json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "MYAGENT-Runtime-Discovery",
            },
            follow_redirects=False,
        )
        try:
            response = await client.get(f"{_GITHUB_API}/repos/{repository}/releases/latest")
            policy = {
                "discovery_is_read_only": True,
                "assets_are_not_install_authorization": True,
                "publisher_digest_is_not_locally_verified": True,
                "official_asset_download_requires_explicit_consent": True,
                "download_does_not_install_or_activate_runtime": True,
                "publisher_digest_is_verified_during_acquisition_when_present": True,
            }
            if response.status_code == 404:
                return {"repository": repository, "release": None, "source_status": "no_stable_release", "installation_policy": policy}
            if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
                return {"repository": repository, "release": None, "source_status": "rate_limited", "installation_policy": policy}
            if response.status_code != 200 or len(response.content) > 2_000_000:
                raise RuntimeDiscoveryError("runtime_release_source_unavailable")

            payload = response.json()
            if not isinstance(payload, dict) or payload.get("draft") is True or payload.get("prerelease") is True:
                raise RuntimeDiscoveryError("runtime_release_response_invalid")
            tag = payload.get("tag_name")
            release_url = payload.get("html_url")
            if (
                not isinstance(tag, str) or not tag or len(tag) > 128
                or release_url != f"https://github.com/{repository}/releases/tag/{tag}"
            ):
                raise RuntimeDiscoveryError("runtime_release_identity_invalid")

            assets: list[dict[str, Any]] = []
            raw_assets = payload.get("assets")
            if isinstance(raw_assets, list):
                for asset in raw_assets[:50]:
                    if not isinstance(asset, dict):
                        continue
                    name, download_url = asset.get("name"), asset.get("browser_download_url")
                    if not isinstance(name, str) or not name or len(name) > 256 or not isinstance(download_url, str):
                        continue
                    try:
                        url = httpx.URL(download_url)
                    except (httpx.InvalidURL, ValueError):
                        continue
                    if (
                        url.scheme != "https" or url.host != "github.com"
                        or url.userinfo or url.port is not None
                        or not url.path.startswith(f"/{repository}/releases/download/")
                        or url.query or url.fragment
                    ):
                        continue
                    size, digest = asset.get("size"), asset.get("digest")
                    has_sha256 = isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest)
                    assets.append({
                        "name": name,
                        "download_url": download_url,
                        "size_bytes": size if isinstance(size, int) and not isinstance(size, bool) and size >= 0 else None,
                        "content_type": asset.get("content_type") if isinstance(asset.get("content_type"), str) else None,
                        "publisher_digest": digest if has_sha256 else None,
                        "digest_status": "publisher_declared_unverified" if has_sha256 else "not_provided",
                        "target_assessment": "not_assessed",
                    })
            return {
                "repository": repository,
                "release": {
                    "tag_name": tag,
                    "name": payload.get("name") if isinstance(payload.get("name"), str) else tag,
                    "published_at": payload.get("published_at") if isinstance(payload.get("published_at"), str) else None,
                    "release_url": release_url,
                    "assets": assets,
                },
                "source_status": "available",
                "installation_policy": policy,
            }
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeDiscoveryError("runtime_release_source_unavailable") from exc
        finally:
            if owns_client:
                await client.aclose()
