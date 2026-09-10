from typing import Any

from agent.actions.protocol import ActionProtocol
from agent.events.event_manager import event_manager
from agent.router.provider_registry import get_provider
from agent.response.pipeline import ResponsePipeline


class ProviderBridge:

    def __init__(self):
        self.response_pipeline = ResponsePipeline()

    async def execute(
        self,
        provider_name: str,
        prompt: str,
        request_id: str,
    ) -> dict[str, Any]:

        provider = get_provider(
            provider_name
        )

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

        if not provider.status().get(
            "connected",
            False,
        ):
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

            pipeline_result = (
                self.response_pipeline.process(
                    raw_result
                )
            )

            structured_response = (
                pipeline_result["response"]
            )

            raw_actions = pipeline_result["actions"]
            normalized_actions = ActionProtocol.normalize_many_strict(
                raw_actions
            )

            actions = [
                {
                    "name": action.name,
                    "parameters": action.parameters,
                }
                for action in normalized_actions
            ]

            text = (
                structured_response.explanation.strip()
            )

            if not text and not actions:
                result = {
                    "success": False,
                    "provider": provider_name,
                    "reason": (
                        "Provider returned "
                        "an empty response"
                    ),
                    "result": "",
                    "actions": [],
                    "metadata": (
                        structured_response.metadata
                    ),
                    "raw": raw_result,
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

            result = {
                "success": True,
                "provider": provider_name,
                "result": text,
                "actions": actions,
                "semantic": (
                    pipeline_result["intent"].to_dict()
                ),
                "metadata": (
                    structured_response.metadata
                ),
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
