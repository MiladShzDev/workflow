from agent.router.provider_registry import get_provider


class ProviderBridge:


    async def execute(
        self,
        provider_name: str,
        prompt: str,
    ):

        provider = get_provider(
            provider_name
        )

        if provider is None:
            return {
                "success": False,
                "reason": "Provider not found",
                "provider": provider_name,
            }


        result = await provider.send(
            prompt
        )


        return {
            "success": True,
            "provider": provider_name,
            "result": result,
        }
