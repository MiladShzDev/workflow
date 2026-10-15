from __future__ import annotations

import unittest

from agent.semantic.nlu import NaturalLanguageIntentResolver


class _Interpreter:
    def __init__(self, payload):
        self.payload = payload

    async def interpret(self, *, text: str, request_id: str):
        return self.payload


class SemanticAdmissionVerificationOperationTests(unittest.IsolatedAsyncioTestCase):
    async def test_accepts_file_create_read_verify_visibility_and_report_graph(self):
        operations = [
            {"kind": "create_directory", "parameters": {"path": "Batch25Acceptance"}, "constraints": {}, "depends_on": []},
            {"kind": "create_file", "parameters": {"path": "Batch25Acceptance/README.md", "content": "Batch 25.7 acceptance artifact."}, "constraints": {}, "depends_on": ["0"]},
            {"kind": "create_file", "parameters": {"path": "Batch25Acceptance/acceptance.txt", "content": "PROJECT_E2E_OK"}, "constraints": {}, "depends_on": ["0"]},
            {"kind": "read_file", "parameters": {"path": "Batch25Acceptance/README.md"}, "constraints": {}, "depends_on": ["1"]},
            {"kind": "read_file", "parameters": {"path": "Batch25Acceptance/acceptance.txt"}, "constraints": {}, "depends_on": ["2"]},
            {"kind": "verify_file_content", "parameters": {"path": "Batch25Acceptance/README.md", "expected_content": "Batch 25.7 acceptance artifact."}, "constraints": {}, "depends_on": ["3"]},
            {"kind": "verify_file_content", "parameters": {"path": "Batch25Acceptance/acceptance.txt", "expected_content": "PROJECT_E2E_OK"}, "constraints": {}, "depends_on": ["4"]},
            {"kind": "verify_workspace_ui_visibility", "parameters": {"path": "Batch25Acceptance"}, "constraints": {}, "depends_on": ["1", "2"]},
            {"kind": "report_operation_results", "parameters": {"operation_indexes": list(range(8)), "only_report_verified_results": True}, "constraints": {}, "depends_on": ["5", "6", "7"]},
        ]
        payload = {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "TASK",
            "evidence": ["explicit file creation and read-back requirements"],
            "goal": "Create and verify the Batch25Acceptance directory and its two files",
            "entities": {},
            "requirements": ["Create both files and verify their exact content"],
            "constraints": {},
            "operations": operations,
        }

        resolved = await NaturalLanguageIntentResolver(
            _Interpreter(payload)
        ).resolve_async("Create and verify acceptance files", "semantic-admission-acceptance-graph")

        self.assertEqual([item["kind"] for item in resolved.operations], [
            "create_directory", "create_file", "create_file", "read_file",
            "read_file", "verify_file_content", "verify_file_content",
            "verify_workspace_ui_visibility", "report_operation_results",
        ])

    async def test_normalizes_non_negative_integer_dependency_indexes(self):
        payload = {
            "success": True,
            "request_id": "numeric-dependency-test",
            "response": {
                "language": "en",
                "confidence": 1.0,
                "intent_class": "TASK",
                "evidence": ["explicit dependency graph"],
                "goal": "Create and verify files",
                "entities": {},
                "requirements": ["Create files and verify exact content"],
                "constraints": {},
                "operations": [
                    {
                        "kind": "create_file",
                        "parameters": {"path": "first.txt", "content": "first"},
                        "constraints": {},
                        "depends_on": [],
                    },
                    {
                        "kind": "read_file",
                        "parameters": {"path": "first.txt"},
                        "constraints": {},
                        "depends_on": [0],
                    },
                ],
            },
        }

        resolved = await NaturalLanguageIntentResolver(
            _Interpreter(payload)
        ).resolve_async("Create and read a file", "numeric-dependency-test")

        self.assertEqual(resolved.operations[1]["parameters"]["depends_on"], ["0"])

    def test_diagnostic_preserves_bounded_provider_failure_reason(self):
        payload = {
            "success": False,
            "provider": "chatgpt",
            "request_id": "webview-failure-test",
            "reason": "chatgpt_webview_javascript_unavailable",
            "response": "",
        }

        diagnostic = NaturalLanguageIntentResolver._semantic_payload_diagnostic(payload)

        self.assertEqual(diagnostic["failure"], "provider_response_unsuccessful")
        self.assertEqual(
            diagnostic["provider_failure_reason"],
            "chatgpt_webview_javascript_unavailable",
        )
        self.assertEqual(diagnostic["provider"], "chatgpt")
        self.assertNotIn("response", diagnostic)

    async def test_rejects_boolean_and_negative_dependency_indexes(self):
        for invalid_dependency in (True, -1):
            with self.subTest(invalid_dependency=invalid_dependency):
                payload = {
                    "success": True,
                    "request_id": "invalid-dependency-test",
                    "response": {
                        "language": "en",
                        "confidence": 1.0,
                        "intent_class": "TASK",
                        "evidence": ["explicit dependency graph"],
                        "goal": "Create and verify files",
                        "entities": {},
                        "requirements": ["Create files and verify exact content"],
                        "constraints": {},
                        "operations": [
                            {
                                "kind": "create_file",
                                "parameters": {"path": "sample.txt", "content": "ok"},
                                "constraints": {},
                                "depends_on": [invalid_dependency],
                            }
                        ],
                    },
                }

                diagnostic = NaturalLanguageIntentResolver._semantic_payload_diagnostic(payload)

                self.assertEqual(diagnostic["failure"], "dependency_value_invalid")


if __name__ == "__main__":
    unittest.main()
