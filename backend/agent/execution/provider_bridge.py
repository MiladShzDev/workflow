from agent.router.provider_registry import get_provider
from agent.events.event_manager import event_manager


class ProviderBridge:


    async def execute(
        self,
        provider_name: str,
        prompt: str,
        request_id: str,
    ):

        provider = get_provider(
            provider_name
        )


        if provider is None:

            result = {
                "success": False,
                "reason": "Provider not found",
                "provider": provider_name,
            }


            await event_manager.publish(
                {
                    "type": "provider_error",
                    "request_id": request_id,
                    "provider": provider_name,
                    "result": result,
                }
            )


            return result



        await event_manager.publish(
            {
                "type": "provider_started",
                "request_id": request_id,
                "provider": provider_name,
            }
        )

        result = await provider.send(
            prompt,
            request_id,
        )



        await event_manager.publish(
            {
                "type": "provider_response",
                "request_id": request_id,
                "provider": provider_name,
                "result": result,
            }
        )


        return {
            "success": True,
            "provider": provider_name,
            "result": result,
        }