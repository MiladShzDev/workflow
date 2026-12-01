from __future__ import annotations

import unittest

from agent.semantic.nlu import NaturalLanguageIntentResolver


class SemanticAdmissionVerificationOperationTests(unittest.TestCase):
    def test_canonicalizer_accepts_bounded_file_verification_graph(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "TASK",
            "evidence": ["explicit file creation and read-back requirements"],
            "goal": "Create and verify acceptance files",
            "entities": {},
            "requirements": ["Create both files and verify their exact content"],
            "constraints": {},
            "operations": [
                {"kind": "create_file", "parameters": {"path": "first.txt", "content": "first"}, "constraints": {}, "depends_on": []},
                {"kind": "read_file", "parameters": {"path": "first.txt"}, "constraints": {}, "depends_on": [0]},
                {"kind": "verify_file_content", "parameters": {"path": "first.txt", "expected_content": "first"}, "constraints": {}, "depends_on": [1]},
            ],
        }

        resolved = NaturalLanguageIntentResolver()._canonicalize(payload)

        self.assertIsNotNone(resolved)
        self.assertEqual(
            [item["kind"] for item in resolved.operations],
            ["create_file", "read_file", "verify_file_content"],
        )
        self.assertEqual(resolved.operations[1]["parameters"]["depends_on"], ["0"])

    def test_canonicalizer_rejects_boolean_and_negative_dependency_indexes(self):
        for invalid_dependency in (True, -1):
            with self.subTest(invalid_dependency=invalid_dependency):
                payload = {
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
                }
                self.assertIsNone(NaturalLanguageIntentResolver()._canonicalize(payload))


if __name__ == "__main__":
    unittest.main()
