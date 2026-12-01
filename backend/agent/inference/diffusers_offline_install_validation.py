"""Disposable, network-denied offline installation validation for Diffusers wheels.

This validator executes wheel installation hooks and imported package code only
inside a temporary macOS sandbox. It never writes to the managed Runtime root,
publishes a Registry record, or activates a Runtime. Explicit acknowledgement is
required because wheel installation is code execution, not a passive file check.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import venv
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_STORED, BadZipFile, ZipFile

from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

_ROOT_VERSIONS = {
    "torch": "2.15.0",
    "diffusers": "0.43.0",
    "transformers": "5.24.1",
    "accelerate": "1.16.0",
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_MAX_REPORT_BYTES = 8 * 1024 * 1024
_MAX_ARCHIVE_BYTES = 1100 * 1024 * 1024
_MAX_WHEEL_BYTES = 256 * 1024 * 1024
_MAX_TOTAL_WHEEL_BYTES = 1024 * 1024 * 1024
_MAX_PACKAGES = 128
_MAX_INSTALLED_BYTES = 4 * 1024 * 1024 * 1024
_MAX_INSTALLED_ENTRIES = 200_000
_SANDBOX_PROFILE_TEMPLATE = (
    "(version 1)"
    "(deny default)"
    "(allow process*)"
    "(allow sysctl-read)"
    "(allow mach-lookup)"
    "(allow iokit-open)"
    "(allow file-read-metadata)"
    "(allow file-read* (subpath \"/System\") (subpath \"/usr\") "
    "(subpath \"/usr/local\") (subpath \"/opt/homebrew\") "
    "(subpath \"/Library/Developer/CommandLineTools\") "
    "(subpath \"/Library/Frameworks\") (subpath \"{python_prefix}\") "
    "(subpath \"{temporary_root}\"))"
    "(allow file-write* (subpath \"{temporary_root}\"))"
    "(allow file-write* (literal \"/dev/null\"))"
    "(deny network*)"
)


class DiffusersOfflineInstallValidationError(RuntimeError):
    """The isolated offline install validation failed closed."""


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DiffusersOfflineInstallValidationError("audit_json_duplicate_key")
        result[key] = value
    return result


def _read_audit(path: Path) -> dict[str, object]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > _MAX_REPORT_BYTES:
        raise DiffusersOfflineInstallValidationError("wheelhouse_audit_file_invalid")
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DiffusersOfflineInstallValidationError("wheelhouse_audit_json_invalid") from exc
    if not isinstance(value, dict):
        raise DiffusersOfflineInstallValidationError("wheelhouse_audit_schema_invalid")
    return value


def _sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            size += len(chunk)
            if size > _MAX_ARCHIVE_BYTES:
                raise DiffusersOfflineInstallValidationError("wheelhouse_archive_size_limit")
            digest.update(chunk)
    return digest.hexdigest(), size


def _safe_profile_path(path: Path) -> str:
    value = str(path.resolve(strict=True))
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _validate_host(target: object) -> str:
    if (
        not isinstance(target, dict)
        or target.get("os") != "darwin"
        or target.get("architecture") != "arm64"
        or target.get("backend") != "metal"
        or target.get("python_implementation") != "cpython"
        or not isinstance(target.get("python_version"), str)
        or target.get("python_version") != "3.14"
        or not isinstance(target.get("python_full_version"), str)
        or not isinstance(target.get("macos_version"), str)
        or not target["python_full_version"].startswith("3.14.")
    ):
        raise DiffusersOfflineInstallValidationError("wheelhouse_target_invalid")
    if (
        sys.platform != "darwin"
        or platform.machine().lower() not in {"arm64", "aarch64"}
        or sys.implementation.name != "cpython"
        or f"{sys.version_info.major}.{sys.version_info.minor}" != target["python_version"]
    ):
        raise DiffusersOfflineInstallValidationError("offline_install_host_mismatch")
    try:
        if Version(platform.mac_ver()[0]) < Version("15.0"):
            raise DiffusersOfflineInstallValidationError("diffusers_macos_version_unsupported")
        if Version(target["macos_version"]) < Version("15.0"):
            raise DiffusersOfflineInstallValidationError("wheelhouse_macos_version_unsupported")
    except (TypeError, ValueError) as exc:
        raise DiffusersOfflineInstallValidationError("diffusers_macos_version_invalid") from exc
    return target["python_version"]


def _validate_audit_document(audit: dict[str, object]) -> tuple[dict[str, dict[str, object]], dict[str, object]]:
    target = audit.get("target")
    _validate_host(target)
    archive = audit.get("archive")
    packages = audit.get("packages")
    if (
        audit.get("schema") != "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1"
        or audit.get("runtime_id") != "diffusers"
        or audit.get("pip_resolved_dependency_closure_complete") is not True
        or not isinstance(archive, dict)
        or not isinstance(packages, list)
        or not 1 <= len(packages) <= _MAX_PACKAGES
        or audit.get("package_count") != len(packages)
    ):
        raise DiffusersOfflineInstallValidationError("wheelhouse_audit_schema_invalid")
    if (
        not isinstance(archive.get("filename"), str)
        or not archive["filename"].endswith(".zip")
        or isinstance(archive.get("size_bytes"), bool)
        or not isinstance(archive.get("size_bytes"), int)
        or not 1 <= archive["size_bytes"] <= _MAX_ARCHIVE_BYTES
        or not isinstance(archive.get("sha256"), str)
        or not _SHA256.fullmatch(archive["sha256"])
    ):
        raise DiffusersOfflineInstallValidationError("wheelhouse_audit_archive_invalid")

    inventory: dict[str, dict[str, object]] = {}
    projects: set[str] = set()
    filenames: set[str] = set()
    total_bytes = 0
    for item in packages:
        if not isinstance(item, dict):
            raise DiffusersOfflineInstallValidationError("wheelhouse_audit_package_invalid")
        project, version, filename = item.get("project"), item.get("version"), item.get("filename")
        digest, size, url = item.get("sha256"), item.get("size_bytes"), item.get("url")
        if (
            not isinstance(project, str)
            or canonicalize_name(project) != project
            or project in projects
            or not isinstance(version, str)
            or not isinstance(filename, str)
            or Path(filename).name != filename
            or not filename.endswith(".whl")
            or filename in filenames
            or not isinstance(digest, str)
            or not _SHA256.fullmatch(digest)
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
            or not isinstance(url, str)
        ):
            raise DiffusersOfflineInstallValidationError("wheelhouse_audit_package_invalid")
        parsed = urlsplit(url)
        try:
            wheel_name, wheel_version, _build, _tags = parse_wheel_filename(filename)
        except (TypeError, ValueError) as exc:
            raise DiffusersOfflineInstallValidationError("wheelhouse_wheel_filename_invalid") from exc
        if (
            canonicalize_name(str(wheel_name)) != project
            or str(wheel_version) != version
            or parsed.scheme != "https"
            or parsed.hostname != "files.pythonhosted.org"
            or parsed.username or parsed.password
            or parsed.port not in (None, 443)
            or parsed.path.rsplit("/", 1)[-1] != filename
            or parsed.query or parsed.fragment
        ):
            raise DiffusersOfflineInstallValidationError("wheelhouse_package_identity_invalid")
        inventory[filename] = item
        projects.add(project)
        filenames.add(filename)
        total_bytes += size
        if total_bytes > _MAX_TOTAL_WHEEL_BYTES:
            raise DiffusersOfflineInstallValidationError("wheelhouse_total_size_limit")
    versions = {item["project"]: item["version"] for item in inventory.values()}
    if any(versions.get(name) != version for name, version in _ROOT_VERSIONS.items()):
        raise DiffusersOfflineInstallValidationError("wheelhouse_root_versions_invalid")
    return inventory, archive


def _extract_verified_wheels(
    archive_path: Path,
    inventory: dict[str, dict[str, object]],
    destination: Path,
) -> list[Path]:
    destination.mkdir(mode=0o700)
    expected_members = {f"wheelhouse/{filename}": item for filename, item in inventory.items()}
    extracted: list[Path] = []
    try:
        with ZipFile(archive_path) as archive:
            members = archive.infolist()
            if len(members) != len(expected_members):
                raise DiffusersOfflineInstallValidationError("wheelhouse_archive_inventory_mismatch")
            seen: set[str] = set()
            for info in members:
                name = info.filename
                if (
                    name in seen
                    or name not in expected_members
                    or info.is_dir()
                    or info.compress_type != ZIP_STORED
                    or info.flag_bits & 0x1
                    or info.file_size != expected_members[name]["size_bytes"]
                ):
                    raise DiffusersOfflineInstallValidationError("wheelhouse_archive_member_invalid")
                mode = info.external_attr >> 16
                file_type = stat.S_IFMT(mode)
                if file_type not in (0, stat.S_IFREG):
                    raise DiffusersOfflineInstallValidationError("wheelhouse_archive_member_type_invalid")
                seen.add(name)
                filename = name.removeprefix("wheelhouse/")
                target = destination / filename
                digest = hashlib.sha256()
                received = 0
                with archive.open(info, "r") as source, target.open("xb") as output:
                    while chunk := source.read(1024 * 1024):
                        received += len(chunk)
                        if received > info.file_size:
                            raise DiffusersOfflineInstallValidationError("wheelhouse_member_size_mismatch")
                        digest.update(chunk)
                        output.write(chunk)
                expected = expected_members[name]
                if received != info.file_size or digest.hexdigest() != expected["sha256"]:
                    raise DiffusersOfflineInstallValidationError("wheelhouse_member_digest_mismatch")
                target.chmod(0o600)
                extracted.append(target)
    except BadZipFile as exc:
        raise DiffusersOfflineInstallValidationError("wheelhouse_archive_invalid") from exc
    if seen != set(expected_members):
        raise DiffusersOfflineInstallValidationError("wheelhouse_archive_inventory_mismatch")
    return extracted


def _installed_tree_size(root: Path) -> tuple[int, int]:
    total = 0
    entries = 0
    for current, directories, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        if current_path.is_symlink():
            raise DiffusersOfflineInstallValidationError("offline_venv_symlink_rejected")
        for name in directories + files:
            path = current_path / name
            metadata = path.lstat()
            entries += 1
            if entries > _MAX_INSTALLED_ENTRIES or stat.S_ISLNK(metadata.st_mode):
                raise DiffusersOfflineInstallValidationError("offline_venv_entry_limit_or_symlink")
            if stat.S_ISREG(metadata.st_mode):
                total += metadata.st_size
            elif not stat.S_ISDIR(metadata.st_mode):
                raise DiffusersOfflineInstallValidationError("offline_venv_special_file_rejected")
            if total > _MAX_INSTALLED_BYTES:
                raise DiffusersOfflineInstallValidationError("offline_venv_size_limit")
    return total, entries


def _subprocess_exit_detail(*, stage: str, executable: str, return_code: int, output: str) -> str:
    parts = [f"stage={stage}", f"executable={executable}", f"exit_status={return_code}"]
    if return_code < 0:
        try:
            parts.append(f"signal={signal.Signals(-return_code).name}")
        except ValueError:
            parts.append(f"signal_number={-return_code}")
    normalized_output = " ".join(output.split())[-1200:]
    if normalized_output:
        parts.append(f"output={normalized_output}")
    else:
        parts.append("output=<empty>")
    return "; ".join(parts)


class DiffusersOfflineInstallValidator:
    """Install exact audited wheels in a disposable, network-denied venv."""

    def __init__(self, *, sandbox_executable: str | None = None) -> None:
        self._sandbox_executable = sandbox_executable

    def _sandbox_command(self, command: list[str], temporary_root: Path) -> list[str]:
        executable = self._sandbox_executable or shutil.which("sandbox-exec")
        if not executable:
            raise DiffusersOfflineInstallValidationError("offline_network_sandbox_unavailable")
        profile = _SANDBOX_PROFILE_TEMPLATE.format(
            python_prefix=_safe_profile_path(Path(sys.base_prefix)),
            temporary_root=_safe_profile_path(temporary_root),
        )
        return [executable, "-p", profile, *command]

    def _run(
        self,
        command: list[str],
        *,
        stage: str,
        temporary_root: Path,
        environment: dict[str, str],
        timeout_seconds: int,
    ) -> None:
        log_path = temporary_root / "command-output.log"
        try:
            with log_path.open("wb") as log_stream:
                process = subprocess.Popen(
                    self._sandbox_command(command, temporary_root),
                    cwd=temporary_root,
                    env=environment,
                    stdin=subprocess.DEVNULL,
                    stdout=log_stream,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                try:
                    return_code = process.wait(timeout=timeout_seconds)
                except subprocess.TimeoutExpired as exc:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    except OSError:
                        process.kill()
                    process.wait()
                    raise DiffusersOfflineInstallValidationError(
                        "offline_install_command_timeout"
                    ) from exc
        except DiffusersOfflineInstallValidationError:
            raise
        except OSError as exc:
            raise DiffusersOfflineInstallValidationError("offline_install_command_unavailable") from exc
        if return_code != 0:
            with log_path.open("rb") as log_stream:
                log_stream.seek(0, os.SEEK_END)
                log_size = log_stream.tell()
                log_stream.seek(max(0, log_size - 8192))
                detail = log_stream.read(8192).decode("utf-8", errors="replace")
            detail = detail.replace(str(temporary_root), "<sandbox>")
            detail = detail.replace(str(Path.home()), "<home>")
            detail = re.sub(r"https?://[^\s]+", "<redacted-url>", detail)
            detail = " ".join(detail.split())[-2000:]
            detail = _subprocess_exit_detail(
                stage=stage,
                executable=Path(command[0]).name,
                return_code=return_code,
                output=detail,
            )
            raise DiffusersOfflineInstallValidationError(
                f"offline_install_command_failed: {detail}"
            )

    def validate(
        self,
        *,
        archive_path: Path,
        audit_path: Path,
        output_path: Path,
        acknowledge_unreviewed_wheel_execution: bool,
    ) -> dict[str, object]:
        if acknowledge_unreviewed_wheel_execution is not True:
            raise DiffusersOfflineInstallValidationError("explicit_unreviewed_wheel_execution_acknowledgement_required")
        for path in (archive_path, audit_path):
            if not path.is_absolute() or path.is_symlink() or not path.is_file():
                raise DiffusersOfflineInstallValidationError("offline_validation_input_path_invalid")
        if not output_path.is_absolute() or output_path.exists() or output_path.is_symlink():
            raise DiffusersOfflineInstallValidationError("offline_validation_output_path_conflict")

        audit = _read_audit(audit_path)
        inventory, expected_archive = _validate_audit_document(audit)
        if archive_path.name != expected_archive["filename"]:
            raise DiffusersOfflineInstallValidationError("wheelhouse_archive_filename_mismatch")
        digest, size = _sha256_file(archive_path)
        if digest != expected_archive["sha256"] or size != expected_archive["size_bytes"]:
            raise DiffusersOfflineInstallValidationError("wheelhouse_archive_digest_mismatch")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="myagent-diffusers-offline-validation-") as temporary:
            temporary_root = Path(temporary)
            temporary_root.chmod(0o700)
            wheel_dir = temporary_root / "wheelhouse"
            wheel_paths = _extract_verified_wheels(archive_path, inventory, wheel_dir)
            venv_root = temporary_root / "venv"
            try:
                venv.EnvBuilder(with_pip=True, clear=True, symlinks=False).create(venv_root)
            except (OSError, subprocess.SubprocessError) as exc:
                raise DiffusersOfflineInstallValidationError("offline_validation_venv_creation_failed") from exc
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise DiffusersOfflineInstallValidationError("offline_validation_python_unavailable")

            environment = {
                "HOME": str(temporary_root),
                "TMPDIR": str(temporary_root),
                "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                "VIRTUAL_ENV": str(venv_root),
                "PIP_CONFIG_FILE": os.devnull,
                "PIP_NO_INDEX": "1",
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": "",
                "LC_ALL": "C",
                "PYTHONFAULTHANDLER": "1",
                "PYTHONUNBUFFERED": "1",
            }
            self._run(
                [str(python_path), "-I", "-m", "pip", "--version"],
                stage="sandbox_python_pip_preflight",
                temporary_root=temporary_root,
                environment=environment,
                timeout_seconds=60,
            )
            for wheel_path in sorted(wheel_paths):
                self._run(
                    [
                        str(python_path), "-I", "-m", "pip", "install",
                        "--no-index", "--no-deps", "--only-binary=:all:",
                        "--no-cache-dir", "--disable-pip-version-check", "--no-input",
                        str(wheel_path),
                    ],
                    stage=f"wheel_install:{wheel_path.name}",
                    temporary_root=temporary_root,
                    environment=environment,
                    timeout_seconds=240,
                )
            self._run(
                [str(python_path), "-I", "-m", "pip", "check"],
                stage="pip_check",
                temporary_root=temporary_root,
                environment=environment,
                timeout_seconds=120,
            )
            expected_versions = {item["project"]: item["version"] for item in inventory.values()}
            probe = (
                "import importlib.metadata as m; "
                "import torch, diffusers, transformers, accelerate; "
                "from diffusers import CogVideoXPipeline; "
                "from diffusers.utils import export_to_video; "
                f"expected = {expected_versions!r}; "
                "actual = {name: m.version(name) for name in expected}; "
                "assert actual == expected, (actual, expected); "
                "assert torch.backends.mps.is_built(); "
                "assert torch.backends.mps.is_available(); "
                "assert callable(export_to_video) and CogVideoXPipeline is not None"
            )
            self._run(
                [str(python_path), "-I", "-c", probe],
                stage="runtime_import_mps_probe",
                temporary_root=temporary_root,
                environment=environment,
                timeout_seconds=240,
            )
            video_path = temporary_root / "video-export-smoke.mp4"
            export_probe = (
                "import sys; from PIL import Image; "
                "from diffusers.utils import export_to_video; "
                "frames = [Image.new('RGB', (16, 16), (0, 0, 0)) for _ in range(2)]; "
                "export_to_video(frames, sys.argv[1], fps=2)"
            )
            self._run(
                [str(python_path), "-I", "-c", export_probe, str(video_path)],
                stage="synthetic_video_export",
                temporary_root=temporary_root,
                environment=environment,
                timeout_seconds=240,
            )
            metadata = video_path.lstat()
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or not 16 <= metadata.st_size <= 16 * 1024 * 1024
            ):
                raise DiffusersOfflineInstallValidationError("offline_video_export_smoke_invalid")
            with video_path.open("rb") as stream:
                header = stream.read(12)
            if len(header) < 12 or header[4:8] != b"ftyp":
                raise DiffusersOfflineInstallValidationError("offline_video_export_smoke_invalid")
            installed_bytes, installed_entries = _installed_tree_size(venv_root)

        report = {
            "schema": "myagent.diffusers-offline-install-validation.v1",
            "status": "offline_install_validation_passed",
            "runtime_id": "diffusers",
            "archive": {
                "filename": archive_path.name,
                "size_bytes": size,
                "sha256": digest,
            },
            "package_count": len(inventory),
            "installed_packages": dict(sorted(expected_versions.items())),
            "offline_install": "passed",
            "pip_check": "passed",
            "exact_versions": "passed",
            "imports": "passed",
            "cogvideox_pipeline_import": "passed",
            "mps_built": True,
            "mps_available": True,
            "video_export_smoke": "passed",
            "installed_venv_size_bytes": installed_bytes,
            "installed_venv_entry_count": installed_entries,
            "network_sandbox": "macos_sandbox_exec_deny_network",
            "temporary_venv": True,
            "temporary_venv_removed": True,
            "managed_runtime_registry_modified": False,
            "runtime_activated": False,
            "model_weights_included": False,
            "publisher_identity_verified": False,
            "signed": False,
            "security_approved": False,
            "installable": False,
            "runtime_activation_eligible": False,
        }
        try:
            with output_path.open("x", encoding="utf-8") as stream:
                json.dump(report, stream, sort_keys=True, indent=2)
                stream.write("\n")
        except OSError as exc:
            raise DiffusersOfflineInstallValidationError("offline_validation_report_write_failed") from exc
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--wheelhouse-audit", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--acknowledge-unreviewed-wheel-execution",
        action="store_true",
        help="Acknowledge that installing/importing wheels executes unreviewed package code in a network-denied temporary sandbox.",
    )
    args = parser.parse_args(argv)
    try:
        report = DiffusersOfflineInstallValidator().validate(
            archive_path=args.archive.expanduser().absolute(),
            audit_path=args.wheelhouse_audit.expanduser().absolute(),
            output_path=args.output.expanduser().absolute(),
            acknowledge_unreviewed_wheel_execution=args.acknowledge_unreviewed_wheel_execution,
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary must sanitize unexpected validator failures.
        code = "offline_install_validation_failed"
        detail = ""
        if isinstance(exc, DiffusersOfflineInstallValidationError):
            match = re.match(r"^([a-z0-9_]{1,96})(?::\s*(.*))?$", str(exc), re.DOTALL)
            if match:
                code = match.group(1)
                detail = match.group(2) or ""
        else:
            detail = f"{type(exc).__name__}: {exc}"
        for sensitive_path in (
            str(Path.home()),
            str(args.archive.expanduser().absolute()),
            str(args.wheelhouse_audit.expanduser().absolute()),
            str(args.output.expanduser().absolute()),
        ):
            if sensitive_path:
                detail = detail.replace(sensitive_path, "<redacted-path>")
        detail = re.sub(r"https?://[^\s]+", "<redacted-url>", detail)
        detail = re.sub(
            r"(?<![A-Za-z0-9])/(?:private/)?(?:Users|var|tmp|Volumes)/[^\s,:;]+",
            "<redacted-path>",
            detail,
        )
        detail = " ".join(detail.split())[:1200]
        if detail:
            code = f"{code}: {detail}"
        print(f"Diffusers offline install validation rejected: {code}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": report["status"],
        "package_count": report["package_count"],
        "pip_check": report["pip_check"],
        "mps_available": report["mps_available"],
        "video_export_smoke": report["video_export_smoke"],
        "managed_runtime_registry_modified": report["managed_runtime_registry_modified"],
        "runtime_activated": report["runtime_activated"],
        "security_approved": report["security_approved"],
        "installable": report["installable"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
