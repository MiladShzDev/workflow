import copy
import unittest

from agent.computer_use.provider_tool_contract import (
    MAX_TOOL_ARGUMENT_BYTES,
    ProviderToolCall,
    ProviderToolContractError,
    ProviderToolResult,
)


class ProviderToolContractTests(unittest.TestCase):
    def setUp(self):
        self.call_payload = {
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "discover_applications",
            "arguments": {"include_hidden": False, "limit": 20},
            "idempotency_key": "tool-call-1",
        }
        self.result_payload = {
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "status": "succeeded",
            "result": {"applications": []},
            "evidence_refs": ["e" * 32],
            "operation_id": None,
            "retryable": False,
            "requires_reconciliation": False,
        }

    def test_tool_call_is_canonical_and_returns_defensive_copies(self):
        payload = copy.deepcopy(self.call_payload)
        call = ProviderToolCall.from_untrusted(payload)
        self.assertEqual(call.to_dict(), payload)
        self.assertEqual(
            list(call.to_dict()),
            [
                "arguments", "idempotency_key", "iteration_id",
                "provider_interaction_id", "schema_version", "session_id",
                "tool_call_id", "tool_name",
            ],
        )
        returned = call.to_dict()
        returned["arguments"]["limit"] = 1
        self.assertEqual(call.to_dict()["arguments"]["limit"], 20)

    def test_tool_call_rejects_missing_extra_or_unsupported_fields(self):
        for mutate in (
            lambda value: value.pop("arguments"),
            lambda value: value.update({"untrusted": True}),
            lambda value: value.update({"schema_version": "2.0"}),
        ):
            payload = copy.deepcopy(self.call_payload)
            mutate(payload)
            with self.subTest(payload=payload), self.assertRaises(ProviderToolContractError):
                ProviderToolCall.from_untrusted(payload)

    def test_tool_call_rejects_invalid_identity_tool_name_and_idempotency(self):
        invalid = (
            {"session_id": "A" * 32},
            {"iteration_id": "not-an-id"},
            {"provider_interaction_id": "f" * 31},
            {"tool_call_id": "../" + "a" * 29},
            {"tool_name": "DiscoverApplications"},
            {"tool_name": "discover applications"},
            {"idempotency_key": "bad key"},
        )
        for override in invalid:
            payload = copy.deepcopy(self.call_payload)
            payload.update(override)
            with self.subTest(override=override), self.assertRaises(ProviderToolContractError):
                ProviderToolCall.from_untrusted(payload)

    def test_tool_call_rejects_non_json_arguments_and_non_finite_numbers(self):
        for arguments in (
            {"callable": lambda: None},
            {"not_finite": float("nan")},
            {1: "non-string key"},
        ):
            payload = copy.deepcopy(self.call_payload)
            payload["arguments"] = arguments
            with self.subTest(arguments=arguments), self.assertRaises(ProviderToolContractError):
                ProviderToolCall.from_untrusted(payload)

    def test_tool_call_rejects_oversized_arguments(self):
        payload = copy.deepcopy(self.call_payload)
        payload["arguments"] = {"content": "x" * MAX_TOOL_ARGUMENT_BYTES}
        with self.assertRaises(ProviderToolContractError):
            ProviderToolCall.from_untrusted(payload)

    def test_tool_result_accepts_a_matching_success_envelope(self):
        call = ProviderToolCall.from_untrusted(self.call_payload)
        result = ProviderToolResult.from_untrusted(self.result_payload)
        result.assert_correlates_with(call)
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.to_dict(), self.result_payload)

    def test_tool_result_rejects_cross_session_iteration_interaction_or_call(self):
        call = ProviderToolCall.from_untrusted(self.call_payload)
        for field in (
            "session_id", "iteration_id", "provider_interaction_id", "tool_call_id",
        ):
            payload = copy.deepcopy(self.result_payload)
            payload[field] = "f" * 32
            result = ProviderToolResult.from_untrusted(payload)
            with self.subTest(field=field), self.assertRaises(ProviderToolContractError):
                result.assert_correlates_with(call)

    def test_unknown_tool_result_is_non_retryable_and_requires_reconciliation(self):
        payload = copy.deepcopy(self.result_payload)
        payload.update({
            "status": "unknown",
            "retryable": False,
            "requires_reconciliation": True,
        })
        result = ProviderToolResult.from_untrusted(payload)
        self.assertEqual(result.status, "unknown")
        self.assertTrue(result.requires_reconciliation)
        self.assertFalse(result.retryable)

    def test_unknown_tool_result_cannot_be_retried_or_skip_reconciliation(self):
        invalid = (
            {"retryable": True, "requires_reconciliation": True},
            {"retryable": False, "requires_reconciliation": False},
        )
        for override in invalid:
            payload = copy.deepcopy(self.result_payload)
            payload.update({"status": "unknown", **override})
            with self.subTest(override=override), self.assertRaises(ProviderToolContractError):
                ProviderToolResult.from_untrusted(payload)

    def test_succeeded_and_rejected_results_cannot_claim_retry_or_reconciliation(self):
        for status in ("succeeded", "rejected"):
            for override in (
                {"retryable": True},
                {"requires_reconciliation": True},
            ):
                payload = copy.deepcopy(self.result_payload)
                payload.update({"status": status, **override})
                with self.subTest(status=status, override=override), self.assertRaises(ProviderToolContractError):
                    ProviderToolResult.from_untrusted(payload)

    def test_tool_result_rejects_invalid_refs_flags_status_and_extra_fields(self):
        invalid = (
            {"evidence_refs": ["not-opaque"]},
            {"evidence_refs": ["e" * 32, "e" * 32]},
            {"operation_id": "not-opaque"},
            {"retryable": 1},
            {"status": []},
            {"status": "pending"},
            {"unexpected": "field"},
        )
        for override in invalid:
            payload = copy.deepcopy(self.result_payload)
            payload.update(override)
            with self.subTest(override=override), self.assertRaises(ProviderToolContractError):
                ProviderToolResult.from_untrusted(payload)


if __name__ == "__main__":
    unittest.main()
