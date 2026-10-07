import unittest
from unittest.mock import AsyncMock, patch

from agent.providers.dynamic import DynamicWebProvider
from agent.providers.models import ProviderDefinition, ProviderType


class DynamicWebProviderInteractionKindTests(unittest.IsolatedAsyncioTestCase):
    async def test_dynamic_web_provider_forwards_planning_interaction_kind(self):
        definition = ProviderDefinition(
            id="catalog-provider",
            display_name="Catalog Provider",
            provider_type=ProviderType.WEB,
            endpoint="https://example.test",
            capabilities=("reasoning",),
        )
        provider = DynamicWebProvider(definition)
        session_send = AsyncMock(return_value='{"schema_version":"1"}')

        with patch.object(provider.session, "send", session_send):
            result = await provider.send(
                "planning prompt",
                "request-1",
                interaction_kind="planning",
            )

        self.assertEqual(result, '{"schema_version":"1"}')
        session_send.assert_awaited_once_with(
            "planning prompt",
            "request-1",
            interaction_kind="planning",
        )


if __name__ == "__main__":
    unittest.main()
