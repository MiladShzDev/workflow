from datetime import datetime, timedelta, timezone


class ProviderHealth:

    def __init__(
        self,
        cooldown_minutes: int = 30,
    ):
        self.cooldown_minutes = cooldown_minutes
        self._limits = {}
        self._errors = {}

    def mark_rate_limit(
        self,
        provider: str,
        minutes: int | None = None,
    ):
        cooldown = (
            self.cooldown_minutes
            if minutes is None
            else minutes
        )

        self._limits[provider] = (
            datetime.now(timezone.utc)
            + timedelta(minutes=cooldown)
        )

    def mark_error(
        self,
        provider: str,
    ):
        self._errors[provider] = (
            self._errors.get(provider, 0) + 1
        )

    def clear(
        self,
        provider: str,
    ):
        self._limits.pop(
            provider,
            None,
        )
        self._errors.pop(
            provider,
            None,
        )

    def available(
        self,
        provider: str,
    ) -> bool:
        limit = self._limits.get(provider)

        if limit is None:
            return True

        if datetime.now(timezone.utc) >= limit:
            del self._limits[provider]
            return True

        return False

    def status(
        self,
        provider: str,
    ):
        return {
            "provider": provider,
            "available": self.available(provider),
            "rate_limit_until": str(
                self._limits.get(provider)
            ),
            "error_count": self._errors.get(
                provider,
                0,
            ),
        }
