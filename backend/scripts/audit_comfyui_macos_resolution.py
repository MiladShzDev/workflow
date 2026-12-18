"""Independently audit the active dependency graph in ComfyUI pip resolution evidence.

This consumes the resolver's JSON evidence, not pip's installation report. It
checks root identity, target binding, wheel metadata, PEP 508 markers, versions,
dependency reachability and evidence fingerprint. It does not download or
inspect wheel bytes, authenticate publishers, create a lockfile, or install.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import sys
import sysconfig
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from packaging import __version__ as PACKAGING_VERSION
from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version

COMFYUI_COMMIT = "4fcb66254e833ef1f22a81f8bcdd033b57579618"
REQUIREMENTS_SHA256 = "beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25"
MAX_EVIDENCE_BYTES = 32 * 1024 * 1024
MAX_PACKAGES = 256
MAX_REQUIREMENTS_PER_PACKAGE = 512
EXPECTED_ROOTS = (
    "comfyui-frontend-package==1.59.6",
    "comfyui-workflow-templates==0.11.121",
    "comfyui-embedded-docs==0.5.17",
    "torch",
    "torchsde",
    "torchvision",
    "numpy>=1.25.0",
    "einops",
    "transformers>=4.50.3",
    "tokenizers>=0.13.3",
    "sentencepiece",
    "safetensors>=0.4.2",
    "aiohttp>=3.11.8",
    "yarl>=1.18.0",
    "pyyaml",
    "Pillow>=10.1.0",
    "scipy",
    "tqdm",
    "psutil",
    "alembic",
    "SQLAlchemy>=2.0.0",
    "filelock",
    "av>=17.0.0",
    "comfy-aimdo==0.6.0",
    "comfy-kitchen==0.2.41",
    "requests",
    "simpleeval>=1.0.0",
    "blake3",
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class ComfyUIResolutionAuditError(ValueError):
    """The supplied ComfyUI resolution evidence is invalid or incomplete."""


def _json_file(path: Path) -> dict:
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size > MAX_EVIDENCE_BYTES
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_EVIDENCE_INVALID")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ComfyUIResolutionAuditError(
            "COMFYUI_RESOLUTION_EVIDENCE_INVALID"
        ) from exc
    if not isinstance(value, dict):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_EVIDENCE_INVALID")
    return value


def _validate_fingerprint(evidence: dict) -> str:
    supplied = evidence.get("evidence_sha256")
    if not isinstance(supplied, str) or not _SHA256.fullmatch(supplied):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_FINGERPRINT_INVALID")
    payload = dict(evidence)
    payload.pop("evidence_sha256", None)
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    actual = hashlib.sha256(canonical).hexdigest()
    if actual != supplied:
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_FINGERPRINT_MISMATCH")
    return actual


def _actual_host() -> dict[str, str]:
    machine = platform.machine().lower()
    if (
        sys.platform != "darwin"
        or machine not in {"arm64", "aarch64"}
        or platform.python_implementation() != "CPython"
        or sys.version_info[:2] not in {(3, 12), (3, 13)}
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_AUDIT_HOST_MISMATCH")
    macos = platform.mac_ver()[0]
    try:
        mac_version = tuple(int(part) for part in macos.split(".")[:2])
    except (TypeError, ValueError) as exc:
        raise ComfyUIResolutionAuditError("COMFYUI_AUDIT_HOST_MISMATCH") from exc
    if len(mac_version) != 2 or mac_version < (15, 0):
        raise ComfyUIResolutionAuditError("COMFYUI_AUDIT_HOST_MISMATCH")
    return {
        "os": "darwin",
        "architecture": "arm64",
        "python_implementation": "cpython",
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
        "python_full_version": platform.python_version(),
        "python_soabi": sysconfig.get_config_var("SOABI") or "",
        "macos_version": macos,
    }


def _parse_packages(evidence: dict, supported_tags: set[str]) -> dict[str, dict]:
    raw_packages = evidence.get("packages")
    if (
        not isinstance(raw_packages, list)
        or not 1 <= len(raw_packages) <= MAX_PACKAGES
        or evidence.get("package_count") != len(raw_packages)
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_PACKAGE_COUNT_INVALID")

    packages: dict[str, dict] = {}
    for item in raw_packages:
        if not isinstance(item, dict):
            raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_PACKAGE_INVALID")
        name, version = item.get("project"), item.get("version")
        filename, url, digest = (
            item.get("filename"),
            item.get("url"),
            item.get("sha256"),
        )
        requires_dist = item.get("requires_dist")
        requires_python = item.get("requires_python")
        direct = item.get("is_direct")
        requested = item.get("requested")
        if direct is True:
            raise ComfyUIResolutionAuditError(
                "COMFYUI_DIRECT_URL_ARTIFACT_REJECTED"
            )
        if (
            not isinstance(name, str)
            or not name
            or canonicalize_name(name) != name
            or not isinstance(version, str)
            or not version
            or not isinstance(filename, str)
            or not filename
            or len(filename) > 255
            or not isinstance(url, str)
            or len(url) > 2048
            or not isinstance(digest, str)
            or not _SHA256.fullmatch(digest)
            or not isinstance(direct, bool)
            or not isinstance(requested, bool)
            or not isinstance(requires_dist, list)
            or len(requires_dist) > MAX_REQUIREMENTS_PER_PACKAGE
            or any(
                not isinstance(req, str) or not req or len(req) > 1024
                for req in requires_dist
            )
            or (
                requires_python is not None
                and (not isinstance(requires_python, str) or not requires_python)
            )
        ):
            raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_PACKAGE_INVALID")
        try:
            parsed_url = urlsplit(url)
            port = parsed_url.port
            wheel_name, wheel_version, _build, wheel_tags = parse_wheel_filename(
                filename
            )
            parsed_version = Version(version)
        except (ValueError, InvalidVersion) as exc:
            raise ComfyUIResolutionAuditError(
                "COMFYUI_RESOLUTION_PACKAGE_INVALID"
            ) from exc
        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != "files.pythonhosted.org"
            or parsed_url.username is not None
            or parsed_url.password is not None
            or port not in (None, 443)
            or not parsed_url.path.startswith("/packages/")
            or parsed_url.path.rsplit("/", 1)[-1] != filename
            or parsed_url.query
            or parsed_url.fragment
            or canonicalize_name(str(wheel_name)) != name
            or wheel_version != parsed_version
            or not {str(tag) for tag in wheel_tags}.intersection(supported_tags)
            or name in packages
        ):
            raise ComfyUIResolutionAuditError(
                "COMFYUI_RESOLUTION_ARTIFACT_IDENTITY_INVALID"
            )
        packages[name] = {
            "project": name,
            "version": parsed_version,
            "filename": filename,
            "sha256": digest,
            "requires_dist": requires_dist,
            "requires_python": requires_python,
            "is_direct": direct,
            "requested": requested,
        }
    return packages


def _dependency_graph(
    packages: dict[str, dict],
    root_requirements: list[str],
    marker_environment: dict[str, str],
) -> tuple[list[dict[str, str]], list[str]]:
    roots: set[str] = set()
    requested_extras: dict[str, set[str]] = {name: set() for name in packages}
    for raw in root_requirements:
        if not isinstance(raw, str) or not raw or len(raw) > 1024:
            raise ComfyUIResolutionAuditError("COMFYUI_ROOT_REQUIREMENT_INVALID")
        try:
            requirement = Requirement(raw)
        except (TypeError, ValueError) as exc:
            raise ComfyUIResolutionAuditError(
                "COMFYUI_ROOT_REQUIREMENT_INVALID"
            ) from exc
        if requirement.url or requirement.marker or requirement.extras:
            raise ComfyUIResolutionAuditError("COMFYUI_ROOT_REQUIREMENT_UNSUPPORTED")
        name = canonicalize_name(requirement.name)
        package = packages.get(name)
        if package is None or not requirement.specifier.contains(
            package["version"], prereleases=True
        ):
            raise ComfyUIResolutionAuditError("COMFYUI_ROOT_REQUIREMENT_UNRESOLVED")
        roots.add(name)

    requested_packages = {name for name, item in packages.items() if item["requested"]}
    if requested_packages != roots:
        raise ComfyUIResolutionAuditError("COMFYUI_DIRECT_ROOT_SET_MISMATCH")

    edges: set[tuple[str, str]] = set()
    for _iteration in range(MAX_PACKAGES + 1):
        changed = False
        for name, package in packages.items():
            extras = {""} | requested_extras[name]
            for raw in package["requires_dist"]:
                try:
                    requirement = Requirement(raw)
                except (TypeError, ValueError) as exc:
                    raise ComfyUIResolutionAuditError(
                        "COMFYUI_DEPENDENCY_METADATA_INVALID"
                    ) from exc
                if requirement.url:
                    raise ComfyUIResolutionAuditError(
                        "COMFYUI_DIRECT_URL_DEPENDENCY_REJECTED"
                    )
                if requirement.marker and not any(
                    requirement.marker.evaluate({**marker_environment, "extra": extra})
                    for extra in extras
                ):
                    continue
                dependency_name = canonicalize_name(requirement.name)
                dependency = packages.get(dependency_name)
                if dependency is None or not requirement.specifier.contains(
                    dependency["version"], prereleases=True
                ):
                    raise ComfyUIResolutionAuditError(
                        "COMFYUI_DEPENDENCY_CLOSURE_INCOMPLETE"
                    )
                edges.add((name, dependency_name))
                before = len(requested_extras[dependency_name])
                requested_extras[dependency_name].update(requirement.extras)
                changed = changed or len(requested_extras[dependency_name]) != before
        if not changed:
            break
    else:
        raise ComfyUIResolutionAuditError("COMFYUI_DEPENDENCY_GRAPH_UNBOUNDED")

    adjacency: dict[str, set[str]] = {}
    for source, target in edges:
        adjacency.setdefault(source, set()).add(target)
    reachable = set(roots)
    pending = list(roots)
    while pending:
        current = pending.pop()
        for dependency in adjacency.get(current, ()):
            if dependency not in reachable:
                reachable.add(dependency)
                pending.append(dependency)
    if reachable != set(packages):
        raise ComfyUIResolutionAuditError("COMFYUI_DEPENDENCY_GRAPH_ORPHAN_PACKAGE")

    return (
        [{"from": source, "to": target} for source, target in sorted(edges)],
        sorted(roots),
    )


def audit_evidence(
    evidence: dict,
    *,
    actual_host: dict[str, str] | None = None,
    marker_env: dict[str, str] | None = None,
    supported_tags: set[str] | None = None,
) -> dict[str, object]:
    if not isinstance(evidence, dict):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_EVIDENCE_INVALID")
    fingerprint = _validate_fingerprint(evidence)
    if (
        evidence.get("schema") != "myagent.comfyui-target-host-resolution-evidence.v1"
        or evidence.get("runtime_id") != "comfyui"
        or evidence.get("profile") != "stable-pypi"
        or evidence.get("pip_resolution_completed") is not True
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_EVIDENCE_UNSUPPORTED")

    source = evidence.get("source")
    if (
        not isinstance(source, dict)
        or source.get("repository") != "Comfy-Org/ComfyUI"
        or source.get("version") != "0.46.4"
        or source.get("commit") != COMFYUI_COMMIT
        or source.get("requirements_path") != "requirements.txt"
        or source.get("requirements_sha256") != REQUIREMENTS_SHA256
        or source.get("root_count") != 28
        or source.get("root_requirements") != list(EXPECTED_ROOTS)
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_PINNED_SOURCE_IDENTITY_MISMATCH")

    target = evidence.get("target")
    host = actual_host or _actual_host()
    required_host_fields = (
        "os",
        "architecture",
        "python_implementation",
        "python_version",
        "python_full_version",
        "python_soabi",
        "macos_version",
    )
    if (
        not isinstance(target, dict)
        or any(not isinstance(host.get(key), str) for key in required_host_fields)
        or any(target.get(key) != host.get(key) for key in required_host_fields)
        or target.get("os") != "darwin"
        or target.get("architecture") != "arm64"
        or target.get("python_implementation") != "cpython"
        or target.get("python_version") not in {"3.12", "3.13"}
        or not target.get("python_full_version", "").startswith(
            target.get("python_version", "") + "."
        )
        or target.get("packaging_version") != PACKAGING_VERSION
        or not isinstance(target.get("pip_version"), str)
        or not target.get("pip_version", "").startswith("pip ")
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_TARGET_MISMATCH")

    resolver = evidence.get("resolver")
    if not isinstance(resolver, dict):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_POLICY_INVALID")
    current_markers = marker_env or default_environment()
    recorded_markers = resolver.get("marker_environment")
    if not isinstance(recorded_markers, dict) or recorded_markers != current_markers:
        raise ComfyUIResolutionAuditError(
            "COMFYUI_RESOLUTION_MARKER_ENVIRONMENT_MISMATCH"
        )
    tags = supported_tags or {str(tag) for tag in sys_tags()}
    recorded_tags = resolver.get("ordered_supported_tags")
    if (
        not isinstance(recorded_tags, list)
        or not recorded_tags
        or any(not isinstance(tag, str) or not tag for tag in recorded_tags)
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_TAGS_INVALID")
    if not recorded_tags or not set(recorded_tags).issubset(tags):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_TAGS_MISMATCH")

    policy = evidence.get("index_policy")
    if (
        not isinstance(policy, dict)
        or policy.get("primary_index") != "https://pypi.org/simple"
        or policy.get("allowed_wheel_host") != "files.pythonhosted.org"
        or policy.get("extra_indexes") != []
        or policy.get("fallback") is not False
        or not isinstance(resolver, dict)
        or resolver.get("binary_only") is not True
        or resolver.get("source_builds_allowed") is not False
        or resolver.get("downloaded_packages_executed") is not False
        or resolver.get("network_used_for_resolution") is not True
    ):
        raise ComfyUIResolutionAuditError("COMFYUI_RESOLUTION_POLICY_INVALID")

    packages = _parse_packages(evidence, tags)
    for package in packages.values():
        if package["requires_python"] is not None:
            try:
                compatible = SpecifierSet(package["requires_python"]).contains(
                    Version(target["python_full_version"]), prereleases=True
                )
            except (InvalidVersion, ValueError) as exc:
                raise ComfyUIResolutionAuditError(
                    "COMFYUI_PACKAGE_PYTHON_METADATA_INVALID"
                ) from exc
            if not compatible:
                raise ComfyUIResolutionAuditError(
                    "COMFYUI_PACKAGE_PYTHON_VERSION_MISMATCH"
                )

    edges, roots = _dependency_graph(
        packages, source["root_requirements"], current_markers
    )
    result = {
        "schema": "myagent.comfyui-resolution-closure-audit.v1",
        "runtime_id": "comfyui",
        "source_commit": COMFYUI_COMMIT,
        "requirements_sha256": REQUIREMENTS_SHA256,
        "target": {key: target[key] for key in required_host_fields},
        "profile": "stable-pypi",
        "input_evidence_sha256": fingerprint,
        "package_count": len(packages),
        "root_packages": roots,
        "dependency_edges": edges,
        "dependency_closure_complete": True,
        "metadata_source": "pip_resolution_report_unverified",
        "wheel_bytes_downloaded_and_verified": False,
        "canonical_lockfile_created": False,
        "offline_install_tested": False,
        "mps_tested": False,
        "publisher_identity_verified": False,
        "runtime_installable": False,
        "audited_at": datetime.now(UTC).isoformat(),
    }
    canonical = json.dumps(
        result, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    result["audit_fingerprint"] = hashlib.sha256(canonical).hexdigest()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        evidence = _json_file(args.evidence)
        result = audit_evidence(evidence)
        if args.output.exists() or args.output.is_symlink():
            raise ComfyUIResolutionAuditError("COMFYUI_AUDIT_OUTPUT_ALREADY_EXISTS")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(f".{args.output.name}.tmp")
        if temporary.exists() or temporary.is_symlink():
            raise ComfyUIResolutionAuditError("COMFYUI_AUDIT_TEMPORARY_PATH_EXISTS")
        temporary.write_text(
            json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8"
        )
        temporary.rename(args.output)
    except (
        ComfyUIResolutionAuditError,
        OSError,
        TypeError,
        ValueError,
        RecursionError,
    ) as exc:
        code = (
            str(exc)
            if isinstance(exc, ComfyUIResolutionAuditError)
            else "COMFYUI_AUDIT_FAILED"
        )
        print(f"ComfyUI resolution audit rejected: {code}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "status": "metadata_dependency_closure_audited",
                "package_count": result["package_count"],
                "dependency_edge_count": len(result["dependency_edges"]),
                "dependency_closure_complete": True,
                "wheel_bytes_downloaded_and_verified": False,
                "canonical_lockfile_created": False,
                "offline_install_tested": False,
                "mps_tested": False,
                "runtime_installable": False,
                "output": str(args.output),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
