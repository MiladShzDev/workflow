"""Collect target-host ComfyUI dependency-resolution evidence without installing packages.

Run on macOS 15+ Apple Silicon with CPython 3.13 or 3.12 and a pre-provisioned
pip/packaging environment. The source checkout is read as inert data only.
Only the explicitly selected stable PyPI profile is enabled; the ComfyUI
upstream Apple-Silicon nightly profile remains blocked pending an approved
macOS index and immutable artifact provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from packaging import __version__ as PACKAGING_VERSION
from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

COMFYUI_COMMIT = "4fcb66254e833ef1f22a81f8bcdd033b57579618"
REQUIREMENTS_SIZE = 529
REQUIREMENTS_SHA256 = "beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25"
SOURCE_REQUIREMENTS = "requirements.txt"
PYPI_INDEX = "https://pypi.org/simple"
MAX_REPORT_BYTES = 32 * 1024 * 1024
MAX_PACKAGES = 256
_SHA256_LENGTH = 64


class ComfyUIResolutionError(ValueError):
    """Stable failure from target-host dependency resolution."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(arguments: list[str], *, timeout: int = 1800) -> str:
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("PIP_")
    }
    environment.update(
        {
            "PIP_CONFIG_FILE": os.devnull,
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PIP_NO_INPUT": "1",
            "PYTHONNOUSERSITE": "1",
        }
    )
    try:
        completed = subprocess.run(
            arguments,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=environment,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ComfyUIResolutionError("COMFYUI_RESOLVER_SUBPROCESS_FAILED") from exc
    if completed.returncode:
        # Keep diagnostics useful while redacting URL user-info and bounding output.
        diagnostic = re.sub(
            r"(https?://)[^/@\s]+@",
            r"\1[REDACTED]@",
            completed.stderr[-4000:],
        )
        if diagnostic.strip():
            print(
                "ComfyUI resolver subprocess diagnostics (redacted): " + diagnostic,
                file=sys.stderr,
            )
        raise ComfyUIResolutionError("COMFYUI_PIP_RESOLUTION_FAILED")
    return completed.stdout


def validate_host() -> dict[str, str]:
    machine = platform.machine().lower()
    if (
        sys.platform != "darwin"
        or machine not in {"arm64", "aarch64"}
        or platform.python_implementation() != "CPython"
        or sys.version_info[:2] not in {(3, 12), (3, 13)}
    ):
        raise ComfyUIResolutionError("COMFYUI_RESOLVER_HOST_MISMATCH")
    try:
        mac_version = tuple(int(part) for part in platform.mac_ver()[0].split(".")[:2])
    except (TypeError, ValueError) as exc:
        raise ComfyUIResolutionError("COMFYUI_MACOS_VERSION_UNAVAILABLE") from exc
    if len(mac_version) != 2 or mac_version < (15, 0):
        raise ComfyUIResolutionError("COMFYUI_MACOS_MINIMUM_NOT_MET")
    return {
        "os": "darwin",
        "architecture": "arm64",
        "macos_version": platform.mac_ver()[0],
        "python_implementation": "cpython",
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
        "python_full_version": platform.python_version(),
        "python_executable": str(Path(sys.executable).resolve()),
        "python_soabi": sysconfig_soabi(),
        "pip_version": _run([sys.executable, "-m", "pip", "--version"]).strip(),
        "packaging_version": PACKAGING_VERSION,
    }


def sysconfig_soabi() -> str:
    # sysconfig is imported lazily so host validation remains straightforward to test.
    import sysconfig

    value = sysconfig.get_config_var("SOABI")
    if not isinstance(value, str) or not value:
        raise ComfyUIResolutionError("COMFYUI_PYTHON_ABI_UNAVAILABLE")
    return value


def load_roots(source_checkout: Path) -> tuple[list[str], str]:
    if source_checkout.is_symlink() or not source_checkout.is_dir():
        raise ComfyUIResolutionError("COMFYUI_SOURCE_CHECKOUT_INVALID")
    try:
        head = _run(["git", "-C", str(source_checkout), "rev-parse", "HEAD"]).strip()
        requirements_path = source_checkout / SOURCE_REQUIREMENTS
        if (
            head != COMFYUI_COMMIT
            or requirements_path.is_symlink()
            or not requirements_path.is_file()
            or requirements_path.stat().st_size != REQUIREMENTS_SIZE
            or _sha256_file(requirements_path) != REQUIREMENTS_SHA256
        ):
            raise ComfyUIResolutionError("COMFYUI_PINNED_REQUIREMENTS_MISMATCH")
        lines = requirements_path.read_text(encoding="utf-8").splitlines()
    except ComfyUIResolutionError:
        raise
    except (OSError, UnicodeError, subprocess.SubprocessError) as exc:
        raise ComfyUIResolutionError("COMFYUI_SOURCE_CHECKOUT_INVALID") from exc

    roots: list[str] = []
    for line in lines:
        value = line.strip()
        if not value or value.startswith("#"):
            if value.lower().startswith("#non essential dependencies"):
                break
            continue
        try:
            requirement = Requirement(value)
        except Exception as exc:
            raise ComfyUIResolutionError("COMFYUI_ROOT_REQUIREMENTS_INVALID") from exc
        if requirement.url or requirement.marker or requirement.extras:
            raise ComfyUIResolutionError("COMFYUI_ROOT_REQUIREMENTS_UNSUPPORTED")
        roots.append(value)
    if len(roots) != 28:
        raise ComfyUIResolutionError("COMFYUI_ROOT_REQUIREMENTS_COUNT_MISMATCH")
    return roots, REQUIREMENTS_SHA256


def validate_report(path: Path) -> list[dict[str, object]]:
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size > MAX_REPORT_BYTES
    ):
        raise ComfyUIResolutionError("COMFYUI_PIP_REPORT_INVALID")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ComfyUIResolutionError("COMFYUI_PIP_REPORT_INVALID") from exc
    installs = payload.get("install") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or payload.get("version") != "1"
        or not isinstance(installs, list)
        or not 1 <= len(installs) <= MAX_PACKAGES
    ):
        raise ComfyUIResolutionError("COMFYUI_PIP_REPORT_INVALID")

    packages: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in installs:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("is_direct"), bool)
            or not isinstance(item.get("requested"), bool)
        ):
            raise ComfyUIResolutionError("COMFYUI_PIP_REPORT_ENTRY_INVALID")
        if item["is_direct"]:
            raise ComfyUIResolutionError("COMFYUI_PIP_DIRECT_URL_REJECTED")
        metadata = item.get("metadata")
        download = item.get("download_info")
        if not isinstance(metadata, dict) or not isinstance(download, dict):
            raise ComfyUIResolutionError("COMFYUI_PIP_REPORT_ENTRY_INVALID")
        name, version, url = (
            metadata.get("name"),
            metadata.get("version"),
            download.get("url"),
        )
        archive = download.get("archive_info")
        hashes = archive.get("hashes") if isinstance(archive, dict) else None
        digest = hashes.get("sha256") if isinstance(hashes, dict) else None
        parsed = urlsplit(url) if isinstance(url, str) else None
        if (
            not isinstance(name, str)
            or not name
            or not isinstance(version, str)
            or not version
            or canonicalize_name(name) in seen
            or parsed is None
            or parsed.scheme != "https"
            or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
            or parsed.query
            or parsed.fragment
            or not parsed.path.lower().endswith(".whl")
            or not isinstance(digest, str)
            or len(digest) != _SHA256_LENGTH
            or any(char not in "0123456789abcdef" for char in digest)
            or item.get("is_yanked") is True
        ):
            raise ComfyUIResolutionError("COMFYUI_PIP_ARTIFACT_REJECTED")
        filename = parsed.path.rsplit("/", 1)[-1]
        try:
            wheel_name, wheel_version, _build, tags = parse_wheel_filename(filename)
        except (TypeError, ValueError) as exc:
            raise ComfyUIResolutionError("COMFYUI_PIP_WHEEL_INVALID") from exc
        if (
            canonicalize_name(str(wheel_name)) != canonicalize_name(name)
            or str(wheel_version) != version
            or not tags.intersection(set(sys_tags()))
        ):
            raise ComfyUIResolutionError("COMFYUI_PIP_WHEEL_INCOMPATIBLE")
        requires_dist = metadata.get("requires_dist") or []
        if not isinstance(requires_dist, list) or any(
            not isinstance(value, str) or not value for value in requires_dist
        ):
            raise ComfyUIResolutionError("COMFYUI_PIP_METADATA_INVALID")
        project = canonicalize_name(name)
        seen.add(project)
        packages.append(
            {
                "project": project,
                "version": version,
                "filename": filename,
                "url": url,
                "sha256": digest,
                "is_direct": item["is_direct"],
                "requested": item["requested"],
                "requires_python": metadata.get("requires_python"),
                "requires_dist": sorted(requires_dist),
            }
        )
    return sorted(packages, key=lambda value: str(value["project"]))


