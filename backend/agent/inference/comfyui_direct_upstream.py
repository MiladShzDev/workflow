"""Direct official-source ComfyUI offline acquisition and installation.

The online phase downloads the immutable upstream source revision and a complete
host-specific wheelhouse. The install phase never contacts a package index.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

import httpx

_REPOSITORY = "Comfy-Org/ComfyUI"
_API = "https://api.github.com/repos/Comfy-Org/ComfyUI/commits/master"
_MAX_SOURCE = 2 * 1024**3
_MAX_WHEELHOUSE = 10 * 1024**3
_MAX_FILES = 20000
_MAX_BUNDLE_BYTES = 12 * 1024**3
_MAX_MANIFEST_BYTES = 2 * 1024 * 1024


class ComfyUIDirectInstallError(RuntimeError):
    pass


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _emit(callback, phase: str, **values) -> None:
    if callback is not None:
        callback({"phase": phase, **values})


def _run(args: list[str], *, cwd: Path | None = None, timeout: int = 7200) -> None:
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            check=False,
            env={
                **os.environ,
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PIP_NO_INPUT": "1",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ComfyUIDirectInstallError("comfyui_subprocess_failed") from exc
    if result.returncode:
        # Do not return untrusted subprocess output to the API/UI.
        raise ComfyUIDirectInstallError("comfyui_command_failed")


async def _run_async(
    args: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 7200,
    progress_callback: Callable[[dict[str, object]], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> None:
    """Run pip without blocking the ASGI event loop and bound its lifetime."""
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env={
                **os.environ,
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PIP_NO_INPUT": "1",
                "PYTHONUNBUFFERED": "1",
            },
        )
        output_lines = 0
        assert process.stdout is not None

        async def consume_output() -> None:
            nonlocal output_lines
            async for _line in process.stdout:
                output_lines += 1
                # Do not expose arbitrary pip output (URLs, paths, index details)
                # to API clients; report only bounded activity metadata.
                if (
                    output_lines == 1 or output_lines % 10 == 0
                ) and progress_callback is not None:
                    progress_callback(
                        {
                            "stage": "downloading_dependencies",
                            "completed": output_lines,
                            "total": 0,
                        }
                    )

        combined = asyncio.gather(consume_output(), process.wait())
        deadline = asyncio.get_running_loop().time() + timeout
        while not combined.done():
            if cancel_event is not None and cancel_event.is_set():
                raise asyncio.CancelledError
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError
            try:
                await asyncio.wait_for(
                    asyncio.shield(combined), timeout=min(0.25, remaining)
                )
            except TimeoutError:
                continue
        await combined
    except TimeoutError as exc:
        if process is not None and process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=10)
            except TimeoutError:
                process.kill()
                await process.wait()
        raise ComfyUIDirectInstallError("comfyui_dependency_download_timeout") from exc
    except asyncio.CancelledError:
        if process is not None and process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=10)
            except TimeoutError:
                process.kill()
                await process.wait()
        raise
    except (OSError, RuntimeError) as exc:
        raise ComfyUIDirectInstallError("comfyui_dependency_download_failed") from exc
    if process is None or process.returncode != 0:
        raise ComfyUIDirectInstallError("comfyui_dependency_download_failed")


def _safe_extract(archive: Path, destination: Path) -> Path:
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if not infos or len(infos) > _MAX_FILES:
            raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
        total = 0
        prefix = None
        seen: set[str] = set()
        entry_types: dict[str, bool] = {}
        for info in infos:
            name = info.filename
            member = PurePosixPath(name)
            mode = (info.external_attr >> 16) & 0xFFFF
            member_type = stat.S_IFMT(mode)
            is_directory = info.is_dir()
            allowed_types = {0, stat.S_IFDIR} if is_directory else {0, stat.S_IFREG}
            normalized = name.rstrip("/").casefold()
            if (
                member.is_absolute()
                or not member.parts
                or any(part in ("", ".", "..") for part in member.parts)
                or "\\" in name
                or normalized in seen
                or info.flag_bits & (0x1 | 0x40)
                or member_type not in allowed_types
                or info.file_size < 0
                or info.file_size > _MAX_SOURCE
                or (info.file_size and info.compress_size == 0)
                or (info.compress_size and info.file_size / info.compress_size > 200)
            ):
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
            seen.add(normalized)
            entry_types[normalized] = is_directory
            if prefix is None:
                prefix = member.parts[0]
            if member.parts[0].casefold() != prefix.casefold():
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
            total += info.file_size
            if total > _MAX_SOURCE:
                raise ComfyUIDirectInstallError("comfyui_source_archive_too_large")
            target = root.joinpath(*member.parts)
            resolved = target.resolve()
            if resolved != root and root not in resolved.parents:
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
            for index in range(1, len(member.parts)):
                ancestor = PurePosixPath(*member.parts[:index]).as_posix().casefold()
                if ancestor in entry_types and not entry_types[ancestor]:
                    raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")

        for name, is_directory in entry_types.items():
            if not is_directory and any(
                other.startswith(name + "/") for other in entry_types
            ):
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")

        # Extract each member with exclusive file creation. Never delegate path
        # handling or special-file materialization to ZipFile.extractall().
        for info in infos:
            member = PurePosixPath(info.filename)
            target = root.joinpath(*member.parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True, mode=0o700)
                continue
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            received = 0
            with zf.open(info, "r") as source_stream, target.open("xb") as output:
                while chunk := source_stream.read(1024 * 1024):
                    received += len(chunk)
                    if received > info.file_size or received > _MAX_SOURCE:
                        raise ComfyUIDirectInstallError(
                            "comfyui_source_archive_invalid"
                        )
                    output.write(chunk)
            if received != info.file_size:
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")

    source = root / str(prefix)
    required_files = ("requirements.txt", "main.py", "nodes.py")
    if (
        any(not (source / name).is_file() for name in required_files)
        or not (source / "comfy").is_dir()
    ):
        raise ComfyUIDirectInstallError("comfyui_source_archive_incomplete")
    return source


async def download_offline_bundle(
    destination_root: str | os.PathLike[str],
    *,
    progress_callback: Callable[[dict[str, object]], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, object]:
    """Download upstream ComfyUI and all target-host Python wheels into one ZIP."""
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 13):
        raise ComfyUIDirectInstallError("comfyui_requires_cpython_313")
    if platform.system() != "Darwin" or platform.machine() not in {"arm64", "aarch64"}:
        raise ComfyUIDirectInstallError("comfyui_host_unsupported")
    root = Path(destination_root).expanduser()
    if not root.is_absolute() or root.is_symlink() or ".." in root.parts:
        raise ComfyUIDirectInstallError("comfyui_storage_path_invalid")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.is_symlink() or not root.is_dir():
        raise ComfyUIDirectInstallError("comfyui_storage_path_invalid")
    os.chmod(root, 0o700)
    stage = Path(tempfile.mkdtemp(prefix=".comfyui-acquire-", dir=root))

    def report(stage: str, completed: int = 0, total: int = 0) -> None:
        if progress_callback is not None:
            progress_callback({"stage": stage, "completed": completed, "total": total})

    def check_cancelled() -> None:
        if cancel_event is not None and cancel_event.is_set():
            raise asyncio.CancelledError

    try:
        check_cancelled()
        report("validating")
        async with httpx.AsyncClient(
            timeout=60, follow_redirects=False, trust_env=False
        ) as client:
            response = await client.get(
                _API, headers={"Accept": "application/vnd.github+json"}
            )
            if response.status_code != 200:
                raise ComfyUIDirectInstallError("comfyui_upstream_resolution_failed")
            commit = response.json().get("sha")
            if (
                not isinstance(commit, str)
                or len(commit) != 40
                or any(c not in "0123456789abcdef" for c in commit)
            ):
                raise ComfyUIDirectInstallError("comfyui_upstream_revision_invalid")
            archive_url = f"https://codeload.github.com/{_REPOSITORY}/zip/{commit}"
            report("downloading_source")
            source_zip = stage / "source.zip"
            total_source_bytes = 0
            async with client.stream(
                "GET", archive_url, headers={"Accept-Encoding": "identity"}
            ) as response:
                if response.status_code != 200:
                    raise ComfyUIDirectInstallError("comfyui_source_download_failed")
                raw_length = response.headers.get("content-length")
                expected_source_bytes = (
                    int(raw_length)
                    if raw_length is not None and raw_length.isdigit()
                    else 0
                )
                if expected_source_bytes > _MAX_SOURCE:
                    raise ComfyUIDirectInstallError("comfyui_source_too_large")
                with source_zip.open("wb") as output:
                    async for chunk in response.aiter_bytes(1024 * 1024):
                        check_cancelled()
                        total_source_bytes += len(chunk)
                        if total_source_bytes > _MAX_SOURCE:
                            raise ComfyUIDirectInstallError("comfyui_source_too_large")
                        output.write(chunk)
                        report(
                            "downloading_source",
                            total_source_bytes,
                            expected_source_bytes,
                        )
        check_cancelled()
        report("extracting")
        source_root = stage / "source"
        source_root.mkdir(mode=0o700)
        source = _safe_extract(source_zip, source_root)
        wheelhouse = stage / "wheelhouse"
        wheelhouse.mkdir(mode=0o700)
        report("downloading_dependencies")
        # Include the Metal-capable PyTorch stack explicitly; ComfyUI's requirements
        # file does not consistently declare the platform-specific torch wheels.
        await _run_async(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--only-binary=:all:",
                "--dest",
                str(wheelhouse),
                "-r",
                str(source / "requirements.txt"),
                "torch",
                "torchvision",
            ],
            cwd=source,
            progress_callback=progress_callback,
            cancel_event=cancel_event,
        )
        check_cancelled()
        wheels = sorted(
            p for p in wheelhouse.iterdir() if p.is_file() and p.suffix == ".whl"
        )
        if not wheels or sum(p.stat().st_size for p in wheels) > _MAX_WHEELHOUSE:
            raise ComfyUIDirectInstallError(
                "comfyui_dependency_wheelhouse_empty_or_too_large"
            )
        manifest = {
            "schema": "myagent.comfyui.offline-bundle.v1",
            "repository": f"https://github.com/{_REPOSITORY}",
            "commit": commit,
            "python": "3.13",
            "target": "darwin-arm64-metal",
            "source_archive_sha256": _sha(source_zip),
            "wheels": [
                {"name": p.name, "size": p.stat().st_size, "sha256": _sha(p)}
                for p in wheels
            ],
        }
        manifest_path = stage / "bundle.json"
        manifest_path.write_text(
            json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8"
        )
        bundle = root / f"comfyui-{commit[:12]}-macos-arm64-offline.zip"
        partial = bundle.with_suffix(".zip.partial")
        with zipfile.ZipFile(
            partial, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1
        ) as zf:
            zf.write(manifest_path, "bundle.json")
            zf.write(source_zip, "source.zip")
            for wheel in wheels:
                zf.write(wheel, f"wheelhouse/{wheel.name}")
        os.replace(partial, bundle)
        report("staging")
        return {
            "bundle_path": str(bundle),
            "bundle_sha256": _sha(bundle),
            "revision": commit,
            "wheel_count": len(wheels),
            "size_bytes": bundle.stat().st_size,
            "installable": True,
        }
    except ComfyUIDirectInstallError:
        raise
    except Exception as exc:
        raise ComfyUIDirectInstallError("comfyui_offline_acquisition_failed") from exc
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def install_offline_bundle(
    bundle_path: str | os.PathLike[str],
    runtime_root: str | os.PathLike[str],
    *,
    expected_bundle_sha256: str,
    progress_callback: Callable[[dict[str, object]], None] | None = None,
) -> dict[str, object]:
    """Install a byte-bound bundle without contacting any network service."""
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 13):
        raise ComfyUIDirectInstallError("comfyui_requires_cpython_313")
    if platform.system() != "Darwin" or platform.machine() not in {"arm64", "aarch64"}:
        raise ComfyUIDirectInstallError("comfyui_host_unsupported")
    bundle = Path(bundle_path).expanduser()
    root = Path(runtime_root).expanduser()
    if (
        not bundle.is_absolute()
        or bundle.is_symlink()
        or not bundle.is_file()
        or not isinstance(expected_bundle_sha256, str)
        or len(expected_bundle_sha256) != 64
        or any(char not in "0123456789abcdef" for char in expected_bundle_sha256)
        or bundle.stat().st_size < 1
        or bundle.stat().st_size > _MAX_BUNDLE_BYTES
        or _sha(bundle) != expected_bundle_sha256
    ):
        raise ComfyUIDirectInstallError("comfyui_bundle_digest_or_path_invalid")
    if not root.is_absolute() or root.is_symlink() or ".." in root.parts:
        raise ComfyUIDirectInstallError("comfyui_runtime_path_invalid")
    root.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.parent.is_symlink() or not root.parent.is_dir():
        raise ComfyUIDirectInstallError("comfyui_runtime_parent_invalid")
    stage = Path(tempfile.mkdtemp(prefix=".comfyui-install-", dir=root.parent))
    try:
        with zipfile.ZipFile(bundle) as zf:
            infos = zf.infolist()
            if not 2 <= len(infos) <= _MAX_FILES:
                raise ComfyUIDirectInstallError("comfyui_bundle_inventory_invalid")
            members = {}
            expanded = 0
            for info in infos:
                name = info.filename
                mode = (info.external_attr >> 16) & 0xFFFF
                if (
                    not name
                    or name.endswith("/")
                    or name.startswith("/")
                    or "\\" in name
                    or any(part in {"", ".", ".."} for part in name.split("/"))
                    or info.is_dir()
                    or info.flag_bits & (0x1 | 0x40)
                    or stat.S_IFMT(mode) not in {0, stat.S_IFREG}
                    or name in members
                    or info.file_size < 0
                    or info.file_size > _MAX_BUNDLE_BYTES
                    or (info.file_size and info.compress_size == 0)
                    or (
                        info.compress_size and info.file_size / info.compress_size > 200
                    )
                ):
                    raise ComfyUIDirectInstallError("comfyui_bundle_member_invalid")
                expanded += info.file_size
                if expanded > _MAX_BUNDLE_BYTES:
                    raise ComfyUIDirectInstallError(
                        "comfyui_bundle_expanded_size_exceeded"
                    )
                members[name] = info
            manifest_info = members.get("bundle.json")
            source_info = members.get("source.zip")
            if (
                manifest_info is None
                or source_info is None
                or manifest_info.file_size > _MAX_MANIFEST_BYTES
            ):
                raise ComfyUIDirectInstallError("comfyui_bundle_invalid")
            try:
                manifest = json.loads(zf.read(manifest_info))
            except (ValueError, UnicodeDecodeError, RecursionError) as exc:
                raise ComfyUIDirectInstallError(
                    "comfyui_bundle_manifest_invalid"
                ) from exc
            if (
                not isinstance(manifest, dict)
                or manifest.get("schema") != "myagent.comfyui.offline-bundle.v1"
                or manifest.get("repository") != f"https://github.com/{_REPOSITORY}"
                or manifest.get("python") != "3.13"
                or manifest.get("target") != "darwin-arm64-metal"
                or not isinstance(manifest.get("commit"), str)
                or len(manifest["commit"]) != 40
                or any(char not in "0123456789abcdef" for char in manifest["commit"])
                or not isinstance(manifest.get("source_archive_sha256"), str)
                or not isinstance(manifest.get("wheels"), list)
                or not manifest["wheels"]
            ):
                raise ComfyUIDirectInstallError("comfyui_bundle_target_mismatch")
            if not 1 <= len(manifest["wheels"]) <= 128:
                raise ComfyUIDirectInstallError(
                    "comfyui_bundle_wheel_inventory_invalid"
                )
            wheel_entries = {}
            for item in manifest["wheels"]:
                if not isinstance(item, dict):
                    raise ComfyUIDirectInstallError(
                        "comfyui_bundle_wheel_inventory_invalid"
                    )
                name, size, digest = (
                    item.get("name"),
                    item.get("size"),
                    item.get("sha256"),
                )
                if (
                    not isinstance(name, str)
                    or Path(name).name != name
                    or not name.endswith(".whl")
                    or name in wheel_entries
                    or type(size) is not int
                    or size < 1
                    or size > _MAX_WHEELHOUSE
                    or not isinstance(digest, str)
                    or len(digest) != 64
                    or any(char not in "0123456789abcdef" for char in digest)
                ):
                    raise ComfyUIDirectInstallError(
                        "comfyui_bundle_wheel_inventory_invalid"
                    )
                wheel_entries[name] = (size, digest)
            expected_names = {"bundle.json", "source.zip"} | {
                f"wheelhouse/{name}" for name in wheel_entries
            }
            if set(members) != expected_names:
                raise ComfyUIDirectInstallError("comfyui_bundle_inventory_mismatch")
            source_zip = stage / "source.zip"
            source_digest = hashlib.sha256()
            with (
                zf.open(source_info, "r") as source_stream,
                source_zip.open("xb") as output,
            ):
                received = 0
                while chunk := source_stream.read(1024 * 1024):
                    received += len(chunk)
                    if received > _MAX_SOURCE:
                        raise ComfyUIDirectInstallError("comfyui_source_too_large")
                    source_digest.update(chunk)
                    output.write(chunk)
            if source_digest.hexdigest() != manifest["source_archive_sha256"]:
                raise ComfyUIDirectInstallError("comfyui_source_digest_mismatch")
            wheel_dir = stage / "wheelhouse"
            wheel_dir.mkdir(mode=0o700)
            for name, (expected_size, expected_digest) in wheel_entries.items():
                digest = hashlib.sha256()
                received = 0
                target = wheel_dir / name
                with (
                    zf.open(members[f"wheelhouse/{name}"], "r") as source_stream,
                    target.open("xb") as output,
                ):
                    while chunk := source_stream.read(1024 * 1024):
                        received += len(chunk)
                        if received > expected_size or received > _MAX_WHEELHOUSE:
                            raise ComfyUIDirectInstallError(
                                "comfyui_wheel_size_mismatch"
                            )
                        digest.update(chunk)
                        output.write(chunk)
                if received != expected_size or digest.hexdigest() != expected_digest:
                    raise ComfyUIDirectInstallError("comfyui_wheel_digest_mismatch")
        source_root = stage / "source"
        source_root.mkdir(mode=0o700)
        source = _safe_extract(source_zip, source_root)
        venv = stage / "venv"
        _emit(progress_callback, "creating_environment")
        _run([sys.executable, "-m", "venv", "--copies", str(venv)])
        python = venv / "bin" / "python"
        _emit(progress_callback, "installing_offline_dependencies")
        _run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--no-index",
                "--find-links",
                str(wheel_dir),
                "-r",
                str(source / "requirements.txt"),
                "torch",
                "torchvision",
            ],
            cwd=source,
        )
        _emit(progress_callback, "validating_installed_dependencies")
        _run([str(python), "-m", "pip", "check"], cwd=source)
        _emit(progress_callback, "qualifying_mps")
        try:
            _run(
                [
                    str(python),
                    "-c",
                    (
                        "import torch, torchvision; "
                        "assert torch.backends.mps.is_built() and torch.backends.mps.is_available()"
                    ),
                ],
                cwd=source,
            )
        except ComfyUIDirectInstallError as exc:
            raise ComfyUIDirectInstallError("comfyui_mps_qualification_failed") from exc
        payload = stage / "runtime"
        payload.mkdir()
        shutil.move(str(source), str(payload / "ComfyUI"))
        shutil.move(str(venv), str(payload / "venv"))
        # The process launch plan invokes <runtime-root>/main.py using the
        # registered venv/bin/python executable. Keep this shim tiny and fixed:
        # it delegates only to the bundled upstream ComfyUI entrypoint.
        (payload / "main.py").write_text(
            "from pathlib import Path\n"
            "import runpy\n"
            "runpy.run_path(str(Path(__file__).parent / 'ComfyUI' / 'main.py'), run_name='__main__')\n",
            encoding="utf-8",
        )
        (payload / "revision.txt").write_text(str(manifest["commit"]), encoding="ascii")
        if _sha(bundle) != expected_bundle_sha256:
            raise ComfyUIDirectInstallError("comfyui_bundle_changed_during_install")
        if root.exists() or root.is_symlink():
            raise ComfyUIDirectInstallError("comfyui_runtime_already_exists")
        os.replace(payload, root)
        _emit(progress_callback, "installed")
        return {
            "runtime_path": str(root),
            "entrypoint": str(root / "venv" / "bin" / "python"),
            "comfyui_path": str(root / "ComfyUI"),
            "revision": manifest["commit"],
            "install_mode": "offline",
            "bundle_sha256": expected_bundle_sha256,
        }
    except ComfyUIDirectInstallError:
        raise
    except Exception as exc:
        raise ComfyUIDirectInstallError("comfyui_offline_install_failed") from exc
    finally:
        shutil.rmtree(stage, ignore_errors=True)
