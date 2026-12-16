"""Fail-closed verification of llama.cpp inside the signed macOS app."""
from __future__ import annotations
import hashlib, json, os, subprocess, sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PINNED_LLAMA_REVISION = "620d2225cc436ab0b001e3200e590e3b286ef9ab"
EXE = Path("Contents/Frameworks/InferenceEngines/llama-cli")
VISION_EXE = Path("Contents/Frameworks/InferenceEngines/llama-server")
INVENTORY = Path("Contents/Resources/InferenceEngines/staged-engine-payload.json")
CANDIDATE = Path("Contents/Resources/InferenceEngines/candidate-build-metadata.json")
MAX_JSON_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class RuntimeVerification:
    verified: bool
    reason_code: str
    executable_path: Path | None = None
    signature_verified: bool = False
    artifact_digest_verified: bool = False
    architecture_verified: bool = False
    executable_is_bundled: bool = False
    vision_executable_path: Path | None = None


class BundledRuntimeVerifier:
    """Verify app/nested signatures, digest, arm64 and pinned source metadata.

    A successful real GGUF response is the model-backed execution proof. A valid
    code signature proves bundle integrity, not a pinned Developer ID identity.
    """
    def __init__(self, app_bundle_path: str | Path | None, configured_executable: str | Path | None):
        self.app_bundle_path = app_bundle_path
        self.configured_executable = configured_executable

    @staticmethod
    def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_json_key")
            result[key] = value
        return result

    @classmethod
    def _json(cls, path: Path) -> dict[str, Any] | None:
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_JSON_BYTES:
                return None
            value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=cls._pairs)
            return value if isinstance(value, dict) else None
        except (OSError, RuntimeError, ValueError, TypeError):
            return None

    @staticmethod
    def _has_symlink_component(path: Path, stop: Path) -> bool:
        current = path
        while current != stop:
            if current.is_symlink():
                return True
            parent = current.parent
            if parent == current:
                return True
            current = parent
        return False

    @staticmethod
    def _sha256(path: Path) -> str | None:
        digest = hashlib.sha256()
        try:
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            return digest.hexdigest()
        except OSError:
            return None

    @staticmethod
    def _run(args: list[str]) -> tuple[bool, str]:
        try:
            result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=15, check=False)
        except (OSError, subprocess.SubprocessError):
            return False, ""
        return result.returncode == 0, result.stdout.decode("utf-8", errors="replace").strip()

    def _verified_vision_executable(self, app: Path, artifacts: list) -> Path | None:
        """Return llama-server only when its bundled digest, signature and architecture verify."""
        raw = app / VISION_EXE
        if self._has_symlink_component(raw, app):
            return None
        try:
            executable = raw.resolve(strict=True)
            if not executable.is_file() or not os.access(executable, os.X_OK) or not executable.is_relative_to(app):
                return None
            record = next(
                (item for item in artifacts if isinstance(item, dict) and item.get("path") == str(VISION_EXE)),
                None,
            )
            digest = record.get("sha256") if isinstance(record, dict) else None
            if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                return None
            if self._sha256(executable) != digest or record.get("size_bytes") != executable.stat().st_size:
                return None
            nested, _ = self._run(["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", str(executable)])
            arch_ok, archs = self._run(["/usr/bin/lipo", "-archs", str(executable)])
            if not nested or not arch_ok or set(archs.split()) != {"arm64"}:
                return None
            return executable
        except (OSError, RuntimeError, ValueError, TypeError):
            return None

    def verify(self) -> RuntimeVerification:
        if sys.platform != "darwin":
            return RuntimeVerification(False, "UNSUPPORTED_PLATFORM")
        if not isinstance(self.app_bundle_path, (str, Path)) or not str(self.app_bundle_path).strip():
            return RuntimeVerification(False, "APP_BUNDLE_PATH_UNAVAILABLE")
        try:
            raw_app = Path(self.app_bundle_path).expanduser()
            if not raw_app.is_absolute() or raw_app.is_symlink():
                return RuntimeVerification(False, "APP_BUNDLE_PATH_UNSAFE")
            app = raw_app.resolve(strict=True)
            if not app.is_dir() or app.suffix != ".app":
                return RuntimeVerification(False, "APP_BUNDLE_UNAVAILABLE")
            raw_exe = app / EXE
            if self._has_symlink_component(raw_exe, app):
                return RuntimeVerification(False, "BUNDLED_EXECUTABLE_UNSAFE")
            exe = raw_exe.resolve(strict=True)
            if not exe.is_file() or not os.access(exe, os.X_OK) or not exe.is_relative_to(app):
                return RuntimeVerification(False, "BUNDLED_EXECUTABLE_UNAVAILABLE")
        except (OSError, RuntimeError, ValueError):
            return RuntimeVerification(False, "BUNDLED_EXECUTABLE_UNAVAILABLE")
        try:
            configured = Path(self.configured_executable).expanduser().resolve(strict=True) if self.configured_executable is not None else None
        except (OSError, RuntimeError, ValueError):
            return RuntimeVerification(False, "RUNTIME_EXECUTABLE_MISMATCH")
        if configured != exe:
            return RuntimeVerification(False, "RUNTIME_EXECUTABLE_MISMATCH", executable_path=exe)

        inventory, candidate = self._json(app / INVENTORY), self._json(app / CANDIDATE)
        if inventory is None or candidate is None:
            return RuntimeVerification(False, "BUNDLE_INVENTORY_INVALID", exe, executable_is_bundled=True)
        target, engines, artifacts = inventory.get("target"), inventory.get("engines"), inventory.get("artifacts")
        engine = engines.get("llama.cpp") if isinstance(engines, dict) else None
        if (inventory.get("schema_version") != 1 or not isinstance(target, dict)
                or target.get("os") != "macos" or target.get("architecture") != "arm64"
                or not isinstance(engine, dict) or engine.get("packaged") is not True or not isinstance(artifacts, list)):
            return RuntimeVerification(False, "BUNDLE_INVENTORY_INVALID", exe, executable_is_bundled=True)
        revisions, ctarget = candidate.get("source_revisions"), candidate.get("target")
        if (candidate.get("schema_version") != 1 or not isinstance(revisions, dict)
                or revisions.get("llama.cpp") != PINNED_LLAMA_REVISION or not isinstance(ctarget, dict)
                or ctarget.get("os") != "macos" or ctarget.get("architecture") != "arm64"):
            return RuntimeVerification(False, "RUNTIME_SOURCE_REVISION_MISMATCH", exe, executable_is_bundled=True)
        artifact = next((x for x in artifacts if isinstance(x, dict) and x.get("path") == str(EXE)), None)
        digest = artifact.get("sha256") if isinstance(artifact, dict) else None
        try:
            size = exe.stat().st_size
        except OSError:
            return RuntimeVerification(False, "BUNDLED_EXECUTABLE_UNAVAILABLE", exe, executable_is_bundled=True)
        if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            return RuntimeVerification(False, "RUNTIME_ARTIFACT_DIGEST_MISSING", exe, executable_is_bundled=True)
        if self._sha256(exe) != digest:
            return RuntimeVerification(False, "RUNTIME_ARTIFACT_DIGEST_MISMATCH", exe, executable_is_bundled=True)
        if artifact.get("size_bytes") != size:
            return RuntimeVerification(False, "RUNTIME_ARTIFACT_SIZE_MISMATCH", exe, executable_is_bundled=True)
        outer, _ = self._run(["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", str(app)])
        nested, _ = self._run(["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", str(exe)])
        if not outer or not nested:
            return RuntimeVerification(False, "RUNTIME_CODE_SIGNATURE_INVALID", exe,
                                        artifact_digest_verified=True, executable_is_bundled=True)
        arch_ok, archs = self._run(["/usr/bin/lipo", "-archs", str(exe)])
        if not arch_ok or set(archs.split()) != {"arm64"}:
            return RuntimeVerification(False, "RUNTIME_ARCHITECTURE_UNSUPPORTED", exe,
                                        signature_verified=True, artifact_digest_verified=True, executable_is_bundled=True)
        return RuntimeVerification(
            True, "BUNDLED_RUNTIME_VERIFIED", exe, True, True, True, True,
            vision_executable_path=self._verified_vision_executable(app, artifacts),
        )
