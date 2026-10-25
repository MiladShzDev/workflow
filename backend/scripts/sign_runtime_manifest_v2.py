#!/usr/bin/env python3
"""Validate and sign a reviewed Runtime Manifest v2 with an Ed25519 release key.

This tool never creates keys, fetches artifacts, or installs runtimes. The signing
key must be supplied by the release operator from protected secret storage.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from datetime import datetime, timezone
from typing import Sequence

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_manifest_contract import RuntimeManifestContract
from agent.inference.runtime_manifest_signatures import (
    ManifestReplayState,
    RuntimeManifestSignatureVerifier,
)


def sign_manifest_payload(
    payload: bytes,
    private_key: Ed25519PrivateKey,
    *,
    key_id: str,
    allowed_hosts: Sequence[str],
    now: datetime | None = None,
) -> bytes:
    """Return the signed transport envelope after contract and freshness checks."""
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("release_key_must_be_ed25519")
    if not isinstance(key_id, str) or not key_id or len(key_id) > 128:
        raise ValueError("invalid_release_key_id")
    hosts = frozenset(host.lower().rstrip(".") for host in allowed_hosts if host)
    if not hosts:
        raise ValueError("allowed_hosts_required")

    # Parse the exact bytes that will be signed; don't reserialize the payload.
    RuntimeManifestContract.from_json_bytes(payload, allowed_hosts=hosts)
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    signature = private_key.sign(payload)
    envelope = {
        "algorithm": "Ed25519",
        "key_id": key_id,
        "signature": base64.urlsafe_b64encode(signature).decode("ascii").rstrip("="),
    }
    # Self-verify against the derived public key to catch envelope/format mistakes.
    RuntimeManifestSignatureVerifier(
        trusted_public_keys={key_id: public_key}
    ).verify(
        payload,
        envelope,
        replay_state=ManifestReplayState(
            initialized=True, highest_sequence=0, last_payload_sha256=None
        ),
        now=now or datetime.now(timezone.utc),
    )
    transport = {
        "payload_base64url": base64.urlsafe_b64encode(payload).decode("ascii").rstrip("="),
        "signature": envelope,
    }
    return (json.dumps(transport, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _read_private_key(path: Path) -> Ed25519PrivateKey:
    if path.is_symlink() or not path.is_file():
        raise ValueError("release_key_must_be_a_regular_non_symlink_file")
    if os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError("release_key_file_permissions_must_be_0600")
    key = serialization.load_pem_private_key(path.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("release_key_must_be_ed25519")
    return key


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.is_symlink():
        raise ValueError("output_must_not_be_a_symlink")
    fd, temporary_name = tempfile.mkstemp(prefix=".runtime-manifest-", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        if os.name == "posix":
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", required=True, type=Path, help="Reviewed raw v2 manifest JSON")
    parser.add_argument("--private-key-pem", required=True, type=Path, help="Protected Ed25519 private key PEM")
    parser.add_argument("--key-id", required=True, help="Release key ID configured in the app trust store")
    parser.add_argument("--allowed-host", action="append", required=True, help="Allowed artifact host; repeat per host")
    parser.add_argument("--output", required=True, type=Path, help="Output signed transport envelope JSON")
    args = parser.parse_args(argv)

    try:
        payload = args.payload.read_bytes()
        private_key = _read_private_key(args.private_key_pem)
        signed = sign_manifest_payload(
            payload,
            private_key,
            key_id=args.key_id,
            allowed_hosts=args.allowed_host,
        )
        _atomic_write(args.output, signed)
    except (OSError, ValueError, TypeError) as exc:
        print(f"runtime manifest signing failed: {exc}", file=sys.stderr)
        return 2

    print(f"Signed manifest envelope written: {args.output}")
    print("The derived public key must be reviewed and provisioned through the trusted application release.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
