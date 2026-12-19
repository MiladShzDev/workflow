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
import zipfile
from pathlib import Path, PurePosixPath
from typing import Callable

import httpx

_REPOSITORY = "comfyanonymous/ComfyUI"
_API = "https://api.github.com/repos/comfyanonymous/ComfyUI/commits/master"
_MAX_SOURCE = 2 * 1024**3
_MAX_WHEELHOUSE = 10 * 1024**3
_MAX_FILES = 20000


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
            args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, timeout=timeout, check=False,
            env={**os.environ, "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                 "PIP_NO_INPUT": "1"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ComfyUIDirectInstallError("comfyui_subprocess_failed") from exc
    if result.returncode:
        # Do not return untrusted subprocess output to the API/UI.
        raise ComfyUIDirectInstallError("comfyui_command_failed")


def _safe_extract(archive: Path, destination: Path) -> Path:
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if not infos or len(infos) > _MAX_FILES:
            raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
        total = 0
        prefix = None
        for info in infos:
            name = info.filename
            member = PurePosixPath(name)
            mode = info.external_attr >> 16
            if (member.is_absolute() or not member.parts
                or any(part in ("", ".", "..") for part in member.parts)
                or stat.S_ISLNK(mode)):
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
            if prefix is None:
                prefix = member.parts[0]
            if member.parts[0] != prefix:
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
            total += info.file_size
            if total > _MAX_SOURCE:
                raise ComfyUIDirectInstallError("comfyui_source_archive_too_large")
            target = (root / Path(*member.parts)).resolve()
            if target != root and root not in target.parents:
                raise ComfyUIDirectInstallError("comfyui_source_archive_invalid")
        zf.extractall(root)
    source = root / str(prefix)
    if not (source / "requirements.txt").is_file() or not (source / "main.py").is_file():
        raise ComfyUIDirectInstallError("comfyui_source_archive_incomplete")
    return source


async def download_offline_bundle(
    destination_root: str | os.PathLike[str],
    *,
    progress_callback: Callable[[dict[str, object]], None] | None = None,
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
    try:
        _emit(progress_callback, "resolving_upstream")
        async with httpx.AsyncClient(timeout=60, follow_redirects=False, trust_env=False) as client:
            response = await client.get(_API, headers={"Accept": "application/vnd.github+json"})
            if response.status_code != 200:
                raise ComfyUIDirectInstallError("comfyui_upstream_resolution_failed")
            commit = response.json().get("sha")
            if not isinstance(commit, str) or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
                raise ComfyUIDirectInstallError("comfyui_upstream_revision_invalid")
            archive_url = f"https://codeload.github.com/{_REPOSITORY}/zip/{commit}"
            _emit(progress_callback, "downloading_source", revision=commit)
            source_zip = stage / "source.zip"
            total_source_bytes = 0
            async with client.stream(
                "GET", archive_url, headers={"Accept-Encoding": "identity"}
            ) as response:
                if response.status_code != 200:
                    raise ComfyUIDirectInstallError("comfyui_source_download_failed")
                with source_zip.open("wb") as output:
                    async for chunk in response.aiter_bytes(1024 * 1024):
                        total_source_bytes += len(chunk)
                        if total_source_bytes > _MAX_SOURCE:
                            raise ComfyUIDirectInstallError("comfyui_source_too_large")
                        output.write(chunk)
        source_root = stage / "source"
        source_root.mkdir(mode=0o700)
        source = _safe_extract(source_zip, source_root)
        wheelhouse = stage / "wheelhouse"
        wheelhouse.mkdir(mode=0o700)
        _emit(progress_callback, "downloading_dependencies")
        # Include the Metal-capable PyTorch stack explicitly; ComfyUI's requirements
        # file does not consistently declare the platform-specific torch wheels.
        _run([
            sys.executable, "-m", "pip", "download", "--only-binary=:all:",
            "--dest", str(wheelhouse), "-r", str(source / "requirements.txt"),
            "torch", "torchvision",
        ], cwd=source)
        wheels = sorted(p for p in wheelhouse.iterdir() if p.is_file() and p.suffix == ".whl")
        if not wheels or sum(p.stat().st_size for p in wheels) > _MAX_WHEELHOUSE:
            raise ComfyUIDirectInstallError("comfyui_wheelhouse_invalid")
        manifest = {
            "schema": "myagent.comfyui.offline-bundle.v1",
            "repository": f"https://github.com/{_REPOSITORY}",
            "commit": commit,
            "python": "3.13",
            "target": "darwin-arm64-metal",
            "source_archive_sha256": _sha(source_zip),
            "wheels": [{"name": p.name, "size": p.stat().st_size, "sha256": _sha(p)} for p in wheels],
        }
        manifest_path = stage / "bundle.json"
        manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
        bundle = root / f"comfyui-{commit[:12]}-macos-arm64-offline.zip"
        partial = bundle.with_suffix(".zip.partial")
        with zipfile.ZipFile(partial, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
            zf.write(manifest_path, "bundle.json")
            zf.write(source_zip, "source.zip")
            for wheel in wheels:
                zf.write(wheel, f"wheelhouse/{wheel.name}")
        os.replace(partial, bundle)
        _emit(progress_callback, "bundle_ready", size_bytes=bundle.stat().st_size)
        return {"bundle_path": str(bundle), "bundle_sha256": _sha(bundle),
                "revision": commit, "wheel_count": len(wheels),
                "size_bytes": bundle.stat().st_size, "installable": True}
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
    progress_callback: Callable[[dict[str, object]], None] | None = None,
) -> dict[str, object]:
    """Install from a previously downloaded bundle without any network access."""
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 13):
        raise ComfyUIDirectInstallError("comfyui_requires_cpython_313")
    if platform.system() != "Darwin" or platform.machine() not in {"arm64", "aarch64"}:
        raise ComfyUIDirectInstallError("comfyui_host_unsupported")
    bundle = Path(bundle_path).expanduser()
    root = Path(runtime_root).expanduser()
    if not bundle.is_absolute() or bundle.is_symlink() or not bundle.is_file():
        raise ComfyUIDirectInstallError("comfyui_bundle_missing")
    if not root.is_absolute() or root.is_symlink() or ".." in root.parts:
        raise ComfyUIDirectInstallError("comfyui_runtime_path_invalid")
    stage = Path(tempfile.mkdtemp(prefix=".comfyui-install-", dir=root.parent))
    try:
        with zipfile.ZipFile(bundle) as zf:
            names = set(zf.namelist())
            if "bundle.json" not in names or "source.zip" not in names:
                raise ComfyUIDirectInstallError("comfyui_bundle_invalid")
            manifest = json.loads(zf.read("bundle.json"))
            if (manifest.get("schema") != "myagent.comfyui.offline-bundle.v1"
                or manifest.get("python") != "3.13"
                or manifest.get("target") != "darwin-arm64-metal"):
                raise ComfyUIDirectInstallError("comfyui_bundle_target_mismatch")
            source_zip = stage / "source.zip"
            source_bytes = zf.read("source.zip")
            if (not isinstance(manifest.get("commit"), str)
                or len(manifest["commit"]) != 40
                or any(c not in "0123456789abcdef" for c in manifest["commit"])
                or hashlib.sha256(source_bytes).hexdigest() != manifest.get("source_archive_sha256")):
                raise ComfyUIDirectInstallError("comfyui_source_digest_mismatch")
            source_zip.write_bytes(source_bytes)
            wheel_dir = stage / "wheelhouse"
            wheel_dir.mkdir()
            for item in manifest.get("wheels", []):
                name = item.get("name")
                if not isinstance(name, str) or Path(name).name != name or f"wheelhouse/{name}" not in names:
                    raise ComfyUIDirectInstallError("comfyui_bundle_invalid")
                data = zf.read(f"wheelhouse/{name}")
                if len(data) != item.get("size") or hashlib.sha256(data).hexdigest() != item.get("sha256"):
                    raise ComfyUIDirectInstallError("comfyui_wheel_digest_mismatch")
                (wheel_dir / name).write_bytes(data)
        source = _safe_extract(source_zip, stage / "source")
        venv = stage / "venv"
        _emit(progress_callback, "creating_environment")
        _run([sys.executable, "-m", "venv", "--copies", str(venv)])
        python = venv / "bin" / "python"
        _emit(progress_callback, "installing_offline_dependencies")
        _run([str(python), "-m", "pip", "install", "--no-index",
              "--find-links", str(wheel_dir), "-r", str(source / "requirements.txt"),
              "torch", "torchvision"], cwd=source)
        # Publish the source tree and environment together as one atomic directory.
        payload = stage / "runtime"
        payload.mkdir()
        shutil.move(str(source), str(payload / "ComfyUI"))
        shutil.move(str(venv), str(payload / "venv"))
        (payload / "revision.txt").write_text(str(manifest["commit"]), encoding="ascii")
        if root.exists():
            raise ComfyUIDirectInstallError("comfyui_runtime_already_exists")
        os.replace(payload, root)
        _emit(progress_callback, "installed")
        return {"runtime_path": str(root), "entrypoint": str(root / "venv" / "bin" / "python"),
                "comfyui_path": str(root / "ComfyUI"), "revision": manifest["commit"],
                "install_mode": "offline"}
    except ComfyUIDirectInstallError:
        raise
    except Exception as exc:
        raise ComfyUIDirectInstallError("comfyui_offline_install_failed") from exc
    finally:
        shutil.rmtree(stage, ignore_errors=True)
