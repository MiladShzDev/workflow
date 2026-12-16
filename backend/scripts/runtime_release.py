#!/usr/bin/env python3
"""Validate/sign a Runtime Manifest v2 and render release-owned public trust config.

The Ed25519 private key is read only from an environment variable. It is never
accepted as a command-line argument, printed, or written to an output file.
This tool does not build runtime packages or publish them to a server.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_manifest_contract import RuntimeManifestContract


_KEY_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_TRUST_DOMAIN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _load_private_key(env_name: str) -> Ed25519PrivateKey:
    encoded = os.environ.get(env_name, "")
    if not encoded:
        raise ValueError(f"required signing key environment variable is missing: {env_name}")
    if encoded != encoded.strip():
        raise ValueError("signing key environment value must not contain surrounding whitespace")
    try:
        raw = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("signing key must be unpadded base64url for a 32-byte Ed25519 seed") from exc
    if len(raw) != 32 or _b64url(raw) != encoded:
        raise ValueError("signing key must be canonical unpadded base64url for a 32-byte Ed25519 seed")
    return Ed25519PrivateKey.from_private_bytes(raw)


def _allowed_hosts(values: list[str]) -> frozenset[str]:
    hosts: set[str] = set()
    for raw in values:
        host = raw.strip().lower()
        if (not host or host != raw or host.endswith(".") or "." not in host
                or len(host) > 253 or any(
                    not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
                    or not all(c in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in label)
                    for label in host.split(".")
                )):
            raise ValueError(f"invalid allowlisted hostname: {raw!r}")
        if host in hosts:
            raise ValueError(f"duplicate allowlisted hostname: {host}")
        hosts.add(host)
    if not hosts:
        raise ValueError("at least one --allowed-host is required")
    return frozenset(hosts)


def _read_manifest(path: Path, hosts: frozenset[str]) -> tuple[bytes, dict]:
    if path.is_symlink() or not path.is_file():
        raise ValueError("manifest input must be a regular non-symlink file")
    raw = path.read_bytes()
    contract = RuntimeManifestContract.from_json_bytes(raw, allowed_hosts=hosts)
    document = json.loads(raw.decode("utf-8"))
    if document.get("schema_version") != 2:
        raise ValueError("only Runtime Manifest Contract v2 can be release-signed")
    if not isinstance(document.get("manifest_sequence"), int) or isinstance(document.get("manifest_sequence"), bool) or document["manifest_sequence"] < 1:
        raise ValueError("manifest_sequence must be a positive integer")
    timestamp_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")
    timestamps = {}
    for field in ("issued_at", "expires_at"):
        value = document.get(field)
        if not isinstance(value, str) or not timestamp_pattern.fullmatch(value):
            raise ValueError(f"{field} must be a UTC timestamp ending in Z")
        try:
            timestamps[field] = datetime.fromisoformat(value[:-1] + "+00:00")
        except ValueError as exc:
            raise ValueError(f"{field} is not a valid UTC timestamp") from exc
    now = datetime.now(timezone.utc)
    if timestamps["expires_at"] <= timestamps["issued_at"]:
        raise ValueError("manifest expiry must be later than issue time")
    if timestamps["issued_at"] > now:
        raise ValueError("refusing to sign a manifest that is not yet valid")
    if timestamps["expires_at"] <= now:
        raise ValueError("refusing to sign an already expired manifest")
    if not contract.packages:
        raise ValueError("manifest must contain at least one package")
    for package in contract.packages:
        if not package.review_metadata_complete:
            raise ValueError(f"package lacks reviewed source/license/provenance metadata: {package.runtime_id}@{package.version}")
    return raw, document


def _verify_local_artifacts(document: dict, artifact_dir: Path) -> None:
    if artifact_dir.is_symlink() or not artifact_dir.is_dir():
        raise ValueError("artifact directory must be a directory and not a symlink")
    seen_names: set[str] = set()
    for package in document["packages"]:
        url = urlsplit(package["artifact_url"])
        filename = Path(url.path).name
        if not filename or filename in {".", ".."} or filename in seen_names:
            raise ValueError("artifact URLs must have unique, safe filenames")
        seen_names.add(filename)
        path = artifact_dir / filename
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"missing regular artifact file: {filename}")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                size += len(chunk)
                digest.update(chunk)
        expected = package["archive"]
        if size != expected["size_bytes"]:
            raise ValueError(f"artifact size mismatch: {filename}")
        if digest.hexdigest() != expected["sha256"]:
            raise ValueError(f"artifact SHA-256 mismatch: {filename}")


def sign_manifest(args: argparse.Namespace) -> None:
    hosts = _allowed_hosts(args.allowed_host)
    payload, document = _read_manifest(Path(args.manifest), hosts)
    _verify_local_artifacts(document, Path(args.artifact_dir))
    private_key = _load_private_key(args.key_env)
    envelope = {
        "payload_base64url": _b64url(payload),
        "signature": {
            "algorithm": "Ed25519",
            "key_id": args.key_id,
            "signature": _b64url(private_key.sign(payload)),
        },
    }
    output = Path(args.output)
    if output.exists() or output.is_symlink():
        raise ValueError("refusing to overwrite an existing signed envelope")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(envelope, separators=(",", ":"), ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"Signed manifest written: {output}")
    print(f"Manifest sequence: {document['manifest_sequence']}")
    print(f"Payload SHA-256: {hashlib.sha256(payload).hexdigest()}")
    print(f"Packages verified: {len(document['packages'])}")


def render_config(args: argparse.Namespace) -> None:
    hosts = _allowed_hosts(args.allowed_host)
    if not _KEY_ID.fullmatch(args.key_id):
        raise ValueError("invalid key id")
    if not _TRUST_DOMAIN.fullmatch(args.trust_domain):
        raise ValueError("invalid trust domain")
    endpoint = args.manifest_endpoint
    parsed = urlsplit(endpoint)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.hostname.lower() not in hosts
            or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment
            or parsed.port not in (None, 443) or parsed.netloc not in (parsed.hostname, parsed.hostname + ":443")):
        raise ValueError("manifest endpoint must be HTTPS on an allowlisted hostname without query or fragment")
    private_key = _load_private_key(args.key_env)
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    config = {
        "schema_version": 1,
        "manifest_endpoint": endpoint,
        "allowed_hosts": sorted(hosts),
        "trust_store": {
            "schema_version": 1,
            "trust_domain": args.trust_domain,
            "keys": [{
                "key_id": args.key_id,
                "algorithm": "Ed25519",
                "public_key": _b64url(public_key),
            }],
            "revoked_key_ids": [],
        },
    }
    output = Path(args.output)
    if output.exists() or output.is_symlink():
        raise ValueError("refusing to overwrite an existing release trust config")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Release-owned public trust config written: {output}")
    print("The private key was not written. Review and package this public config through the signed app release.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sign = commands.add_parser("sign-manifest", help="validate artifacts and sign exact manifest bytes")
    sign.add_argument("--manifest", required=True)
    sign.add_argument("--artifact-dir", required=True)
    sign.add_argument("--output", required=True)
    sign.add_argument("--key-id", required=True)
    sign.add_argument("--allowed-host", action="append", default=[])
    sign.add_argument("--key-env", default="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY")
    sign.set_defaults(run=sign_manifest)
    config = commands.add_parser("render-config", help="derive public trust config from the signing key")
    config.add_argument("--manifest-endpoint", required=True)
    config.add_argument("--output", required=True)
    config.add_argument("--trust-domain", required=True)
    config.add_argument("--key-id", required=True)
    config.add_argument("--allowed-host", action="append", default=[])
    config.add_argument("--key-env", default="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY")
    config.set_defaults(run=render_config)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if not _KEY_ID.fullmatch(args.key_id):
            raise ValueError("invalid key id")
        args.run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"runtime release preparation failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
