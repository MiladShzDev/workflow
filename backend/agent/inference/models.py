"""Typed domain contracts for native inference discovery and resource planning."""

from dataclasses import dataclass
from enum import Enum


class ModelFormat(str, Enum):
    """Open format identifier namespace; built-ins are conveniences, not an allowlist."""

    GGUF = "gguf"
    SAFETENSORS = "safetensors"
    ONNX = "onnx"
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value):
        if (
            isinstance(value, str)
            and value == value.strip()
            and 1 <= len(value) <= 128
            and value[0].isalnum()
            and all(char.isalnum() or char in "._+-" for char in value)
        ):
            member = str.__new__(cls, value)
            member._name_ = f"CUSTOM_{value.upper().replace('-', '_').replace('.', '_')}"
            member._value_ = value
            return member
        return None


@dataclass(frozen=True, slots=True)
class ModelInspection:
    path: str
    format: ModelFormat
    size_bytes: int
    supported_for_inspection: bool
    runnable_candidate: bool
    reason_code: str
    reason: str


@dataclass(frozen=True, slots=True)
class SystemProfile:
    os_name: str
    architecture: str
    total_ram_bytes: int
    available_ram_bytes: int
    available_storage_bytes: int | None = None
    accelerator: str | None = None
    available_device_memory_bytes: int | None = None
    accelerator_memory_bytes: int | None = None

    def __post_init__(self) -> None:
        if not self.os_name.strip() or not self.architecture.strip():
            raise ValueError("OS and architecture are required")
        for field_name in ("total_ram_bytes", "available_ram_bytes"):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{field_name} must be a non-negative integer")
        if self.available_ram_bytes > self.total_ram_bytes:
            raise ValueError("available RAM cannot exceed total RAM")
        for field_name in ("available_storage_bytes", "available_device_memory_bytes", "accelerator_memory_bytes"):
            value = getattr(self, field_name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
                raise ValueError(f"{field_name} must be a non-negative integer or None")


@dataclass(frozen=True, slots=True)
class ResourceEstimate:
    model_bytes: int
    estimated_runtime_bytes: int
    estimated_context_bytes: int
    reserve_bytes: int
    required_ram_bytes: int
    available_ram_bytes: int
    fits_available_ram: bool
    is_advisory: bool = True


@dataclass(frozen=True, slots=True)
class RuntimeResolution:
    supported: bool
    runtime_id: str | None
    reason_code: str
    reason: str
    platform: str
