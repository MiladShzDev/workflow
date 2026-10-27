"""Read-only discovery of official llama.cpp release assets.

Upstream release metadata is untrusted discovery input, not install authorization.
The signed runtime manifest and existing installer remain the only installation path.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import httpx

_CATALOG_PATH = Path(__file__).with_name("runtime_source_catalog.json")
_MAX_RESPONSE_BYTES = 4 * 1024 * 1024
_MAX_ASSET_BYTES = 2 * 1024**3
_SHA256 = re.compile(r"^sha256:([0-9a-fA-F]{64})$")
_API_HOST = "api.github.com"
_ASSET_HOSTS = frozenset({
    "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com",
})


class OfficialRuntimeDiscoveryError(RuntimeError):
    """The official runtime source could not be safely inspected."""


def load_runtime_source_catalog() -> dict:
    try:
        raw = _CATALOG_PATH.read_bytes()
        if len(raw) > 64 * 1024:
            raise ValueError("catalog_too_large")
        catalog = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise OfficialRuntimeDiscoveryError("runtime_source_catalog_invalid") from exc
    if not isinstance(catalog, dict) or catalog.get("schema_version") != 1:
        raise OfficialRuntimeDiscoveryError("runtime_source_catalog_invalid")
    runtimes = catalog.get("runtimes")
    if not isinstance(runtimes, list) or not runtimes:
        raise OfficialRuntimeDiscoveryError("runtime_source_catalog_invalid")
    for runtime in runtimes:
        if not isinstance(runtime, dict):
            raise OfficialRuntimeDiscoveryError("runtime_source_catalog_invalid")
        parsed = urlsplit(str(runtime.get("release_api_url", "")))
        if (
            runtime.get("runtime_id") != "llama.cpp-cli"
            or runtime.get("source_repository") != "ggml-org/llama.cpp"
            or parsed.scheme != "https"
            or parsed.hostname != _API_HOST
            or parsed.path != "/repos/ggml-org/llama.cpp/releases/latest"
        ):
            raise OfficialRuntimeDiscoveryError("runtime_source_catalog_policy_rejected")
    return catalog


def _read_json(response: httpx.Response) -> object:
    if response.status_code != 200:
        raise OfficialRuntimeDiscoveryError("official_runtime_source_http_rejected")
    declared = response.headers.get("content-length")
    if declared is not None and (
        not declared.isascii() or not declared.isdecimal()
        or int(declared) > _MAX_RESPONSE_BYTES
    ):
        raise OfficialRuntimeDiscoveryError("official_runtime_source_response_too_large")
    body = bytearray()
    for chunk in response.iter_bytes():
        if len(body) + len(chunk) > _MAX_RESPONSE_BYTES:
            raise OfficialRuntimeDiscoveryError("official_runtime_source_response_too_large")
        body.extend(chunk)
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OfficialRuntimeDiscoveryError("official_runtime_source_json_invalid") from exc


def _target_label(name: str, target: dict) -> str | None:
    """Conservative filename heuristic; never use this alone to install a package."""
    lowered = name.lower()
    if any(x in lowered for x in ("source", "sha256", "checksum", "attestation", "cmake", "debug")):
        return None
    if lowered.endswith((".sig", ".asc", ".sha256", ".sha256sum", ".txt", ".json")):
        return None
    os_name, arch, backend = target["os"], target["architecture"], target["backend"]
    if os_name == "darwin":
        if not any(x in lowered for x in ("macos", "darwin", "apple")):
            return None
        if arch == "arm64" and not any(x in lowered for x in ("arm64", "aarch64", "apple-silicon", "metal")):
            return None
        if arch == "x86_64" and not any(x in lowered for x in ("x64", "x86_64", "intel")):
            return None
        if backend == "metal" and not any(x in lowered for x in ("metal", "apple-silicon", "arm64", "aarch64")):
            return None
        return "candidate_target_match"
    if os_name == "windows":
        if not any(x in lowered for x in ("win", "windows")):
            return None
        if arch == "x86_64" and not any(x in lowered for x in ("x64", "x86_64", "win64")):
            return None
        if arch == "arm64" and not any(x in lowered for x in ("arm64", "aarch64")):
            return None
        return "candidate_target_match"
    return None


class OfficialLlamaCppReleaseCatalog:
    """Fetch the latest official release and classify assets without downloading them."""

    async def candidates(self, target: dict, *, client_factory=httpx.AsyncClient) -> dict:
        catalog = load_runtime_source_catalog()
        runtime = catalog["runtimes"][0]
        if not isinstance(target, dict) or set(target) != {"os", "architecture", "backend", "abi"}:
            raise ValueError("invalid_runtime_target")
        if target not in runtime.get("supported_targets", []):
            return {
                "catalog_id": catalog["catalog_id"], "runtime_id": runtime["runtime_id"],
                "source_url": runtime["source_url"], "releases_url": runtime["releases_url"],
                "target": target, "release_tag": None, "candidates": [],
                "status": "unsupported_target", "install_authorized": False,
                "reason_code": "target_not_in_embedded_catalog",
            }
        try:
            async with client_factory(timeout=8, trust_env=False, follow_redirects=False) as client:
                async with client.stream(
                    "GET", runtime["release_api_url"],
                    headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"},
                ) as response:
                    if response.url.host != _API_HOST or str(response.url) != runtime["release_api_url"]:
                        raise OfficialRuntimeDiscoveryError("official_runtime_source_url_rejected")
                    if response.status_code in {301, 302, 303, 307, 308}:
                        raise OfficialRuntimeDiscoveryError("official_runtime_source_redirect_rejected")
                    payload = _read_json(response)
        except OfficialRuntimeDiscoveryError:
            raise
        except (httpx.HTTPError, OSError, ValueError) as exc:
            raise OfficialRuntimeDiscoveryError("official_runtime_source_unavailable") from exc
        if not isinstance(payload, dict) or payload.get("draft") is True or payload.get("prerelease") is True:
            raise OfficialRuntimeDiscoveryError("official_runtime_release_shape_invalid")
        tag, release_url, assets = payload.get("tag_name"), payload.get("html_url"), payload.get("assets")
        if (
            not isinstance(tag, str) or not tag or len(tag) > 128
            or release_url != f"https://github.com/ggml-org/llama.cpp/releases/tag/{tag}"
            or not isinstance(assets, list)
        ):
            raise OfficialRuntimeDiscoveryError("official_runtime_release_shape_invalid")
        candidates = []
        for asset in assets:
            if not isinstance(asset, dict):
                continue
            name, url, size = asset.get("name"), asset.get("browser_download_url"), asset.get("size")
            if not isinstance(name, str) or not 1 <= len(name) <= 255:
                continue
            parsed = urlsplit(url) if isinstance(url, str) else None
            if (
                parsed is None or parsed.scheme != "https" or parsed.hostname not in _ASSET_HOSTS
                or parsed.username is not None or parsed.password is not None
                or parsed.port not in (None, 443) or parsed.fragment
                or not isinstance(size, int) or isinstance(size, bool)
                or not 1 <= size <= _MAX_ASSET_BYTES or _target_label(name, target) is None
            ):
                continue
            raw_digest = asset.get("digest")
            match = _SHA256.fullmatch(raw_digest) if isinstance(raw_digest, str) else None
            candidates.append({
                "asset_name": name, "download_url": url, "size_bytes": size,
                "sha256": match.group(1).lower() if match else None,
                "digest_reported_by_upstream_api": bool(match),
                "target_match": "filename_heuristic_only",
                "license_id": runtime["license_id"], "source_url": runtime["source_url"],
                "release_url": release_url, "source_revision": tag,
                "trust_tier": "official_source_unverified_artifact", "installable": False,
                "installability_reason_codes": [
                    "official_source_discovery_is_not_a_signed_runtime_manifest",
                    *([] if match else ["upstream_sha256_digest_missing"]),
                ],
            })
        return {
            "catalog_id": catalog["catalog_id"], "runtime_id": runtime["runtime_id"],
            "source_url": runtime["source_url"], "releases_url": runtime["releases_url"],
            "target": target, "release_tag": tag, "candidates": candidates,
            "status": "discovered" if candidates else "no_matching_assets",
            "install_authorized": False, "generation_enabled": False,
            "source_policy": "official_upstream_release_api",
        }
