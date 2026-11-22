#!/usr/bin/env python3
"""Build an unsigned Runtime Manifest v2 draft from a locally inspected artifact.

All provenance/release fields are explicit operator inputs. The resulting JSON is
validated but unsigned and must never be treated as trusted by the application.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from agent.inference.runtime_manifest_contract import RuntimeManifestContract
from scripts.inspect_runtime_artifact import ArtifactInspectionError, inspect_runtime_artifact


def build_manifest_draft(args: argparse.Namespace) -> bytes:
    hosts = tuple(args.allowed_host)
    artifact = inspect_runtime_artifact(
        args.archive,
        archive_format=args.format,
        entrypoint=args.entrypoint,
        max_entries=args.max_entries,
        max_unpacked_bytes=args.max_unpacked_bytes,
    )
    now = datetime.now(timezone.utc).replace(microsecond=0)
    manifest = {
        "schema_version": 2,
        "manifest_sequence": args.sequence,
        "issued_at": now.isoformat().replace("+00:00", "Z"),
        "expires_at": (now + timedelta(days=args.expires_days)).isoformat().replace("+00:00", "Z"),
        "packages": [{
            "runtime_id": args.runtime_id,
            "version": args.version,
            "release_id": args.release_id,
            "os": args.os,
            "architecture": args.architecture,
            "backend": args.backend,
            "abi": args.abi,
            "minimum_app_version": args.minimum_app_version,
            "artifact_url": args.artifact_url,
            "archive": {
                "format": artifact["archive_format"],
                "size_bytes": artifact["size_bytes"],
                "unpacked_size_bytes": artifact["unpacked_size_bytes"],
                "sha256": artifact["sha256"],
                "max_entries": args.max_entries,
                "allow_symlinks": False,
            },
            "entrypoint": {"path": artifact["entrypoint"], "kind": "native_executable"},
            "resources": {
                "minimum_ram_bytes": args.minimum_ram_bytes,
                "download_bytes": artifact["size_bytes"],
                "unpacked_bytes": artifact["unpacked_size_bytes"],
                "rollback_reserve_bytes": args.rollback_reserve_bytes,
            },
            "dependencies": [],
            "required_capabilities": args.required_capability,
            "license_id": args.license_id,
            "source_url": args.source_url,
            "source_revision": args.source_revision,
            "provenance_url": args.provenance_url,
        }],
    }
    health_arguments = tuple(getattr(args, "health_argument", ()) or ())
    capability_arguments = tuple(getattr(args, "capability_argument", ()) or ())
    if health_arguments or capability_arguments:
        if not health_arguments or not capability_arguments:
            raise ValueError("probe_policy_requires_health_and_capability_arguments")
        environment = {}
        for item in tuple(getattr(args, "probe_environment", ()) or ()):
            if not isinstance(item, str) or "=" not in item:
                raise ValueError("invalid_probe_environment")
            key, value = item.split("=", 1)
            if not key or key in environment:
                raise ValueError("invalid_probe_environment")
            environment[key] = value
        manifest["packages"][0]["probe_policy"] = {
            "health_arguments": list(health_arguments),
            "capability_arguments": list(capability_arguments),
            "timeout_seconds": getattr(args, "probe_timeout_seconds", 10.0),
            "environment": environment,
        }

    model_formats = tuple(getattr(args, "model_format", ()) or ())
    model_architectures = tuple(getattr(args, "model_architecture", ()) or ())
    model_tasks = tuple(getattr(args, "model_task", ()) or ())
    if any((model_formats, model_architectures, model_tasks)):
        if not all((model_formats, model_architectures, model_tasks)):
            raise ValueError("model_compatibility_profile_requires_format_architecture_and_task")
        if not health_arguments or not capability_arguments:
            raise ValueError("model_compatibility_profile_requires_probe_policy")
        model_capabilities = sorted({
            *(f"model.format.{value}" for value in model_formats),
            *(f"model.task.{value}" for value in model_tasks),
        })
        manifest["packages"][0]["model_compatibility"] = {
            "formats": list(model_formats),
            "architectures": list(model_architectures),
            "tasks": list(model_tasks),
            "capabilities": model_capabilities,
        }

    payload = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    RuntimeManifestContract.from_json_bytes(payload, allowed_hosts=hosts)
    if not manifest["packages"][0]["license_id"]:
        raise ValueError("reviewed_license_id_required")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--format", required=True, choices=("zip", "tar.gz"))
    parser.add_argument("--entrypoint", required=True)
    parser.add_argument("--artifact-url", required=True)
    parser.add_argument("--allowed-host", action="append", required=True)
    parser.add_argument("--runtime-id", default="llama.cpp-cli")
    parser.add_argument("--version", required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--os", required=True, choices=("darwin", "windows"))
    parser.add_argument("--architecture", required=True, choices=("arm64", "x86_64"))
    parser.add_argument("--backend", required=True, choices=("cpu", "metal", "cuda", "vulkan"))
    parser.add_argument("--abi", required=True)
    parser.add_argument("--minimum-app-version", required=True)
    parser.add_argument("--minimum-ram-bytes", type=int, required=True)
    parser.add_argument("--rollback-reserve-bytes", type=int, default=0)
    parser.add_argument("--required-capability", action="append", default=[])
    parser.add_argument("--health-argument", action="append", default=[])
    parser.add_argument("--capability-argument", action="append", default=[])
    parser.add_argument("--probe-timeout-seconds", type=float, default=10.0)
    parser.add_argument("--probe-environment", action="append", default=[])
    parser.add_argument("--model-format", action="append", choices=("gguf", "safetensors", "onnx"), default=[])
    parser.add_argument("--model-architecture", action="append", default=[])
    parser.add_argument(
        "--model-task",
        action="append",
        choices=("text_generation", "image_generation", "speech_to_text", "embeddings", "vision"),
        default=[],
    )
    parser.add_argument("--license-id", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--provenance-url", required=True)
    parser.add_argument("--sequence", type=int, required=True)
    parser.add_argument("--expires-days", type=int, default=7)
    parser.add_argument("--max-entries", type=int, default=20_000)
    parser.add_argument("--max-unpacked-bytes", type=int, default=8 * 1024**3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.sequence < 1 or not 1 <= args.expires_days <= 30:
            raise ValueError("invalid_manifest_sequence_or_expiry")
        artifact_host = urlsplit(args.artifact_url).hostname
        if not artifact_host or artifact_host.lower().rstrip(".") not in {
            host.lower().rstrip(".") for host in args.allowed_host
        }:
            raise ValueError("artifact_url_host_not_allowlisted")
        payload = build_manifest_draft(args)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        with temporary.open("xb") as handle:
            handle.write(payload)
            handle.flush()
        temporary.replace(args.output)
    except (ArtifactInspectionError, ValueError, OSError) as exc:
        print(f"runtime manifest draft rejected: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({
        "status": "unsigned_manifest_draft_created",
        "output": str(args.output),
        "bytes": len(payload),
        "trusted": False,
        "signed": False,
        "next_step": "review the source/provenance fields, then sign with sign_runtime_manifest_v2.py",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
