"""Trusted one-time release service for approved Computer Use ingress payloads."""
from __future__ import annotations

from agent.computer_use.data_envelope import ComputerUseDataDirection
from agent.computer_use.disclosure_store import ComputerUseDisclosureStore
from agent.computer_use.payload_store import (
    ComputerUsePayloadStore,
    PayloadAccessDenied,
    PayloadNotFound,
)


class ComputerUseDisclosureService:
    """Coordinates durable disclosure claims with request-bound payload reads."""

    def __init__(
        self,
        disclosure_store: ComputerUseDisclosureStore,
        payload_store: ComputerUsePayloadStore,
    ) -> None:
        if not isinstance(disclosure_store, ComputerUseDisclosureStore):
            raise TypeError("a trusted ComputerUseDisclosureStore is required")
        if not isinstance(payload_store, ComputerUsePayloadStore):
            raise TypeError("a trusted ComputerUsePayloadStore is required")
        self._disclosures = disclosure_store
        self._payloads = payload_store

    def release(
        self, disclosure_id: str, *, expected_digest: str, request_id: str,
        conversation_id: str, provider_id: str, model_id: str,
    ) -> bytes:
        """Return bytes once, only after a durable approval and exact identity claim.

        A claim is consumed before reading bytes. Any read failure is terminal,
        preventing retries from accidentally disclosing the same payload twice.
        """
        claim = self._disclosures.claim_release(
            disclosure_id,
            expected_digest=expected_digest,
            request_id=request_id,
            conversation_id=conversation_id,
            provider_id=provider_id,
            model_id=model_id,
        )
        try:
            envelope = self._payloads.describe(claim["payload_ref"], request_id=request_id)
            if (
                envelope.direction is not ComputerUseDataDirection.COMPUTER_TO_AGENT
                or envelope.media_type != claim["media_type"]
                or envelope.byte_length != claim["byte_length"]
                or envelope.sha256 != claim["sha256"]
                or envelope.source != claim["source"]
                or envelope.sensitivity.value != claim["sensitivity"]
            ):
                raise PayloadAccessDenied("payload metadata no longer matches the approved disclosure")
            data = self._payloads.read_for_provider(
                claim["payload_ref"],
                request_id=request_id,
                provider_id=provider_id,
                model_id=model_id,
            )
        except (PayloadAccessDenied, PayloadNotFound, OSError, ValueError):
            self._disclosures.finish_release(
                disclosure_id, release_id=claim["release_id"],
                outcome="failed", result_code="payload_unavailable_or_mismatch",
            )
            raise
        self._disclosures.finish_release(
            disclosure_id, release_id=claim["release_id"],
            outcome="released", result_code="payload_released",
        )
        return data
