import unittest
from dataclasses import dataclass

from agent.core.decision_aggregator import DecisionAggregator


class DecisionAggregatorTests(unittest.TestCase):

    def setUp(self):
        self.aggregator = DecisionAggregator()

    @staticmethod
    def _result(request_id, provider, success, result, actions=None, **extra):
        return {
            "provider": provider,
            "request_id": request_id,
            "success": success,
            "result": result,
            "actions": [] if actions is None else actions,
            **extra,
        }

    def test_majority_result_is_selected(self):
        request_id = "request-1"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", True, "Same answer"),
                self._result(request_id, "b", True, "  same   answer "),
                self._result(request_id, "c", True, "Different answer"),
            ],
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["contract_version"], 1)
        self.assertEqual(result["selected_provider"], "a")
        self.assertTrue(result["consensus"])
        self.assertFalse(result["no_consensus"])
        self.assertEqual(result["support"], 2)
        self.assertEqual(result["result"], "Same answer")
        self.assertEqual(
            result["selection"]["strategy"],
            "majority_executable_plan_then_input_order",
        )

    def test_no_consensus_is_explicit_and_tie_uses_input_order(self):
        request_id = "request-no-consensus"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "first", True, "alpha"),
                self._result(request_id, "second", True, "beta"),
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
        request_id = "request-2"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", False, "Same answer", reason="timeout"),
                self._result(request_id, "b", True, "Valid answer"),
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
        request_id = "request-3"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", False, "", reason="timeout"),
                self._result(request_id, "b", False, "", reason="disconnected"),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["contract_version"], 1)
        self.assertIsNone(result["selected_provider"])
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["provider_count"], 2)
        self.assertEqual(result["failed_provider_count"], 2)

    def test_divergent_actions_with_same_text_fail_closed(self):
        request_id = "request-4"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", True, "same", [{"name": "create_file"}]),
                self._result(
                    request_id,
                    "b",
                    True,
                    "same",
                    [{"name": "create_file", "parameters": {"path": "other"}}],
                ),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "No executable action consensus")
        self.assertEqual(result["actions"], [])
        self.assertIsNone(result["selected_provider"])

    def test_equivalent_action_plans_reach_consensus(self):
        request_id = "request-equivalent-actions"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(
                    request_id,
                    "a",
                    True,
                    "same",
                    [{"name": "create_file", "parameters": {"path": "a", "content": "x"}}],
                ),
                self._result(
                    request_id,
                    "b",
                    True,
                    " SAME ",
                    [{"parameters": {"content": "x", "path": "a"}, "name": "create_file"}],
                ),
            ],
        })

        self.assertTrue(result["success"])
        self.assertTrue(result["consensus"])
        self.assertEqual(result["support"], 2)
        self.assertEqual(result["selected_provider"], "a")

    def test_execution_plan_serialization_preserves_nested_dataclass_shape(self):
        @dataclass
        class Nested:
            value: str

        @dataclass
        class Payload:
            nested: Nested
            values: tuple[int, int]

        key = self.aggregator._execution_plan_key(
            "  same   answer ",
            [Payload(nested=Nested("ok"), values=(1, 2))],
        )
        self.assertIn('"nested":{"value":"ok"}', key)
        self.assertIn('"values":[1,2]', key)
        self.assertIn('"result":"same answer"', key)

    def test_invalid_results_fail_closed(self):
        result = self.aggregator.aggregate({
            "request_id": "request-5",
            "results": "invalid",
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider results")
        self.assertEqual(result["actions"], [])

    def test_successful_result_with_invalid_provider_fails_closed(self):
        request_id = "request-invalid-provider"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "", True, "answer"),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_successful_result_with_non_list_actions_fails_closed(self):
        request_id = "request-invalid-actions"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", True, "answer", actions={}),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_successful_result_with_non_string_result_fails_closed(self):
        request_id = "request-invalid-result-type"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", True, {"answer": "value"}),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_result_with_non_boolean_success_fails_closed(self):
        request_id = "request-invalid-success"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", "true", "answer"),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_result_with_missing_success_fails_closed(self):
        request_id = "request-missing-success"
        item = self._result(request_id, "a", True, "answer")
        del item["success"]
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [item],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["actions"], [])

    def test_result_with_missing_request_id_fails_closed(self):
        request_id = "request-missing-result-request-id"
        item = self._result(request_id, "a", True, "answer")
        del item["request_id"]
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [item],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")

    def test_result_with_mismatched_request_id_fails_closed(self):
        request_id = "request-expected"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result("request-other", "a", True, "answer"),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")

    def test_duplicate_provider_results_fail_closed(self):
        request_id = "request-duplicate-provider"
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", True, "same"),
                self._result(request_id, "a", True, "same"),
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Duplicate provider result")
        self.assertEqual(result["actions"], [])

    def test_malformed_entry_keeps_precedence_over_duplicate_provider(self):
        request_id = "request-validation-precedence"
        malformed = self._result(request_id, "a", True, "answer")
        malformed["actions"] = None
        result = self.aggregator.aggregate({
            "request_id": request_id,
            "results": [
                self._result(request_id, "a", True, "answer"),
                malformed,
            ],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider result entry")
        self.assertEqual(result["provider_count"], 2)

    def test_invalid_execution_object_fails_closed(self):
        result = self.aggregator.aggregate(None)

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid provider execution")

    def test_invalid_request_identity_fails_closed(self):
        result = self.aggregator.aggregate({
            "request_id": " ",
            "results": [],
        })

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Invalid request identity")


if __name__ == "__main__":
    unittest.main()
