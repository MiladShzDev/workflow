"""Apple-Silicon local image generation adapter backed by MLX-Gen.

Model acquisition is deliberately delegated to the existing managed Hugging Face
package lifecycle. This adapter never downloads models and always runs offline.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import platform
import stat
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any, Callable

from agent.inference.image_input import MAX_IMAGE_BYTES
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.model_sources import (
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
)
from agent.inference.system_profiler import SystemProfiler

logger = logging.getLogger(__name__)


class MlxGenError(RuntimeError):
    """Stable, user-safe MLX-Gen adapter failure."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class MlxGenImageGenerationAdapter:
    RUNTIME_ID = "mlxgen_mlx"
    PACKAGE_TYPE = "mlx_image"
    EXPECTED_VERSION = "0.38.0"
    MAX_PROMPT_CHARS = 8000
    MAX_DIMENSION = 1024
    MAX_PIXELS = 1024 * 1024
    GENERATION_TIMEOUT_SECONDS = 1800
    _MAX_STDERR_BYTES = 16 * 1024

    def __init__(
        self,
        storage: ManagedInferenceStorage,
        *,
        process_factory=asyncio.create_subprocess_exec,
        system_profiler: SystemProfiler | None = None,
    ) -> None:
        self._storage = storage
        self._process_factory = process_factory
        self._profiler = system_profiler or SystemProfiler()
        self._generation_lock = asyncio.Semaphore(1)

    def _safe_runtime_root(self) -> Path:
        root = self._storage.runtime_root
        if root.is_symlink() or not root.is_absolute():
            raise MlxGenError("IMAGE_RUNTIME_STORAGE_UNSAFE")
        try:
            resolved = root.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise MlxGenError("IMAGE_RUNTIME_NOT_INSTALLED") from exc
        if resolved != root or not resolved.is_dir():
            raise MlxGenError("IMAGE_RUNTIME_STORAGE_UNSAFE")
        return resolved

    def _executable(self) -> Path:
        root = self._safe_runtime_root()
        configured = os.environ.get("MYAGENT_MLXGEN_EXECUTABLE")
        candidate = Path(configured).expanduser() if configured else root / "mlx-gen" / "bin" / "mlxgen"
        if not candidate.is_absolute() or candidate.is_symlink():
            raise MlxGenError("IMAGE_RUNTIME_NOT_INSTALLED")
        try:
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(root)
            info = resolved.stat()
        except (OSError, RuntimeError, ValueError) as exc:
            raise MlxGenError("IMAGE_RUNTIME_NOT_INSTALLED") from exc
        if not stat.S_ISREG(info.st_mode) or not os.access(resolved, os.X_OK):
            raise MlxGenError("IMAGE_RUNTIME_NOT_INSTALLED")
        return resolved

    @staticmethod
    def _sha256_file(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _model_id(repo_id: str, revision: str) -> str:
        try:
            repo = validate_hugging_face_repo_id(repo_id)
            rev = validate_hugging_face_revision(revision)
        except (TypeError, ValueError) as exc:
            raise MlxGenError("INVALID_IMAGE_MODEL_SELECTION") from exc
        return hashlib.sha256(f"{repo}@{rev}".encode()).hexdigest()[:32]

    def _resolve_model(
        self, repo_id: str, revision: str, *, verify_hashes: bool = True,
    ) -> tuple[Path, dict[str, Any], str, str]:
        from agent.inference.model_package_downloader import (
            HuggingFaceModelPackageDownloader,
        )

        root = self._storage.model_root
        if root.is_symlink() or not root.is_dir():
            raise MlxGenError("MODEL_STORE_NOT_READY")
        try:
            repo_id = validate_hugging_face_repo_id(repo_id)
            revision = validate_hugging_face_revision(revision)
        except (TypeError, ValueError) as exc:
            raise MlxGenError("INVALID_IMAGE_MODEL_SELECTION") from exc
        model_id = self._model_id(repo_id, revision)
        try:
            folder = HuggingFaceModelPackageDownloader.model_directory(root, repo_id, revision, create=False)
            folder.resolve(strict=True).relative_to(root.resolve(strict=True))
            marker = folder / ".myagent-package-complete.json"
            if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 1024 * 1024:
                raise MlxGenError("IMAGE_MODEL_NOT_DOWNLOADED")
            manifest = json.loads(marker.read_text("utf-8"))
        except MlxGenError:
            raise
        except FileNotFoundError as exc:
            raise MlxGenError("IMAGE_MODEL_NOT_DOWNLOADED") from exc
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID") from exc
        if (
            not isinstance(manifest, dict)
            or manifest.get("repo_id") != repo_id
            or manifest.get("revision") != revision
            or manifest.get("package_type") != self.PACKAGE_TYPE
            or manifest.get("status") != "downloaded_and_digest_verified"
            or not isinstance(manifest.get("files"), list)
            or not manifest["files"]
            or len(manifest["files"]) > 256
        ):
            raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID")

        total_bytes = 0
        stat_entries = []
        for entry in manifest["files"]:
            if not isinstance(entry, dict):
                raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID")
            name, expected_hash, expected_size = entry.get("filename"), entry.get("sha256"), entry.get("size_bytes")
            if (
                not isinstance(name, str) or not name or name.startswith("/")
                or "\\" in name or any(part in {"", ".", ".."} for part in name.split("/"))
                or not isinstance(expected_hash, str) or len(expected_hash) != 64
                or any(ch not in "0123456789abcdef" for ch in expected_hash)
                or isinstance(expected_size, bool) or not isinstance(expected_size, int) or expected_size < 1
            ):
                raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID")
            artifact = folder.joinpath(*name.split("/"))
            try:
                if artifact.is_symlink() or not artifact.is_file():
                    raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID")
                resolved = artifact.resolve(strict=True)
                resolved.relative_to(folder)
                info = resolved.stat()
                if info.st_size != expected_size:
                    raise MlxGenError("IMAGE_MODEL_INTEGRITY_FAILED")
                if verify_hashes and self._sha256_file(resolved) != expected_hash:
                    raise MlxGenError("IMAGE_MODEL_INTEGRITY_FAILED")
                stat_entries.append((name, info.st_size, info.st_mtime_ns, info.st_ino))
            except MlxGenError:
                raise
            except (OSError, RuntimeError, ValueError) as exc:
                raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID") from exc
            total_bytes += expected_size
        if total_bytes <= 0:
            raise MlxGenError("IMAGE_MODEL_PACKAGE_INVALID")
        stat_fingerprint = hashlib.sha256(json.dumps(
            stat_entries, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        return folder, manifest, model_id, stat_fingerprint

    @staticmethod
    def _offline_environment() -> dict[str, str]:
        allowed = {
            "PATH", "HOME", "TMPDIR", "TEMP", "TMP", "LANG", "LC_ALL",
            "SYSTEMROOT", "WINDIR",
        }
        env = {key: value for key, value in os.environ.items() if key in allowed}
        env.update({
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "TOKENIZERS_PARALLELISM": "false",
            "PYTHONNOUSERSITE": "1",
        })
        return env

    async def _run(
        self,
        args: list[str],
        *,
        timeout: float,
        on_event: Callable[[dict[str, Any]], None] | None = None,
    ) -> tuple[int, bytes, bytes]:
        try:
            process = await self._process_factory(
                *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                env=self._offline_environment(),
            )
        except (OSError, ValueError) as exc:
            raise MlxGenError("IMAGE_RUNTIME_LAUNCH_FAILED") from exc

        async def read_stdout() -> bytes:
            output = bytearray()
            while line := await process.stdout.readline():
                if len(output) < 1024 * 1024:
                    output.extend(line[: 1024 * 1024 - len(output)])
                if on_event is None or len(line) > 64 * 1024:
                    continue
                try:
                    event = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if isinstance(event, dict) and event.get("type") == "runtime":
                    try:
                        on_event(event)
                    except Exception:
                        logger.exception("MLX-Gen progress callback failed")
            return bytes(output)

        async def read_stderr() -> bytes:
            output = bytearray()
            while chunk := await process.stderr.read(4096):
                output.extend(chunk)
                if len(output) > self._MAX_STDERR_BYTES:
                    del output[: len(output) - self._MAX_STDERR_BYTES]
            return bytes(output)

        stdout_task = asyncio.create_task(read_stdout())
        stderr_task = asyncio.create_task(read_stderr())
        try:
            await asyncio.wait_for(process.wait(), timeout=timeout)
            stdout, stderr = await asyncio.gather(stdout_task, stderr_task)
        except asyncio.CancelledError:
            if process.returncode is None:
                try:
                    process.terminate()
                except ProcessLookupError:
                    pass
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
            except TimeoutError:
                if process.returncode is None:
                    process.kill()
                await process.wait()
            await asyncio.gather(stdout_task, stderr_task, return_exceptions=True)
            raise
        except TimeoutError as exc:
            if process.returncode is None:
                try:
                    process.terminate()
                except ProcessLookupError:
                    pass
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
            except TimeoutError:
                if process.returncode is None:
                    process.kill()
                await process.wait()
            await asyncio.gather(stdout_task, stderr_task, return_exceptions=True)
            raise MlxGenError("IMAGE_GENERATION_TIMED_OUT") from exc
        return process.returncode, stdout, stderr

    @staticmethod
    def _has_text_to_image(value: Any) -> bool:
        if isinstance(value, list):
            return any(MlxGenImageGenerationAdapter._has_text_to_image(item) for item in value)
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"task", "tasks", "public_task", "public_tasks"}:
                    candidates = item if isinstance(item, list) else [item]
                    if any(
                        isinstance(candidate, str)
                        and candidate.lower().replace("_", "-") == "text-to-image"
                        for candidate in candidates
                    ):
                        return True
                if isinstance(item, (dict, list)) and MlxGenImageGenerationAdapter._has_text_to_image(item):
                    return True
        return False


    @staticmethod
    def _image_edit_capabilities(value: Any) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []

        def collect(item: Any) -> None:
            if isinstance(item, list):
                for child in item:
                    collect(child)
                return
            if not isinstance(item, dict):
                return
            direct_task = any(
                isinstance(item.get(key), str)
                and item[key].lower().replace("_", "-") == "image-to-image"
                for key in ("task", "public_task")
            )
            for key in ("tasks", "public_tasks"):
                candidates = item.get(key)
                candidates = candidates if isinstance(candidates, list) else [candidates]
                direct_task = direct_task or any(
                    isinstance(candidate, str)
                    and candidate.lower().replace("_", "-") == "image-to-image"
                    for candidate in candidates
                )
            if direct_task:
                rows.append(item)
                return
            for child in item.values():
                if isinstance(child, (dict, list)):
                    collect(child)

        collect(value)
        modes: set[str] = set()
        mask = False

        def inspect_row(row: dict[str, Any]) -> None:
            nonlocal mask
            def visit(item: Any) -> None:
                nonlocal mask
                if isinstance(item, list):
                    for child in item:
                        visit(child)
                elif isinstance(item, dict):
                    for key, child in item.items():
                        if key in {"i2i_modes", "image_to_image_modes", "internal_modes", "internal_mode", "i2i_mode"}:
                            candidates = child if isinstance(child, list) else [child]
                            for candidate in candidates:
                                if isinstance(candidate, str):
                                    mode = candidate.lower().replace("_", "-")
                                    if mode in {"edit-reference", "edit"}:
                                        modes.add("edit")
                                    elif mode in {"latent-img2img", "latent"}:
                                        modes.add("variation")
                        if key in {"supports_mask", "supports_inpaint", "supports_masked_edit"} and child is True:
                            mask = True
                        if isinstance(child, (dict, list)):
                            visit(child)
            visit(row)

        for row in rows:
            inspect_row(row)
        supported = bool(rows)
        return {
            "supported": supported,
            "modes": sorted(modes) if supported else [],
            "supports_mask": supported and mask,
        }

    async def activate(self, repo_id: str, revision: str) -> dict[str, Any]:
        if sys.platform != "darwin" or platform.machine().lower() not in {"arm64", "aarch64"}:
            raise MlxGenError("IMAGE_RUNTIME_REQUIRES_APPLE_SILICON")
        try:
            profile = self._profiler.profile_system()
        except RuntimeError as exc:
            raise MlxGenError("IMAGE_SYSTEM_PROFILE_UNAVAILABLE") from exc
        if SystemProfiler._metal_support() is not True:
            raise MlxGenError("METAL_NOT_VERIFIED")
        executable = self._executable()
        version_code, version_stdout, version_stderr = await self._run(
            [str(executable), "--help"], timeout=30,
        )
        version_output = (version_stdout + version_stderr).decode("utf-8", errors="replace")
        if version_code != 0 or f"MLX-Gen {self.EXPECTED_VERSION}" not in version_output:
            raise MlxGenError("IMAGE_RUNTIME_VERSION_UNSUPPORTED")
        folder, manifest, model_id, model_stat_fingerprint = await asyncio.to_thread(
            self._resolve_model, repo_id, revision, verify_hashes=True,
        )
        code, stdout, _stderr = await self._run(
            [str(executable), "capabilities", "--model", str(folder)], timeout=60,
        )
        if code != 0:
            raise MlxGenError("IMAGE_MODEL_CAPABILITY_PROBE_FAILED")
        try:
            capabilities = json.loads(stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise MlxGenError("IMAGE_MODEL_CAPABILITY_PROBE_INVALID") from exc
        if not self._has_text_to_image(capabilities):
            raise MlxGenError("IMAGE_GENERATION_CAPABILITY_UNSUPPORTED")
        editing = self._image_edit_capabilities(capabilities)
        executable_digest = await asyncio.to_thread(self._sha256_file, executable)
        runtime_fingerprint = hashlib.sha256(
            f"mlx-gen:{self.EXPECTED_VERSION}:{executable_digest}".encode("ascii")
        ).hexdigest()
        model_fingerprint = hashlib.sha256(json.dumps(
            {"repo_id": repo_id, "revision": revision, "files": manifest["files"]},
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        return {
            "runtime_id": self.RUNTIME_ID,
            "model_id": model_id,
            "repo_id": repo_id,
            "revision": revision,
            "runtime_fingerprint": runtime_fingerprint,
            "model_fingerprint": model_fingerprint,
            "model_stat_fingerprint": model_stat_fingerprint,
            "capability": "image_generation",
            "image_editing": editing,
            "capability_state": "declared",
            "available_ram_bytes": profile.available_ram_bytes,
            "quality_profile": "model_native_default",
        }

    async def generate(
        self,
        *,
        activation: dict[str, Any],
        prompt: str,
        request_id: str,
        conversation_id: str,
        asset_manager,
        width: int = 1024,
        height: int = 1024,
        seed: int | None = None,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > self.MAX_PROMPT_CHARS:
            raise MlxGenError("INVALID_IMAGE_GENERATION_PROMPT")
        if (
            isinstance(width, bool) or not isinstance(width, int) or not 64 <= width <= self.MAX_DIMENSION
            or isinstance(height, bool) or not isinstance(height, int) or not 64 <= height <= self.MAX_DIMENSION
            or width * height > self.MAX_PIXELS
        ):
            raise MlxGenError("IMAGE_DIMENSIONS_OUT_OF_BOUNDS")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1):
            raise MlxGenError("INVALID_IMAGE_GENERATION_SEED")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in (request_id, conversation_id)):
            raise MlxGenError("INVALID_ASSET_OWNERSHIP")

        async with self._generation_lock:
            executable = self._executable()
            folder, manifest, model_id, model_stat_fingerprint = await asyncio.to_thread(
                self._resolve_model, activation["repo_id"], activation["revision"], verify_hashes=False,
            )
            executable_digest = await asyncio.to_thread(self._sha256_file, executable)
            runtime_fingerprint = hashlib.sha256(
                f"mlx-gen:{self.EXPECTED_VERSION}:{executable_digest}".encode("ascii")
            ).hexdigest()
            model_fingerprint = hashlib.sha256(json.dumps(
                {"repo_id": activation["repo_id"], "revision": activation["revision"],
                 "files": manifest["files"]}, sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")).hexdigest()
            if (
                activation.get("runtime_id") != self.RUNTIME_ID
                or activation.get("model_id") != model_id
                or activation.get("runtime_fingerprint") != runtime_fingerprint
                or activation.get("model_fingerprint") != model_fingerprint
                or activation.get("model_stat_fingerprint") != model_stat_fingerprint
            ):
                raise MlxGenError("IMAGE_MODEL_ACTIVATION_STALE")
            try:
                self._profiler.profile_system()
            except RuntimeError as exc:
                raise MlxGenError("IMAGE_SYSTEM_PROFILE_UNAVAILABLE") from exc

            try:
                with tempfile.TemporaryDirectory(prefix="myagent-image-generation-",
                                                  dir=self._storage.app_state_root) as temporary:
                    output = Path(temporary) / "generated.png"
                    args = [
                        str(executable), "generate", "--model", str(folder),
                        "--prompt", prompt.strip(), "--width", str(width),
                        "--height", str(height), "--output", str(output), "--json-events",
                        "--replace", "false",
                    ]
                    if seed is not None:
                        args.extend(["--seed", str(seed)])
                    code, _stdout, stderr = await self._run(
                        args, timeout=self.GENERATION_TIMEOUT_SECONDS, on_event=on_progress,
                    )
                    if code != 0:
                        diagnostic = stderr.decode("utf-8", errors="replace").strip()
                        logger.error(
                            "MLX-Gen image generation subprocess failed (exit_code=%s): %s",
                            code,
                            diagnostic or "<empty stderr>",
                        )
                        raise MlxGenError("IMAGE_GENERATION_FAILED")
                    if output.is_symlink() or not output.is_file():
                        raise MlxGenError("IMAGE_GENERATION_OUTPUT_MISSING")
                    image = await asyncio.to_thread(output.read_bytes)
            except MlxGenError:
                raise
            except OSError as exc:
                raise MlxGenError("IMAGE_GENERATION_OUTPUT_READ_FAILED") from exc

            media_type = "image/png"
            if len(image) > MAX_IMAGE_BYTES:
                try:
                    from PIL import Image
                    with Image.open(BytesIO(image)) as decoded:
                        buffer = BytesIO()
                        decoded.convert("RGB").save(buffer, format="WEBP", quality=88, method=6)
                        image = buffer.getvalue()
                    media_type = "image/webp"
                except Exception as exc:
                    raise MlxGenError("IMAGE_GENERATION_OUTPUT_TOO_LARGE") from exc
            try:
                metadata = asset_manager.create_transient(
                    image, media_type, purpose="generated",
                    request_id=request_id, conversation_id=conversation_id,
                )
            except Exception as exc:
                code = getattr(exc, "code", "IMAGE_GENERATION_ASSET_REGISTRATION_FAILED")
                raise MlxGenError(str(code).upper()) from exc
            return {
                "status": "completed",
                "asset": metadata,
                "saved": False,
                "retention_seconds": asset_manager.TRANSIENT_TTL_SECONDS,
                "model_id": model_id,
                "runtime_id": self.RUNTIME_ID,
                "quality_profile": "model_native_default",
                "seed": seed,
            }

    async def edit(
        self,
        *,
        activation: dict[str, Any],
        source_asset_id: str,
        prompt: str,
        mode: str,
        request_id: str,
        conversation_id: str,
        asset_manager,
        mask_asset_id: str | None = None,
        image_strength: float | None = None,
        seed: int | None = None,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Create a distinct edited asset while retaining the original source."""
        if (
            not isinstance(prompt, str) or not prompt.strip()
            or len(prompt) > self.MAX_PROMPT_CHARS or "\x00" in prompt
        ):
            raise MlxGenError("INVALID_IMAGE_EDIT_PROMPT")
        if mode not in {"edit", "variation"}:
            raise MlxGenError("INVALID_IMAGE_EDIT_MODE")
        if any(not isinstance(value, str) or not value.strip() or len(value) > 128
               for value in (source_asset_id, request_id, conversation_id)):
            raise MlxGenError("INVALID_ASSET_OWNERSHIP")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1
        ):
            raise MlxGenError("INVALID_IMAGE_GENERATION_SEED")
        if image_strength is not None and (
            isinstance(image_strength, bool) or not isinstance(image_strength, (int, float))
            or not 0.0 < image_strength <= 1.0
        ):
            raise MlxGenError("INVALID_IMAGE_STRENGTH")
        editing = activation.get("image_editing")
        if not isinstance(editing, dict) or editing.get("supported") is not True:
            raise MlxGenError("IMAGE_EDITING_CAPABILITY_UNSUPPORTED")
        modes = editing.get("modes")
        if not isinstance(modes, list) or mode not in modes:
            raise MlxGenError("IMAGE_EDIT_MODE_UNSUPPORTED")
        if mask_asset_id is not None:
            if not isinstance(mask_asset_id, str) or not mask_asset_id.strip():
                raise MlxGenError("INVALID_IMAGE_MASK_ASSET")
            if editing.get("supports_mask") is not True:
                raise MlxGenError("IMAGE_MASK_CAPABILITY_UNSUPPORTED")
            if mode != "edit":
                raise MlxGenError("IMAGE_MASK_MODE_CONFLICT")
            if image_strength is not None:
                raise MlxGenError("IMAGE_MASK_STRENGTH_CONFLICT")
        elif mode == "edit" and image_strength is not None:
            raise MlxGenError("IMAGE_STRENGTH_NOT_SUPPORTED_FOR_EDIT")

        try:
            source, source_type = asset_manager.get_bytes(
                source_asset_id, request_id=request_id, conversation_id=conversation_id,
            )
            source_metadata = asset_manager.get_metadata(
                source_asset_id, request_id=request_id, conversation_id=conversation_id,
            )
            mask = None
            if mask_asset_id is not None:
                mask, _mask_type = asset_manager.get_bytes(
                    mask_asset_id, request_id=request_id, conversation_id=conversation_id,
                )
                mask_metadata = asset_manager.get_metadata(
                    mask_asset_id, request_id=request_id, conversation_id=conversation_id,
                )
                if (mask_metadata.get("width"), mask_metadata.get("height")) != (
                    source_metadata.get("width"), source_metadata.get("height"),
                ):
                    raise MlxGenError("IMAGE_MASK_DIMENSIONS_MISMATCH")
        except MlxGenError:
            raise
        except Exception as exc:
            code = getattr(exc, "code", "SOURCE_IMAGE_ASSET_UNAVAILABLE")
            raise MlxGenError(str(code).upper()) from exc

        async with self._generation_lock:
            executable = self._executable()
            folder, manifest, model_id, model_stat_fingerprint = await asyncio.to_thread(
                self._resolve_model, activation["repo_id"], activation["revision"], verify_hashes=False,
            )
            executable_digest = await asyncio.to_thread(self._sha256_file, executable)
            runtime_fingerprint = hashlib.sha256(
                f"mlx-gen:{self.EXPECTED_VERSION}:{executable_digest}".encode("ascii")
            ).hexdigest()
            model_fingerprint = hashlib.sha256(json.dumps(
                {"repo_id": activation["repo_id"], "revision": activation["revision"],
                 "files": manifest["files"]}, sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")).hexdigest()
            if (
                activation.get("runtime_id") != self.RUNTIME_ID
                or activation.get("model_id") != model_id
                or activation.get("runtime_fingerprint") != runtime_fingerprint
                or activation.get("model_fingerprint") != model_fingerprint
                or activation.get("model_stat_fingerprint") != model_stat_fingerprint
            ):
                raise MlxGenError("IMAGE_MODEL_ACTIVATION_STALE")
            try:
                self._profiler.profile_system()
            except RuntimeError as exc:
                raise MlxGenError("IMAGE_SYSTEM_PROFILE_UNAVAILABLE") from exc
            try:
                with tempfile.TemporaryDirectory(
                    prefix="myagent-image-edit-", dir=self._storage.app_state_root,
                ) as temporary:
                    root = Path(temporary)
                    suffix = {
                        "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
                    }.get(source_type)
                    if suffix is None:
                        raise MlxGenError("UNSUPPORTED_SOURCE_IMAGE_TYPE")
                    source_path = root / ("source" + suffix)
                    output_path = root / "edited.png"
                    source_path.write_bytes(source)
                    args = [
                        str(executable), "generate", "--model", str(folder),
                        "--image", str(source_path), "--prompt", prompt.strip(),
                        "--output", str(output_path), "--json-events", "--replace", "false",
                        "--i2i-mode", "edit" if mode == "edit" else "latent",
                    ]
                    if mask is not None:
                        from PIL import Image
                        try:
                            with Image.open(BytesIO(mask)) as decoded:
                                normalized = decoded.convert("L").point(
                                    lambda pixel: 255 if pixel >= 128 else 0,
                                )
                                mask_path = root / "mask.png"
                                normalized.save(mask_path, format="PNG")
                        except Exception as exc:
                            raise MlxGenError("INVALID_IMAGE_MASK") from exc
                        args.extend(["--mask-path", str(mask_path)])
                    if image_strength is not None:
                        args.extend(["--image-strength", str(float(image_strength))])
                    if seed is not None:
                        args.extend(["--seed", str(seed)])
                    code, _stdout, stderr = await self._run(
                        args, timeout=self.GENERATION_TIMEOUT_SECONDS, on_event=on_progress,
                    )
                    if code != 0:
                        diagnostic = stderr.decode("utf-8", errors="replace").strip()
                        logger.error(
                            "MLX-Gen image edit subprocess failed (exit_code=%s): %s",
                            code,
                            diagnostic or "<empty stderr>",
                        )
                        raise MlxGenError("IMAGE_EDIT_FAILED")
                    if output_path.is_symlink() or not output_path.is_file():
                        raise MlxGenError("IMAGE_EDIT_OUTPUT_MISSING")
                    image = await asyncio.to_thread(output_path.read_bytes)
            except MlxGenError:
                raise
            except OSError as exc:
                raise MlxGenError("IMAGE_EDIT_OUTPUT_READ_FAILED") from exc

            media_type = "image/png"
            if len(image) > MAX_IMAGE_BYTES:
                try:
                    from PIL import Image
                    with Image.open(BytesIO(image)) as decoded:
                        buffer = BytesIO()
                        decoded.convert("RGB").save(buffer, format="WEBP", quality=88, method=6)
                        image = buffer.getvalue()
                    media_type = "image/webp"
                except Exception as exc:
                    raise MlxGenError("IMAGE_EDIT_OUTPUT_TOO_LARGE") from exc
            try:
                metadata = asset_manager.create_transient(
                    image, media_type, purpose="generated", source_asset_id=source_asset_id,
                    request_id=request_id, conversation_id=conversation_id,
                )
            except Exception as exc:
                code = getattr(exc, "code", "IMAGE_EDIT_ASSET_REGISTRATION_FAILED")
                raise MlxGenError(str(code).upper()) from exc
            return {
                "status": "completed", "asset": metadata, "saved": False,
                "retention_seconds": asset_manager.TRANSIENT_TTL_SECONDS,
                "source_asset_id": source_asset_id, "model_id": model_id,
                "runtime_id": self.RUNTIME_ID, "mode": mode,
                "inpainting": mask_asset_id is not None, "seed": seed,
            }

