from typing import Any

import httpx

from agent.actions.protocol import ActionProtocol
from agent.events.event_manager import event_manager
from agent.router.provider_registry import get_provider
from agent.response.pipeline import ResponsePipeline


class ProviderBridge:

    DESKTOP_BRIDGE_URL = "http://127.0.0.1:9876"
    CANCEL_TIMEOUT_SECONDS = 5.0

    def __init__(self):
        self.response_pipeline = ResponsePipeline()

    async def execute(
        self,
        provider_name: str,
        prompt: str,
        request_id: str,
    ) -> dict[str, Any]:

        if not isinstance(provider_name, str) or not provider_name.strip():
            return {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
                "reason": "Provider name must be a non-empty string",
                "result": "",
                "actions": [],
            }

        if not isinstance(prompt, str):
            return {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
                "reason": "Prompt must be a string",
                "result": "",
                "actions": [],
            }

        if not isinstance(request_id, str) or not request_id.strip():
            return {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
                "reason": "Request ID must be a non-empty string",
                "result": "",
                "actions": [],
            }

        provider = get_provider(provider_name)

        if provider is None:
            result = {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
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

        try:
            provider_status = provider.status()
        except Exception as exc:
            result = {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
                "reason": f"Provider status check failed: {exc}",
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

        if not isinstance(provider_status, dict):
            result = {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
                "reason": "Invalid provider status",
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

        if provider_status.get("connected") is not True:
            result = {
                "success": False,
                "provider": provider_name,
                "request_id": request_id,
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
                    "request_id": request_id,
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
                "request_id": request_id,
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
                "request_id": request_id,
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

    async def cancel(self, request_id: str) -> bool:
        """Ask the desktop bridge to stop the active WebView request."""
        if not isinstance(request_id, str) or not request_id.strip():
            return False

        try:
            async with httpx.AsyncClient(timeout=self.CANCEL_TIMEOUT_SECONDS) as client:
                response = await client.post(
                    f"{self.DESKTOP_BRIDGE_URL}/cancel",
                    json={"request_id": request_id},
                )
                if response.status_code != 200:
                    return False

                data = response.json()
                if not isinstance(data, dict):
                    return False

                return (
                    data.get("success") is True
                    and data.get("request_id") == request_id
                    and data.get("status") == "cancelled"
                )
        except Exception:
            return False