def resolve(source_checkout: Path, output_dir: Path, profile: str) -> dict[str, object]:
    host = validate_host()
    if profile != "stable-pypi":
        raise ComfyUIResolutionError("COMFYUI_TORCH_NIGHTLY_SOURCE_NOT_APPROVED")
    if output_dir.exists() or output_dir.is_symlink():
        raise ComfyUIResolutionError("COMFYUI_OUTPUT_DIRECTORY_MUST_NOT_EXIST")
    source_path = source_checkout.expanduser()
    if source_path.is_symlink():
        raise ComfyUIResolutionError("COMFYUI_SOURCE_CHECKOUT_INVALID")
    source_path = source_path.resolve()
    roots, roots_digest = load_roots(source_path)
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(prefix=".comfyui-resolution-", dir=output_dir.parent)
    )
    try:
        report_path = staging / "pip-installation-report.json"
        arguments = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--dry-run",
            "--ignore-installed",
            "--only-binary=:all:",
            "--no-cache-dir",
            "--disable-pip-version-check",
            "--no-input",
            "--report",
            str(report_path),
            "--index-url",
            PYPI_INDEX,
            "-r",
            str(source_path / SOURCE_REQUIREMENTS),
        ]
        _run(arguments)
        packages = validate_report(report_path)
        root_names = {canonicalize_name(Requirement(value).name) for value in roots}
        resolved_names = {str(item["project"]) for item in packages}
        if not root_names.issubset(resolved_names):
            raise ComfyUIResolutionError("COMFYUI_ROOT_RESOLUTION_INCOMPLETE")

        marker_env = default_environment()
        tags = [str(tag) for tag in sys_tags()]
        evidence = {
            "schema": "myagent.comfyui-target-host-resolution-evidence.v1",
            "runtime_id": "comfyui",
            "source": {
                "repository": "Comfy-Org/ComfyUI",
                "version": "0.46.4",
                "commit": COMFYUI_COMMIT,
                "requirements_path": SOURCE_REQUIREMENTS,
                "requirements_sha256": roots_digest,
                "root_requirements": roots,
                "root_count": len(roots),
            },
            "target": host,
            "profile": profile,
            "index_policy": {
                "primary_index": PYPI_INDEX,
                "allowed_wheel_host": "files.pythonhosted.org",
                "extra_indexes": [],
                "fallback": False,
            },
            "network_environment": {
                "proxy_variable_names_present": sorted(
                    key
                    for key in os.environ
                    if key.lower()
                    in {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}
                ),
                "proxy_values_recorded": False,
            },
            "resolver": {
                "arguments": arguments[3:],
                "marker_environment": marker_env,
                "ordered_supported_tags": tags,
                "pip_report_version": "1",
                "installed_packages_ignored": True,
                "binary_only": True,
                "source_builds_allowed": False,
                "downloaded_packages_executed": False,
                "network_used_for_resolution": True,
            },
            "packages": packages,
            "package_count": len(packages),
            "pip_resolution_completed": True,
            "dependency_closure_independently_audited": False,
            "wheel_bytes_downloaded_and_verified": False,
            "offline_install_tested": False,
            "mps_tested": False,
            "runtime_installable": False,
            "trust_status": "pypi_artifact_hash_metadata_only",
            "publisher_identity_verified": False,
            "created_at": datetime.now(UTC).isoformat(),
        }
        canonical = json.dumps(
            evidence, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
        evidence["evidence_sha256"] = hashlib.sha256(canonical).hexdigest()
        (staging / "resolution-evidence.json").write_text(
            json.dumps(evidence, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        staging.rename(output_dir)
        return evidence
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RecursionError,
        subprocess.SubprocessError,
    ) as exc:
        if isinstance(exc, ComfyUIResolutionError):
            raise
        raise ComfyUIResolutionError("COMFYUI_RESOLUTION_FAILED") from exc
    finally:
        if staging.exists() and not staging.is_symlink():
            shutil.rmtree(staging, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-checkout", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--profile", choices=("stable-pypi", "nightly"), required=True)
    args = parser.parse_args(argv)
    try:
        evidence = resolve(args.source_checkout, args.output_dir, args.profile)
    except ComfyUIResolutionError as exc:
        print(f"ComfyUI dependency resolution rejected: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "status": "resolution_evidence_collected",
                "output_dir": str(args.output_dir),
                "python_version": evidence["target"]["python_full_version"],
                "profile": evidence["profile"],
                "package_count": evidence["package_count"],
                "evidence_sha256": evidence["evidence_sha256"],
                "dependency_closure_independently_audited": False,
                "wheel_bytes_downloaded_and_verified": False,
                "offline_install_tested": False,
                "mps_tested": False,
                "runtime_installable": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
