#!/usr/bin/env python3
"""Build and package a pinned local llama.cpp checkout into a normalized TAR.GZ.

Archive metadata is normalized for deterministic packaging. This does not promise
bit-for-bit reproducible native binaries or establish source/artifact provenance.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from scripts.inspect_runtime_artifact import ArtifactInspectionError, inspect_runtime_artifact

_UPSTREAM_REMOTE = re.compile(
    r"^(?:https://github\.com/ggml-org/llama\.cpp(?:\.git)?|git@github\.com:ggml-org/llama\.cpp(?:\.git)?)$"
)
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


class RuntimeBuildError(ValueError):
    """The pinned source or build/package inputs violate policy."""


def _git(source: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(source), *args],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
            shell=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeBuildError("git_inspection_failed") from exc
    return result.stdout.strip()


def _validate_source(source: Path, expected_revision: str) -> dict[str, object]:
    if not _REVISION.fullmatch(expected_revision):
        raise RuntimeBuildError("expected_revision_must_be_immutable_git_oid")
    if source.is_symlink() or not source.is_dir():
        raise RuntimeBuildError("source_must_be_directory_not_symlink")
    revision = _git(source, "rev-parse", "--verify", "HEAD^{commit}")
    if revision != expected_revision:
        raise RuntimeBuildError("source_revision_mismatch")
    remotes = _git(source, "remote", "-v").splitlines()
    origins = [line.split()[1] for line in remotes if line.split() and line.split()[0] == "origin"]
    if not origins or any(not _UPSTREAM_REMOTE.fullmatch(url) for url in origins):
        raise RuntimeBuildError("source_origin_not_official_llama_cpp")
    if len(set(origins)) != 1:
        raise RuntimeBuildError("source_origin_urls_disagree")
    if _git(source, "status", "--porcelain", "--untracked-files=all"):
        raise RuntimeBuildError("source_checkout_not_clean")
    submodules = _git(source, "submodule", "status", "--recursive")
    if any(line and line[0] in "-+U" for line in submodules.splitlines()):
        raise RuntimeBuildError("source_submodule_state_invalid")
    return {
        "repository": "https://github.com/ggml-org/llama.cpp",
        "origin_url": origins[0],
        "revision": revision,
        "checkout_clean": True,
        "submodules_initialized": True,
        "submodule_status": submodules.splitlines(),
    }


def _host_target() -> tuple[str, str]:
    system = platform.system().lower()
    os_name = {"darwin": "darwin", "windows": "windows"}.get(system)
    machine = platform.machine().lower()
    architecture = {
        "arm64": "arm64",
        "aarch64": "arm64",
        "x86_64": "x86_64",
        "amd64": "x86_64",
    }.get(machine)
    if os_name is None or architecture is None:
        raise RuntimeBuildError("host_os_or_architecture_not_supported_by_builder")
    return os_name, architecture


def _validate_backend(target_os: str, architecture: str, backend: str) -> None:
    if backend == "metal" and target_os != "darwin":
        raise RuntimeBuildError("metal_backend_requires_macos")
    if backend == "cuda" and (target_os != "windows" or architecture != "x86_64"):
        raise RuntimeBuildError("cuda_backend_requires_windows_x86_64")
    if backend == "vulkan" and target_os != "windows":
        raise RuntimeBuildError("vulkan_backend_requires_windows")
    if backend not in {"cpu", "metal", "cuda", "vulkan"}:
        raise RuntimeBuildError("unsupported_backend")


def _run_build_command(command: list[str], timeout: int) -> None:
    try:
        subprocess.run(command, check=True, timeout=timeout, shell=False)
    except subprocess.CalledProcessError as exc:
        raise RuntimeBuildError(f"build_command_failed_exit_{exc.returncode}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeBuildError("build_command_timed_out") from exc
    except OSError as exc:
        raise RuntimeBuildError("build_tool_unavailable") from exc


def _read_cmake_build_evidence(build_dir: Path, *, target_os: str, backend: str) -> dict[str, object]:
    """Capture and verify the effective CMake configuration from the completed configure step."""
    cache_path = build_dir / "CMakeCache.txt"
    if cache_path.is_symlink() or not cache_path.is_file():
        raise RuntimeBuildError("cmake_cache_missing_or_unsafe")
    raw = cache_path.read_bytes()
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeBuildError("cmake_cache_encoding_invalid") from exc

    values: dict[str, str] = {}
    for line in text.splitlines():
        if not line or line.startswith(("#", "//")):
            continue
        match = re.fullmatch(r"([^:=]+):[^=]+=([^\r\n]*)", line)
        if match is None:
            continue
        key, value = match.groups()
        previous = values.get(key)
        if previous is not None and previous != value:
            raise RuntimeBuildError("cmake_cache_duplicate_key_conflict")
        values[key] = value

    expected = {
        "CMAKE_BUILD_TYPE": "Release",
        "CMAKE_GENERATOR": "Ninja",
        "LLAMA_BUILD_TESTS": "OFF",
        "LLAMA_BUILD_EXAMPLES": "OFF",
        "LLAMA_BUILD_TOOLS": "ON",
        "LLAMA_BUILD_SERVER": "ON",
        "LLAMA_BUILD_APP": "OFF",
        "GGML_NATIVE": "OFF",
        "GGML_OPENMP": "OFF",
        "GGML_METAL": "ON" if backend == "metal" else "OFF",
        "GGML_CUDA": "ON" if backend == "cuda" else "OFF",
        "GGML_VULKAN": "ON" if backend == "vulkan" else "OFF",
    }
    if target_os == "darwin":
        expected["LLAMA_OPENSSL"] = "OFF"
    for key, expected_value in expected.items():
        if values.get(key, "").upper() != expected_value.upper():
            raise RuntimeBuildError(f"cmake_cache_configuration_mismatch:{key}")

    required = (
        "CMAKE_CACHE_MAJOR_VERSION",
        "CMAKE_CACHE_MINOR_VERSION",
        "CMAKE_CACHE_PATCH_VERSION",
        "CMAKE_CXX_COMPILER",
        "CMAKE_CXX_COMPILER_ID",
        "CMAKE_CXX_COMPILER_VERSION",
        "CMAKE_MAKE_PROGRAM",
    )
    if any(not values.get(key) for key in required):
        raise RuntimeBuildError("cmake_cache_toolchain_identity_missing")

    evidence_keys = (
        *expected.keys(),
        *required,
        "CMAKE_C_COMPILER",
        "CMAKE_C_COMPILER_ID",
        "CMAKE_C_COMPILER_VERSION",
    )
    return {
        "cache_sha256": hashlib.sha256(raw).hexdigest(),
        "cmake_version": ".".join(
            values[key]
            for key in (
                "CMAKE_CACHE_MAJOR_VERSION",
                "CMAKE_CACHE_MINOR_VERSION",
                "CMAKE_CACHE_PATCH_VERSION",
            )
        ),
        "selected_cache_values": {
            key: values[key] for key in evidence_keys if key in values
        },
        "limitations": [
            "The CMake cache is local build evidence, not a signed attestation.",
            "It does not prove that the packaged binaries were produced from the reported source revision.",
        ],
    }


def _write_json_report(path: Path, report: dict[str, object]) -> None:
    """Atomically create a private JSON report without replacing an existing path."""
    if path.is_symlink() or path.exists():
        raise RuntimeBuildError("report_output_must_not_already_exist")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=".llama-build-report-", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        if os.name == "posix":
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as exc:
            raise RuntimeBuildError("report_output_must_not_already_exist") from exc
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    temporary.unlink(missing_ok=True)


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _archive_install_tree(install_root: Path, output_temp: Path, entrypoint: str) -> None:
    safe_entrypoint = PurePosixPath(entrypoint)
    if (
        safe_entrypoint.is_absolute()
        or not safe_entrypoint.parts
        or any(part in {"", ".", ".."} for part in safe_entrypoint.parts)
        or "\\" in entrypoint
    ):
        raise RuntimeBuildError("unsafe_entrypoint_path")
    if install_root.is_symlink() or not install_root.is_dir():
        raise RuntimeBuildError("install_root_must_be_directory_not_symlink")

    files: list[tuple[str, Path]] = []
    for item in sorted(install_root.rglob("*"), key=lambda path: path.relative_to(install_root).as_posix()):
        relative = item.relative_to(install_root).as_posix()
        if item.is_symlink():
            try:
                resolved = item.resolve(strict=True)
                resolved.relative_to(install_root.resolve())
            except (OSError, ValueError) as exc:
                raise RuntimeBuildError("installed_symlink_escapes_or_is_broken") from exc
            if not resolved.is_file():
                raise RuntimeBuildError("installed_symlink_target_not_regular_file")
            files.append((relative, resolved))
        elif item.is_file():
            files.append((relative, item))
        elif not item.is_dir():
            raise RuntimeBuildError("installed_special_file_rejected")

    names = [name for name, _ in files]
    if len(names) != len(set(names)):
        raise RuntimeBuildError("duplicate_installed_path")
    if safe_entrypoint.as_posix() not in names:
        raise RuntimeBuildError("runtime_entrypoint_missing_from_install_tree")

    output_temp.parent.mkdir(parents=True, exist_ok=True)
    with output_temp.open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                for name, source_file in files:
                    resolved = source_file.resolve(strict=True)
                    try:
                        resolved.relative_to(install_root.resolve())
                    except ValueError as exc:
                        raise RuntimeBuildError("installed_file_escapes_install_root") from exc
                    info = tarfile.TarInfo(name=name)
                    info.size = source_file.stat().st_size
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    info.mtime = 0
                    info.mode = 0o755 if (source_file.stat().st_mode & 0o111 or name == entrypoint or name.lower().endswith(".exe")) else 0o644
                    with source_file.open("rb") as handle:
                        archive.addfile(info, handle)


def build_runtime_archive(
    source: Path,
    build_dir: Path,
    output: Path,
    *,
    expected_revision: str,
    target_os: str,
    architecture: str,
    backend: str,
    jobs: int,
    timeout: int,
) -> dict[str, object]:
    """Build the text llama-cli and multimodal-capable llama-server, then package both."""
    if source.is_symlink():
        raise RuntimeBuildError("source_must_be_directory_not_symlink")
    source = source.resolve()
    source_info = _validate_source(source, expected_revision)
    host_os, host_arch = _host_target()
    if (target_os, architecture) != (host_os, host_arch):
        raise RuntimeBuildError("cross_compilation_not_supported_by_this_builder")
    _validate_backend(target_os, architecture, backend)
    if jobs < 1 or timeout < 1:
        raise RuntimeBuildError("invalid_build_limits")

    build_dir = build_dir.parent.resolve() / build_dir.name
    output = output.parent.resolve() / output.name
    output_parent = output.parent
    if _inside(build_dir, source) or _inside(output, source):
        raise RuntimeBuildError("build_and_output_must_be_outside_source_checkout")
    if _inside(output, build_dir):
        raise RuntimeBuildError("output_must_be_outside_build_directory")
    if build_dir.is_symlink():
        raise RuntimeBuildError("build_directory_must_not_be_symlink")
    if build_dir.exists() and (not build_dir.is_dir() or any(build_dir.iterdir())):
        raise RuntimeBuildError("build_directory_must_be_missing_or_empty")
    if output.is_symlink() or output.exists():
        raise RuntimeBuildError("output_must_not_already_exist")
    if output.suffixes[-2:] != [".tar", ".gz"]:
        raise RuntimeBuildError("output_must_end_in_tar_gz")

    build_dir.mkdir(parents=True, exist_ok=True)
    output_parent.mkdir(parents=True, exist_ok=True)
    entrypoint = "bin/llama-cli.exe" if target_os == "windows" else "bin/llama-cli"
    with tempfile.TemporaryDirectory(prefix="llama-runtime-stage-", dir=output_parent) as stage_name:
        stage = Path(stage_name) / "install"
        stage.mkdir()
        flags = {
            "GGML_METAL": backend == "metal",
            "GGML_CUDA": backend == "cuda",
            "GGML_VULKAN": backend == "vulkan",
        }
        configure = [
            "cmake", "-S", str(source), "-B", str(build_dir), "-G", "Ninja",
            "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_INSTALL_PREFIX={stage}",
            *([ "-DCMAKE_INSTALL_RPATH=@loader_path/../lib" ] if target_os == "darwin" else []),
            *([ "-DLLAMA_OPENSSL=OFF" ] if target_os == "darwin" else []),
            "-DLLAMA_BUILD_TESTS=OFF",
            "-DLLAMA_BUILD_EXAMPLES=OFF",
            "-DLLAMA_BUILD_TOOLS=ON",
            "-DLLAMA_BUILD_SERVER=ON",
            "-DLLAMA_BUILD_APP=OFF",
            "-DGGML_NATIVE=OFF",
            "-DGGML_OPENMP=OFF",
            *[f"-D{key}={'ON' if value else 'OFF'}" for key, value in flags.items()],
        ]
        _run_build_command(configure, timeout)
        cmake_evidence = _read_cmake_build_evidence(
            build_dir, target_os=target_os, backend=backend
        )
        _run_build_command(["cmake", "--build", str(build_dir), "--config", "Release", "--parallel", str(jobs)], timeout)
        _run_build_command(["cmake", "--install", str(build_dir), "--config", "Release"], timeout)

        fd, temp_name = tempfile.mkstemp(prefix=".llama-runtime-", suffix=".tar.gz", dir=output_parent)
        os.close(fd)
        temporary_archive = Path(temp_name)
        temporary_archive.unlink()
        try:
            _archive_install_tree(stage, temporary_archive, entrypoint)
            artifact = inspect_runtime_artifact(
                temporary_archive,
                archive_format="tar.gz",
                entrypoint=entrypoint,
            )
            try:
                os.link(temporary_archive, output)
            except FileExistsError as exc:
                raise RuntimeBuildError("output_must_not_already_exist") from exc
        finally:
            temporary_archive.unlink(missing_ok=True)

    return {
        "schema_version": 2,
        "status": "local_runtime_archive_created",
        "source": source_info,
        "target": {"os": target_os, "architecture": architecture, "backend": backend},
        "build": {
            "configuration": "Release",
            "generator": "Ninja",
            "llama_build_tests": False,
            "llama_build_examples": False,
            "llama_build_tools": True,
            "llama_build_server": True,
            "llama_build_app": False,
            "llama_server_multimodal_enabled": True,
            "llama_openssl_option": "OFF" if target_os == "darwin" else "upstream_default",
            "https_support": "disabled_by_builder" if target_os == "darwin" else "upstream_cmake_default",
            "build_scope": "all_enabled_tools_required_by_cmake_install",
            "multimodal_entrypoint": "bin/llama-server",
            "ggml_native": False,
            "ggml_openmp": False,
            "toolchain_versions": "CMake/Ninja/compiler versions are not pinned by this builder.",
        },
        "build_evidence": cmake_evidence,
        "artifact": {**artifact, "path": str(output)},
        "claims": {
            "archive_metadata_normalized": True,
            "binary_bit_for_bit_reproducible": False,
            "source_artifact_linkage_verified": False,
            "upstream_provenance_verified": False,
            "runtime_trust_established": False,
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--os", choices=("darwin", "windows"), required=True)
    parser.add_argument("--architecture", choices=("arm64", "x86_64"), required=True)
    parser.add_argument("--backend", choices=("cpu", "metal", "cuda", "vulkan"), required=True)
    parser.add_argument("--jobs", type=int, default=max(1, os.cpu_count() or 1))
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument(
        "--report-output", type=Path,
        help="Write the machine-readable build report to a new file (never overwrite)",
    )
    args = parser.parse_args(argv)
    try:
        if args.report_output is not None:
            report_path = args.report_output
            if report_path.is_symlink() or report_path.exists():
                raise RuntimeBuildError("report_output_must_not_already_exist")
            resolved_report = report_path.parent.resolve() / report_path.name
            resolved_source = args.source.resolve()
            resolved_build = args.build_dir.parent.resolve() / args.build_dir.name
            resolved_output = args.output.parent.resolve() / args.output.name
            if (
                resolved_report in {resolved_source, resolved_build, resolved_output}
                or _inside(resolved_report, resolved_source)
                or _inside(resolved_report, resolved_build)
            ):
                raise RuntimeBuildError("report_output_must_be_outside_source_and_build")
        report = build_runtime_archive(
            args.source, args.build_dir, args.output,
            expected_revision=args.revision, target_os=args.os,
            architecture=args.architecture, backend=args.backend,
            jobs=args.jobs, timeout=args.timeout,
        )
        if args.report_output is not None:
            _write_json_report(args.report_output, report)
    except (ArtifactInspectionError, RuntimeBuildError, OSError) as exc:
        print(f"llama.cpp runtime build rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
