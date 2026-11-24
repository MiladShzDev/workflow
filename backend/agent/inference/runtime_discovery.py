"""Read-only discovery of upstream inference runtime projects.

Upstream discovery is deliberately separate from the signed UMRMP catalog:
discovering a repository never authorizes download, installation or execution.
"""
from __future__ import annotations

import asyncio
import platform as host_platform
import re
import shutil
from dataclasses import dataclass
from typing import Any

import httpx

_GITHUB_API = "https://api.github.com"
_QUERY_PATTERN = re.compile(r"^[^\x00-\x1f]{0,100}$")
_OFFICIAL_PROJECTS = (
    {
        "repository": "ggml-org/llama.cpp",
        "name": "llama.cpp",
        "vendor": "ggml-org",
        "description": "LLM inference in C/C++",
        "formats": ["gguf"],
        "tasks": ["text_generation"],
    },
    {
        "repository": "ollama/ollama",
        "name": "Ollama",
        "vendor": "Ollama",
        "description": "Local model runner and model-serving application",
        "formats": ["ollama"],
        "tasks": ["text_generation", "vision", "embeddings"],
    },
    {
        "repository": "ml-explore/mlx-lm",
        "name": "MLX-LM",
        "vendor": "Apple MLX community",
        "description": "Run language models with MLX",
        "formats": ["mlx"],
        "tasks": ["text_generation"],
    },
    {
        "repository": "mlc-ai/mlc-llm",
        "name": "MLC LLM",
        "vendor": "MLC AI",
        "description": "Universal LLM deployment engine with machine-learning compilation",
        "formats": ["mlc"],
        "tasks": ["text_generation"],
    },
    {
        "repository": "ggml-org/whisper.cpp",
        "name": "whisper.cpp",
        "vendor": "ggml-org",
        "description": "Whisper inference in C/C++",
        "formats": ["whisper"],
        "tasks": ["automatic_speech_recognition"],
    },
    {
        "repository": "vllm-project/vllm",
        "name": "vLLM",
        "vendor": "vLLM project",
        "description": "High-throughput LLM inference and serving engine",
        "formats": [],
        "tasks": ["text_generation"],
    },
    {
        "repository": "openvinotoolkit/openvino",
        "name": "OpenVINO",
        "vendor": "Intel OpenVINO",
        "description": "Toolkit for optimizing and deploying AI inference",
        "formats": ["onnx", "openvino"],
        "tasks": [],
    },
    {
        "repository": "NVIDIA/TensorRT-LLM",
        "name": "TensorRT-LLM",
        "vendor": "NVIDIA",
        "description": "LLM inference runtime optimized for NVIDIA GPUs",
        "formats": ["tensorrt"],
        "tasks": ["text_generation"],
    },
    {
        "repository": "sgl-project/sglang",
        "name": "SGLang",
        "vendor": "SGLang project",
        "description": "Serving framework for LLMs and multimodal models",
        "formats": [],
        "tasks": ["text_generation"],
    },
)
_OFFICIAL_BY_REPOSITORY = {
    item["repository"].casefold(): item for item in _OFFICIAL_PROJECTS
}

_HOMEBREW_RUNTIME_FORMULAE = {
    "llama.cpp": {
        "name": "llama.cpp",
        "formats": ["gguf"],
        "tasks": ["text_generation"],
    },
    "ollama": {
        "name": "Ollama",
        "formats": ["ollama"],
        "tasks": ["text_generation", "vision", "embeddings"],
    },
    "whisper-cpp": {
        "name": "whisper.cpp",
        "formats": ["whisper"],
        "tasks": ["automatic_speech_recognition"],
    },
    "openvino": {
        "name": "OpenVINO",
        "formats": ["onnx", "openvino"],
        "tasks": [],
    },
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
            or limit > 20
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
            "formats": list(project["formats"]),
            "tasks": list(project["tasks"]),
            "version": None,
            "installable": False,
            "installability_reason_code": "RUNTIME_RELEASE_ADAPTER_NOT_REGISTERED",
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

    async def _search_homebrew(
        self,
        client: httpx.AsyncClient,
        query: str,
    ) -> tuple[list[dict[str, Any]], str]:
        targets = [
            (formula, metadata)
            for formula, metadata in _HOMEBREW_RUNTIME_FORMULAE.items()
            if not query
            or query.casefold() in " ".join(
                (formula, metadata["name"], *metadata["formats"], *metadata["tasks"])
            ).casefold()
        ]

        homebrew_install_available = (
            host_platform.system() == "Darwin" and shutil.which("brew") is not None
        )

        async def fetch_formula(formula: str, metadata: dict[str, Any]):
            try:
                response = await client.get(
                    f"https://formulae.brew.sh/api/formula/{formula}.json"
                )
                if response.status_code != 200 or len(response.content) > 1_000_000:
                    return None
                payload = response.json()
                if (
                    not isinstance(payload, dict)
                    or payload.get("name") != formula
                    or payload.get("tap") != "homebrew/core"
                    or payload.get("deprecated") is True
                    or payload.get("disabled") is True
                ):
                    return None
                versions = payload.get("versions")
                version = versions.get("stable") if isinstance(versions, dict) else None
                if not isinstance(version, str) or not version:
                    return None
                homepage = payload.get("homepage")
                return {
                    "runtime_id": f"homebrew:{formula}",
                    "name": metadata["name"],
                    "vendor": "Homebrew core",
                    "description": payload.get("desc") if isinstance(payload.get("desc"), str) else "",
                    "source": "homebrew",
                    "source_label": "Homebrew core formula",
                    "source_url": f"https://formulae.brew.sh/formula/{formula}",
                    "repository": None,
                    "homepage": homepage if isinstance(homepage, str) else None,
                    "source_verified": True,
                    "verification_basis": "homebrew_core_formula_api",
                    "formats": list(metadata["formats"]),
                    "tasks": list(metadata["tasks"]),
                    "version": version,
                    "license": payload.get("license") if isinstance(payload.get("license"), str) else None,
                    "dependencies": payload.get("dependencies", []) if isinstance(payload.get("dependencies"), list) else [],
                    "executables": payload.get("executables", []) if isinstance(payload.get("executables"), list) else [],
                    "installable": homebrew_install_available,
                    "installability_reason_code": None if homebrew_install_available else (
                        "HOMEBREW_NOT_AVAILABLE_ON_HOST"
                        if host_platform.system() != "Darwin" or shutil.which("brew") is None
                        else "HOMEBREW_INSTALL_ADAPTER_NOT_REGISTERED"
                    ),
                    "compatibility": "not_assessed",
                    "archived": False,
                }
            except (httpx.HTTPError, ValueError):
                return None

        fetched = await asyncio.gather(
            *(fetch_formula(formula, metadata) for formula, metadata in targets)
        )
        results = [item for item in fetched if item is not None]
        status = "available" if results else ("not_requested" if not targets else "unavailable")
        return results, status

    async def search(self, query: str = "", *, limit: int = 20) -> RuntimeDiscoveryResult:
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
            homebrew_results, homebrew_status = await self._search_homebrew(client, needle)
            source_status["homebrew_formulae"] = homebrew_status
            for item in homebrew_results:
                results[item["runtime_id"]] = item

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
