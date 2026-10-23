"""Explicit runtime capability resolution; this batch intentionally loads no models."""

from agent.inference.models import ModelFormat, ModelInspection, RuntimeResolution


class RuntimeRegistry:
    """Fail-closed registry. Runtime adapters are added in a later validated batch."""

    SUPPORTED_PLATFORMS = {"windows", "darwin"}

    def resolve_runtime(self, model: ModelInspection, platform: str) -> RuntimeResolution:
        normalized = platform.strip().lower()
        if normalized not in self.SUPPORTED_PLATFORMS:
            return RuntimeResolution(False, None, "UNSUPPORTED_PLATFORM",
                                     "Native inference currently targets Windows and macOS; no adapter is enabled yet.", normalized)
        if model.format is not ModelFormat.GGUF or not model.runnable_candidate:
            return RuntimeResolution(False, None, "UNSUPPORTED_MODEL_FORMAT",
                                     "No runtime adapter is enabled for this model inspection.", normalized)
        return RuntimeResolution(False, None, "RUNTIME_NOT_INSTALLED",
                                 "GGUF was recognized, but no native runtime adapter is installed or registered in this batch.", normalized)
