#!/usr/bin/env python3
"""Audit a locally built llama.cpp archive before Runtime Manifest v2 preparation.

This records facts measured from a clean, pinned upstream checkout and a local
archive. It does not prove that the archive was produced from that checkout,
verify upstream release provenance, or establish runtime trust.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Sequence

from scripts.inspect_runtime_artifact import ArtifactInspectionError, inspect_runtime_artifact

_UPSTREAM_REMOTE = re.compile(r"^(?:https://github\\.com/ggml-org/llama\\.cpp(?:\\.git)?|git@github\\.com:ggml-org/llama\\.cpp(?:\\.git)?)$")
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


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


def audit_llama_cpp_build(
    source: Path,
    archive: Path,
    *,
    expected_revision: str,
    archive_format: str,
    entrypoint: str,
    max_entries: int = 20_000,
    max_unpacked_bytes: int = 8 * 1024**3,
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
    submodule_status = _git(source, "submodule", "status", "--recursive")
    if any(line and line[0] in "-+U" for line in submodule_status.splitlines()):
        raise BuildAuditError("source_submodule_state_invalid")

    artifact = inspect_runtime_artifact(
        archive,
        archive_format=archive_format,
        entrypoint=entrypoint,
        max_entries=max_entries,
        max_unpacked_bytes=max_unpacked_bytes,
    )
    return {
        "schema_version": 1,
        "source": {
            "repository": "https://github.com/ggml-org/llama.cpp",
            "origin_url": origin_urls[0],
            "revision": revision,
            "checkout_clean": True,
            "submodules_initialized": True,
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
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit_llama_cpp_build(
            args.source, args.archive, expected_revision=args.revision,
            archive_format=args.format, entrypoint=args.entrypoint,
            max_entries=args.max_entries, max_unpacked_bytes=args.max_unpacked_bytes,
        )
        _atomic_write(args.output, (json.dumps(report, indent=2, sort_keys=True) + "\\n").encode("utf-8"))
    except (ArtifactInspectionError, BuildAuditError, OSError) as exc:
        print(f"llama.cpp build audit rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "local_build_audit_report_created",
        "output": str(args.output),
        "source_artifact_linkage_verified": False,
        "runtime_trust_established": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
