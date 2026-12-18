"""Acquire inert ComfyUI wheels and verify their bytes against PyPI metadata.

This is an acquisition/quarantine step only. It never extracts, imports,
installs, or executes downloaded package content. A PyPI hash match is not
publisher authentication or a trust decision.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import platform
import stat
import sys
import sysconfig
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

import httpx

from scripts.audit_comfyui_macos_resolution import audit_evidence

MAX_PACKAGES = 128
MAX_METADATA_BYTES = 8 * 1024 * 1024
MAX_WHEEL_BYTES = 2 * 1024 * 1024 * 1024
MAX_WHEELHOUSE_BYTES = 12 * 1024 * 1024 * 1024
MAX_ACQUISITION_SECONDS = 3600


class ComfyUIWheelhouseAcquisitionError(RuntimeError):
    """A ComfyUI wheel acquisition or byte-integrity check failed closed."""


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _existing_wheel_matches(path: Path, size: int, expected_sha256: str) -> bool:
    if path.is_symlink():
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_CHECKPOINT_FILE_UNSAFE")
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(metadata.st_mode):
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_CHECKPOINT_FILE_UNSAFE")
    if metadata.st_size != size:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return hmac.compare_digest(digest.hexdigest(), expected_sha256)


async def _read_bounded(response: httpx.Response, maximum: int) -> bytes:
    chunks: list[bytes] = []
    size = 0
    async for chunk in response.aiter_bytes():
        size += len(chunk)
        if size > maximum:
            raise ComfyUIWheelhouseAcquisitionError("COMFYUI_METADATA_SIZE_LIMIT")
        chunks.append(chunk)
    return b"".join(chunks)


def _validate_evidence(
    evidence_path: Path, audit_path: Path
) -> tuple[dict[str, object], dict[str, object], list[dict[str, object]]]:
    for path in (evidence_path, audit_path):
        if (
            path.is_symlink()
            or not path.is_file()
            or path.stat().st_size > MAX_METADATA_BYTES
        ):
            raise ComfyUIWheelhouseAcquisitionError("COMFYUI_INPUT_FILE_INVALID")
    try:
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        supplied_audit = json.loads(audit_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_INPUT_FILE_INVALID") from exc
    if not isinstance(evidence, dict) or not isinstance(supplied_audit, dict):
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_INPUT_FILE_INVALID")
    try:
        actual_audit = audit_evidence(evidence)
        supplied_fingerprint = supplied_audit.get("audit_fingerprint")
        supplied_payload = dict(supplied_audit)
        supplied_payload.pop("audit_fingerprint", None)
        canonical = json.dumps(
            supplied_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
        fingerprint_matches = isinstance(
            supplied_fingerprint, str
        ) and hmac.compare_digest(
            hashlib.sha256(canonical).hexdigest(), supplied_fingerprint
        )
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        raise ComfyUIWheelhouseAcquisitionError(
            "COMFYUI_METADATA_CLOSURE_AUDIT_FAILED"
        ) from exc
    audit_fields = (
        "schema",
        "input_evidence_sha256",
        "package_count",
        "root_packages",
        "dependency_edges",
        "dependency_closure_complete",
        "wheel_bytes_downloaded_and_verified",
        "runtime_installable",
    )
    if (
        not fingerprint_matches
        or any(supplied_audit.get(key) != actual_audit.get(key) for key in audit_fields)
        or supplied_audit.get("schema") != "myagent.comfyui-resolution-closure-audit.v1"
        or supplied_audit.get("input_evidence_sha256")
        != evidence.get("evidence_sha256")
        or supplied_audit.get("dependency_closure_complete") is not True
        or supplied_audit.get("runtime_installable") is not False
    ):
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_AUDIT_EVIDENCE_MISMATCH")
    packages = evidence.get("packages")
    if (
        evidence.get("schema") != "myagent.comfyui-target-host-resolution-evidence.v1"
        or evidence.get("runtime_id") != "comfyui"
        or evidence.get("profile") != "stable-pypi"
        or not isinstance(packages, list)
        or not 1 <= len(packages) <= MAX_PACKAGES
        or evidence.get("wheel_bytes_downloaded_and_verified") is not False
    ):
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_RESOLUTION_EVIDENCE_INVALID")
    target = evidence.get("target")
    if not isinstance(target, dict):
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_TARGET_INVALID")
    machine = platform.machine().lower()
    macos = platform.mac_ver()[0]
    try:
        minimum = tuple(int(part) for part in macos.split(".")[:2])
    except (TypeError, ValueError) as exc:
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_TARGET_HOST_MISMATCH") from exc
    actual_host = {
        "os": "darwin" if sys.platform == "darwin" else sys.platform,
        "architecture": "arm64" if machine in {"arm64", "aarch64"} else machine,
        "python_implementation": platform.python_implementation().lower(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
        "python_full_version": platform.python_version(),
        "python_soabi": sysconfig.get_config_var("SOABI") or "",
        "macos_version": macos,
    }
    if (
        len(minimum) != 2
        or minimum < (15, 0)
        or any(target.get(key) != value for key, value in actual_host.items())
    ):
        raise ComfyUIWheelhouseAcquisitionError("COMFYUI_TARGET_HOST_MISMATCH")
    seen: set[str] = set()
    for item in packages:
        if not isinstance(item, dict):
            raise ComfyUIWheelhouseAcquisitionError("COMFYUI_PACKAGE_INVENTORY_INVALID")
        name, version, filename, url, digest = (
            item.get("project"),
            item.get("version"),
            item.get("filename"),
            item.get("url"),
            item.get("sha256"),
        )
        parsed = urlsplit(url) if isinstance(url, str) else None
        if (
            not isinstance(name, str)
            or not name
            or name in seen
            or not isinstance(version, str)
            or not version
            or not isinstance(filename, str)
            or not filename.endswith(".whl")
            or len(filename) > 255
            or "/" in filename
            or "\\" in filename
            or not isinstance(digest, str)
            or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest)
            or parsed is None
            or parsed.scheme != "https"
            or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
            or not parsed.path.startswith("/packages/")
            or parsed.path.rsplit("/", 1)[-1] != filename
            or parsed.query
            or parsed.fragment
            or item.get("is_direct") is not False
        ):
            raise ComfyUIWheelhouseAcquisitionError("COMFYUI_PACKAGE_INVENTORY_INVALID")
        seen.add(name)
    return evidence, supplied_audit, packages


class ComfyUIWheelhouseAcquirer:
    """Cross-check PyPI JSON metadata and atomically publish verified wheel bytes."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 300.0,
    ) -> None:
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 0 < timeout_seconds <= 600
        ):
            raise ValueError("COMFYUI_ACQUISITION_TIMEOUT_INVALID")
        self._client = client
        self._timeout = float(timeout_seconds)

    async def acquire(
        self,
        evidence_path: str | os.PathLike[str],
        audit_path: str | os.PathLike[str],
        *,
        destination_root: str | os.PathLike[str],
        consent: bool,
        progress_callback: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> dict[str, object]:
        if consent is not True:
            raise ComfyUIWheelhouseAcquisitionError("COMFYUI_EXPLICIT_CONSENT_REQUIRED")
        evidence, audit, packages = _validate_evidence(
            Path(evidence_path).expanduser(), Path(audit_path).expanduser()
        )
        root = Path(destination_root).expanduser()
        if not root.is_absolute() or ".." in root.parts or root.is_symlink():
            raise ComfyUIWheelhouseAcquisitionError("COMFYUI_STORAGE_PATH_UNSAFE")
        try:
            root.mkdir(parents=True, exist_ok=True, mode=0o700)
            if root.is_symlink() or not root.is_dir():
                raise ComfyUIWheelhouseAcquisitionError("COMFYUI_STORAGE_PATH_UNSAFE")
            if os.name != "nt" and root.stat().st_mode & 0o077:
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_STORAGE_PERMISSIONS_INVALID"
                )
        except ComfyUIWheelhouseAcquisitionError:
            raise
        except OSError as exc:
            raise ComfyUIWheelhouseAcquisitionError(
                "COMFYUI_STORAGE_UNAVAILABLE"
            ) from exc

        checkpoint_payload = {
            "input_evidence_sha256": evidence["evidence_sha256"],
            "audit_fingerprint": audit["audit_fingerprint"],
            "target": evidence["target"],
            "packages": [
                {
                    "project": item["project"],
                    "version": item["version"],
                    "filename": item["filename"],
                    "sha256": item["sha256"],
                }
                for item in packages
            ],
        }
        checkpoint_bytes = json.dumps(
            checkpoint_payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        checkpoint_id = hashlib.sha256(checkpoint_bytes).hexdigest()
        staging = root / f".comfyui-wheelhouse-{checkpoint_id}.partial"
        wheel_dir = staging / "wheels"
        lock_path = root / f".comfyui-wheelhouse-{checkpoint_id}.lock"
        try:
            import fcntl
        except ImportError as exc:  # pragma: no cover - non-POSIX host
            raise ComfyUIWheelhouseAcquisitionError(
                "COMFYUI_ACQUISITION_LOCK_UNSUPPORTED"
            ) from exc
        try:
            lock_flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
            lock_fd = os.open(lock_path, lock_flags, 0o600)
            if not stat.S_ISREG(os.fstat(lock_fd).st_mode):
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_ACQUISITION_LOCK_UNSAFE"
                )
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            if "lock_fd" in locals():
                os.close(lock_fd)
            raise ComfyUIWheelhouseAcquisitionError(
                "COMFYUI_ACQUISITION_ALREADY_RUNNING"
            ) from exc
        except ComfyUIWheelhouseAcquisitionError:
            if "lock_fd" in locals():
                os.close(lock_fd)
            raise
        except OSError as exc:
            if "lock_fd" in locals():
                os.close(lock_fd)
            raise ComfyUIWheelhouseAcquisitionError(
                "COMFYUI_ACQUISITION_LOCK_UNAVAILABLE"
            ) from exc
        client = self._client
        owns_client = client is None
        acquired: list[dict[str, object]] = []
        total_expected = 0
        started = time.monotonic()
        try:
            if client is None:
                client = httpx.AsyncClient(
                    timeout=httpx.Timeout(self._timeout),
                    follow_redirects=False,
                    trust_env=False,
                    headers={
                        "User-Agent": "MYAGENT-ComfyUI-Wheelhouse",
                        "Accept-Encoding": "identity",
                    },
                )
            if staging.is_symlink():
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_CHECKPOINT_DIRECTORY_UNSAFE"
                )
            staging.mkdir(mode=0o700, exist_ok=True)
            if not staging.is_dir() or staging.is_symlink():
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_CHECKPOINT_DIRECTORY_UNSAFE"
                )
            if os.name != "nt":
                os.chmod(staging, 0o700)
            if wheel_dir.is_symlink():
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_CHECKPOINT_DIRECTORY_UNSAFE"
                )
            wheel_dir.mkdir(mode=0o700, exist_ok=True)
            if not wheel_dir.is_dir() or wheel_dir.is_symlink():
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_CHECKPOINT_DIRECTORY_UNSAFE"
                )
            if os.name != "nt":
                os.chmod(wheel_dir, 0o700)
            async with asyncio.timeout(MAX_ACQUISITION_SECONDS):
                for index, package in enumerate(packages, start=1):
                    if cancelled is not None and cancelled():
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_ACQUISITION_CANCELLED"
                        )
                    project, version = str(package["project"]), str(package["version"])
                    metadata_url = (
                        f"https://pypi.org/pypi/{quote(project, safe='')}/"
                        f"{quote(version, safe='')}/json"
                    )
                    async with client.stream("GET", metadata_url) as metadata_response:
                        if (
                            metadata_response.status_code != 200
                            or str(metadata_response.url) != metadata_url
                            or metadata_response.history
                            or metadata_response.headers.get(
                                "Content-Encoding", "identity"
                            ).lower()
                            != "identity"
                        ):
                            raise ComfyUIWheelhouseAcquisitionError(
                                "COMFYUI_PYPI_METADATA_REJECTED"
                            )
                        raw_metadata = await _read_bounded(
                            metadata_response, MAX_METADATA_BYTES
                        )
                    try:
                        release = json.loads(raw_metadata)
                    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_PYPI_METADATA_INVALID"
                        ) from exc
                    urls = release.get("urls") if isinstance(release, dict) else None
                    if not isinstance(urls, list):
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_PYPI_METADATA_INVALID"
                        )
                    matches = [
                        record
                        for record in urls
                        if isinstance(record, dict)
                        and record.get("filename") == package["filename"]
                    ]
                    if len(matches) != 1:
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_PYPI_RELEASE_FILE_MISMATCH"
                        )
                    record = matches[0]
                    digests = record.get("digests")
                    size = record.get("size")
                    if (
                        record.get("packagetype") != "bdist_wheel"
                        or record.get("yanked") is True
                        or record.get("url") != package["url"]
                        or not isinstance(digests, dict)
                        or digests.get("sha256") != package["sha256"]
                        or isinstance(size, bool)
                        or not isinstance(size, int)
                        or not 1 <= size <= MAX_WHEEL_BYTES
                    ):
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_PYPI_RELEASE_FILE_MISMATCH"
                        )
                    total_expected += size
                    if total_expected > MAX_WHEELHOUSE_BYTES:
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_WHEELHOUSE_SIZE_LIMIT"
                        )
                    if progress_callback is not None:
                        progress_callback(
                            {
                                "stage": "metadata_verified",
                                "current_project": project,
                                "completed_packages": index - 1,
                                "total_packages": len(packages),
                            }
                        )
                    destination = wheel_dir / str(package["filename"])
                    if _existing_wheel_matches(
                        destination, size, str(package["sha256"])
                    ):
                        acquired.append(
                            {
                                "project": project,
                                "version": version,
                                "filename": package["filename"],
                                "size_bytes": size,
                                "expected_sha256": package["sha256"],
                                "actual_sha256": package["sha256"],
                                "digest_match": True,
                                "digest_source": "pypi_release_metadata_cross_checked",
                            }
                        )
                        if progress_callback is not None:
                            progress_callback(
                                {
                                    "stage": "wheel_reused",
                                    "current_project": project,
                                    "completed_packages": index,
                                    "total_packages": len(packages),
                                    "downloaded_bytes": sum(
                                        int(item["size_bytes"]) for item in acquired
                                    ),
                                }
                            )
                        continue
                    if destination.exists():
                        destination.unlink()
                    part_path = wheel_dir / f"{package['filename']}.part"
                    if part_path.is_symlink():
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_CHECKPOINT_FILE_UNSAFE"
                        )
                    if part_path.exists():
                        if not stat.S_ISREG(part_path.lstat().st_mode):
                            raise ComfyUIWheelhouseAcquisitionError(
                                "COMFYUI_CHECKPOINT_FILE_UNSAFE"
                            )
                        part_path.unlink()
                    digest = hashlib.sha256()
                    received = 0
                    async with client.stream("GET", str(package["url"])) as download:
                        if (
                            download.status_code != 200
                            or str(download.url) != package["url"]
                            or download.history
                            or download.headers.get(
                                "Content-Encoding", "identity"
                            ).lower()
                            != "identity"
                        ):
                            raise ComfyUIWheelhouseAcquisitionError(
                                "COMFYUI_WHEEL_DOWNLOAD_REJECTED"
                            )
                        length = download.headers.get("Content-Length")
                        if length is not None and (
                            not length.isdigit() or int(length) != size
                        ):
                            raise ComfyUIWheelhouseAcquisitionError(
                                "COMFYUI_WHEEL_SIZE_MISMATCH"
                            )
                        descriptor = os.open(
                            part_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
                        )
                        try:
                            with os.fdopen(descriptor, "wb") as stream:
                                async for chunk in download.aiter_raw(1024 * 1024):
                                    if cancelled is not None and cancelled():
                                        raise ComfyUIWheelhouseAcquisitionError(
                                            "COMFYUI_ACQUISITION_CANCELLED"
                                        )
                                    received += len(chunk)
                                    if received > size:
                                        raise ComfyUIWheelhouseAcquisitionError(
                                            "COMFYUI_WHEEL_SIZE_LIMIT"
                                        )
                                    digest.update(chunk)
                                    stream.write(chunk)
                                stream.flush()
                                os.fsync(stream.fileno())
                        except BaseException:
                            if part_path.exists() and not part_path.is_symlink():
                                part_path.unlink()
                            raise
                    actual_digest = digest.hexdigest()
                    if received != size:
                        part_path.unlink(missing_ok=True)
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_WHEEL_SIZE_MISMATCH"
                        )
                    if not hmac.compare_digest(actual_digest, str(package["sha256"])):
                        part_path.unlink(missing_ok=True)
                        raise ComfyUIWheelhouseAcquisitionError(
                            "COMFYUI_WHEEL_DIGEST_MISMATCH"
                        )
                    os.replace(part_path, destination)
                    _fsync_directory(wheel_dir)
                    acquired.append(
                        {
                            "project": project,
                            "version": version,
                            "filename": package["filename"],
                            "size_bytes": received,
                            "expected_sha256": package["sha256"],
                            "actual_sha256": actual_digest,
                            "digest_match": True,
                            "digest_source": "pypi_release_metadata_cross_checked",
                        }
                    )
                    if progress_callback is not None:
                        progress_callback(
                            {
                                "stage": "wheel_verified",
                                "current_project": project,
                                "completed_packages": index,
                                "total_packages": len(packages),
                                "downloaded_bytes": sum(
                                    int(item["size_bytes"]) for item in acquired
                                ),
                            }
                        )
            expected_files = {str(item["filename"]) for item in packages}
            actual_files = list(wheel_dir.iterdir())
            if (
                {item.name for item in actual_files} != expected_files
                or any(item.is_symlink() or not item.is_file() for item in actual_files)
            ):
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_CHECKPOINT_INVENTORY_MISMATCH"
                )
            result: dict[str, object] = {
                "schema": "myagent.comfyui-wheelhouse-acquisition.v1",
                "runtime_id": "comfyui",
                "source_commit": evidence["source"]["commit"],
                "target": evidence["target"],
                "input_evidence_sha256": evidence["evidence_sha256"],
                "input_audit_fingerprint": audit["audit_fingerprint"],
                "packages": acquired,
                "package_count": len(acquired),
                "total_size_bytes": sum(int(item["size_bytes"]) for item in acquired),
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "installable": False,
                "installation_status": "not_installed",
                "acquired_at": datetime.now(UTC).isoformat(),
                "elapsed_seconds": round(time.monotonic() - started, 3),
            }
            fingerprint_payload = dict(result)
            fingerprint_payload.pop("acquired_at")
            fingerprint_payload.pop("elapsed_seconds")
            canonical = json.dumps(
                fingerprint_payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
            ).encode("utf-8")
            result["wheelhouse_fingerprint"] = hashlib.sha256(canonical).hexdigest()
            marker = staging / "wheelhouse-verification.json"
            descriptor = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(result, stream, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            _fsync_directory(staging)
            wheelhouse_id = str(result["wheelhouse_fingerprint"])
            destination = root / wheelhouse_id
            if destination.exists() or destination.is_symlink():
                raise ComfyUIWheelhouseAcquisitionError(
                    "COMFYUI_WHEELHOUSE_ALREADY_EXISTS"
                )
            os.rename(staging, destination)
            _fsync_directory(root)
            return {
                **result,
                "wheelhouse_id": wheelhouse_id,
                "wheelhouse_path": str(destination),
            }
        except TimeoutError as exc:
            raise ComfyUIWheelhouseAcquisitionError(
                "COMFYUI_ACQUISITION_TIMEOUT"
            ) from exc
        except ComfyUIWheelhouseAcquisitionError:
            raise
        except (httpx.HTTPError, OSError, TypeError, ValueError, KeyError) as exc:
            raise ComfyUIWheelhouseAcquisitionError(
                "COMFYUI_ACQUISITION_FAILED"
            ) from exc
        finally:
            try:
                if owns_client and client is not None:
                    await client.aclose()
            finally:
                try:
                    fcntl.flock(lock_fd, fcntl.LOCK_UN)
                finally:
                    os.close(lock_fd)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--destination-root", required=True, type=Path)
    parser.add_argument(
        "--consent",
        action="store_true",
        help="explicitly authorize downloading the exact reviewed wheel inventory",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=300.0,
        help="per-request timeout in seconds (default: 300; maximum: 600)",
    )
    args = parser.parse_args(argv)
    if not 0 < args.timeout_seconds <= 600:
        parser.error("--timeout-seconds must be greater than 0 and at most 600")

    def report_progress(event: dict[str, object]) -> None:
        print(json.dumps(event, sort_keys=True), flush=True)

    try:
        result = asyncio.run(
            ComfyUIWheelhouseAcquirer(timeout_seconds=args.timeout_seconds).acquire(
                args.evidence,
                args.audit,
                destination_root=args.destination_root,
                consent=args.consent,
                progress_callback=report_progress,
            )
        )
    except ComfyUIWheelhouseAcquisitionError as exc:
        print(f"ComfyUI wheel acquisition rejected: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "status": "wheelhouse_bytes_verified",
                "wheelhouse_id": result["wheelhouse_id"],
                "wheelhouse_path": result["wheelhouse_path"],
                "package_count": result["package_count"],
                "total_size_bytes": result["total_size_bytes"],
                "byte_verification_status": result["byte_verification_status"],
                "trust_status": result["trust_status"],
                "publisher_identity_verified": False,
                "installable": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
