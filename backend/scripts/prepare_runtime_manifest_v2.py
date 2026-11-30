"""Build an unsigned Runtime Manifest v2 draft from a reviewed local artifact.

Native packages must contain their declared entrypoint. Python packages instead
carry a complete wheelhouse; their venv entrypoint is created by the managed
installer and is therefore intentionally absent from the source archive.

All provenance/release fields are explicit operator inputs. The resulting JSON is
validated but unsigned and must never be treated as trusted by the application.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import tarfile
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

from agent.inference.runtime_manifest_contract import (
    MAX_PYTHON_WHEEL_BYTES,
    MAX_PYTHON_WHEELHOUSE_BYTES,
    MAX_PYTHON_WHEELS,
    RuntimeManifestContract,
)
from scripts.inspect_runtime_artifact import (
    ArtifactInspectionError,
    inspect_runtime_artifact,
)


def _safe_relative_path(value: str, field: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or value.startswith("/")
        or any(part in {"", ".", ".."} for part in value.split("/"))
    ):
        raise ValueError(f"unsafe_{field}")
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or ":" in path.parts[0]:
        raise ValueError(f"unsafe_{field}")
    return value


def _validate_python_build_host(args: argparse.Namespace) -> None:
    host_os = {"darwin": "darwin", "linux": "linux"}.get(sys.platform)
    machine = platform.machine().lower()
    host_arch = (
        "arm64" if machine in {"arm64", "aarch64"}
        else "x86_64" if machine in {"x86_64", "amd64"}
        else None
    )
    if (
        args.python_implementation != "cpython"
        or host_os != args.os
        or host_arch != args.architecture
        or f"{sys.version_info.major}.{sys.version_info.minor}" != args.python_version
    ):
        raise ValueError("python_environment_builder_host_mismatch")


def inspect_python_wheelhouse(
    archive_path: Path,
    *,
    archive_format: str,
    wheelhouse_path: str,
    venv_path: str,
) -> list[dict[str, object]]:
    """Derive exact wheel identities and digests from the archive's target wheelhouse."""
    wheelhouse_path = _safe_relative_path(wheelhouse_path, "python_wheelhouse_path")
    prefix = wheelhouse_path + "/"
    venv_prefix = venv_path + "/"
    supported_tags = set(sys_tags())
    wheels: list[dict[str, object]] = []
    seen_projects: set[str] = set()
    seen_filenames: set[str] = set()
    total_bytes = 0

    def add_wheel(name: str, declared_size: int, stream) -> None:
        nonlocal total_bytes
        relative_name = name[len(prefix):]
        if len(wheels) >= MAX_PYTHON_WHEELS:
            raise ValueError("invalid_python_wheel_count")
        if (
            not relative_name
            or "/" in relative_name
            or not relative_name.endswith(".whl")
            or relative_name in seen_filenames
        ):
            raise ValueError("python_wheelhouse_member_invalid")
        if (
            isinstance(declared_size, bool)
            or not isinstance(declared_size, int)
            or not 1 <= declared_size <= MAX_PYTHON_WHEEL_BYTES
        ):
            raise ValueError("python_wheel_size_limit")
        if total_bytes + declared_size > MAX_PYTHON_WHEELHOUSE_BYTES:
            raise ValueError("python_wheelhouse_size_limit")
        try:
            parsed_project, parsed_version, _build, tags = parse_wheel_filename(
                relative_name
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("python_wheel_filename_invalid") from exc
        project = canonicalize_name(parsed_project)
        version = str(parsed_version)
        if (
            project == "pip"
            or project in seen_projects
            or not tags.intersection(supported_tags)
        ):
            raise ValueError("python_wheel_target_or_identity_invalid")
        digest = hashlib.sha256()
        actual_size = 0
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            actual_size += len(chunk)
            if actual_size > MAX_PYTHON_WHEEL_BYTES:
                raise ValueError("python_wheel_size_limit")
            digest.update(chunk)
        if actual_size != declared_size or actual_size < 1:
            raise ValueError("python_wheel_size_mismatch")
        total_bytes += actual_size
        if total_bytes > MAX_PYTHON_WHEELHOUSE_BYTES:
            raise ValueError("python_wheelhouse_size_limit")
        seen_projects.add(project)
        seen_filenames.add(relative_name)
        wheels.append({
            "project": project,
            "version": version,
            "filename": relative_name,
            "sha256": digest.hexdigest(),
            "size_bytes": actual_size,
        })

    try:
        if archive_format == "zip":
            with ZipFile(archive_path) as archive:
                for info in archive.infolist():
                    name = info.filename.rstrip("/")
                    if name == venv_path or name.startswith(venv_prefix):
                        raise ValueError("python_venv_destination_in_archive")
                    if info.is_dir() or not name.startswith(prefix):
                        continue
                    with archive.open(info) as stream:
                        add_wheel(name, info.file_size, stream)
        elif archive_format == "tar.gz":
            with tarfile.open(archive_path, mode="r:gz") as archive:
                for info in archive:
                    name = info.name.rstrip("/")
                    if name == venv_path or name.startswith(venv_prefix):
                        raise ValueError("python_venv_destination_in_archive")
                    if info.isdir() or not name.startswith(prefix):
                        continue
                    if not info.isfile():
                        raise ValueError("python_wheelhouse_special_file_rejected")
                    stream = archive.extractfile(info)
                    if stream is None:
                        raise ValueError("python_wheelhouse_member_unreadable")
                    with stream:
                        add_wheel(name, info.size, stream)
        else:
            raise ValueError("unsupported_archive_format")
    except (BadZipFile, OSError, EOFError, tarfile.TarError) as exc:
        raise ValueError("python_wheelhouse_archive_unreadable") from exc

    if not 1 <= len(wheels) <= MAX_PYTHON_WHEELS:
        raise ValueError("invalid_python_wheel_count")
    return sorted(wheels, key=lambda item: str(item["project"]))


def _python_environment_from_args(
    args: argparse.Namespace,
) -> dict[str, object] | None:
    fields = (
        "python_implementation",
        "python_version",
        "wheelhouse_path",
        "venv_path",
    )
    values = [getattr(args, field, None) for field in fields]
    if not any(value is not None for value in values):
        return None
    if any(value is None for value in values):
        raise ValueError("python_environment_arguments_incomplete")
    _validate_python_build_host(args)
    wheelhouse_path = _safe_relative_path(
        args.wheelhouse_path, "python_wheelhouse_path"
    )
    venv_path = _safe_relative_path(args.venv_path, "python_venv_path")
    if (
        wheelhouse_path == venv_path
        or wheelhouse_path.startswith(venv_path + "/")
        or venv_path.startswith(wheelhouse_path + "/")
    ):
        raise ValueError("python_environment_paths_overlap")
    expected_entrypoint = f"{venv_path}/bin/python"
    if args.entrypoint != expected_entrypoint:
        raise ValueError("python_environment_entrypoint_mismatch")
    wheels = inspect_python_wheelhouse(
        args.archive,
        archive_format=args.format,
        wheelhouse_path=wheelhouse_path,
        venv_path=venv_path,
    )
    max_installed_bytes = getattr(args, "max_installed_bytes", None)
    if (
        isinstance(max_installed_bytes, bool)
        or not isinstance(max_installed_bytes, int)
        or not 1 <= max_installed_bytes <= 8 * 1024**3
    ):
        raise ValueError("invalid_python_environment_size_limit")
    return {
        "implementation": args.python_implementation,
        "version": args.python_version,
        "wheelhouse_path": wheelhouse_path,
        "venv_path": venv_path,
        "max_installed_bytes": max_installed_bytes,
        "wheels": wheels,
    }


def build_manifest_draft(args: argparse.Namespace) -> bytes:
    hosts = tuple(args.allowed_host)
    python_fields = (
        "python_implementation",
        "python_version",
        "wheelhouse_path",
        "venv_path",
    )
    python_environment_requested = any(
        getattr(args, field, None) is not None for field in python_fields
    )
    artifact = inspect_runtime_artifact(
        args.archive,
        archive_format=args.format,
        entrypoint=args.entrypoint,
        max_entries=args.max_entries,
        max_unpacked_bytes=args.max_unpacked_bytes,
        require_entrypoint=not python_environment_requested,
    )
    python_environment = _python_environment_from_args(args)
    now = datetime.now(UTC).replace(microsecond=0)
    package = {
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
        "entrypoint": {
            "path": artifact["entrypoint"],
            "kind": "platform_launcher" if python_environment is not None
            else "native_executable",
        },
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
    }
    if python_environment is not None:
        package["python_environment"] = python_environment

    manifest = {
        "schema_version": 2,
        "manifest_sequence": args.sequence,
        "issued_at": now.isoformat().replace("+00:00", "Z"),
        "expires_at": (now + timedelta(days=args.expires_days)).isoformat().replace("+00:00", "Z"),
        "packages": [package],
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
        package["probe_policy"] = {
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
        package["model_compatibility"] = {
            "formats": list(model_formats),
            "architectures": list(model_architectures),
            "tasks": list(model_tasks),
            "capabilities": model_capabilities,
        }

    payload = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    RuntimeManifestContract.from_json_bytes(payload, allowed_hosts=hosts)
    if not package["license_id"]:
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
    parser.add_argument("--os", required=True, choices=("darwin", "linux", "windows"))
    parser.add_argument("--architecture", required=True, choices=("arm64", "x86_64"))
    parser.add_argument("--backend", required=True, choices=("cpu", "metal", "cuda", "vulkan"))
    parser.add_argument("--abi", required=True)
    parser.add_argument("--minimum-app-version", required=True)
    parser.add_argument("--minimum-ram-bytes", type=int, required=True)
    parser.add_argument("--rollback-reserve-bytes", type=int, default=0)
    parser.add_argument("--required-capability", action="append", default=[])
    parser.add_argument("--health-argument", action="append", default=[])
    parser.add_argument("--capability-argument", action="append", default=[])
    parser.add_argument("--probe-timeout-seconds", type=int, default=10)
    parser.add_argument("--probe-environment", action="append", default=[])
    parser.add_argument("--model-format", action="append", choices=("gguf", "safetensors", "onnx", "diffusers"), default=[])
    parser.add_argument("--model-architecture", action="append", default=[])
    parser.add_argument(
        "--model-task",
        action="append",
        choices=("text_generation", "image_generation", "speech_to_text", "embeddings", "vision", "video_generation"),
        default=[],
    )
    parser.add_argument("--python-implementation")
    parser.add_argument("--python-version")
    parser.add_argument("--wheelhouse-path")
    parser.add_argument("--venv-path")
    parser.add_argument("--max-installed-bytes", type=int)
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
