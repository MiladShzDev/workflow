from collections import Counter
from typing import Any


class DecisionAggregator:
    """Select one deterministic provider result without executing actions."""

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

        if not successful:
            return self._failure(
                request_id,
                "No successful provider result",
            )

        groups: dict[str, list[dict[str, Any]]] = {}
        order: list[str] = []
        for item in successful:
            key = self._canonical_text(item.get("result", ""))
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(item)

        counts = Counter(
            {key: len(groups[key]) for key in groups}
        )
        winner_key = max(
            order,
            key=lambda key: counts[key],
        )
        winner = groups[winner_key][0]

        return {
            "success": True,
            "request_id": request_id,
            "selected_provider": winner.get("provider"),
            "consensus": counts[winner_key] > 1,
            "support": counts[winner_key],
            "successful_provider_count": len(successful),
            "result": winner.get("result", ""),
            "actions": list(winner.get("actions", [])),
            "metadata": winner.get("metadata", {}),
            "raw": winner.get("raw"),
            "semantic": winner.get("semantic"),
            "providers": [
                item.get("provider")
                for item in successful
            ],
            "candidate_results": successful,
        }

    @staticmethod
    def _canonical_text(value: Any) -> str:
        if not isinstance(value, str):
            return ""
        return " ".join(value.split()).casefold()

    @staticmethod
    def _failure(
        request_id: str | None,
        reason: str,
    ) -> dict[str, Any]:
        return {
            "success": False,
            "request_id": request_id,
            "selected_provider": None,
            "consensus": False,
            "support": 0,
            "successful_provider_count": 0,
            "result": "",
            "actions": [],
            "providers": [],
            "candidate_results": [],
            "reason": reason,
        }
