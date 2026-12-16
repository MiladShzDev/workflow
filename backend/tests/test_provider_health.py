import unittest
from datetime import datetime, timedelta, timezone

from agent.router.provider_health import ProviderHealth


class ProviderHealthTests(unittest.TestCase):

    def test_provider_is_available_by_default(self):
        health = ProviderHealth()

        self.assertTrue(
            health.available("chatgpt_web")
        )

    def test_rate_limited_provider_becomes_unavailable(self):
        health = ProviderHealth()

        health.mark_rate_limit(
            "chatgpt_web",
            minutes=30,
        )

        self.assertFalse(
            health.available("chatgpt_web")
        )

    def test_expired_rate_limit_recovers(self):
        health = ProviderHealth()

        health._limits["chatgpt_web"] = (
            datetime.now(timezone.utc)
            - timedelta(seconds=1)
        )

        self.assertTrue(
            health.available("chatgpt_web")
        )

    def test_error_count(self):
        health = ProviderHealth()

        health.mark_error("claude_web")
        health.mark_error("claude_web")

        status = health.status(
            "claude_web"
        )

        self.assertEqual(
            status["error_count"],
            2,
        )

    def test_clear_health(self):
        health = ProviderHealth()

        health.mark_rate_limit(
            "gemini_web",
            minutes=30,
        )
        health.mark_error(
            "gemini_web"
        )

        health.clear(
            "gemini_web"
        )

        status = health.status(
            "gemini_web"
        )

        self.assertTrue(
            status["available"]
        )
        self.assertEqual(
            status["error_count"],
            0,
        )


if __name__ == "__main__":
    unittest.main()
