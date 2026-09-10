import asyncio
from typing import Any


class MultiProviderExecutor:
    """Execute independent provider calls without executing provider actions."""

    def __init__(self, bridge, max_concurrency: int = 2):
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1")

        self.bridge = bridge
        self.max_concurrency = max_concurrency

    async def execute(
        self,
        providers: list[str],
        prompt: str,
        request_id: str,
    ) -> dict[str, Any]:
        unique_providers = list(dict.fromkeys(providers))
        if not unique_providers:
            return {
                "success": False,
                "request_id": request_id,
                "providers": [],
                "results": [],
                "reason": "No providers supplied",
            }

        semaphore = asyncio.Semaphore(self.max_concurrency)

        async def run_provider(provider: str) -> dict[str, Any]:
            async with semaphore:
                try:
                    result = await self.bridge.execute(
                        provider,
                        prompt,
                        request_id,
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    return {
                        "success": False,
                        "provider": provider,
                        "reason": str(exc),
                        "result": "",
                        "actions": [],
                    }

                if not isinstance(result, dict):
                    return {
                        "success": False,
                        "provider": provider,
                        "reason": "Invalid provider result",
                        "result": "",
                        "actions": [],
                    }

                normalized = dict(result)
                normalized["provider"] = provider
                normalized["request_id"] = request_id
                return normalized

        results = await asyncio.gather(
            *(run_provider(provider) for provider in unique_providers)
        )

        return {
            "success": any(
                result.get("success", False)
                for result in results
            ),
            "request_id": request_id,
            "providers": unique_providers,
            "results": results,
        }
