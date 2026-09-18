from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum


class ProviderHealthState(StrEnum):
    ACTIVE = "active"
    DEGRADED = "degraded"
    RATE_LIMITED = "rate_limited"
    COOLDOWN = "cooldown"
    AUTH_REQUIRED = "auth_required"
    UNAVAILABLE = "unavailable"
    DISABLED = "disabled"


class ProviderFailureKind(StrEnum):
    QUOTA = "quota"
    RATE_LIMIT = "rate_limit"
    AUTHENTICATION = "authentication"
    NETWORK = "network"
    INTERNAL = "internal"
    INVALID_REQUEST = "invalid_request"


@dataclass(frozen=True, slots=True)
class ProviderHealth:
    provider_id: str
    state: ProviderHealthState = ProviderHealthState.ACTIVE
    consecutive_failures: int = 0
    total_failures: int = 0
    cooldown_until: datetime | None = None
    probe_required: bool = False
    last_failure: ProviderFailureKind | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id is required")
        if self.consecutive_failures < 0 or self.total_failures < 0:
            raise ValueError("failure counts must be non-negative")
        if self.cooldown_until is not None and self.cooldown_until.tzinfo is None:
            raise ValueError("cooldown_until must be timezone-aware")
        if self.updated_at is not None and self.updated_at.tzinfo is None:
            raise ValueError("updated_at must be timezone-aware")


class ProviderHealthTracker:
    def __init__(self, *, default_cooldown_seconds: int = 300) -> None:
        if default_cooldown_seconds < 1:
            raise ValueError("default_cooldown_seconds must be positive")
        self._default_cooldown = default_cooldown_seconds
        self._records: dict[str, ProviderHealth] = {}

    def status(self, provider_id: str, *, now: datetime | None = None) -> ProviderHealth:
        current = self._records.get(provider_id, ProviderHealth(provider_id=provider_id))
        current_time = now or datetime.now(timezone.utc)
        if current.state == ProviderHealthState.RATE_LIMITED:
            if current.cooldown_until is None or current_time < current.cooldown_until:
                return current
            return ProviderHealth(
                provider_id=provider_id,
                state=ProviderHealthState.COOLDOWN,
                consecutive_failures=current.consecutive_failures,
                total_failures=current.total_failures,
                cooldown_until=current.cooldown_until,
                probe_required=True,
                last_failure=current.last_failure,
                updated_at=current_time,
            )
        return current

    def record_failure(
        self,
        provider_id: str,
        kind: ProviderFailureKind,
        *,
        now: datetime | None = None,
        cooldown_seconds: int | None = None,
    ) -> ProviderHealth:
        current_time = now or datetime.now(timezone.utc)
        current = self.status(provider_id, now=current_time)
        total = current.total_failures + 1
        consecutive = current.consecutive_failures + 1

        if kind in {ProviderFailureKind.QUOTA, ProviderFailureKind.RATE_LIMIT}:
            seconds = self._default_cooldown if cooldown_seconds is None else cooldown_seconds
            if seconds < 1:
                raise ValueError("cooldown_seconds must be positive")
            state = ProviderHealthState.RATE_LIMITED
            cooldown_until = current_time + timedelta(seconds=seconds)
            probe_required = True
        elif kind == ProviderFailureKind.AUTHENTICATION:
            state = ProviderHealthState.AUTH_REQUIRED
            cooldown_until = None
            probe_required = False
        elif kind in {ProviderFailureKind.NETWORK, ProviderFailureKind.INTERNAL}:
            state = ProviderHealthState.DEGRADED
            cooldown_until = None
            probe_required = False
        else:
            state = ProviderHealthState.DEGRADED
            cooldown_until = None
            probe_required = False

        record = ProviderHealth(
            provider_id=provider_id,
            state=state,
            consecutive_failures=consecutive,
            total_failures=total,
            cooldown_until=cooldown_until,
            probe_required=probe_required,
            last_failure=kind,
            updated_at=current_time,
        )
        self._records[provider_id] = record
        return record

    def mark_disabled(self, provider_id: str, *, now: datetime | None = None) -> ProviderHealth:
        record = ProviderHealth(
            provider_id=provider_id,
            state=ProviderHealthState.DISABLED,
            updated_at=now or datetime.now(timezone.utc),
        )
        self._records[provider_id] = record
        return record

    def mark_unavailable(self, provider_id: str, *, now: datetime | None = None) -> ProviderHealth:
        record = ProviderHealth(
            provider_id=provider_id,
            state=ProviderHealthState.UNAVAILABLE,
            updated_at=now or datetime.now(timezone.utc),
        )
        self._records[provider_id] = record
        return record

    def record_probe(
        self,
        provider_id: str,
        *,
        success: bool,
        now: datetime | None = None,
    ) -> ProviderHealth:
        current_time = now or datetime.now(timezone.utc)
        current = self.status(provider_id, now=current_time)
        if current.state != ProviderHealthState.COOLDOWN and not current.probe_required:
            raise ValueError("probe is only required after cooldown/rate limit")

        if success:
            record = ProviderHealth(
                provider_id=provider_id,
                state=ProviderHealthState.ACTIVE,
                consecutive_failures=0,
                total_failures=current.total_failures,
                updated_at=current_time,
            )
        else:
            record = ProviderHealth(
                provider_id=provider_id,
                state=ProviderHealthState.COOLDOWN,
                consecutive_failures=current.consecutive_failures,
                total_failures=current.total_failures,
                cooldown_until=current.cooldown_until,
                probe_required=True,
                last_failure=current.last_failure,
                updated_at=current_time,
            )
        self._records[provider_id] = record
        return record

    def mark_authenticated(self, provider_id: str, *, now: datetime | None = None) -> ProviderHealth:
        current = self.status(provider_id, now=now)
        if current.state != ProviderHealthState.AUTH_REQUIRED:
            raise ValueError("provider is not waiting for authentication")
        record = ProviderHealth(
            provider_id=provider_id,
            state=ProviderHealthState.ACTIVE,
            consecutive_failures=0,
            total_failures=current.total_failures,
            updated_at=now or datetime.now(timezone.utc),
        )
        self._records[provider_id] = record
        return record

    def record_success(self, provider_id: str, *, now: datetime | None = None) -> ProviderHealth:
        current = self.status(provider_id, now=now)
        if current.state in {
            ProviderHealthState.DISABLED,
            ProviderHealthState.AUTH_REQUIRED,
            ProviderHealthState.RATE_LIMITED,
            ProviderHealthState.COOLDOWN,
        }:
            raise ValueError("provider requires explicit lifecycle transition")
        record = ProviderHealth(
            provider_id=provider_id,
            state=ProviderHealthState.ACTIVE,
            consecutive_failures=0,
            total_failures=current.total_failures,
            updated_at=now or datetime.now(timezone.utc),
        )
        self._records[provider_id] = record
        return record

    def available_for_routing(self, provider_id: str, *, now: datetime | None = None) -> bool:
        return self.status(provider_id, now=now).state in {
            ProviderHealthState.ACTIVE,
            ProviderHealthState.DEGRADED,
        }
