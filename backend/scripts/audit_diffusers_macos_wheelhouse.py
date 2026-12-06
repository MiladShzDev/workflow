"""Audit a target-host Diffusers wheelhouse without installing or importing packages.

Produces an SPDX 2.3 package SBOM, license metadata inventory, and a bounded
Mach-O dependency report. This is a review aid, not publisher authentication,
legal advice, a signed release, or an installability decision.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from email.parser import Parser
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

MAX_REPORT_BYTES = 32 * 1024 * 1024
MAX_ARCHIVE_BYTES = 6 * 1024**3
MAX_WHEEL_BYTES = 2 * 1024**3
MAX_WHEELS = 128
MAX_ENTRIES = 100_000
MAX_METADATA_BYTES = 1024 * 1024
MAX_LICENSE_FILES = 128
MAX_LICENSE_BYTES = 2 * 1024 * 1024
MAX_NATIVE_FILES = 256
MAX_WHEEL_MEMBER_BYTES = 2 * 1024**3
MAX_WHEELHOUSE_UNPACKED_BYTES = 8 * 1024**3
MAX_TOTAL_WHEEL_ENTRIES = 250_000
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_MACHO_MAGICS = {
    b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
    b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",
    b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",
}


class DiffusersWheelhouseAuditError(ValueError):
    """The supplied wheelhouse evidence is malformed or inconsistent."""


def _json_file(path: Path, limit: int) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise DiffusersWheelhouseAuditError("audit_input_file_invalid")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise DiffusersWheelhouseAuditError("audit_input_json_invalid") from exc
    if not isinstance(value, dict):
        raise DiffusersWheelhouseAuditError("audit_input_json_invalid")
    return value


def _sha256_stream(stream) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        size += len(chunk)
        digest.update(chunk)
    return digest.hexdigest(), size


def _safe_member(info) -> str:
    name = info.filename
    path = PurePosixPath(name)
    mode = info.external_attr >> 16
    if (
        not name or "\\" in name or path.is_absolute()
        or any(part in {"", ".", ".."} for part in path.parts)
        or stat.S_ISLNK(mode) or info.flag_bits & 1
    ):
        raise DiffusersWheelhouseAuditError("wheelhouse_archive_member_unsafe")
    return name


def _validate_audit_host(
    target: dict, *, actual_host: dict[str, str] | None = None,
) -> None:
    """Require the audit process to run on the exact wheel-resolution host.

    PEP 508 markers and wheel tags are evaluated against the running Python
    process. Comparing only the caller-supplied target document would allow a
    report for macOS arm64 to be audited on a different host with a different
    marker environment.
    """
    if actual_host is None:
        machine = platform.machine().lower()
        actual_host = {
            "os": sys.platform,
            "architecture": "arm64" if machine in {"arm64", "aarch64"} else machine,
            "python_implementation": platform.python_implementation().lower(),
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
            "python_full_version": platform.python_version(),
            "macos_version": platform.mac_ver()[0],
        }

    required = (
        "os", "architecture", "python_implementation",
        "python_version", "python_full_version", "macos_version",
    )
    if (
        not isinstance(actual_host, dict)
        or any(not isinstance(actual_host.get(key), str) for key in required)
        or actual_host.get("os") != "darwin"
        or actual_host.get("architecture") != "arm64"
        or actual_host.get("python_implementation") != "cpython"
        or actual_host.get("python_version") != "3.14"
        or target.get("backend") != "metal"
        or any(target.get(key) != actual_host.get(key) for key in required)
    ):
        raise DiffusersWheelhouseAuditError("wheelhouse_audit_host_mismatch")

    try:
        python_version = tuple(
            int(part) for part in actual_host["python_full_version"].split(".")[:3]
        )
        macos_version = tuple(
            int(part) for part in actual_host["macos_version"].split(".")[:2]
        )
    except (TypeError, ValueError) as exc:
        raise DiffusersWheelhouseAuditError(
            "wheelhouse_audit_host_mismatch"
        ) from exc
    if (
        len(python_version) != 3 or python_version < (3, 14, 6)
        or len(macos_version) != 2 or macos_version < (15, 0)
    ):
        raise DiffusersWheelhouseAuditError("wheelhouse_audit_host_mismatch")


def _resolver_inventory(payload: dict) -> dict[str, dict]:
    installs = payload.get("install")
    if payload.get("version") != "1" or not isinstance(installs, list) or not 1 <= len(installs) <= MAX_WHEELS:
        raise DiffusersWheelhouseAuditError("pip_resolution_report_invalid")
    result: dict[str, dict] = {}
    for item in installs:
        if not isinstance(item, dict) or item.get("is_direct") is not False or item.get("is_yanked") is not False:
            raise DiffusersWheelhouseAuditError("pip_resolution_entry_invalid")
        metadata = item.get("metadata")
        download = item.get("download_info")
        if not isinstance(metadata, dict) or not isinstance(download, dict):
            raise DiffusersWheelhouseAuditError("pip_resolution_entry_invalid")
        name, version, url = metadata.get("name"), metadata.get("version"), download.get("url")
        archive_info = download.get("archive_info")
        hashes = archive_info.get("hashes") if isinstance(archive_info, dict) else None
        digest = hashes.get("sha256") if isinstance(hashes, dict) else None
        parsed = urlsplit(url) if isinstance(url, str) else None
        if (
            not isinstance(name, str) or not isinstance(version, str)
            or parsed is None or parsed.scheme != "https"
            or parsed.hostname != "files.pythonhosted.org"
            or parsed.username or parsed.password or parsed.port not in (None, 443)
            or parsed.query or parsed.fragment or not parsed.path.lower().endswith(".whl")
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
        ):
            raise DiffusersWheelhouseAuditError("pip_resolution_artifact_invalid")
        filename = parsed.path.rsplit("/", 1)[-1]
        try:
            wheel_name, wheel_version, _build, tags = parse_wheel_filename(filename)
        except (TypeError, ValueError) as exc:
            raise DiffusersWheelhouseAuditError("pip_resolution_wheel_invalid") from exc
        project = canonicalize_name(name)
        if (
            canonicalize_name(str(wheel_name)) != project
            or str(wheel_version) != version
            or not tags.intersection(set(sys_tags()))
            or project in result
        ):
            raise DiffusersWheelhouseAuditError("pip_resolution_identity_invalid")
        result[project] = {
            "project": project, "version": version, "filename": filename,
            "url": url, "sha256": digest,
            "requires_dist": metadata.get("requires_dist") or [],
            "requires_python": metadata.get("requires_python"),
        }
    return result



def _dependency_relationships(
    packages: dict[str, dict], root_requirements: list[str],
) -> tuple[list[tuple[str, str]], set[str]]:
    """Resolve the active PEP 508 dependency graph for this target environment."""
    if not isinstance(root_requirements, list) or not root_requirements:
        raise DiffusersWheelhouseAuditError("wheelhouse_root_requirements_missing")

    roots: set[str] = set()
    requested_extras: dict[str, set[str]] = {
        project: set() for project in packages
    }
    for raw_requirement in root_requirements:
        if not isinstance(raw_requirement, str):
            raise DiffusersWheelhouseAuditError("wheelhouse_root_requirement_invalid")
        try:
            requirement = Requirement(raw_requirement)
        except (TypeError, ValueError) as exc:
            raise DiffusersWheelhouseAuditError(
                "wheelhouse_root_requirement_invalid"
            ) from exc
        if requirement.url:
            raise DiffusersWheelhouseAuditError("wheelhouse_direct_url_dependency_rejected")
        project = canonicalize_name(requirement.name)
        package = packages.get(project)
        if package is None or not requirement.specifier.contains(
            package["version"], prereleases=True
        ):
            raise DiffusersWheelhouseAuditError("wheelhouse_root_requirement_unresolved")
        roots.add(project)
        requested_extras[project].update(requirement.extras)

    environment = default_environment()
    edges: set[tuple[str, str]] = set()
    # Extras can be requested transitively, so evaluate markers to a fixed point.
    for _iteration in range(MAX_WHEELS + 1):
        changed = False
        for project, package in packages.items():
            extras = requested_extras[project] or {""}
            for raw_requirement in package.get("requires_dist") or []:
                if not isinstance(raw_requirement, str):
                    raise DiffusersWheelhouseAuditError(
                        "wheelhouse_dependency_metadata_invalid"
                    )
                try:
                    requirement = Requirement(raw_requirement)
                except (TypeError, ValueError) as exc:
                    raise DiffusersWheelhouseAuditError(
                        "wheelhouse_dependency_metadata_invalid"
                    ) from exc
                if requirement.url:
                    raise DiffusersWheelhouseAuditError(
                        "wheelhouse_direct_url_dependency_rejected"
                    )
                if requirement.marker and not any(
                    requirement.marker.evaluate({**environment, "extra": extra})
                    for extra in extras
                ):
                    continue
                dependency = canonicalize_name(requirement.name)
                resolved = packages.get(dependency)
                if resolved is None or not requirement.specifier.contains(
                    resolved["version"], prereleases=True
                ):
                    raise DiffusersWheelhouseAuditError(
                        "wheelhouse_dependency_closure_incomplete"
                    )
                edges.add((project, dependency))
                before = len(requested_extras[dependency])
                requested_extras[dependency].update(requirement.extras)
                changed = changed or len(requested_extras[dependency]) != before
        if not changed:
            break
    else:
        raise DiffusersWheelhouseAuditError("wheelhouse_dependency_graph_unbounded")

    reachable = set(roots)
    pending = list(roots)
    adjacency: dict[str, set[str]] = {}
    for source, target in edges:
        adjacency.setdefault(source, set()).add(target)
    while pending:
        current = pending.pop()
        for dependency in adjacency.get(current, ()):
            if dependency not in reachable:
                reachable.add(dependency)
                pending.append(dependency)
    if reachable != set(packages):
        raise DiffusersWheelhouseAuditError("wheelhouse_dependency_graph_orphan_package")
    return sorted(edges), roots


def _license_inventory(archive: ZipFile, dist_info: str) -> tuple[list[dict], str]:
    candidates = []
    for info in archive.infolist():
        name = info.filename
        if name.startswith(dist_info + "/"):
            relative = name[len(dist_info) + 1:]
            if (
                relative.startswith("licenses/")
                or (
                    "/" not in relative
                    and relative.upper().startswith(("LICENSE", "COPYING", "NOTICE"))
                )
            ) and not info.is_dir():
                candidates.append(info)
    if len(candidates) > MAX_LICENSE_FILES:
        wheel_label = PurePosixPath(dist_info).name[:200]
        raise DiffusersWheelhouseAuditError(
            f"wheel_license_file_count_limit:{wheel_label}:"
            f"{len(candidates)}>{MAX_LICENSE_FILES}"
        )
    records = []
    total = 0
    for info in candidates:
        if info.file_size > MAX_LICENSE_BYTES:
            raise DiffusersWheelhouseAuditError("wheel_license_file_size_limit")
        total += info.file_size
        if total > MAX_LICENSE_BYTES:
            raise DiffusersWheelhouseAuditError("wheel_license_total_size_limit")
        with archive.open(info) as stream:
            digest, size = _sha256_stream(stream)
        records.append({"path": info.filename, "size_bytes": size, "sha256": digest})
    return records, ""


def _macho_magic(archive: ZipFile, info) -> bool:
    if info.is_dir() or info.file_size < 4:
        return False
    with archive.open(info) as stream:
        return stream.read(4) in _MACHO_MAGICS


def _otool_list_values(output: str) -> list[str]:
    """Extract otool -L/-D entries, excluding per-slice universal-binary headers."""
    values = []
    for line in output.splitlines()[1:]:
        value = line.strip()
        if not value or re.fullmatch(r".+ \\(architecture [^)]+\\):", value):
            continue
        value = value.split(" (compatibility version", 1)[0].strip()
        if value:
            values.append(value)
    return values


def _otool_rpaths(output: str) -> list[str]:
    rpaths = []
    lines = output.splitlines()
    for index, line in enumerate(lines):
        if line.strip() != "cmd LC_RPATH":
            continue
        for candidate in lines[index + 1:index + 5]:
            value = candidate.strip()
            if value.startswith("path ") and " (offset " in value:
                rpaths.append(value[5:].split(" (offset ", 1)[0])
                break
    return rpaths


def _inspect_native_binary(path: Path) -> dict:
    tools = {name: shutil.which(name) for name in ("otool", "lipo")}
    if not all(tools.values()):
        return {
            "path": path.name, "status": "tooling_unavailable",
            "dependencies": [], "install_id": None, "rpaths": [], "architectures": [],
        }
    try:
        linked = subprocess.run(
            [tools["otool"], "-L", str(path)], check=False, capture_output=True,
            text=True, timeout=20,
        )
        install = subprocess.run(
            [tools["otool"], "-D", str(path)], check=False, capture_output=True,
            text=True, timeout=20,
        )
        load_commands = subprocess.run(
            [tools["otool"], "-l", str(path)], check=False, capture_output=True,
            text=True, timeout=20,
        )
        arches = subprocess.run(
            [tools["lipo"], "-archs", str(path)], check=False, capture_output=True,
            text=True, timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {
            "path": path.name, "status": "inspection_failed",
            "dependencies": [], "install_id": None, "rpaths": [], "architectures": [],
        }
    if (
        linked.returncode or arches.returncode or load_commands.returncode
        or len(linked.stdout) > 256 * 1024 or len(install.stdout) > 4096
        or len(load_commands.stdout) > 256 * 1024 or len(arches.stdout) > 4096
    ):
        return {
            "path": path.name, "status": "inspection_failed",
            "dependencies": [], "install_id": None, "rpaths": [], "architectures": [],
        }
    install_ids = _otool_list_values(install.stdout) if install.returncode == 0 else []
    install_id = install_ids[0] if install_ids else None
    dependencies = _otool_list_values(linked.stdout)
    # The first otool -L entry for a dylib is its own LC_ID_DYLIB, not a dependency.
    if install_id and dependencies and dependencies[0] == install_id:
        dependencies.pop(0)
    architectures = arches.stdout.strip().split()
    return {
        "path": path.name, "status": "inspected", "dependencies": dependencies,
        "install_id": install_id, "rpaths": _otool_rpaths(load_commands.stdout),
        "architectures": architectures,
    }


def _is_system_library(path: str) -> bool:
    return path.startswith(("/System/Library/", "/usr/lib/"))


def _inside_wheel(candidate: Path, wheel_root: Path) -> bool:
    try:
        candidate.resolve(strict=True).relative_to(wheel_root.resolve(strict=True))
    except (OSError, ValueError):
        return False
    return candidate.is_file()


def _resolve_native_dependency(
    dependency: str, binary_path: Path, wheel_root: Path, rpaths: list[str],
) -> dict:
    if dependency.startswith("/") and _is_system_library(dependency):
        return {"dependency": dependency, "status": "system"}
    candidates = []
    if dependency.startswith("@loader_path/"):
        candidates.append(binary_path.parent / dependency[len("@loader_path/"):])
    elif dependency.startswith("@rpath/"):
        suffix = dependency[len("@rpath/"):]
        for rpath in rpaths:
            if rpath == "@loader_path":
                candidates.append(binary_path.parent / suffix)
            elif rpath.startswith("@loader_path/"):
                candidates.append(binary_path.parent / rpath[len("@loader_path/"):] / suffix)
            elif rpath.startswith("/"):
                candidates.append(Path(rpath) / suffix)
    elif dependency.startswith("/"):
        return {"dependency": dependency, "status": "unresolved"}
    else:
        return {"dependency": dependency, "status": "unresolved"}

    for candidate in candidates:
        candidate_text = str(candidate)
        if candidate.is_absolute() and _is_system_library(candidate_text):
            return {"dependency": dependency, "status": "system", "resolved_path": candidate_text}
        if _inside_wheel(candidate, wheel_root):
            return {
                "dependency": dependency, "status": "bundled",
                "resolved_member": candidate.resolve().relative_to(wheel_root.resolve()).as_posix(),
            }
    return {"dependency": dependency, "status": "unresolved"}


def _inspect_native_payloads(native_files: list[tuple], staging: Path) -> tuple[list[dict], list[dict]]:
    """Extract every Mach-O member before resolving any intra-wheel references.

    A dependency can appear later in ZIP member order than its consumer. A
    single extract-and-resolve pass therefore creates false unresolved results.
    """
    extracted_files = []
    for wheel_name, member_name, wheel_path, info in native_files:
        extracted = staging.joinpath(
            "native", wheel_name, *PurePosixPath(member_name).parts
        )
        extracted.parent.mkdir(parents=True, exist_ok=True)
        with (
            ZipFile(wheel_path) as wheel,
            wheel.open(info) as source,
            extracted.open("xb") as native_output,
        ):
            shutil.copyfileobj(source, native_output, 1024 * 1024)
        extracted_files.append((wheel_name, member_name, extracted))

    native_results = []
    unresolved = []
    for wheel_name, member_name, extracted in extracted_files:
        wheel_root = staging.joinpath("native", wheel_name)
        result = _inspect_native_binary(extracted)
        result["wheel"] = wheel_name
        result["member"] = member_name
        resolutions = [
            _resolve_native_dependency(
                dependency, extracted, wheel_root, result["rpaths"]
            )
            for dependency in result["dependencies"]
        ]
        result["dependency_resolution"] = resolutions
        for resolution in resolutions:
            if resolution["status"] == "unresolved":
                unresolved.append({
                    "wheel": wheel_name,
                    "binary": member_name,
                    "dependency": resolution["dependency"],
                })
        native_results.append(result)
    return native_results, unresolved


def audit(archive_path: Path, audit_path: Path, resolver_path: Path, output_dir: Path) -> dict:
    if (
        archive_path.is_symlink() or not archive_path.is_file()
        or archive_path.stat().st_size > MAX_ARCHIVE_BYTES + 64 * 1024 * 1024
        or output_dir.exists() or output_dir.is_symlink()
    ):
        raise DiffusersWheelhouseAuditError("audit_path_or_archive_invalid")
    audit_doc = _json_file(audit_path, MAX_REPORT_BYTES)
    resolver_doc = _json_file(resolver_path, MAX_REPORT_BYTES)
    target = audit_doc.get("target")
    if (
        audit_doc.get("schema") != "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1"
        or audit_doc.get("runtime_id") != "diffusers"
        or not isinstance(target, dict)
        or target.get("os") != "darwin"
        or target.get("architecture") != "arm64"
        or target.get("backend") != "metal"
        or target.get("python_implementation") != "cpython"
        or target.get("python_version") != "3.14"
        or not isinstance(target.get("python_full_version"), str)
        or tuple(int(part) for part in target["python_full_version"].split(".")[:3]) < (3, 14, 6)
        or not isinstance(target.get("macos_version"), str)
        or tuple(int(part) for part in target["macos_version"].split(".")[:2]) < (15, 0)
    ):
        raise DiffusersWheelhouseAuditError("wheelhouse_target_or_schema_invalid")
    _validate_audit_host(target)
    expected_archive = audit_doc.get("archive")
    if not isinstance(expected_archive, dict):
        raise DiffusersWheelhouseAuditError("wheelhouse_audit_archive_missing")
    with archive_path.open("rb") as stream:
        archive_digest, archive_size = _sha256_stream(stream)
    if (
        archive_digest != expected_archive.get("sha256")
        or archive_size != expected_archive.get("size_bytes")
        or archive_path.name != expected_archive.get("filename")
    ):
        raise DiffusersWheelhouseAuditError("wheelhouse_archive_digest_mismatch")

    resolver = _resolver_inventory(resolver_doc)
    packages = audit_doc.get("packages")
    if not isinstance(packages, list) or len(packages) != len(resolver) or len(packages) > MAX_WHEELS:
        raise DiffusersWheelhouseAuditError("wheelhouse_inventory_invalid")
    if audit_doc.get("package_count") != len(packages):
        raise DiffusersWheelhouseAuditError("wheelhouse_package_count_mismatch")
    expected = {}
    for item in packages:
        if not isinstance(item, dict):
            raise DiffusersWheelhouseAuditError("wheelhouse_inventory_invalid")
        project = item.get("project")
        if not isinstance(project, str) or project in expected or project not in resolver:
            raise DiffusersWheelhouseAuditError("wheelhouse_inventory_invalid")
        if any(
            item.get(key) != resolver[project].get(key)
            for key in ("version", "filename", "sha256", "url", "requires_python")
        ) or sorted(item.get("requires_dist") or []) != sorted(
            resolver[project].get("requires_dist") or []
        ):
            raise DiffusersWheelhouseAuditError("wheelhouse_resolver_mismatch")
        expected[project] = item
    if set(expected) != set(resolver):
        raise DiffusersWheelhouseAuditError("wheelhouse_resolver_mismatch")
    dependency_edges, _roots = _dependency_relationships(
        expected, audit_doc.get("root_requirements")
    )

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".diffusers-audit-", dir=output_dir.parent))
    sbom_packages = []
    native_files = []
    total_wheel_entries = 0
    total_unpacked_bytes = 0
    try:
        with ZipFile(archive_path) as outer:
            members = outer.infolist()
            if len(members) > MAX_WHEELS + 1:
                raise DiffusersWheelhouseAuditError("wheelhouse_archive_entry_limit")
            seen = set()
            wheel_members = {}
            for info in members:
                name = _safe_member(info)
                if name in seen:
                    raise DiffusersWheelhouseAuditError("wheelhouse_archive_duplicate_member")
                seen.add(name)
                if name.startswith("wheelhouse/") and name.count("/") == 1 and name.endswith(".whl"):
                    wheel_members[name.split("/", 1)[1]] = info
                elif name != "wheelhouse":
                    raise DiffusersWheelhouseAuditError("wheelhouse_archive_unexpected_member")
            if set(wheel_members) != {item["filename"] for item in expected.values()}:
                raise DiffusersWheelhouseAuditError("wheelhouse_archive_inventory_mismatch")

            verified_wheelhouse_bytes = 0
            for project in sorted(expected):
                item = expected[project]
                member = wheel_members[item["filename"]]
                if not 1 <= member.file_size <= MAX_WHEEL_BYTES:
                    raise DiffusersWheelhouseAuditError("wheel_size_limit")
                with outer.open(member) as stream:
                    digest, size = _sha256_stream(stream)
                if digest != item["sha256"] or size != item.get("size_bytes"):
                    raise DiffusersWheelhouseAuditError("wheel_digest_or_size_mismatch")
                verified_wheelhouse_bytes += size
                wheel_path = staging / item["filename"]
                with outer.open(member) as source, wheel_path.open("xb") as wheel_output:
                    shutil.copyfileobj(source, wheel_output, 1024 * 1024)
                try:
                    with ZipFile(wheel_path) as wheel:
                        infos = wheel.infolist()
                        if len(infos) > MAX_ENTRIES:
                            raise DiffusersWheelhouseAuditError("wheel_entry_limit")
                        total_wheel_entries += len(infos)
                        if total_wheel_entries > MAX_TOTAL_WHEEL_ENTRIES:
                            raise DiffusersWheelhouseAuditError("wheelhouse_total_entry_limit")
                        for wheel_info in infos:
                            if wheel_info.file_size > MAX_WHEEL_MEMBER_BYTES:
                                raise DiffusersWheelhouseAuditError("wheel_member_size_limit")
                            total_unpacked_bytes += wheel_info.file_size
                            if total_unpacked_bytes > MAX_WHEELHOUSE_UNPACKED_BYTES:
                                raise DiffusersWheelhouseAuditError("wheelhouse_unpacked_size_limit")
                        root_metadata = [
                            info for info in infos
                            if len(info.filename.split("/")) == 2
                            and info.filename.split("/")[0].endswith(".dist-info")
                            and info.filename.split("/")[1] == "METADATA"
                        ]
                        if len(root_metadata) != 1 or root_metadata[0].file_size > MAX_METADATA_BYTES:
                            raise DiffusersWheelhouseAuditError("wheel_metadata_invalid")
                        metadata_bytes = wheel.read(root_metadata[0])
                        metadata = Parser().parsestr(metadata_bytes.decode("utf-8", errors="strict"))
                        dist_info = root_metadata[0].filename.rsplit("/", 1)[0]
                        if (
                            canonicalize_name(metadata.get("Name", "")) != project
                            or metadata.get("Version") != item["version"]
                            or metadata.get("Requires-Python") != item.get("requires_python")
                            or sorted(metadata.get_all("Requires-Dist", [])) != sorted(item.get("requires_dist") or [])
                        ):
                            raise DiffusersWheelhouseAuditError("wheel_metadata_identity_mismatch")
                        license_files, _ = _license_inventory(wheel, dist_info)
                        license_fields = {
                            "license": metadata.get("License"),
                            "license_expression": metadata.get("License-Expression"),
                            "license_classifiers": metadata.get_all("Classifier", []),
                        }
                        wheel_seen = set()
                        for info in infos:
                            member_name = _safe_member(info)
                            if member_name in wheel_seen:
                                raise DiffusersWheelhouseAuditError("wheel_duplicate_member")
                            wheel_seen.add(member_name)
                            if _macho_magic(wheel, info):
                                if len(native_files) >= MAX_NATIVE_FILES:
                                    raise DiffusersWheelhouseAuditError("native_file_count_limit")
                                native_files.append((item["filename"], info.filename, wheel_path, info))
                except (BadZipFile, OSError, UnicodeError, RuntimeError) as exc:
                    if isinstance(exc, DiffusersWheelhouseAuditError):
                        raise
                    raise DiffusersWheelhouseAuditError("wheel_archive_unreadable") from exc

                purl = f"pkg:pypi/{project}@{item['version']}"
                comment = json.dumps({
                    "pypi_url": item["url"],
                    "requires_python": item.get("requires_python"),
                    "requires_dist": item.get("requires_dist", []),
                    "license_metadata": license_fields,
                    "license_files": license_files,
                    "publisher_identity_verified": False,
                }, sort_keys=True, separators=(",", ":"))
                sbom_packages.append({
                    "name": project, "SPDXID": f"SPDXRef-Package-{len(sbom_packages) + 1}",
                    "versionInfo": item["version"], "downloadLocation": "NOASSERTION",
                    "filesAnalyzed": False, "licenseConcluded": "NOASSERTION",
                    "licenseDeclared": "NOASSERTION", "copyrightText": "NOASSERTION",
                    "checksums": [{"algorithm": "SHA256", "checksumValue": item["sha256"]}],
                    "externalRefs": [{
                        "referenceCategory": "PACKAGE-MANAGER",
                        "referenceType": "purl", "referenceLocator": purl,
                    }],
                    "comment": comment,
                })

            if verified_wheelhouse_bytes != audit_doc.get("wheelhouse_size_bytes"):
                raise DiffusersWheelhouseAuditError("wheelhouse_total_size_mismatch")

        native_results, unresolved = _inspect_native_payloads(
            native_files, staging
        )

        native_status = "no_macho_payload_detected" if not native_results else (
            "dependencies_resolved" if all(
                row["status"] == "inspected" and "arm64" in row["architectures"]
                for row in native_results
            ) and not unresolved else "manual_review_required"
        )
        package_index = {
            package["name"]: index
            for index, package in enumerate(sbom_packages)
        }
        document = {
            "spdxVersion": "SPDX-2.3", "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT", "name": "MYAGENT Diffusers macOS arm64 CPython 3.14 wheelhouse",
            "documentNamespace": f"https://spdx.org/spdxdocs/myagent-diffusers-{archive_digest}",
            "creationInfo": {
                "creators": ["Tool: MYAGENT-Diffusers-Wheelhouse-Audit"],
                "created": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            },
            "packages": sbom_packages,
            "relationships": (
                [
                    {
                        "spdxElementId": "SPDXRef-DOCUMENT",
                        "relationshipType": "DESCRIBES",
                        "relatedSpdxElement": row["SPDXID"],
                    }
                    for row in sbom_packages
                ]
                + [
                    {
                        "spdxElementId": f"SPDXRef-Package-{package_index[source] + 1}",
                        "relationshipType": "DEPENDS_ON",
                        "relatedSpdxElement": f"SPDXRef-Package-{package_index[target] + 1}",
                    }
                    for source, target in dependency_edges
                ]
            ),
        }
        report = {
            "schema": "myagent.diffusers-wheelhouse-supply-chain-audit.v1",
            "target": target,
            "target_host_verified": True,
            "archive": {"filename": archive_path.name, "size_bytes": archive_size, "sha256": archive_digest},
            "package_count": len(sbom_packages),
            "dependency_relationship_count": len(dependency_edges),
            "dependency_graph_complete": True,
            "sbom": "diffusers-wheelhouse.spdx.json",
            "wheelhouse_unpacked_size_bytes": total_unpacked_bytes,
            "native_binary_count": len(native_results),
            "native_binaries": native_results,
            "native_unresolved_dependencies": unresolved,
            "native_review_status": native_status,
            "license_review_status": "manual_review_required",
            "publisher_identity_verified": False,
            "signed": False,
            "installable": False,
            "offline_install_smoke": "not_run",
            "model_weights_included": False,
        }
        (staging / "diffusers-wheelhouse.spdx.json").write_text(json.dumps(document, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        (staging / "supply-chain-audit.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        staging.rename(output_dir)
        return report
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--wheelhouse-audit", required=True, type=Path)
    parser.add_argument("--pip-report", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit(args.archive, args.wheelhouse_audit, args.pip_report, args.output_dir)
    except (DiffusersWheelhouseAuditError, OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Diffusers supply-chain audit rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "supply_chain_audit_generated",
        "output_dir": str(args.output_dir),
        "package_count": report["package_count"],
        "dependency_graph_complete": report["dependency_graph_complete"],
        "dependency_relationship_count": report["dependency_relationship_count"],
        "native_binary_count": report["native_binary_count"],
        "native_review_status": report["native_review_status"],
        "license_review_status": report["license_review_status"],
        "target_host_verified": report["target_host_verified"],
        "publisher_identity_verified": False,
        "signed": False,
        "installable": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
