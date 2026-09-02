from datetime import datetime, timedelta


class ProviderHealth:


    def __init__(self):
        self._limits = {}
        self._errors = {}


    def mark_rate_limit(
        self,
        provider: str,
        minutes: int = 30,
    ):

        self._limits[provider] = (
            datetime.utcnow()
            +
            timedelta(minutes=minutes)
        )


    def available(
        self,
        provider: str,
    ) -> bool:

        limit = self._limits.get(provider)

        if limit is None:
            return True


        if datetime.utcnow() >= limit:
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
            )
        }