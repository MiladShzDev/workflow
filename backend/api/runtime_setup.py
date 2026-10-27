"""Explicit, user-consented native runtime build fallback.

Official release discovery is advisory only. This router never promotes a source
build or an upstream release asset to an installable/verified runtime; the signed
Runtime Manifest v2 installer remains the sole activation path.
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException
from starlette.concurrency import run_in_threadpool

router = APIRouter(prefix="/api/v1/native-inference", tags=["native-inference"])

_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_BACKENDS = frozenset({"cpu", "metal", "cuda", "vulkan"})
_MAX_BUILD_SECONDS = 60 * 60 * 4


def _tool_status(name: str) -> dict[str, object]:
    path = shutil.which(name)
    return {"available": bool(path), "path": path if path else None}


def _platform_target() -> tuple[str, str]:
    system = platform.system().lower()
    os_name = "darwin" if system == "darwin" else "windows" if system == "windows" else "unsupported"
    machine = platform.machine().lower()
    architecture = "arm64" if machine in {"arm64", "aarch64"} else "x86_64" if machine in {"x86_64", "amd64"} else "unsupported"
    return os_name, architecture


@router.get("/runtime-setup/diagnostics")
async def runtime_setup_diagnostics():
    """Return actionable setup state without network access or filesystem mutation."""
    raw_config = os.environ.get("MYAGENT_RUNTIME_ACQUISITION_CONFIG", "").strip()
    config_status = "not_configured"
    if raw_config:
        try:
            import json
            from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
            RuntimeAcquisitionConfig.from_mapping(json.loads(raw_config))
            config_status = "configured_not_yet_verified"
        except (ImportError, TypeError, ValueError, json.JSONDecodeError):
            config_status = "invalid_configuration"
    os_name, architecture = _platform_target()
    tools = {name: _tool_status(name) for name in ("git", "cmake", "ninja", "clang")}
    source_raw = os.environ.get("MYAGENT_LLAMA_CPP_SOURCE_ROOT", "").strip()
    source_root = Path(source_raw).expanduser() if source_raw else None
    source_ready = bool(
        source_root and source_root.is_absolute() and not source_root.is_symlink()
        and source_root.is_dir() and (source_root / ".git").exists()
    )
    missing = [name for name, state in tools.items() if not state["available"]]
    if os_name not in {"darwin", "windows"} or architecture not in {"arm64", "x86_64"}:
        fallback_status = "unsupported_target"
    elif config_status == "not_configured":
        fallback_status = "signed_catalog_not_configured"
    elif config_status == "invalid_configuration":
        fallback_status = "signed_catalog_configuration_invalid"
    elif missing:
        fallback_status = "build_tools_missing"
    elif not source_ready:
        fallback_status = "source_checkout_not_configured"
    else:
        fallback_status = "build_prerequisites_available"
    return {
        "target": {"os": os_name, "architecture": architecture},
        "signed_runtime_catalog": {
            "configured": config_status == "configured_not_yet_verified",
            "status": config_status,
        },
        "build_tools": tools,
        "missing_build_tools": missing,
        "source_checkout": {"configured": source_ready},
        "source_build_fallback": {
            "status": fallback_status,
            "build_available": fallback_status == "build_prerequisites_available",
            "installable": False,
            "reason_code": fallback_status.upper(),
        },
        "runtime_trust": {
            "signature_verified": False,
            "artifact_digest_verified": False,
            "real_inference_verified": False,
            "runtime_ready": False,
        },
        "side_effects": False,
    }


@router.post("/runtime/build-tools/install")
async def install_runtime_build_tools(request: dict):
    """Install the allowlisted macOS build tools only after explicit user consent.

    This uses an already-installed Homebrew executable at a known path. It does
    not bootstrap Homebrew or invoke shell commands. On other platforms the API
    reports the missing platform-specific installer rather than guessing.
    """
    if not isinstance(request, dict) or set(request) != {"consent_granted"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_BUILD_TOOLS_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_BUILD_TOOLS_CONSENT_REQUIRED"})
    if platform.system() != "Darwin":
        raise HTTPException(status_code=501, detail={"code": "BUILD_TOOLS_AUTO_INSTALL_UNSUPPORTED_ON_PLATFORM"})
    brew = next((Path(value) for value in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew")
                 if Path(value).is_file() and not Path(value).is_symlink()), None)
    if brew is None:
        raise HTTPException(status_code=409, detail={"code": "HOMEBREW_REQUIRED_FOR_BUILD_TOOLS"})
    try:
        result = await run_in_threadpool(
            subprocess.run,
            [str(brew), "install", "cmake", "ninja"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=1800,
            check=False,
            shell=False,
            env={**os.environ, "HOMEBREW_NO_AUTO_UPDATE": "1", "HOMEBREW_NO_ANALYTICS": "1"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(status_code=502, detail={"code": "BUILD_TOOLS_INSTALL_FAILED"}) from exc
    if result.returncode != 0:
        raise HTTPException(status_code=502, detail={
            "code": "BUILD_TOOLS_INSTALL_FAILED",
            "tools": {name: _tool_status(name) for name in ("cmake", "ninja", "clang")},
        })
    return {
        "status": "build_tools_installed",
        "tools": {name: _tool_status(name) for name in ("cmake", "ninja", "clang")},
        "runtime_installed": False,
        "runtime_trusted": False,
        "runtime_ready": False,
    }


@router.post("/runtime/build/source")
async def build_runtime_from_source(request: dict):
    """Build a review candidate from a configured clean source checkout.

    A successful build creates an untrusted archive candidate only. It does not
    sign a manifest, install/activate a runtime, or enable inference.
    """
    required = {"source_revision", "backend", "consent_granted"}
    if not isinstance(request, dict) or set(request) != required:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_SOURCE_BUILD_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_RUNTIME_BUILD_CONSENT_REQUIRED"})
    revision = request.get("source_revision")
    backend = request.get("backend")
    if not isinstance(revision, str) or _REVISION.fullmatch(revision) is None:
        raise HTTPException(status_code=422, detail={"code": "IMMUTABLE_SOURCE_REVISION_REQUIRED"})
    if not isinstance(backend, str) or backend not in _BACKENDS:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_BUILD_BACKEND"})
    os_name, architecture = _platform_target()
    if os_name not in {"darwin", "windows"} or architecture not in {"arm64", "x86_64"}:
        raise HTTPException(status_code=501, detail={"code": "RUNTIME_SOURCE_BUILD_TARGET_UNSUPPORTED"})
    if backend == "metal" and (os_name != "darwin" or architecture != "arm64"):
        raise HTTPException(status_code=422, detail={"code": "METAL_TARGET_UNSUPPORTED"})
    if backend == "cuda" and os_name != "windows":
        raise HTTPException(status_code=422, detail={"code": "CUDA_TARGET_UNSUPPORTED"})
    missing = [name for name in ("git", "cmake", "ninja", "clang") if not shutil.which(name)]
    if missing:
        raise HTTPException(status_code=409, detail={
            "code": "BUILD_TOOLS_MISSING",
            "missing_tools": missing,
            "next_action": "Use the explicit build-tools setup action where supported, then recheck diagnostics.",
        })
    try:
        from agent.inference.managed_storage import ManagedInferenceStorage
        # This endpoint is explicitly user-triggered, so it may provision only
        # MYAGENT-owned per-user directories before staging the untrusted build.
        storage = ManagedInferenceStorage.from_environment()
        storage.provision()
        storage_root = storage.app_state_root
        build_root = storage_root / "runtime-build-candidates"
        if build_root.is_symlink():
            raise ValueError("build_root_symlink")
        build_root.mkdir(mode=0o700, exist_ok=True)
        if build_root.is_symlink() or not build_root.is_dir():
            raise ValueError("build_root_unsafe")
        source_raw = os.environ.get("MYAGENT_LLAMA_CPP_SOURCE_ROOT", "").strip()
        source = Path(source_raw).expanduser() if source_raw else build_root / f"source-{revision}"
        if source.is_symlink():
            raise ValueError("source_checkout_symlink")
        if not source.exists():
            # The only permitted remote source is the official upstream repository.
            # The immutable commit is user-selected and checked again after checkout
            # and by build_llama_cpp_runtime.py before compilation.
            clone = await run_in_threadpool(
                subprocess.run,
                [shutil.which("git") or "git", "clone", "--filter=blob:none", "--no-checkout",
                 "https://github.com/ggml-org/llama.cpp.git", str(source)],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=1200, check=False, shell=False, cwd=str(build_root),
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            )
            if clone.returncode != 0:
                shutil.rmtree(source, ignore_errors=True)
                raise RuntimeError("official_source_clone_failed")
            checkout = await run_in_threadpool(
                subprocess.run,
                [shutil.which("git") or "git", "-C", str(source), "checkout", "--detach", revision],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=600, check=False, shell=False, cwd=str(build_root),
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            )
            head = await run_in_threadpool(
                subprocess.run,
                [shutil.which("git") or "git", "-C", str(source), "rev-parse", "HEAD"],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=30, check=False, shell=False, cwd=str(build_root),
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            )
            if checkout.returncode != 0 or head.returncode != 0 or head.stdout.decode("ascii", "ignore").strip().lower() != revision:
                shutil.rmtree(source, ignore_errors=True)
                raise RuntimeError("immutable_source_revision_checkout_failed")
        if not source.is_absolute() or not source.is_dir():
            raise ValueError("source_checkout_unsafe")
        resolved_source = source.resolve(strict=True)
        git_status = await run_in_threadpool(
            subprocess.run,
            [shutil.which("git") or "git", "-C", str(resolved_source), "status", "--porcelain"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=30, check=False, shell=False, cwd=str(build_root),
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        head = await run_in_threadpool(
            subprocess.run,
            [shutil.which("git") or "git", "-C", str(resolved_source), "rev-parse", "HEAD"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=30, check=False, shell=False, cwd=str(build_root),
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        if git_status.returncode != 0 or git_status.stdout.strip() or head.returncode != 0 or head.stdout.decode("ascii", "ignore").strip().lower() != revision:
            raise ValueError("source_checkout_not_clean_at_requested_revision")
        output = build_root / f"llama.cpp-{os_name}-{architecture}-{backend}-{revision[:12]}.tar.gz"
        if output.exists() or output.is_symlink():
            raise ValueError("build_candidate_already_exists")
        script = Path(__file__).resolve().parents[1] / "scripts" / "build_llama_cpp_runtime.py"
        command = [
            sys.executable, str(script), "--source", str(resolved_source),
            "--revision", revision, "--build-dir", str(build_root / f"build-{revision[:12]}"),
            "--output", str(output), "--os", os_name, "--architecture", architecture,
            "--backend", backend,
        ]
        result = await run_in_threadpool(
            subprocess.run, command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=_MAX_BUILD_SECONDS, check=False, shell=False,
            cwd=str(resolved_source),
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail={"code": "RUNTIME_SOURCE_BUILD_TIMEOUT"}) from exc
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail={"code": "RUNTIME_SOURCE_BUILD_PRECHECK_FAILED"}) from exc
    if result.returncode != 0 or not output.is_file() or output.is_symlink():
        output.unlink(missing_ok=True)
        raise HTTPException(status_code=502, detail={"code": "RUNTIME_SOURCE_BUILD_FAILED"})
    return {
        "status": "built_untrusted_candidate",
        "runtime_id": "llama.cpp-cli",
        "source_revision": revision,
        "target": {"os": os_name, "architecture": architecture, "backend": backend},
        "artifact_path": str(output),
        "artifact_size_bytes": output.stat().st_size,
        "installable": False,
        "runtime_trusted": False,
        "runtime_ready": False,
        "next_gate": "Release review, artifact digest verification, signed Manifest v2, trust-config verification, installation, and real GGUF generation smoke test are still required.",
    }
