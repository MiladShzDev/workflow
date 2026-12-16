"""Bounded HTTPS retrieval for a detached-signed runtime manifest.

This transport is deliberately not wired into startup. Callers must provide a
release-configured HTTPS endpoint and hostname allowlist, then pass the returned
exact payload bytes and signature envelope to TrustedRuntimePackageManifestLoader.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from agent.inference.runtime_manifest_trust import (
    RuntimeManifestTrustStore,
    RuntimeManifestTrustStoreError,
)


class RuntimeManifestFetchError(RuntimeError):
    """The signed-manifest transport response violates its security contract."""


@dataclass(frozen=True, slots=True)
class FetchedRuntimeManifest:
    """Exact payload bytes and detached signature envelope returned by transport."""

    payload: bytes
    envelope: Mapping[str, str]


_B64URL = re.compile(r"^[A-Za-z0-9_-]+$")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeManifestFetchError("duplicate_manifest_response_key")
        result[key] = value
    return result


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RuntimeManifestFetcher:
    """Fetch a bounded JSON envelope from an allowlisted HTTPS endpoint.

    Response schema is exactly:
      {"payload_base64url": "...",
       "signature": {"algorithm": "Ed25519", "key_id": "...", "signature": "..."}}

    No trust decision is made here. Signature, freshness, replay, and package
    policy remain the responsibility of TrustedRuntimePackageManifestLoader.
    """

    def __init__(
        self,
        *,
        allowed_hosts: set[str] | frozenset[str],
        timeout_seconds: float = 10.0,
        max_response_bytes: int = 3 * 1024 * 1024,
        opener_factory: Callable[..., object] = build_opener,
    ) -> None:
        if not isinstance(timeout_seconds, (int, float)) or isinstance(timeout_seconds, bool) or timeout_seconds <= 0:
            raise ValueError("invalid_manifest_fetch_timeout")
        if not isinstance(max_response_bytes, int) or isinstance(max_response_bytes, bool) or max_response_bytes < 1:
            raise ValueError("invalid_manifest_response_limit")
        normalized_hosts = set()
        for host in allowed_hosts:
            if not isinstance(host, str) or not host or host != host.strip() or host.lower() != host:
                raise ValueError("invalid_manifest_allowed_host")
            normalized_hosts.add(host)
        if not normalized_hosts:
            raise ValueError("manifest_allowed_hosts_required")
        self._allowed_hosts = frozenset(normalized_hosts)
        self.timeout_seconds = float(timeout_seconds)
        self.max_response_bytes = max_response_bytes
        self._opener_factory = opener_factory

    def fetch(self, endpoint_url: str) -> FetchedRuntimeManifest:
        try:
            parsed = urlsplit(endpoint_url) if isinstance(endpoint_url, str) else None
            port = parsed.port if parsed is not None else None
        except ValueError as exc:
            raise RuntimeManifestFetchError("manifest_endpoint_rejected") from exc
        if (
            parsed is None
            or parsed.scheme != "https"
            or not parsed.hostname
            or parsed.hostname.lower() not in self._allowed_hosts
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or port not in (None, 443)
        ):
            raise RuntimeManifestFetchError("manifest_endpoint_rejected")

        opener = self._opener_factory(_RejectRedirects())
        request = Request(
            endpoint_url,
            headers={"Accept": "application/json", "User-Agent": "MyAgent-Runtime-Manifest/1"},
            method="GET",
        )
        try:
            response = opener.open(request, timeout=self.timeout_seconds)
        except HTTPError as exc:
            exc.close()
            raise RuntimeManifestFetchError("manifest_fetch_http_rejected") from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise RuntimeManifestFetchError("manifest_fetch_transport_failed") from exc

        try:
            if getattr(response, "status", 200) != 200:
                raise RuntimeManifestFetchError("manifest_fetch_http_rejected")
            if hasattr(response, "geturl") and response.geturl() != endpoint_url:
                raise RuntimeManifestFetchError("manifest_fetch_redirect_rejected")
            headers = getattr(response, "headers", {})
            content_type = headers.get("Content-Type", "") if headers is not None else ""
            if not isinstance(content_type, str) or content_type.split(";", 1)[0].strip().lower() != "application/json":
                raise RuntimeManifestFetchError("manifest_fetch_content_type_rejected")
            length = headers.get("Content-Length") if headers is not None else None
            if length is not None:
                try:
                    declared = int(length)
                except (TypeError, ValueError) as exc:
                    raise RuntimeManifestFetchError("manifest_fetch_content_length_invalid") from exc
                if declared < 1 or declared > self.max_response_bytes:
                    raise RuntimeManifestFetchError("manifest_fetch_response_limit")
            body = response.read(self.max_response_bytes + 1)
            if not body or len(body) > self.max_response_bytes:
                raise RuntimeManifestFetchError("manifest_fetch_response_limit")
        finally:
            close = getattr(response, "close", None)
            if callable(close):
                close()

        try:
            document = json.loads(
                body.decode("utf-8", errors="strict"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=lambda _value: (_ for _ in ()).throw(
                    RuntimeManifestFetchError("manifest_fetch_nonfinite_json")
                ),
            )
        except RuntimeManifestFetchError:
            raise
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise RuntimeManifestFetchError("manifest_fetch_json_rejected") from exc

        if not isinstance(document, dict) or set(document) != {"payload_base64url", "signature"}:
            raise RuntimeManifestFetchError("manifest_fetch_schema_rejected")
        encoded = document["payload_base64url"]
        envelope = document["signature"]
        if (
            not isinstance(encoded, str)
            or not encoded
            or not _B64URL.fullmatch(encoded)
            or not isinstance(envelope, dict)
            or set(envelope) != {"algorithm", "key_id", "signature"}
            or any(not isinstance(value, str) for value in envelope.values())
        ):
            raise RuntimeManifestFetchError("manifest_fetch_schema_rejected")
        try:
            payload = base64.b64decode(
                encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True
            )
        except (binascii.Error, ValueError) as exc:
            raise RuntimeManifestFetchError("manifest_fetch_payload_encoding_rejected") from exc
        if not payload or base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=") != encoded:
            raise RuntimeManifestFetchError("manifest_fetch_payload_encoding_rejected")
        return FetchedRuntimeManifest(payload=payload, envelope=dict(envelope))



class RuntimeAcquisitionConfigError(ValueError):
    """Release-owned runtime acquisition configuration is invalid."""


@dataclass(frozen=True, slots=True)
class RuntimeAcquisitionConfig:
    """Validated release endpoint, hostname allowlist, and immutable trust roots.

    The caller is responsible for sourcing this mapping from a reviewed app
    release. This type does not fetch manifests or provision replay state.
    """

    manifest_endpoint: str
    allowed_hosts: frozenset[str]
    trust_store: RuntimeManifestTrustStore

    @classmethod
    def from_mapping(cls, document: Any) -> "RuntimeAcquisitionConfig":
        if not isinstance(document, dict) or set(document) != {
            "schema_version", "manifest_endpoint", "allowed_hosts", "trust_store"
        }:
            raise RuntimeAcquisitionConfigError("invalid_acquisition_config_schema")
        version = document["schema_version"]
        if isinstance(version, bool) or not isinstance(version, int) or version != 1:
            raise RuntimeAcquisitionConfigError("unsupported_acquisition_config_schema")

        raw_hosts = document["allowed_hosts"]
        if not isinstance(raw_hosts, list) or not raw_hosts:
            raise RuntimeAcquisitionConfigError("acquisition_allowed_hosts_required")
        hosts: set[str] = set()
        for host in raw_hosts:
            if (
                not isinstance(host, str)
                or not host
                or host != host.strip()
                or host != host.lower()
                or host.endswith(".")
                or "." not in host
                or len(host) > 253
                or any(
                    not label
                    or len(label) > 63
                    or label.startswith("-")
                    or label.endswith("-")
                    or not all(char in "abcdefghijklmnopqrstuvwxyz0123456789" or char == "-" for char in label)
                    for label in host.split(".")
                )
            ):
                raise RuntimeAcquisitionConfigError("invalid_acquisition_allowed_host")
            if host in hosts:
                raise RuntimeAcquisitionConfigError("duplicate_acquisition_allowed_host")
            hosts.add(host)

        endpoint = document["manifest_endpoint"]
        if not isinstance(endpoint, str) or not endpoint or endpoint != endpoint.strip():
            raise RuntimeAcquisitionConfigError("invalid_manifest_endpoint")
        try:
            parsed = urlsplit(endpoint)
            port = parsed.port
        except ValueError as exc:
            raise RuntimeAcquisitionConfigError("invalid_manifest_endpoint") from exc
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.hostname not in hosts
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or port not in (None, 443)
            or parsed.netloc not in (parsed.hostname, parsed.hostname + ":443")
        ):
            raise RuntimeAcquisitionConfigError("manifest_endpoint_not_allowlisted")

        try:
            trust_store = RuntimeManifestTrustStore.from_mapping(document["trust_store"])
        except RuntimeManifestTrustStoreError as exc:
            raise RuntimeAcquisitionConfigError("invalid_release_trust_store") from exc
        return cls(
            manifest_endpoint=endpoint,
            allowed_hosts=frozenset(hosts),
            trust_store=trust_store,
        )

    def create_fetcher(
        self,
        *,
        timeout_seconds: float = 10.0,
        max_response_bytes: int = 3 * 1024 * 1024,
        opener_factory: Callable[..., object] = build_opener,
    ) -> RuntimeManifestFetcher:
        """Bind transport policy to this validated release configuration."""
        return RuntimeManifestFetcher(
            allowed_hosts=self.allowed_hosts,
            timeout_seconds=timeout_seconds,
            max_response_bytes=max_response_bytes,
            opener_factory=opener_factory,
        )

    def fetch_manifest(
        self,
        *,
        timeout_seconds: float = 10.0,
        max_response_bytes: int = 3 * 1024 * 1024,
        opener_factory: Callable[..., object] = build_opener,
    ) -> FetchedRuntimeManifest:
        """Fetch only from the configured endpoint; signature verification is separate."""
        return self.create_fetcher(
            timeout_seconds=timeout_seconds,
            max_response_bytes=max_response_bytes,
            opener_factory=opener_factory,
        ).fetch(self.manifest_endpoint)
