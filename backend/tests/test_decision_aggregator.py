import unittest

from agent.core.decision_aggregator import DecisionAggregator


class DecisionAggregatorTests(unittest.TestCase):

    def setUp(self):
        self.aggregator = DecisionAggregator()

    def test_majority_result_is_selected(self):
        result = self.aggregator.aggregate({
            "request_id": "request-1",
            "results": [
                {"provider": "a", "success": True, "result": "Same answer"},
                {"provider": "b", "success": True, "result": "  same   answer "},
                {"provider": "c", "success": True, "result": "Different answer"},
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["selected_provider"], "a")
        self.assertTrue(result["consensus"])
        self.assertEqual(result["support"], 2)
        self.assertEqual(result["result"], "Same answer")

    def test_failed_provider_is_excluded(self):
        result = self.aggregator.aggregate({
            "request_id": "request-2",
            "results": [
                {"provider": "a", "success": False, "result": "Same answer"},
                {"provider": "b", "success": True, "result": "Valid answer"},
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["selected_provider"], "b")
        self.assertEqual(result["support"], 1)
        self.assertEqual(result["successful_provider_count"], 1)

    def test_no_successful_provider_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-3",
            "results": [
                {"provider": "a", "success": False, "result": ""},
                {"provider": "b", "success": False, "result": ""},
            ],
        })

        self.assertFalse(result["success"])
        self.assertIsNone(result["selected_provider"])
        self.assertEqual(result["actions"], [])

    def test_selected_actions_are_not_merged(self):
        result = self.aggregator.aggregate({
            "request_id": "request-4",
            "results": [
                {
                    "provider": "a",
                    "success": True,
                    "result": "same",
                    "actions": [{"name": "create_file"}],
                },
                {
                    "provider": "b",
                    "success": True,
                    "result": "same",
                    "actions": [{"name": "create_file"}],
                },
            ],
        })

        self.assertEqual(
            result["actions"],
            [{"name": "create_file"}],
        )
        self.assertEqual(result["support"], 2)

    def test_invalid_results_fail_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-5",
            "results": "invalid",
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider results")


if __name__ == "__main__":
    unittest.main()
