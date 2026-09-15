import json
from dataclasses import fields, is_dataclass
from typing import Any


class DecisionAggregator:
    """Select one deterministic provider result without executing actions."""

    CONTRACT_VERSION = 1

    def aggregate(
        self,
        execution: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(execution, dict):
            return self._failure(None, "Invalid provider execution")

        request_id = execution.get("request_id")
        providers = execution.get("providers")
        results = execution.get("results")

        if not isinstance(request_id, str) or not request_id.strip():
            return self._failure(request_id, "Invalid request identity")

        if not isinstance(results, list):
            return self._failure(request_id, "Invalid provider results")

        result_providers: list[str] = []
        provider_names: set[str] = set()
        successful: list[dict[str, Any]] = []
        failed: list[dict[str, Any]] = []
        duplicate_provider = False

        # Validate and classify in one pass.  The validation pass must finish
        # before duplicate detection so malformed entries keep their existing
        # fail-closed precedence over duplicate-provider errors.
        for item in results:
            if not self._is_valid_result(item, request_id):
                return self._failure(
                    request_id,
                    "Invalid provider result entry",
                    provider_count=len(results),
                )

            provider = item["provider"]
            result_providers.append(provider)
            if provider in provider_names:
                duplicate_provider = True
            else:
                provider_names.add(provider)

            if item["success"] is True:
                successful.append(item)
            else:
                failed.append(item)

        if duplicate_provider:
            return self._failure(
                request_id,
                "Duplicate provider result",
                provider_count=len(results),
            )

        if providers is not None:
            if not self._is_valid_provider_list(providers):
                return self._failure(request_id, "Invalid provider list")
            if provider_names != set(providers):
                return self._failure(
                    request_id,
                    "Provider list does not match provider results",
                    provider_count=len(results),
                )

        if not successful:
            return self._failure(
                request_id,
                "No successful provider result",
                provider_count=len(results),
                failed_provider_count=len(failed),
            )

        groups: dict[str, list[dict[str, Any]]] = {}
        order: list[str] = []
        try:
            for item in successful:
                key = self._execution_plan_key(item["result"], item["actions"])
                group = groups.get(key)
                if group is None:
                    group = []
                    groups[key] = group
                    order.append(key)
                group.append(item)
        except (TypeError, ValueError):
            return self._failure(
                request_id,
                "Invalid executable action plan",
                provider_count=len(results),
                failed_provider_count=len(failed),
            )

        winner_key = order[0]
        winner_support = len(groups[winner_key])
        for key in order[1:]:
            support = len(groups[key])
            if support > winner_support:
                winner_key = key
                winner_support = support

        winner = groups[winner_key][0]
        support = winner_support
        successful_count = len(successful)
        consensus = support > 1
        no_consensus = successful_count > 1 and not consensus

        if no_consensus and any(item["actions"] for item in successful):
            return self._failure(
                request_id,
                "No executable action consensus",
                provider_count=len(results),
                failed_provider_count=len(failed),
            )

        candidate_results = [self._candidate(item) for item in successful]
        failed_providers = [item["provider"] for item in failed]
        successful_providers = [item["provider"] for item in successful]

        return {
            "contract_version": self.CONTRACT_VERSION,
            "success": True,
            "request_id": request_id,
            "selected_provider": winner["provider"],
            "consensus": consensus,
            "no_consensus": no_consensus,
            "support": support,
            "successful_provider_count": successful_count,
            "failed_provider_count": len(failed),
            "partial_failure": bool(successful and failed),
            "result": winner["result"],
            "actions": list(winner["actions"]),
            "metadata": winner.get("metadata", {}),
            "raw": winner.get("raw"),
            "semantic": winner.get("semantic"),
            "providers": successful_providers,
            "failed_providers": failed_providers,
            "candidate_results": candidate_results,
            "selection": {
                "strategy": "majority_executable_plan_then_input_order",
                "winner_support": support,
                "successful_provider_count": successful_count,
                "consensus": consensus,
                "no_consensus": no_consensus,
            },
        }

    @staticmethod
    def _execution_plan_key(result: str, actions: list[Any]) -> str:
        return json.dumps(
            {
                "result": " ".join(result.split()).casefold(),
                "actions": actions,
            },
            default=DecisionAggregator._json_default,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @staticmethod
    def _json_default(value: Any) -> Any:
        if is_dataclass(value):
            return {
                field.name: getattr(value, field.name)
                for field in fields(value)
            }
        raise TypeError(f"Unsupported executable action value: {type(value).__name__}")

    @staticmethod
    def _is_valid_provider_list(providers: Any) -> bool:
        return (
            isinstance(providers, list)
            and bool(providers)
            and all(
                isinstance(provider, str) and bool(provider.strip())
                for provider in providers
            )
            and len(providers) == len(set(providers))
        )

    @staticmethod
    def _is_valid_result(item: Any, request_id: str) -> bool:
        if not isinstance(item, dict):
            return False
        provider = item.get("provider")
        returned_request_id = item.get("request_id")
        success = item.get("success")
        result = item.get("result")
        actions = item.get("actions")
        return (
            isinstance(provider, str)
            and bool(provider.strip())
            and isinstance(returned_request_id, str)
            and returned_request_id == request_id
            and isinstance(success, bool)
            and isinstance(result, str)
            and isinstance(actions, list)
        )

    @staticmethod
    def _candidate(item: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": item["provider"],
            "success": True,
            "result": item["result"],
            "actions": list(item["actions"]),
            "metadata": item.get("metadata", {}),
            "raw": item.get("raw"),
            "semantic": item.get("semantic"),
        }

    @classmethod
    def _failure(
        cls,
        request_id: str | None,
        reason: str,
        provider_count: int = 0,
        failed_provider_count: int = 0,
    ) -> dict[str, Any]:
        return {
            "contract_version": cls.CONTRACT_VERSION,
            "success": False,
            "request_id": request_id,
            "selected_provider": None,
            "consensus": False,
            "no_consensus": False,
            "support": 0,
            "successful_provider_count": 0,
            "failed_provider_count": failed_provider_count,
            "partial_failure": False,
            "result": "",
            "actions": [],
            "providers": [],
            "failed_providers": [],
            "candidate_results": [],
            "selection": {
                "strategy": "majority_executable_plan_then_input_order",
                "winner_support": 0,
                "successful_provider_count": 0,
                "consensus": False,
                "no_consensus": False,
            },
            "reason": reason,
            "provider_count": provider_count,
        }
