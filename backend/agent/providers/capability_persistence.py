from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from threading import RLock
from typing import Any

from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfile,
    CapabilityProfileBuilder,
    EvidenceSource,
)


class CapabilityProfileStore:
    """Durable, secret-free storage for discovered provider capability state."""

    VERSION = 1

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = RLock()

    def load(
        self,
        provider_id: str,
    ) -> tuple[tuple[CapabilityEvidence, ...], CapabilityProfile | None]:
        if not isinstance(provider_id, str) or not provider_id.strip():
            raise ValueError("provider_id is required")
        with self._lock:
            if not self.path.exists():
                return (), None
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != self.VERSION:
                raise ValueError("Unsupported capability profile store version")
            entries = raw.get("providers", {})
            if not isinstance(entries, dict):
                raise ValueError("Capability provider records must be an object")
            record = entries.get(provider_id)
            if record is None:
                return (), None
            return self._decode_record(provider_id, record)

    def save(
        self,
        provider_id: str,
        evidence: tuple[CapabilityEvidence, ...],
        profile: CapabilityProfile,
    ) -> None:
        if profile.provider_id != provider_id:
            raise ValueError("profile provider_id does not match")
        if any(item.provider_id != provider_id for item in evidence):
            raise ValueError("all evidence must belong to provider_id")
        expected = CapabilityProfileBuilder().build(provider_id, evidence)
        if profile != expected:
            raise ValueError("capability profile does not match its evidence")
        with self._lock:
            payload: dict[str, Any]
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict) or raw.get("version") != self.VERSION:
                    raise ValueError("Unsupported capability profile store version")
                providers = raw.get("providers", {})
                if not isinstance(providers, dict):
                    raise ValueError("Capability provider records must be an object")
                payload = {"version": self.VERSION, "providers": dict(providers)}
            else:
                payload = {"version": self.VERSION, "providers": {}}
            payload["providers"][provider_id] = self._encode_record(evidence, profile)
            self._atomic_write(payload)

    def remove(self, provider_id: str) -> bool:
        with self._lock:
            if not self.path.exists():
                return False
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != self.VERSION:
                raise ValueError("Unsupported capability profile store version")
            providers = raw.get("providers", {})
            if not isinstance(providers, dict) or provider_id not in providers:
                return False
            del providers[provider_id]
            self._atomic_write({"version": self.VERSION, "providers": providers})
            return True

    @staticmethod
    def _encode_record(
        evidence: tuple[CapabilityEvidence, ...],
        profile: CapabilityProfile,
    ) -> dict[str, Any]:
        return {
            "evidence": [
                {
                    "provider_id": item.provider_id,
                    "capability": item.capability,
                    "source": item.source.value,
                    "confidence": item.confidence,
                    "observed_at": item.observed_at.isoformat(),
                    "evidence_id": item.evidence_id,
                    "success": item.success,
                    "latency_ms": item.latency_ms,
                    "modality": item.modality,
                    "context_capacity": item.context_capacity,
                    "provenance": dict(item.provenance),
                }
                for item in evidence
            ],
            "profile": {
                "provider_id": profile.provider_id,
                "capabilities": list(profile.capabilities),
                "specialization_confidence": dict(profile.specialization_confidence),
                "modalities": list(profile.modalities),
                "context_capacity": profile.context_capacity,
                "reliability": profile.reliability,
                "latency_p50_ms": profile.latency_p50_ms,
                "evidence_count": profile.evidence_count,
            },
        }

    @staticmethod
    def _decode_record(
        provider_id: str,
        raw: Any,
    ) -> tuple[tuple[CapabilityEvidence, ...], CapabilityProfile]:
        if not isinstance(raw, dict) or set(raw) != {"evidence", "profile"}:
            raise ValueError("Invalid capability provider record")
        raw_evidence = raw["evidence"]
        raw_profile = raw["profile"]
        if not isinstance(raw_evidence, list) or not isinstance(raw_profile, dict):
            raise ValueError("Invalid capability provider record")
        evidence: list[CapabilityEvidence] = []
        seen_ids: set[str] = set()
        for item in raw_evidence:
            if not isinstance(item, dict):
                raise ValueError("Invalid capability evidence record")
            if item.get("provider_id") != provider_id:
                raise ValueError("Capability evidence provider mismatch")
            evidence_id = item.get("evidence_id")
            if not isinstance(evidence_id, str) or evidence_id in seen_ids:
                raise ValueError("Duplicate or invalid capability evidence id")
            seen_ids.add(evidence_id)
            try:
                source = EvidenceSource(item["source"])
                observed_at = datetime.fromisoformat(item["observed_at"])
                record = CapabilityEvidence(
                    provider_id=provider_id,
                    capability=item["capability"],
                    source=source,
                    confidence=item["confidence"],
                    observed_at=observed_at,
                    evidence_id=evidence_id,
                    success=item.get("success"),
                    latency_ms=item.get("latency_ms"),
                    modality=item.get("modality"),
                    context_capacity=item.get("context_capacity"),
                    provenance=item.get("provenance", {}),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Invalid capability evidence record") from exc
            evidence.append(record)
        if raw_profile.get("provider_id") != provider_id:
            raise ValueError("Capability profile provider mismatch")
        try:
            profile = CapabilityProfile(
                provider_id=provider_id,
                capabilities=tuple(raw_profile["capabilities"]),
                specialization_confidence=dict(raw_profile["specialization_confidence"]),
                modalities=tuple(raw_profile.get("modalities", ())),
                context_capacity=raw_profile.get("context_capacity"),
                reliability=raw_profile.get("reliability", 0.0),
                latency_p50_ms=raw_profile.get("latency_p50_ms"),
                evidence_count=raw_profile.get("evidence_count", 0),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Invalid capability profile record") from exc
        expected = CapabilityProfileBuilder().build(provider_id, tuple(evidence))
        if profile != expected:
            raise ValueError("persisted capability profile does not match its evidence")
        return tuple(evidence), profile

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
