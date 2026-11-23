"""Bounded, non-loading inspection of local model artifacts."""

from pathlib import Path

from agent.inference.models import ModelFormat, ModelInspection


class ModelInspector:
    """Inspect files only within explicitly approved, pre-existing model roots.

    Inspection never imports a model runtime or deserializes model metadata.
    The foundation recognizes GGUF by its bounded magic header only.
    """

    GGUF_MAGIC = b"GGUF"
    MAX_INSPECTED_FILE_BYTES = 2 * 1024 * 1024 * 1024 * 1024  # 2 TiB safety bound

    def __init__(self, approved_roots: list[str | Path]):
        if not approved_roots:
            raise ValueError("at least one approved model root is required")
        roots: list[Path] = []
        for root in approved_roots:
            candidate = Path(root).expanduser()
            if candidate.is_symlink():
                raise ValueError("approved model roots must not be symlinks")
            try:
                resolved = candidate.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise ValueError("approved model roots must already exist") from exc
            if not resolved.is_dir():
                raise ValueError("approved model roots must be directories")
            roots.append(resolved)
        self._roots = tuple(roots)

    def inspect_model(self, path: str | Path) -> ModelInspection:
        candidate = Path(path).expanduser()
        try:
            if candidate.is_symlink():
                return self._rejected(candidate, "SYMLINK_REJECTED", "Model path must not be a symlink.")
            resolved = candidate.resolve(strict=True)
        except (OSError, RuntimeError):
            return self._rejected(candidate, "MODEL_NOT_FOUND", "Model file does not exist or cannot be resolved.")

        if not any(resolved.is_relative_to(root) for root in self._roots):
            return self._rejected(resolved, "PATH_OUTSIDE_APPROVED_ROOT", "Model path is outside approved model roots.")
        try:
            if not resolved.is_file():
                return self._rejected(resolved, "NOT_A_REGULAR_FILE", "Model path must refer to a regular file.")
            size = resolved.stat().st_size
            if size <= 0:
                return self._rejected(resolved, "EMPTY_MODEL_FILE", "Model file is empty.")
            if size > self.MAX_INSPECTED_FILE_BYTES:
                return self._rejected(resolved, "MODEL_FILE_TOO_LARGE", "Model file exceeds the configured inspection limit.", size)
            with resolved.open("rb") as handle:
                magic = handle.read(4)
        except OSError:
            return self._rejected(resolved, "MODEL_READ_FAILED", "Model file could not be read.")

        if magic == self.GGUF_MAGIC and resolved.suffix.lower() == ".gguf":
            return ModelInspection(str(resolved), ModelFormat.GGUF, size, True, True,
                                   "INSPECTION_OK", "GGUF magic recognized; format metadata and runtime compatibility are not yet verified.")
        return ModelInspection(str(resolved), self._format_from_suffix(resolved), size, True, False,
                               "UNSUPPORTED_FORMAT", "Format is recognized or unknown, but no runtime is enabled in this foundation batch.")

    @staticmethod
    def _format_from_suffix(path: Path) -> ModelFormat:
        suffix = path.suffix.lower()
        if not suffix.startswith(".") or len(suffix) <= 1:
            return ModelFormat.UNKNOWN
        try:
            return ModelFormat(suffix[1:])
        except ValueError:
            return ModelFormat.UNKNOWN

    @staticmethod
    def _rejected(path: Path, code: str, reason: str, size: int = 0) -> ModelInspection:
        return ModelInspection(str(path), ModelFormat.UNKNOWN, size, False, False, code, reason)
