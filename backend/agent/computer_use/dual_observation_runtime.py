"""Independent modality lifecycle primitives for ADR-076 Dual Observation."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


TERMINAL_STATES = {"complete", "partial", "unavailable", "failed", "timed_out", "cancelled", "expired"}
_ALLOWED = {
    "not_started": {"running", "cancelled", "expired"},
    "running": TERMINAL_STATES,
}


@dataclass
class ModalityLifecycle:
    modality: str
    status: str = "not_started"
    started_at: str | None = None
    finished_at: str | None = None
    reference: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def transition(self, next_status: str, *, reference: str | None = None, metadata: dict[str, Any] | None = None) -> None:
        if next_status not in _ALLOWED.get(self.status, set()):
            raise ValueError(f"illegal {self.modality} lifecycle transition: {self.status} -> {next_status}")
        now = datetime.now(timezone.utc).isoformat()
        if next_status == "running":
            self.started_at = now
        else:
            self.finished_at = now
        self.status = next_status
        if reference is not None:
            self.reference = reference
        if metadata:
            self.metadata = dict(metadata)

    def to_dict(self) -> dict[str, Any]:
        return {
            "modality": self.modality,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "reference": self.reference,
            "metadata": dict(self.metadata),
        }


@dataclass
class DualObservationLifecycle:
    ax: ModalityLifecycle = field(default_factory=lambda: ModalityLifecycle("accessibility"))
    visual: ModalityLifecycle = field(default_factory=lambda: ModalityLifecycle("visual_capture"))

    def cancel(self) -> None:
        for modality in (self.ax, self.visual):
            if modality.status in {"not_started", "running"}:
                modality.transition("cancelled")

    def expire(self) -> None:
        for modality in (self.ax, self.visual):
            if modality.status in {"not_started", "running"}:
                modality.transition("expired")

    def to_dict(self) -> dict[str, Any]:
        return {"accessibility": self.ax.to_dict(), "visual_capture": self.visual.to_dict()}
