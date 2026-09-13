import unittest

from agent.core.decision_aggregator import DecisionAggregator


class DecisionAggregatorProviderSetContractTests(unittest.TestCase):
    def setUp(self):
        self.aggregator = DecisionAggregator()

    @staticmethod
    def _result(request_id, provider):
        return {
            "provider": provider,
            "request_id": request_id,
            "success": True,
            "result": "answer",
            "actions": [],
        }

    def test_mismatched_provider_list_fails_closed(self):
        request_id = "provider-set-mismatch"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "providers": ["provider_a", "provider_b"],
            "results": [self._result(request_id, "provider_a")],
        })

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "Provider list does not match provider results",
        )

    def test_duplicate_provider_list_fails_closed(self):
        request_id = "provider-set-duplicate"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "providers": ["provider_a", "provider_a"],
            "results": [self._result(request_id, "provider_a")],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider list")

    def test_matching_provider_list_is_accepted(self):
        request_id = "provider-set-valid"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "providers": ["provider_a", "provider_b"],
            "results": [
                self._result(request_id, "provider_a"),
                {
                    **self._result(request_id, "provider_b"),
                    "result": "different answer",
                },
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["successful_provider_count"], 2)
        self.assertEqual(result["selected_provider"], "provider_a")


if __name__ == "__main__":
    unittest.main()
