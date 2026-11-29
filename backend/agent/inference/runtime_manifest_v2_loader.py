"""Trust-gated loader for Runtime Manifest Contract v2.

Structural parsing alone is not a trust decision. This loader verifies exact signed
payload bytes and replay/freshness policy before exposing v2 package contracts.
It performs no download, filesystem staging, installation, or activation.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from agent.inference.runtime_manifest_contract import (
    RuntimeManifestContract,
    RuntimeManifestContractError,
)
from agent.inference.runtime_manifest_signatures import VerifiedRuntimeManifest
from agent.inference.runtime_manifest_trust import (
    DurableManifestReplayStore,
    RuntimeManifestTrustStore,
)


class TrustedRuntimeManifestV2Error(ValueError):
    """A signed v2 manifest failed trust, replay, or contract validation."""


class TrustedRuntimeManifestV2Loader:
    """Verify signature/freshness/replay before returning a typed v2 manifest."""

    def __init__(
        self,
        *,
        trust_store: RuntimeManifestTrustStore,
        replay_store: DurableManifestReplayStore,
        allowed_hosts: Iterable[str],
        max_payload_bytes: int = 2 * 1024 * 1024,
    ) -> None:
        if not isinstance(trust_store, RuntimeManifestTrustStore):
            raise TypeError("trust_store must be a RuntimeManifestTrustStore")
        if not isinstance(replay_store, DurableManifestReplayStore):
            raise TypeError("replay_store must be a DurableManifestReplayStore")
        if not isinstance(max_payload_bytes, int) or isinstance(max_payload_bytes, bool) or not 1 <= max_payload_bytes <= 2 * 1024 * 1024:
            raise ValueError("invalid_manifest_payload_limit")
        hosts = tuple(allowed_hosts)
        if not hosts:
            raise ValueError("manifest_allowed_hosts_required")
        self._trust_store = trust_store
        self._replay_store = replay_store
        self._verifier = trust_store.create_verifier(max_payload_bytes=max_payload_bytes)
        self._allowed_hosts = frozenset(hosts)
        self._max_payload_bytes = max_payload_bytes

    def load_and_verify(
        self,
        payload: bytes,
        envelope: Mapping[str, Any],
        *,
        now: datetime | None = None,
    ) -> "TrustedRuntimeManifestV2":
        replay_state = self._replay_store.load()
        verified = self._verifier.verify(payload, envelope, replay_state=replay_state, now=now)
        try:
            contract = RuntimeManifestContract.from_json_bytes(
                payload,
                allowed_hosts=self._allowed_hosts,
                max_payload_bytes=self._max_payload_bytes,
            )
        except (RuntimeManifestContractError, UnicodeDecodeError, TypeError, ValueError) as exc:
            raise TrustedRuntimeManifestV2Error("signed_v2_manifest_contract_rejected") from exc

        recorded = self._replay_store.verify_and_record(
            self._verifier, payload, envelope, now=now
        )
        if (
            recorded.manifest_sequence != verified.manifest_sequence
            or recorded.payload_sha256 != verified.payload_sha256
        ):
            raise TrustedRuntimeManifestV2Error("manifest_acceptance_changed")
        return TrustedRuntimeManifestV2(verified=recorded, contract=contract)


@dataclass(frozen=True, slots=True)
class TrustedRuntimeManifestV2:
    """A v2 contract paired with verified signature and durable replay acceptance."""

    verified: VerifiedRuntimeManifest
    contract: RuntimeManifestContract
