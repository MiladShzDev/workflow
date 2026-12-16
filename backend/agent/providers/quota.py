from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class ProviderQuota:
    provider_id: str
    remaining: int | None = None
    limit: int | None = None
    reset_at: datetime | None = None
    exhausted: bool = False
    observed_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id is required")
        if self.remaining is not None and self.remaining < 0:
            raise ValueError("remaining must be non-negative")
        if self.limit is not None and self.limit < 0:
            raise ValueError("limit must be non-negative")
        if self.limit is not None and self.remaining is not None and self.remaining > self.limit:
            raise ValueError("remaining cannot exceed limit")
        if self.reset_at is not None and self.reset_at.tzinfo is None:
            raise ValueError("reset_at must be timezone-aware")
        if self.observed_at is not None and self.observed_at.tzinfo is None:
            raise ValueError("observed_at must be timezone-aware")


class ProviderQuotaTracker:
    def __init__(self) -> None:
        self._records: dict[str, ProviderQuota] = {}

    def status(self, provider_id: str, *, now: datetime | None = None) -> ProviderQuota:
        current = self._records.get(provider_id, ProviderQuota(provider_id=provider_id))
        current_time = now or datetime.now(timezone.utc)
        if current.exhausted and current.reset_at is not None and current_time >= current.reset_at:
            return ProviderQuota(
                provider_id=provider_id,
                remaining=None,
                limit=current.limit,
                reset_at=current.reset_at,
                exhausted=False,
                observed_at=current_time,
            )
        return current

    def update(
        self,
        provider_id: str,
        *,
        remaining: int | None,
        limit: int | None = None,
        reset_at: datetime | None = None,
        now: datetime | None = None,
    ) -> ProviderQuota:
        exhausted = remaining == 0
        record = ProviderQuota(
            provider_id=provider_id,
            remaining=remaining,
            limit=limit,
            reset_at=reset_at,
            exhausted=exhausted,
            observed_at=now or datetime.now(timezone.utc),
        )
        self._records[provider_id] = record
        return record

    def available_for_routing(self, provider_id: str, *, now: datetime | None = None) -> bool:
        return not self.status(provider_id, now=now).exhausted
