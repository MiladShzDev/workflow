import unittest

from agent.core.decision_aggregator import DecisionAggregator


class DecisionAggregatorTests(unittest.TestCase):

    def setUp(self):
        self.aggregator = DecisionAggregator()

    def test_majority_result_is_selected(self):
        result = self.aggregator.aggregate({
            "request_id": "request-1",
            "results": [
                {"provider": "a", "success": True, "result": "Same answer", "actions": []},
                {"provider": "b", "success": True, "result": "  same   answer ", "actions": []},
                {"provider": "c", "success": True, "result": "Different answer", "actions": []},
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["contract_version"], 1)
        self.assertEqual(result["selected_provider"], "a")
        self.assertTrue(result["consensus"])
        self.assertFalse(result["no_consensus"])
        self.assertEqual(result["support"], 2)
        self.assertEqual(result["result"], "Same answer")
        self.assertEqual(result["selection"]["strategy"], "majority_support_then_input_order")

    def test_no_consensus_is_explicit_and_tie_uses_input_order(self):
        result = self.aggregator.aggregate({
            "request_id": "request-no-consensus",
            "results": [
                {"provider": "first", "success": True, "result": "alpha", "actions": []},
                {"provider": "second", "success": True, "result": "beta", "actions": []},
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["selected_provider"], "first")
        self.assertFalse(result["consensus"])
        self.assertTrue(result["no_consensus"])
        self.assertEqual(result["support"], 1)
        self.assertEqual(result["successful_provider_count"], 2)
        self.assertEqual(result["selection"]["no_consensus"], True)

    def test_failed_provider_is_excluded_and_partial_failure_is_explicit(self):
        result = self.aggregator.aggregate({
            "request_id": "request-2",
            "results": [
                {"provider": "a", "success": False, "result": "Same answer", "reason": "timeout", "actions": []},
                {"provider": "b", "success": True, "result": "Valid answer", "actions": []},
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["selected_provider"], "b")
        self.assertEqual(result["support"], 1)
        self.assertEqual(result["successful_provider_count"], 1)
        self.assertEqual(result["failed_provider_count"], 1)
        self.assertTrue(result["partial_failure"])
        self.assertEqual(result["failed_providers"], ["a"])

    def test_no_successful_provider_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-3",
            "results": [
                {"provider": "a", "success": False, "result": "", "reason": "timeout", "actions": []},
                {"provider": "b", "success": False, "result": "", "reason": "disconnected", "actions": []},
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["contract_version"], 1)
        self.assertIsNone(result["selected_provider"])
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["provider_count"], 2)
        self.assertEqual(result["failed_provider_count"], 2)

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
                    "actions": [{"name": "create_file", "parameters": {"path": "other"}}],
                },
            ],
        })

        self.assertEqual(
            result["actions"],
            [{"name": "create_file"}],
        )
        self.assertEqual(result["support"], 2)
        self.assertEqual(len(result["candidate_results"]), 2)
        self.assertEqual(result["candidate_results"][1]["provider"], "b")

    def test_invalid_results_fail_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-5",
            "results": "invalid",
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider results")
        self.assertEqual(result["actions"], [])

    def test_successful_result_with_invalid_provider_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-invalid-provider",
            "results": [
                {"provider": "", "success": True, "result": "answer", "actions": []},
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_successful_result_with_non_list_actions_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-invalid-actions",
            "results": [
                {"provider": "a", "success": True, "result": "answer", "actions": {}},
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_successful_result_with_non_string_result_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-invalid-result-type",
            "results": [
                {"provider": "a", "success": True, "result": {"answer": "value"}, "actions": []},
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_result_with_non_boolean_success_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-invalid-success",
            "results": [
                {"provider": "a", "success": "true", "result": "answer", "actions": []},
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_result_with_missing_success_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-missing-success",
            "results": [
                {"provider": "a", "result": "answer", "actions": []},
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])


if __name__ == "__main__":
    unittest.main()
