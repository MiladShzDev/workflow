"""Strict wire model for candidate-bound runtime installation consent.

This model validates only the request envelope. It does not authorize runtime
acquisition or replace fresh manifest verification, replay protection, or the
installer lifecycle orchestration.
"""
from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StringConstraints

_SHA256_PATTERN = r"^[0-9a-f]{64}$"

RuntimeIdentityString = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=128),
]
Sha256Digest = Annotated[
    str,
    StringConstraints(pattern=_SHA256_PATTERN, min_length=64, max_length=64),
]


class RuntimeInstallConsentRequestModel(BaseModel):
    """Exact client-visible candidate identity plus one explicit decision."""

    model_config = ConfigDict(extra="forbid", strict=True)

    manifest_sequence: Annotated[StrictInt, Field(gt=0)]
    manifest_sha256: Sha256Digest
    runtime_id: RuntimeIdentityString
    version: RuntimeIdentityString
    candidate_fingerprint: Sha256Digest
    approved: StrictBool
