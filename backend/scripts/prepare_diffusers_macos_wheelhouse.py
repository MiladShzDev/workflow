"""Resolve, download and smoke-test the pinned Diffusers wheelhouse on target macOS.

This release-builder runs only on Apple Silicon macOS with CPython 3.14.6+.
It uses pip's resolver for the host's actual PEP 508 environment, downloads
binary wheels only, verifies every downloaded byte against pip's PyPI report,
optionally installs the complete set into a disposable venv with networking disabled when the explicit smoke flag is supplied.
It emits an unsigned wheelhouse archive and an audit report; it never signs a
manifest, changes the application environment, or enables MPS inference.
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
import venv
import zlib
from email.parser import Parser
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_STORED, BadZipFile, ZipFile, ZipInfo

from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

ROOT_REQUIREMENTS = (
    "torch==2.15.0",
    "diffusers==0.43.0",
    "transformers==5.24.1",
    "accelerate==1.16.0",
)
OPTIONAL_TORCHVISION = "torchvision==0.29.2"
MAX_WHEELS = 128
MAX_WHEEL_BYTES = 2 * 1024**3
MAX_WHEELHOUSE_BYTES = 6 * 1024**3
MAX_INSTALLED_BYTES = 8 * 1024**3
MAX_REPORT_BYTES = 32 * 1024**2
MAX_WHEEL_ENTRIES = 100_000
MAX_WHEEL_METADATA_BYTES = 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class WheelhouseBuildError(ValueError):
    """The target-host Diffusers wheelhouse could not be built safely."""


def _run(arguments: list[str], *, cwd: Path | None = None) -> str:
    try:
        completed = subprocess.run(
            arguments,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=1800,
            env={
                **{
                    key: value for key, value in os.environ.items()
                    if not key.startswith("PIP_")
                },
                "PIP_CONFIG_FILE": os.devnull,
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PIP_NO_INPUT": "1",
                "PYTHONNOUSERSITE": "1",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WheelhouseBuildError("wheelhouse_subprocess_failed") from exc
    if completed.returncode:
        # Keep raw pip output out of machine-readable release metadata.
        raise WheelhouseBuildError("wheelhouse_command_failed")
    return completed.stdout


def validate_target_host() -> dict[str, str]:
    if (
        sys.platform != "darwin"
        or platform.machine().lower() not in {"arm64", "aarch64"}
        or platform.python_implementation() != "CPython"
        or sys.version_info[:3] < (3, 14, 6)
    ):
        raise WheelhouseBuildError("diffusers_builder_host_mismatch")
    try:
        mac_version = tuple(
            int(part) for part in platform.mac_ver()[0].split(".")[:2]
        )
    except (TypeError, ValueError) as exc:
        raise WheelhouseBuildError("diffusers_macos_version_unavailable") from exc
    if len(mac_version) != 2 or mac_version < (15, 0):
        raise WheelhouseBuildError("diffusers_mps_macos_minimum_not_met")
    return {
        "os": "darwin",
        "architecture": "arm64",
        "backend": "metal",
        "python_implementation": "cpython",
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
        "python_full_version": platform.python_version(),
        "macos_version": platform.mac_ver()[0],
    }


def _read_report(path: Path) -> list[dict[str, object]]:
    try:
        if (
            path.is_symlink()
            or not path.is_file()
            or path.stat().st_size > MAX_REPORT_BYTES
        ):
            raise WheelhouseBuildError("diffusers_pip_report_invalid")
        payload = json.loads(path.read_text(encoding="utf-8"))
    except WheelhouseBuildError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise WheelhouseBuildError("diffusers_pip_report_invalid") from exc
    installs = payload.get("install") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or payload.get("version") != "1"
        or not isinstance(installs, list)
        or not 1 <= len(installs) <= MAX_WHEELS
    ):
        raise WheelhouseBuildError("diffusers_dependency_count_invalid")

    result: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in installs:
        if (
            not isinstance(item, dict)
            or item.get("is_direct") is not False
            or item.get("is_yanked") is not False
        ):
            raise WheelhouseBuildError("diffusers_pip_report_invalid")
        metadata = item.get("metadata")
        download = item.get("download_info")
        if not isinstance(metadata, dict) or not isinstance(download, dict):
            raise WheelhouseBuildError("diffusers_pip_report_invalid")
        name, version = metadata.get("name"), metadata.get("version")
        url = download.get("url")
        archive = download.get("archive_info")
        hashes = archive.get("hashes") if isinstance(archive, dict) else None
        parsed = urlsplit(url) if isinstance(url, str) else None
        digest = hashes.get("sha256") if isinstance(hashes, dict) else None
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
            or not _SHA256.fullmatch(digest)
        ):
            raise WheelhouseBuildError("diffusers_pip_report_artifact_invalid")
        filename = parsed.path.rsplit("/", 1)[-1]
        try:
            wheel_name, wheel_version, _build, tags = parse_wheel_filename(filename)
        except (TypeError, ValueError) as exc:
            raise WheelhouseBuildError("diffusers_pip_report_wheel_invalid") from exc
        if (
            canonicalize_name(str(wheel_name)) != canonicalize_name(name)
            or str(wheel_version) != version
            or not tags.intersection(set(sys_tags()))
        ):
            raise WheelhouseBuildError("diffusers_pip_report_wheel_incompatible")
        requires_dist = metadata.get("requires_dist") or []
        if (
            not isinstance(requires_dist, list)
            or len(requires_dist) > 256
            or any(
                not isinstance(value, str) or not value or len(value) > 512
                for value in requires_dist
            )
        ):
            raise WheelhouseBuildError("diffusers_pip_report_metadata_invalid")
        seen.add(canonicalize_name(name))
        result.append({
            "project": canonicalize_name(name),
            "version": version,
            "filename": filename,
            "url": url,
            "sha256": digest,
            "requires_python": metadata.get("requires_python"),
            "requires_dist": requires_dist,
        })
    return sorted(result, key=lambda value: str(value["project"]))


def _verify_wheel(path: Path, expected: dict[str, object]) -> int:
    if path.is_symlink() or not path.is_file():
        raise WheelhouseBuildError("diffusers_downloaded_wheel_missing")
    size = path.stat().st_size
    if not 1 <= size <= MAX_WHEEL_BYTES:
        raise WheelhouseBuildError("diffusers_wheel_size_limit")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected["sha256"]:
        raise WheelhouseBuildError("diffusers_wheel_digest_mismatch")
    try:
        wheel_name, wheel_version, _build, tags = parse_wheel_filename(path.name)
    except (TypeError, ValueError) as exc:
        raise WheelhouseBuildError("diffusers_downloaded_wheel_invalid") from exc
    if (
        canonicalize_name(str(wheel_name)) != expected["project"]
        or str(wheel_version) != expected["version"]
        or not tags.intersection(set(sys_tags()))
    ):
        raise WheelhouseBuildError("diffusers_downloaded_wheel_identity_mismatch")
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            # Wheels may bundle vendored distributions with their own nested
            # dist-info trees (for example setuptools). The wheel's canonical
            # metadata is the single dist-info/METADATA at archive root.
            metadata_files = [
                info for info in entries
                if (
                    len(info.filename.split("/")) == 2
                    and info.filename.split("/")[0].endswith(".dist-info")
                    and info.filename.split("/")[1] == "METADATA"
                )
            ]
            metadata_sizes = [
                info.file_size for info in metadata_files[:5]
            ]
            if (
                len(entries) > MAX_WHEEL_ENTRIES
                or len(metadata_files) != 1
                or metadata_files[0].file_size > MAX_WHEEL_METADATA_BYTES
            ):
                raise WheelhouseBuildError(
                    "diffusers_wheel_metadata_invalid"
                    f"[wheel={path.name};entries={len(entries)};"
                    f"metadata_files={len(metadata_files)};"
                    f"metadata_sizes={metadata_sizes};"
                    f"entry_limit={MAX_WHEEL_ENTRIES};"
                    f"metadata_limit_bytes={MAX_WHEEL_METADATA_BYTES}]"
                )
            metadata = Parser().parsestr(
                archive.read(metadata_files[0]).decode("utf-8", errors="strict")
            )
    except (BadZipFile, OSError, UnicodeError, RuntimeError, zlib.error) as exc:
        raise WheelhouseBuildError("diffusers_wheel_metadata_unreadable") from exc
    actual_requirements = metadata.get_all("Requires-Dist", [])
    expected_requirements = expected.get("requires_dist") or []
    if (
        canonicalize_name(metadata.get("Name", "")) != expected["project"]
        or metadata.get("Version") != expected["version"]
        or metadata.get("Requires-Python") != expected.get("requires_python")
        or sorted(actual_requirements) != sorted(expected_requirements)
    ):
        raise WheelhouseBuildError("diffusers_wheel_metadata_identity_mismatch")
    return size


def _measure_tree(root: Path) -> int:
    total = 0
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(directory)
        for name in dirnames:
            item = base / name
            if item.is_symlink():
                raise WheelhouseBuildError("diffusers_validation_venv_symlink")
        for name in filenames:
            item = base / name
            if item.is_symlink():
                continue
            info = item.stat(follow_symlinks=False)
            if not item.is_file() or info.st_size < 0:
                raise WheelhouseBuildError("diffusers_validation_venv_invalid")
            total += info.st_size
            if total > MAX_INSTALLED_BYTES:
                raise WheelhouseBuildError("diffusers_installed_size_limit")
    return total


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_deterministic_archive(wheelhouse: Path, destination: Path) -> None:
    # Wheels are already ZIP-compressed; avoid a second compression pass and
    # stream bytes so a multi-gigabyte wheelhouse never enters RAM.
    with ZipFile(destination, "w", compression=ZIP_STORED, allowZip64=True) as archive:
        for wheel in sorted(wheelhouse.glob("*.whl"), key=lambda item: item.name):
            info = ZipInfo(f"wheelhouse/{wheel.name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_STORED
            info.external_attr = 0o100600 << 16
            with (
                wheel.open("rb") as source,
                archive.open(info, "w", force_zip64=True) as target,
            ):
                shutil.copyfileobj(source, target, length=1024 * 1024)



def _run_offline_video_export_smoke(python: Path, validation_env: Path) -> None:
    """Exercise the exact Diffusers video-export helper with synthetic frames."""
    output = validation_env / "video-export-smoke.mp4"
    if output.exists() or output.is_symlink():
        raise WheelhouseBuildError("diffusers_video_export_smoke_output_exists")
    script = (
        "import sys; "
        "from pathlib import Path; "
        "from PIL import Image; "
        "from diffusers.utils import export_to_video; "
        "frames = [Image.new('RGB', (16, 16), (0, 0, 0)) for _ in range(2)]; "
        "export_to_video(frames, sys.argv[1], fps=2)"
    )
    _run([str(python), "-c", script, str(output)])
    try:
        metadata = output.lstat()
        if (
            not output.is_file()
            or output.is_symlink()
            or metadata.st_size < 16
            or metadata.st_size > 16 * 1024 * 1024
        ):
            raise ValueError
        with output.open("rb") as stream:
            header = stream.read(12)
        if len(header) < 12 or header[4:8] != b"ftyp":
            raise ValueError
    except (OSError, ValueError) as exc:
        raise WheelhouseBuildError("diffusers_video_export_smoke_invalid") from exc


def build(
    output_dir: Path,
    *,
    include_torchvision: bool = False,
    run_offline_smoke: bool = False,
) -> dict[str, object]:
    host = validate_target_host()
    if output_dir.exists() or output_dir.is_symlink():
        raise WheelhouseBuildError("diffusers_output_directory_must_not_exist")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(
            prefix=".diffusers-wheelhouse-",
            dir=output_dir.parent,
        )
    )
    try:
        wheelhouse = staging / "wheelhouse"
        wheelhouse.mkdir(mode=0o700)
        report_path = staging / "pip-resolution-report.json"
        requirements = [*ROOT_REQUIREMENTS]
        if include_torchvision:
            requirements.append(OPTIONAL_TORCHVISION)

        _run([
            sys.executable, "-m", "pip", "install",
            "--dry-run", "--ignore-installed", "--only-binary=:all:", "--no-cache-dir",
            "--report", str(report_path),
            "--index-url", "https://pypi.org/simple", *requirements,
        ])
        packages = _read_report(report_path)
        by_project = {str(item["project"]): str(item["version"]) for item in packages}
        for requirement in requirements:
            root_name, root_version = requirement.split("==", 1)
            if by_project.get(canonicalize_name(root_name)) != root_version:
                raise WheelhouseBuildError("diffusers_root_pin_missing_or_mismatched")
        lock_lines = [
            f"{item['project']}=={item['version']} --hash=sha256:{item['sha256']}"
            for item in packages
        ]
        lock_path = staging / "requirements.lock.txt"
        lock_path.write_text("\n".join(lock_lines) + "\n", encoding="utf-8")

        _run([
            sys.executable, "-m", "pip", "download",
            "--no-deps", "--only-binary=:all:", "--require-hashes", "--no-cache-dir",
            "--dest", str(wheelhouse),
            "--index-url", "https://pypi.org/simple", "-r", str(lock_path),
        ])
        actual_names = {item.name for item in wheelhouse.iterdir()}
        expected_names = {str(item["filename"]) for item in packages}
        if actual_names != expected_names:
            raise WheelhouseBuildError("diffusers_wheelhouse_inventory_mismatch")

        total_bytes = 0
        for item in packages:
            size = _verify_wheel(wheelhouse / str(item["filename"]), item)
            item["size_bytes"] = size
            total_bytes += size
            if total_bytes > MAX_WHEELHOUSE_BYTES:
                raise WheelhouseBuildError("diffusers_wheelhouse_size_limit")

        installed_bytes = None
        offline_smoke = "not_run_untrusted_wheels"
        pipeline_import_smoke = "not_run"
        video_export_smoke = "not_run"
        mps_available = None
        if run_offline_smoke:
            # Installing a wheel executes package installation hooks and may
            # process .pth files. Keep this explicit until release provenance
            # and publisher review authorize execution of the selected wheels.
            validation_env = staging / "validation-venv"
            venv.EnvBuilder(with_pip=True, clear=False).create(validation_env)
            python = validation_env / "bin" / "python"
            _run([
                str(python), "-m", "pip", "install",
                "--no-index", "--find-links", str(wheelhouse),
                "--only-binary=:all:", "--require-hashes", "--no-deps",
                "-r", str(lock_path),
            ])
            _run([str(python), "-m", "pip", "check"])
            _run([
                str(python), "-c",
                (
                    "import torch, diffusers, transformers, accelerate; "
                    "from diffusers import CogVideoXPipeline; "
                    "assert torch.backends.mps.is_built(); "
                    "assert torch.backends.mps.is_available()"
                ),
            ])
            _run_offline_video_export_smoke(python, validation_env)
            installed_bytes = _measure_tree(validation_env)
            offline_smoke = "passed"
            pipeline_import_smoke = "passed"
            video_export_smoke = "passed"
            mps_available = True
            shutil.rmtree(validation_env)

        archive_path = staging / "diffusers-macos-arm64-cp314-wheelhouse.zip"
        _write_deterministic_archive(wheelhouse, archive_path)
        archive_digest = _sha256_file(archive_path)
        report = {
            "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
            "runtime_id": "diffusers",
            "target": host,
            "root_requirements": requirements,
            "packages": packages,
            "package_count": len(packages),
            "wheelhouse_size_bytes": total_bytes,
            "installed_validation_size_bytes": installed_bytes,
            "archive": {
                "filename": archive_path.name,
                "size_bytes": archive_path.stat().st_size,
                "sha256": archive_digest,
            },
            "pip_resolved_dependency_closure_complete": True,
            "offline_install_smoke": offline_smoke,
            "cogvideox_pipeline_import_smoke": pipeline_import_smoke,
            "video_export_smoke": video_export_smoke,
            "mps_backend_available": mps_available,
            "video_export_dependency_review": "pending_human_native_and_license_review",
            "inference_generation_tested": False,
            "trust_status": "pypi_release_metadata_only",
            "publisher_identity_verified": False,
            "signed": False,
            "installable": False,
            "model_weights_included": False,
            "created_with": {
                "python": platform.python_version(),
                "pip": _run([sys.executable, "-m", "pip", "--version"]).strip(),
            },
        }
        (staging / "wheelhouse-audit.json").write_text(
            json.dumps(report, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        shutil.rmtree(wheelhouse)
        staging.rename(output_dir)
        return report
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RecursionError,
        subprocess.SubprocessError,
    ) as exc:
        if isinstance(exc, WheelhouseBuildError):
            raise
        raise WheelhouseBuildError("diffusers_wheelhouse_build_failed") from exc
    finally:
        if staging.exists() and not staging.is_symlink():
            shutil.rmtree(staging, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--run-offline-install-smoke",
        action="store_true",
        help=(
            "Explicitly execute downloaded wheels in a disposable venv "
            "after supply-chain review."
        ),
    )
    parser.add_argument(
        "--include-torchvision",
        action="store_true",
        help=(
            "Include the audited optional torchvision root; disabled unless "
            "the pipeline requires it."
        ),
    )
    args = parser.parse_args(argv)
    try:
        report = build(
            args.output_dir.expanduser(),
            include_torchvision=args.include_torchvision,
            run_offline_smoke=args.run_offline_install_smoke,
        )
    except WheelhouseBuildError as exc:
        print(f"Diffusers wheelhouse build rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "target_host_wheelhouse_built",
        "output_dir": str(args.output_dir),
        "package_count": report["package_count"],
        "wheelhouse_size_bytes": report["wheelhouse_size_bytes"],
        "installed_validation_size_bytes": report["installed_validation_size_bytes"],
        "archive": report["archive"],
        "trust_status": report["trust_status"],
        "offline_install_smoke": report["offline_install_smoke"],
        "video_export_smoke": report["video_export_smoke"],
        "signed": False,
        "installable": False,
        "next_step": (
            "review SBOM/licenses/native libraries and provenance, then "
            "build and sign a Runtime Manifest v2 release"
        ),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
