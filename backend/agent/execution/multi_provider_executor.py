import asyncio
from typing import Any


class MultiProviderExecutor:
    """Execute independent provider calls without executing provider actions."""

    def __init__(
        self,
        bridge,
        max_concurrency: int = 2,
        provider_timeout: float | None = None,
    ):
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1")
        if provider_timeout is not None and provider_timeout <= 0:
            raise ValueError("provider_timeout must be > 0 when provided")

        self.bridge = bridge
        self.max_concurrency = max_concurrency
        self.provider_timeout = provider_timeout

    async def execute(
        self,
        providers: list[str],
        prompt: str,
        request_id: str,
    ) -> dict[str, Any]:
        if not isinstance(providers, list):
            return self._invalid_input(request_id, "Providers must be a list")

        if any(
            not isinstance(provider, str) or not provider.strip()
            for provider in providers
        ):
            return self._invalid_input(
                request_id,
                "Providers must contain only non-empty strings",
            )

        if not isinstance(prompt, str):
            return self._invalid_input(request_id, "Prompt must be a string")

        if not isinstance(request_id, str) or not request_id.strip():
            return self._invalid_input(request_id, "Request ID must be a non-empty string")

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
                    if self.provider_timeout is None:
                        result = await self.bridge.execute(
                            provider,
                            prompt,
                            request_id,
                        )
                    else:
                        result = await asyncio.wait_for(
                            self.bridge.execute(
                                provider,
                                prompt,
                                request_id,
                            ),
                            timeout=self.provider_timeout,
                        )
                except asyncio.TimeoutError:
                    return {
                        "success": False,
                        "provider": provider,
                        "request_id": request_id,
                        "reason": "Provider execution timed out",
                        "result": "",
                        "actions": [],
                    }
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    return {
                        "success": False,
                        "provider": provider,
                        "request_id": request_id,
                        "reason": str(exc),
                        "result": "",
                        "actions": [],
                    }

                if not self._is_valid_result(result):
                    return {
                        "success": False,
                        "provider": provider,
                        "request_id": request_id,
                        "reason": "Invalid provider result",
                        "result": "",
                        "actions": [],
                    }

                if result["provider"] != provider:
                    return {
                        "success": False,
                        "provider": provider,
                        "request_id": request_id,
                        "reason": "Provider identity mismatch",
                        "result": "",
                        "actions": [],
                    }

                if result["request_id"] != request_id:
                    return {
                        "success": False,
                        "provider": provider,
                        "request_id": request_id,
                        "reason": "Request identity mismatch",
                        "result": "",
                        "actions": [],
                    }

                return dict(result)

        # The overwhelmingly common single-provider path does not need task
        # creation or gather scheduling overhead. Directly awaiting the
        # provider also preserves cancellation propagation without an
        # intermediate task lifecycle.
        if len(unique_providers) == 1:
            results = [await run_provider(unique_providers[0])]
        else:
            tasks = [
                asyncio.create_task(run_provider(provider))
                for provider in unique_providers
            ]

            try:
                results = await asyncio.gather(*tasks)
            except asyncio.CancelledError:
                for task in tasks:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                raise

        return {
            "success": any(
                result.get("success") is True
                for result in results
            ),
            "request_id": request_id,
            "providers": unique_providers,
            "results": results,
        }

    @staticmethod
    def _invalid_input(request_id: Any, reason: str) -> dict[str, Any]:
        return {
            "success": False,
            "request_id": request_id,
            "providers": [],
            "results": [],
            "reason": reason,
        }

    @staticmethod
    def _is_valid_result(result: Any) -> bool:
        if not isinstance(result, dict):
            return False

        provider = result.get("provider")
        request_id = result.get("request_id")
        success = result.get("success")
        response = result.get("result")
        actions = result.get("actions")

        return (
            isinstance(provider, str)
            and bool(provider.strip())
            and isinstance(request_id, str)
            and bool(request_id.strip())
            and isinstance(success, bool)
            and isinstance(response, str)
            and isinstance(actions, list)
        )
