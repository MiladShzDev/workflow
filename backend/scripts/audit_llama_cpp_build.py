"""Audit a locally built llama.cpp archive before Runtime Manifest v2 preparation.

This records facts measured from a clean, pinned upstream checkout and a local
archive. The optional macOS portability audit inspects every packaged Mach-O
file with Apple's otool and rejects machine-local Homebrew dependencies/RPATHs.
Neither mode proves source/artifact linkage, upstream provenance, or runtime trust.
"""
from __future__ import annotations

import argparse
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

from scripts.inspect_runtime_artifact import (
    ArtifactInspectionError,
    inspect_runtime_artifact,
)

_UPSTREAM_REMOTE = re.compile(r"^(?:https://github\.com/ggml-org/llama\.cpp(?:\.git)?|git@github\.com:ggml-org/llama\.cpp(?:\.git)?)$")
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_MACHO_MAGICS = {
    b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
    b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",
    b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",
}
_NONPORTABLE_PREFIXES = ("/opt/homebrew/", "/usr/local/")


class BuildAuditError(ValueError):
    """The source checkout or artifact does not meet audit requirements."""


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
        raise BuildAuditError("git_inspection_failed") from exc
    return result.stdout.strip()


def _run_otool(path: Path, option: str) -> str:
    if option not in {"-L", "-l"}:
        raise BuildAuditError("unsupported_otool_operation")
    try:
        result = subprocess.run(
            ["/usr/bin/otool", option, str(path)],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
            shell=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise BuildAuditError("macos_otool_inspection_failed") from exc
    return result.stdout


def _otool_dependencies(output: str) -> list[str]:
    lines = output.splitlines()
    dependencies: list[str] = []
    for line in lines[1:]:
        value = line.strip()
        if not value:
            continue
        dependency = value.split(" (compatibility version ", 1)[0]
        if dependency:
            dependencies.append(dependency)
    return dependencies


def _otool_rpaths(output: str) -> list[str]:
    rpaths: list[str] = []
    awaiting_path = False
    for line in output.splitlines():
        value = line.strip()
        if value == "cmd LC_RPATH":
            awaiting_path = True
        elif awaiting_path and value.startswith("path "):
            rpaths.append(value[5:].split(" (offset ", 1)[0])
            awaiting_path = False
        elif awaiting_path and value.startswith("cmd "):
            awaiting_path = False
    return rpaths


def audit_macos_macho_portability(
    archive_path: Path,
    *,
    entrypoint: str,
    max_macho_bytes: int = 2 * 1024**3,
) -> dict[str, object]:
    """Inspect every Mach-O member without extracting untrusted archive paths."""
    if platform.system().lower() != "darwin":
        raise BuildAuditError("macos_portability_audit_requires_macos_host")
    if archive_path.is_symlink() or not archive_path.is_file():
        raise BuildAuditError("artifact_must_be_regular_non_symlink_file")
    if max_macho_bytes < 4:
        raise BuildAuditError("invalid_macho_size_limit")

    inspected: list[dict[str, object]] = []
    total_macho_bytes = 0
    with tempfile.TemporaryDirectory(prefix="myagent-llama-macho-audit-") as temporary:
        root = Path(temporary)
        try:
            with tarfile.open(archive_path, mode="r:gz") as tar:
                for member in tar:
                    if not member.isfile():
                        # The structural archive inspector rejects these first;
                        # keep this second pass independently fail-closed.
                        raise BuildAuditError("archive_special_file_rejected")
                    relative = PurePosixPath(member.name)
                    if relative.is_absolute() or not relative.parts or any(
                        part in {"", ".", ".."} for part in relative.parts
                    ):
                        raise BuildAuditError("unsafe_archive_member_path")
                    source_stream = tar.extractfile(member)
                    if source_stream is None:
                        raise BuildAuditError("archive_member_unreadable")
                    with source_stream:
                        magic = source_stream.read(4)
                        if magic not in _MACHO_MAGICS:
                            continue
                        if member.size > max_macho_bytes:
                            raise BuildAuditError("macho_file_size_limit_exceeded")
                        total_macho_bytes += member.size
                        if total_macho_bytes > 4 * 1024**3:
                            raise BuildAuditError("total_macho_size_limit_exceeded")
                        destination = root.joinpath(*relative.parts)
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        with destination.open("xb") as output:
                            output.write(magic)
                            while chunk := source_stream.read(1024 * 1024):
                                output.write(chunk)

                    dependencies = _otool_dependencies(_run_otool(destination, "-L"))
                    rpaths = _otool_rpaths(_run_otool(destination, "-l"))
                    inspected.append({
                        "path": relative.as_posix(),
                        "dependencies": dependencies,
                        "rpaths": rpaths,
                    })
        except (tarfile.TarError, OSError, EOFError) as exc:
            raise BuildAuditError("macho_archive_inspection_failed") from exc

    if not inspected:
        raise BuildAuditError("no_macho_files_found")
    entrypoint_record = next((item for item in inspected if item["path"] == entrypoint), None)
    if entrypoint_record is None:
        raise BuildAuditError("runtime_entrypoint_is_not_macho")
    forbidden = [
        f"{item['path']}: {reference}"
        for item in inspected
        for reference in [*item["dependencies"], *item["rpaths"]]
        if any(reference == prefix.rstrip("/") or reference.startswith(prefix) for prefix in _NONPORTABLE_PREFIXES)
    ]
    if forbidden:
        raise BuildAuditError("nonportable_macos_dependency:" + ";".join(forbidden[:20]))

    return {
        "status": "passed",
        "macho_file_count": len(inspected),
        "macho_files": inspected,
        "forbidden_prefixes": list(_NONPORTABLE_PREFIXES),
        "nonportable_references": [],
    }


def audit_llama_cpp_build(
    source: Path,
    archive: Path,
    *,
    expected_revision: str,
    archive_format: str,
    entrypoint: str,
    max_entries: int = 20_000,
    max_unpacked_bytes: int = 8 * 1024**3,
    macos_portability_audit: bool = False,
) -> dict[str, object]:
    """Return measured build-source and archive facts without asserting linkage."""
    if not _REVISION.fullmatch(expected_revision):
        raise BuildAuditError("expected_revision_must_be_immutable_git_oid")
    if source.is_symlink() or not source.is_dir():
        raise BuildAuditError("source_must_be_directory_not_symlink")

    revision = _git(source, "rev-parse", "--verify", "HEAD^{commit}")
    if revision != expected_revision:
        raise BuildAuditError("source_revision_mismatch")
    remotes = _git(source, "remote", "-v").splitlines()
    origin_urls = [line.split()[1] for line in remotes if line.split() and line.split()[0] == "origin"]
    if not origin_urls or any(not _UPSTREAM_REMOTE.fullmatch(url) for url in origin_urls):
        raise BuildAuditError("source_origin_not_official_llama_cpp")
    if len(set(origin_urls)) != 1:
        raise BuildAuditError("source_origin_urls_disagree")
    if _git(source, "status", "--porcelain", "--untracked-files=all"):
        raise BuildAuditError("source_checkout_not_clean")
    submodule_status = _git(source, "submodule", "status", "--recursive").splitlines()
    if any(line and line[0] in "-+U" for line in submodule_status):
        raise BuildAuditError("source_submodule_state_invalid")

    artifact = inspect_runtime_artifact(
        archive,
        archive_format=archive_format,
        entrypoint=entrypoint,
        max_entries=max_entries,
        max_unpacked_bytes=max_unpacked_bytes,
    )
    report: dict[str, object] = {
        "schema_version": 2,
        "source": {
            "repository": "https://github.com/ggml-org/llama.cpp",
            "origin_url": origin_urls[0],
            "revision": revision,
            "checkout_clean": True,
            "submodules_initialized": True,
            "submodule_status": submodule_status,
        },
        "artifact": artifact,
        "audit": {
            "source_artifact_linkage_verified": False,
            "upstream_provenance_verified": False,
            "runtime_trust_established": False,
            "limitations": [
                "A clean pinned source checkout does not prove the archive was built from it.",
                "Build logs, toolchain versions, configuration and a reproducible rebuild comparison must be reviewed separately.",
                "This report is not a signed attestation and must not enable runtime acquisition.",
            ],
        },
    }
    if macos_portability_audit:
        if archive_format != "tar.gz":
            raise BuildAuditError("macos_portability_audit_requires_tar_gz")
        report["macos_portability"] = audit_macos_macho_portability(
            archive, entrypoint=entrypoint
        )
    return report


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise BuildAuditError("output_must_not_be_symlink")
    fd, temporary_name = tempfile.mkstemp(prefix=".llama-build-audit-", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        if os.name == "posix":
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Local llama.cpp Git checkout")
    parser.add_argument("--revision", required=True, help="Exact upstream Git commit object ID")
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--format", required=True, choices=("zip", "tar.gz"))
    parser.add_argument("--entrypoint", required=True)
    parser.add_argument("--max-entries", type=int, default=20_000)
    parser.add_argument("--max-unpacked-bytes", type=int, default=8 * 1024**3)
    parser.add_argument(
        "--macos-portability-audit",
        action="store_true",
        help="Inspect every Mach-O dependency and LC_RPATH with /usr/bin/otool (macOS host only)",
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit_llama_cpp_build(
            args.source, args.archive, expected_revision=args.revision,
            archive_format=args.format, entrypoint=args.entrypoint,
            max_entries=args.max_entries, max_unpacked_bytes=args.max_unpacked_bytes,
            macos_portability_audit=args.macos_portability_audit,
        )
        _atomic_write(args.output, (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    except (ArtifactInspectionError, BuildAuditError, OSError) as exc:
        print(f"llama.cpp build audit rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "local_build_audit_report_created",
        "output": str(args.output),
        "source_artifact_linkage_verified": False,
        "runtime_trust_established": False,
        "macos_portability_audit": args.macos_portability_audit,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
