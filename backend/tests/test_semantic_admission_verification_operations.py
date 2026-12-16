from __future__ import annotations

import unittest

from agent.semantic.nlu import NaturalLanguageIntentResolver


class SemanticAdmissionVerificationOperationTests(unittest.TestCase):
    def test_cloud_semantic_payload_canonicalizer_is_removed(self):
        resolver = NaturalLanguageIntentResolver()
        self.assertFalse(hasattr(resolver, "_canonicalize"))
        self.assertFalse(hasattr(resolver, "_interpreter"))

    def test_local_resolver_only_admits_explicit_literal_file_content(self):
        resolved = NaturalLanguageIntentResolver().resolve(
            'create a file named acceptance_probe.txt containing "MYAGENT_ACCEPTANCE_OK"'
        )

        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.operations[0]["kind"], "create_file")
        self.assertEqual(
            resolved.operations[0]["parameters"],
            {
                "path": "acceptance_probe.txt",
                "content": "MYAGENT_ACCEPTANCE_OK",
            },
        )


if __name__ == "__main__":
    unittest.main()
