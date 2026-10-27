#!/usr/bin/env python3
"""Offline verification gate for a signed MYAGENT runtime release candidate.

Verifies the exact manifest bytes against the release-owned public trust config,
then checks the Runtime Manifest v2 contract and local artifact digests. This
command neither publishes artifacts nor changes application trust configuration.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlsplit

from agent.inference.runtime_manifest_contract import RuntimeManifestContract
from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
from agent.inference.runtime_manifest_signatures import ManifestReplayState


class RuntimeReleaseVerificationError(ValueError):
    """A release candidate does not satisfy the offline verification gate."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeReleaseVerificationError("duplicate_json_key")
        result[key] = value
    return result


def _read_regular_file(path: Path, label: str, *, maximum_bytes: int | None = None) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise RuntimeReleaseVerificationError(f"{label}_must_be_regular_non_symlink_file")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise RuntimeReleaseVerificationError(f"{label}_unreadable") from exc
    if not raw:
        raise RuntimeReleaseVerificationError(f"{label}_empty")
    if maximum_bytes is not None and len(raw) > maximum_bytes:
        raise RuntimeReleaseVerificationError(f"{label}_too_large")
    return raw


def _read_json(raw: bytes, label: str) -> dict[str, Any]:
    try:
        document = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                RuntimeReleaseVerificationError(f"{label}_non_finite_number")
            ),
        )
    except RuntimeReleaseVerificationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise RuntimeReleaseVerificationError(f"{label}_invalid_json") from exc
    if not isinstance(document, dict):
        raise RuntimeReleaseVerificationError(f"{label}_must_be_object")
    return document


def _decode_payload(encoded: Any) -> bytes:
    if not isinstance(encoded, str) or not encoded or any(
        char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-"
        for char in encoded
    ):
        raise RuntimeReleaseVerificationError("envelope_payload_encoding_invalid")
    try:
        payload = base64.b64decode(
            encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True
        )
    except (binascii.Error, ValueError) as exc:
        raise RuntimeReleaseVerificationError("envelope_payload_encoding_invalid") from exc
    if not payload or base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=") != encoded:
        raise RuntimeReleaseVerificationError("envelope_payload_encoding_invalid")
    return payload


def _verify_artifacts(document: dict[str, Any], artifact_dir: Path) -> int:
    if artifact_dir.is_symlink() or not artifact_dir.is_dir():
        raise RuntimeReleaseVerificationError("artifact_directory_must_be_directory_not_symlink")
    seen: set[str] = set()
    count = 0
    for package in document["packages"]:
        artifact_url = urlsplit(package["artifact_url"])
        filename = Path(artifact_url.path).name
        if not filename or filename in {".", ".."} or filename in seen:
            raise RuntimeReleaseVerificationError("artifact_filenames_must_be_unique")
        seen.add(filename)
        artifact_path = artifact_dir / filename
        if artifact_path.is_symlink() or not artifact_path.is_file():
            raise RuntimeReleaseVerificationError(f"artifact_missing_or_not_regular:{filename}")
        digest = hashlib.sha256()
        size = 0
        try:
            with artifact_path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    size += len(chunk)
                    digest.update(chunk)
        except OSError as exc:
            raise RuntimeReleaseVerificationError(f"artifact_unreadable:{filename}") from exc
        expected = package["archive"]
        if size != expected["size_bytes"]:
            raise RuntimeReleaseVerificationError(f"artifact_size_mismatch:{filename}")
        if digest.hexdigest() != expected["sha256"]:
            raise RuntimeReleaseVerificationError(f"artifact_sha256_mismatch:{filename}")
        count += 1
    return count


def verify_release_candidate(
    *, config_path: Path, manifest_path: Path, envelope_path: Path, artifact_dir: Path
) -> dict[str, Any]:
    config_raw = _read_regular_file(config_path, "config", maximum_bytes=256 * 1024)
    manifest_raw = _read_regular_file(manifest_path, "manifest", maximum_bytes=2 * 1024 * 1024)
    envelope_raw = _read_regular_file(envelope_path, "envelope", maximum_bytes=3 * 1024 * 1024)

    config_document = _read_json(config_raw, "config")
    try:
        config = RuntimeAcquisitionConfig.from_mapping(config_document)
    except (TypeError, ValueError) as exc:
        raise RuntimeReleaseVerificationError("release_config_invalid") from exc

    envelope_document = _read_json(envelope_raw, "envelope")
    if set(envelope_document) != {"payload_base64url", "signature"}:
        raise RuntimeReleaseVerificationError("envelope_schema_invalid")
    payload = _decode_payload(envelope_document["payload_base64url"])
    if payload != manifest_raw:
        raise RuntimeReleaseVerificationError("envelope_payload_does_not_match_manifest_file")
    signature = envelope_document["signature"]
    if not isinstance(signature, dict) or set(signature) != {"algorithm", "key_id", "signature"}:
        raise RuntimeReleaseVerificationError("signature_schema_invalid")

    try:
        verified = config.trust_store.create_verifier().verify(
            payload,
            signature,
            replay_state=ManifestReplayState(
                initialized=True, highest_sequence=0, last_payload_sha256=None
            ),
        )
    except (TypeError, ValueError) as exc:
        raise RuntimeReleaseVerificationError("manifest_signature_or_validity_rejected") from exc

    try:
        contract = RuntimeManifestContract.from_json_bytes(
            payload, allowed_hosts=config.allowed_hosts
        )
    except (TypeError, ValueError) as exc:
        raise RuntimeReleaseVerificationError("manifest_contract_rejected") from exc
    if not contract.packages or any(not package.review_metadata_complete for package in contract.packages):
        raise RuntimeReleaseVerificationError("package_review_metadata_incomplete")

    artifact_count = _verify_artifacts(verified.manifest, artifact_dir)
    endpoint_host = urlsplit(config.manifest_endpoint).hostname
    return {
        "status": "verified_release_candidate",
        "trusted": True,
        "published": False,
        "runtime_acquisition_enabled": False,
        "trust_domain": config.trust_store.trust_domain,
        "manifest_endpoint_host": endpoint_host,
        "key_id": signature["key_id"],
        "manifest_sequence": verified.manifest_sequence,
        "manifest_payload_sha256": verified.payload_sha256,
        "package_count": len(contract.packages),
        "artifact_count": artifact_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--envelope", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = verify_release_candidate(
            config_path=args.config,
            manifest_path=args.manifest,
            envelope_path=args.envelope,
            artifact_dir=args.artifact_dir,
        )
    except (OSError, RuntimeReleaseVerificationError, TypeError, ValueError) as exc:
        print(f"runtime release candidate rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
