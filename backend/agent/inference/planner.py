"""Metadata-aware, conservative RAM planning; no model activation occurs here."""

from pathlib import Path

from agent.inference.gguf_parser import GGUFMetadata
from agent.inference.models import ModelFormat, ModelInspection, ResourceEstimate, SystemProfile


class ResourcePlanner:
    """Produce advisory estimates; GGUF metadata is not runtime validation."""

    BASELINE_CONTEXT_TOKENS = 4096

    def __init__(self, *, runtime_overhead_ratio: float = 0.20,
                 context_reserve_bytes: int = 2 * 1024**3,
                 system_reserve_ratio: float = 0.25):
        if not 0 <= runtime_overhead_ratio <= 2:
            raise ValueError("runtime_overhead_ratio must be between 0 and 2")
        if isinstance(context_reserve_bytes, bool) or not isinstance(context_reserve_bytes, int) or context_reserve_bytes < 0:
            raise ValueError("context_reserve_bytes must be a non-negative integer")
        if not 0 <= system_reserve_ratio < 1:
            raise ValueError("system_reserve_ratio must be in [0, 1)")
        self._runtime_overhead_ratio = runtime_overhead_ratio
        self._context_reserve_bytes = context_reserve_bytes
        self._system_reserve_ratio = system_reserve_ratio

    def estimate_resources(
        self, model: ModelInspection, profile: SystemProfile,
        metadata: GGUFMetadata | None = None,
    ) -> ResourceEstimate:
        if not model.runnable_candidate or model.size_bytes <= 0:
            raise ValueError("resource planning requires a positive-size inspection candidate")
        context_reserve = self._context_reserve_bytes
        if metadata is not None:
            if model.format is not ModelFormat.GGUF:
                raise ValueError("GGUF metadata can only be used with an inspected GGUF model")
            if Path(metadata.path).resolve() != Path(model.path).resolve():
                raise ValueError("GGUF metadata path does not match the inspected model")
            if metadata.context_length is not None:
                if isinstance(metadata.context_length, bool) or metadata.context_length <= 0:
                    raise ValueError("GGUF context length must be positive")
                context_reserve = (
                    self._context_reserve_bytes * metadata.context_length
                    + self.BASELINE_CONTEXT_TOKENS - 1
                ) // self.BASELINE_CONTEXT_TOKENS

        runtime = int(model.size_bytes * self._runtime_overhead_ratio)
        reserve = int(profile.total_ram_bytes * self._system_reserve_ratio)
        required = model.size_bytes + runtime + context_reserve + reserve
        return ResourceEstimate(
            model_bytes=model.size_bytes,
            estimated_runtime_bytes=runtime,
            estimated_context_bytes=context_reserve,
            reserve_bytes=reserve,
            required_ram_bytes=required,
            available_ram_bytes=profile.available_ram_bytes,
            fits_available_ram=required <= profile.available_ram_bytes,
            is_advisory=True,
        )
