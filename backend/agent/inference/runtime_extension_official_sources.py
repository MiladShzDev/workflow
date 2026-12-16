"""Official, read-only GitHub Releases connector for the pinned llama.cpp source.

Release metadata and API-reported digests are untrusted discovery claims. This
connector emits structurally valid descriptors only; it never authorizes install.
"""
from __future__ import annotations

import json
import re
from urllib.parse import unquote, urlsplit

import httpx

from agent.inference.official_runtime_catalog import (
    _target_label,
    load_runtime_source_catalog,
)
from agent.inference.runtime_extension_contract import MAX_DESCRIPTOR_BYTES

_MAX_RESPONSE_BYTES = 4 * 1024 * 1024
_MAX_ASSET_BYTES = 2 * 1024**3
_API_HOST = "api.github.com"
_ASSET_HOSTS = frozenset({
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
})
_SHA256 = re.compile(r"^sha256:([0-9a-fA-F]{64})$")
_RELEASE_TAG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class OfficialRuntimeConnectorError(RuntimeError):
    """The pinned official source could not be inspected safely."""


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise OfficialRuntimeConnectorError("official_release_duplicate_json_key")
        result[key] = value
    return result


def _read_release_json(response: httpx.Response) -> object:
    if response.status_code != 200:
        raise OfficialRuntimeConnectorError("official_release_http_rejected")
    declared = response.headers.get("content-length")
    if declared is not None and (
        not declared.isascii()
        or not declared.isdecimal()
        or int(declared) > _MAX_RESPONSE_BYTES
    ):
        raise OfficialRuntimeConnectorError("official_release_response_too_large")
    body = bytearray()
    for chunk in response.iter_bytes():
        if len(body) + len(chunk) > _MAX_RESPONSE_BYTES:
            raise OfficialRuntimeConnectorError("official_release_response_too_large")
        body.extend(chunk)
    try:
        return json.loads(
            body.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                OfficialRuntimeConnectorError("official_release_non_finite_json")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise OfficialRuntimeConnectorError("official_release_json_invalid") from exc


def _safe_asset(
    asset: object,
    *,
    tag: str,
    repository: str,
) -> tuple[str, str, int, str, str] | None:
    if not isinstance(asset, dict):
        return None
    name = asset.get("name")
    url = asset.get("browser_download_url")
    size = asset.get("size")
    digest = asset.get("digest")
    if (
        not isinstance(name, str)
        or not 1 <= len(name) <= 255
        or not isinstance(url, str)
        or isinstance(size, bool)
        or not isinstance(size, int)
        or not 1 <= size <= _MAX_ASSET_BYTES
    ):
        return None
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        return None
    expected_prefix = f"/{repository}/releases/download/{tag}/"
    if (
        parsed.scheme != "https"
        or parsed.hostname not in _ASSET_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.query
        or parsed.fragment
        or not parsed.path.startswith(expected_prefix)
        or "/" in name
        or "\\" in name
        or unquote(parsed.path.rsplit("/", 1)[-1]) != name
    ):
        return None
    match = _SHA256.fullmatch(digest) if isinstance(digest, str) else None
    if match is None:
        # Never synthesize an artifact digest or pass an unverifiable candidate
        # into the descriptor contract.
        return None
    lowered = name.lower()
    if not lowered.endswith((".zip", ".tar.gz", ".tgz")):
        return None
    media_type = (
        "application/zip" if lowered.endswith(".zip") else "application/gzip"
    )
    return name, url, size, match.group(1).lower(), media_type


class OfficialLlamaCppRuntimeExtensionConnector:
    """Adapt the exact embedded llama.cpp source to Runtime Extension Descriptor v1."""

    source_kind = "github_release"
    connector_id = "ggml_org_llama_cpp"
    allowed_origins = ("https://github.com",)
    allowed_repositories = ("ggml-org/llama.cpp",)

    def __init__(self, *, client_factory=httpx.Client) -> None:
        self._client_factory = client_factory

    def discover(self, query: str, limit: int):
        catalog = load_runtime_source_catalog()
        runtime = catalog["runtimes"][0]
        runtime_id = runtime["runtime_id"]
        runtime_name = runtime["display_name"]
        search = query.strip().casefold()
        if (
            search
            and search not in runtime_id.casefold()
            and search not in runtime_name.casefold()
        ):
            return ()

        release_api_url = runtime["release_api_url"]
        expected_api_path = "/repos/ggml-org/llama.cpp/releases/latest"
        try:
            parsed_api = urlsplit(release_api_url)
            api_port = parsed_api.port
        except ValueError as exc:
            raise OfficialRuntimeConnectorError(
                "official_release_api_policy_rejected"
            ) from exc
        if (
            release_api_url != f"https://{_API_HOST}{expected_api_path}"
            or parsed_api.scheme != "https"
            or parsed_api.hostname != _API_HOST
            or parsed_api.username is not None
            or parsed_api.password is not None
            or api_port not in (None, 443)
            or parsed_api.path != expected_api_path
            or parsed_api.query
            or parsed_api.fragment
        ):
            raise OfficialRuntimeConnectorError("official_release_api_policy_rejected")

        try:
            with (
                self._client_factory(
                    timeout=8,
                    trust_env=False,
                    follow_redirects=False,
                ) as client,
                client.stream(
                    "GET",
                    release_api_url,
                    headers={
                        "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28",
                    },
                ) as response,
            ):
                if (
                    response.url.host != _API_HOST
                    or str(response.url) != release_api_url
                    or response.status_code in {301, 302, 303, 307, 308}
                ):
                    raise OfficialRuntimeConnectorError(
                        "official_release_redirect_or_origin_rejected"
                    )
                payload = _read_release_json(response)
        except OfficialRuntimeConnectorError:
            raise
        except (httpx.HTTPError, OSError, ValueError) as exc:
            raise OfficialRuntimeConnectorError(
                "official_release_source_unavailable"
            ) from exc

        if (
            not isinstance(payload, dict)
            or payload.get("draft") is not False
            or payload.get("prerelease") is not False
        ):
            raise OfficialRuntimeConnectorError("official_release_shape_invalid")
        tag = payload.get("tag_name")
        release_url = payload.get("html_url")
        assets = payload.get("assets")
        repository = runtime["source_repository"]
        if (
            not isinstance(tag, str)
            or not _RELEASE_TAG.fullmatch(tag)
            or release_url != f"https://github.com/{repository}/releases/tag/{tag}"
            or not isinstance(assets, list)
        ):
            raise OfficialRuntimeConnectorError("official_release_shape_invalid")

        descriptors: list[str] = []
        seen_assets: set[tuple[str, str]] = set()
        for asset in assets:
            safe = _safe_asset(asset, tag=tag, repository=repository)
            if safe is None:
                continue
            name, url, size, digest, media_type = safe
            for target in runtime["supported_targets"]:
                if _target_label(name, target) is None:
                    continue
                backend = target["backend"]
                if backend not in {"cpu", "metal"} or not re.search(
                    rf"(?:^|[-_.]){re.escape(backend)}(?:[-_.]|$)",
                    name,
                    re.IGNORECASE,
                ):
                    # Require an explicit backend marker; architecture alone is
                    # insufficient evidence for CPU vs accelerator builds.
                    continue
                target_identity = "-".join(
                    (target["os"], target["architecture"], backend)
                )
                identity = (name, target_identity)
                if identity in seen_assets:
                    continue
                seen_assets.add(identity)
                target_id = identity[1].replace("_", "-")
                descriptor = {
                    "schema_version": 1,
                    "descriptor_id": f"{runtime_id}.{tag}.{target_id}",
                    "publisher": {
                        "publisher_id": "ggml-org",
                        "display_name": "ggml-org",
                        "homepage": "https://github.com",
                    },
                    "runtime": {
                        "runtime_id": runtime_id,
                        "display_name": runtime_name,
                        "version": tag,
                    },
                    "source": {
                        "kind": self.source_kind,
                        "origin": "https://github.com",
                        "repository": repository,
                    },
                    "targets": [{
                        "target_id": target_id,
                        "operating_system": target["os"],
                        "architecture": target["architecture"],
                        "abi": target["abi"],
                        "accelerator": target["backend"],
                    }],
                    "artifacts": [{
                        "artifact_id": f"{runtime_id}-{target_id}",
                        "target_id": target_id,
                        "source_ref": url,
                        "media_type": media_type,
                        "size_bytes": size,
                        "sha256": digest,
                    }],
                    "requirements": [],
                    "dependencies": [],
                    "installation": {
                        "adapter_id": "archive-installer.v1",
                        "operations": [
                            "download_artifact",
                            "verify_sha256",
                            "extract_archive",
                            "register_runtime",
                        ],
                    },
                    "inference": {
                        "protocol": "openai_http",
                        "formats": ["gguf"],
                        "tasks": ["text_generation"],
                    },
                    "probes": [{
                        "probe_id": "runtime-version",
                        "kind": "process_version",
                        "timeout_seconds": 10,
                    }],
                }
                encoded = json.dumps(
                    descriptor,
                    ensure_ascii=False,
                    separators=(",", ":"),
                    sort_keys=True,
                )
                if len(encoded.encode("utf-8")) > MAX_DESCRIPTOR_BYTES:
                    raise OfficialRuntimeConnectorError(
                        "official_release_descriptor_too_large"
                    )
                descriptors.append(encoded)
                if len(descriptors) >= limit:
                    return tuple(descriptors)
        return tuple(descriptors)
