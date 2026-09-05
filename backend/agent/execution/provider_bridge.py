from typing import Any

from agent.actions.extractor import ActionExtractor
from agent.events.event_manager import event_manager
from agent.response_parser import ResponseParser
from agent.router.provider_registry import get_provider


class ProviderBridge:

    async def execute(
        self,
        provider_name: str,
        prompt: str,
        request_id: str,
    ) -> dict[str, Any]:

        provider = get_provider(provider_name)

        if provider is None:
            result = {
                "success": False,
                "provider": provider_name,
                "reason": "Provider not found",
                "result": "",
                "actions": [],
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

        if not provider.status().get("connected", False):
            result = {
                "success": False,
                "provider": provider_name,
                "reason": "Provider not connected",
                "result": "",
                "actions": [],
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

        try:
            raw_result = await provider.send(
                prompt,
                request_id,
            )

            parsed_result = ResponseParser.parse(
                raw_result
            )

            actions = ActionExtractor.extract(
                parsed_result["text"]
            )

            result = {
                "success": True,
                "provider": provider_name,
                "result": parsed_result["text"],
                "actions": [
                    {
                        "name": action.name,
                        "parameters": action.parameters,
                    }
                    for action in actions
                ],
                "metadata": parsed_result["metadata"],
                "raw": raw_result,
            }

            await event_manager.publish(
                {
                    "type": "provider_response",
                    "request_id": request_id,
                    "provider": provider_name,
                    "result": result,
                }
            )

            return result

        except Exception as exc:
            result = {
                "success": False,
                "provider": provider_name,
                "reason": str(exc),
                "result": "",
                "actions": [],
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