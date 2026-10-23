"""Trust-gated parsing of signed runtime package manifests.

This loader verifies exact signed bytes and freshness/replay policy before parsing
package metadata. It never performs network, filesystem package, or activation I/O.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Iterable, Mapping

from agent.inference.runtime_manifest_signatures import VerifiedRuntimeManifest
from agent.inference.runtime_manifest_trust import (
    DurableManifestReplayStore,
    RuntimeManifestTrustStore,
)
from agent.inference.runtime_packages import RuntimePackageManifest


class TrustedRuntimePackageManifestError(ValueError):
    """A signed manifest could not be converted into an allowed package manifest."""


class TrustedRuntimePackageManifestLoader:
    """Verify a manifest through release trust + durable replay before exposing packages.

    Use one loader/replay-store coordinator per process. Package metadata is validated
    before the durable sequence is advanced, so a signed but structurally invalid
    package document does not consume its manifest sequence.
    """

    def __init__(
        self,
        *,
        trust_store: RuntimeManifestTrustStore,
        replay_store: DurableManifestReplayStore,
        allowed_hosts: Iterable[str],
        max_package_bytes: int = 2 * 1024**3,
        max_payload_bytes: int = 2 * 1024 * 1024,
    ) -> None:
        if not isinstance(trust_store, RuntimeManifestTrustStore):
            raise TypeError("trust_store must be a RuntimeManifestTrustStore")
        if not isinstance(replay_store, DurableManifestReplayStore):
            raise TypeError("replay_store must be a DurableManifestReplayStore")
        self._trust_store = trust_store
        self._replay_store = replay_store
        self._verifier = trust_store.create_verifier(max_payload_bytes=max_payload_bytes)
        self._allowed_hosts = tuple(allowed_hosts)
        self._max_package_bytes = max_package_bytes

    def load_and_verify(
        self,
        payload: bytes,
        envelope: Mapping[str, Any],
        *,
        now: datetime | None = None,
    ) -> "TrustedRuntimePackageManifest":
        """Return validated package metadata only after signature/replay acceptance."""
        # Verify without advancing state first, then enforce package URL/size/platform
        # policy. The coordinator verifies again under its lock before committing state;
        # this avoids advancing the checkpoint for a trusted but unusable package list.
        replay_state = self._replay_store.load()
        verified = self._verifier.verify(
            payload, envelope, replay_state=replay_state, now=now
        )
        try:
            document = json.loads(payload.decode("utf-8", errors="strict"))
            packages = RuntimePackageManifest.from_dict(
                document,
                allowed_hosts=self._allowed_hosts,
                max_package_bytes=self._max_package_bytes,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise TrustedRuntimePackageManifestError("signed_package_manifest_rejected") from exc

        recorded = self._replay_store.verify_and_record(
            self._verifier, payload, envelope, now=now
        )
        if (
            recorded.manifest_sequence != verified.manifest_sequence
            or recorded.payload_sha256 != verified.payload_sha256
        ):
            raise TrustedRuntimePackageManifestError("manifest_acceptance_changed")
        return TrustedRuntimePackageManifest(verified=recorded, packages=packages)


class TrustedRuntimePackageManifest:
    """Accepted signed manifest paired with policy-validated package entries."""

    __slots__ = ("_verified", "_packages")

    def __init__(
        self,
        *,
        verified: VerifiedRuntimeManifest,
        packages: RuntimePackageManifest,
    ) -> None:
        if not isinstance(verified, VerifiedRuntimeManifest):
            raise TypeError("verified must be a VerifiedRuntimeManifest")
        if not isinstance(packages, RuntimePackageManifest):
            raise TypeError("packages must be a RuntimePackageManifest")
        self._verified = verified
        self._packages = packages

    @property
    def verified(self) -> VerifiedRuntimeManifest:
        return self._verified

    @property
    def packages(self) -> RuntimePackageManifest:
        return self._packages
