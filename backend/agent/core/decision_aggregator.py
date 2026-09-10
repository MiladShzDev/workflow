from collections import Counter
from typing import Any


class DecisionAggregator:
    """Select one deterministic provider result without executing actions."""

    CONTRACT_VERSION = 1

    def aggregate(
        self,
        execution: dict[str, Any],
    ) -> dict[str, Any]:
        request_id = execution.get("request_id")
        results = execution.get("results")

        if not isinstance(results, list):
            return self._failure(request_id, "Invalid provider results")

        successful = [
            item
            for item in results
            if isinstance(item, dict) and item.get("success") is True
        ]
        failed = [
            item
            for item in results
            if isinstance(item, dict) and item.get("success") is not True
        ]

        if not successful:
            return self._failure(
                request_id,
                "No successful provider result",
                provider_count=len(results),
                failed_provider_count=len(failed),
            )

        groups: dict[str, list[dict[str, Any]]] = {}
        order: list[str] = []
        for item in successful:
            key = self._canonical_text(item.get("result", ""))
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(item)

        counts = Counter({key: len(groups[key]) for key in groups})
        winner_key = max(order, key=lambda key: counts[key])
        winner = groups[winner_key][0]
        support = counts[winner_key]
        successful_count = len(successful)
        consensus = support > 1
        no_consensus = successful_count > 1 and not consensus

        candidate_results = [self._candidate(item) for item in successful]
        failed_providers = [item.get("provider") for item in failed]
        providers = [item.get("provider") for item in successful]

        return {
            "contract_version": self.CONTRACT_VERSION,
            "success": True,
            "request_id": request_id,
            "selected_provider": winner.get("provider"),
            "consensus": consensus,
            "no_consensus": no_consensus,
            "support": support,
            "successful_provider_count": successful_count,
            "failed_provider_count": len(failed),
            "partial_failure": bool(successful and failed),
            "result": winner.get("result", ""),
            "actions": list(winner.get("actions", [])),
            "metadata": winner.get("metadata", {}),
            "raw": winner.get("raw"),
            "semantic": winner.get("semantic"),
            "providers": providers,
            "failed_providers": failed_providers,
            "candidate_results": candidate_results,
            "selection": {
                "strategy": "majority_support_then_input_order",
                "winner_support": support,
                "successful_provider_count": successful_count,
                "consensus": consensus,
                "no_consensus": no_consensus,
            },
        }

    @staticmethod
    def _candidate(item: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": item.get("provider"),
            "success": True,
            "result": item.get("result", ""),
            "actions": list(item.get("actions", [])),
            "metadata": item.get("metadata", {}),
            "raw": item.get("raw"),
            "semantic": item.get("semantic"),
        }

    @staticmethod
    def _canonical_text(value: Any) -> str:
        if not isinstance(value, str):
            return ""
        return " ".join(value.split()).casefold()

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
                "strategy": "majority_support_then_input_order",
                "winner_support": 0,
                "successful_provider_count": 0,
                "consensus": False,
                "no_consensus": False,
            },
            "reason": reason,
            "provider_count": provider_count,
        }
