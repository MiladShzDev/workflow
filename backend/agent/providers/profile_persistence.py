from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from threading import RLock
from typing import Any

from agent.providers.intelligence import CapabilityEvidence, EvidenceSource


class CapabilityProfileStore:
    """Durable evidence and profile-control state for provider capabilities."""

    VERSION = 1

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = RLock()

    def load(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            if not self.path.exists():
                return {}
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != self.VERSION:
                raise ValueError("Unsupported capability profile store version")
            providers = raw.get("providers", {})
            if not isinstance(providers, dict):
                raise ValueError("Capability profile providers must be an object")
            return {
                provider_id: self._decode_state(provider_id, state)
                for provider_id, state in providers.items()
            }

    def save(self, providers: dict[str, dict[str, Any]]) -> None:
        payload = {
            "version": self.VERSION,
            "providers": {
                provider_id: self._encode_state(state)
                for provider_id, state in providers.items()
            },
        }
        self._atomic_write(payload)

    @staticmethod
    def _decode_state(provider_id: str, state: Any) -> dict[str, Any]:
        if not isinstance(provider_id, str) or not provider_id.strip():
            raise ValueError("Capability profile provider id is required")
        if not isinstance(state, dict):
            raise ValueError("Capability profile state must be an object")

        raw_evidence = state.get("evidence", [])
        if not isinstance(raw_evidence, list):
            raise ValueError("Capability profile evidence must be a list")

        evidence: list[CapabilityEvidence] = []
        for raw in raw_evidence:
            if not isinstance(raw, dict):
                raise ValueError("Capability evidence must be an object")
            try:
                evidence.append(
                    CapabilityEvidence(
                        provider_id=provider_id,
                        capability=raw["capability"],
                        source=EvidenceSource(raw["source"]),
                        confidence=float(raw["confidence"]),
                        observed_at=datetime.fromisoformat(raw["observed_at"]),
                        evidence_id=raw["evidence_id"],
                        success=raw.get("success"),
                        latency_ms=raw.get("latency_ms"),
                        modality=raw.get("modality"),
                        context_capacity=raw.get("context_capacity"),
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Invalid capability evidence") from exc

        manual = state.get("manual_capabilities")
        if manual is not None:
            if not isinstance(manual, list) or not all(
                isinstance(value, str) and value.strip() for value in manual
            ):
                raise ValueError("Manual capabilities must be a list of strings")

        automatic_updates = state.get("automatic_updates", True)
        if not isinstance(automatic_updates, bool):
            raise ValueError("automatic_updates must be a boolean")

        return {
            "evidence": tuple(evidence),
            "manual_capabilities": None if manual is None else tuple(manual),
            "automatic_updates": automatic_updates,
        }

    @staticmethod
    def _encode_state(state: dict[str, Any]) -> dict[str, Any]:
        evidence = state.get("evidence", ())
        return {
            "evidence": [
                {
                    "capability": item.capability,
                    "source": item.source.value,
                    "confidence": item.confidence,
                    "observed_at": item.observed_at.isoformat(),
                    "evidence_id": item.evidence_id,
                    "success": item.success,
                    "latency_ms": item.latency_ms,
                    "modality": item.modality,
                    "context_capacity": item.context_capacity,
                }
                for item in evidence
            ],
            "manual_capabilities": (
                None
                if state.get("manual_capabilities") is None
                else list(state["manual_capabilities"])
            ),
            "automatic_updates": bool(state.get("automatic_updates", True)),
        }

    def _atomic_write(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.path.name}.",
            dir=self.path.parent,
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
