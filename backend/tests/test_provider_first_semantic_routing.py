from __future__ import annotations

import hashlib
import json
import unittest

from agent.domain.intelligence import IntelligenceDecisionKind
from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationBoundary,
)
from agent.semantic.nlu import (
    ExistingProviderLanguageInterpreter,
    NaturalLanguageIntentResolver,
)


class _SemanticProvider:
    def __init__(self, intent_class: str):
        self.intent_class = intent_class
        self.calls = []

    async def classify(self, *, text: str, request_id: str):
        self.calls.append((text, request_id))
        token = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:20]
        payload = {
            "schema_version": "1",
            "language": "en",
            "confidence": 0.99,
            "intent_class": self.intent_class,
            "evidence": ["Intent is represented by the provider semantic envelope."],
            "goal": "classification only",
            "entities": {},
            "requirements": [],
            "constraints": {},
            "operations": [],
        }
        marked_response = (
            f"MYAGENT_SEMANTIC_BEGIN_{token}\n"
            f"{json.dumps(payload)}\n"
            f"MYAGENT_SEMANTIC_END_{token}"
        )
        return {
            "success": True,
            "request_id": request_id,
            "provider": "test-provider",
            "response": marked_response,
        }

    async def interpret(self, *, text: str, request_id: str):
        raise AssertionError("CHAT/QUESTION classification must not request an operation graph")


class ProviderFirstSemanticRoutingTests(unittest.IsolatedAsyncioTestCase):
    def test_classification_marker_extraction_accepts_markdown_fences_only(self):
        request_id = "fenced-classifier-response"
        begin, end = ExistingProviderLanguageInterpreter._response_markers(
            request_id
        )
        payload = json.dumps(
            {
                "intent_class": "CHAT",
                "confidence": 0.99,
                "language": "en",
                "evidence": ["A greeting is a conversational request."],
            }
        )
        response = "\n".join(
            (
                "```text",
                begin,
                "```json",
                payload,
                "```",
                end,
                "```",
            )
        )
        self.assertEqual(
            ExistingProviderLanguageInterpreter._extract_marked_response(
                response, request_id
            ),
            payload,
        )
        prose_response = "\n".join(
            ("Here is the result:", begin, payload, end)
        )
        self.assertIsNone(
            ExistingProviderLanguageInterpreter._extract_marked_response(
                prose_response, request_id
            )
        )
        wrong_request_response = "\n".join((begin, payload, end))
        self.assertIsNone(
            ExistingProviderLanguageInterpreter._extract_marked_response(
                wrong_request_response, "different-request"
            )
        )

    async def test_classifier_failure_exposes_only_safe_reason_code(self):
        class _RejectedClassifier:
            async def classify(self, *, text: str, request_id: str):
                return {
                    "success": False,
                    "request_id": request_id,
                    "reason": "classification_markers_missing",
                    "response": "",
                }

        resolver = NaturalLanguageIntentResolver(_RejectedClassifier())
        with self.assertRaisesRegex(
            ValueError, "classification_markers_missing"
        ):
            await resolver.classify_async("say hello", "rejected-classifier")

    async def test_chat_and_question_are_provider_classified_without_workspace_actions(self):
        for prompt, intent_class in (
            ("say hello", "CHAT"),
            ("what is the best product of OpenAI?", "QUESTION"),
        ):
            with self.subTest(prompt=prompt):
                provider = _SemanticProvider(intent_class)
                boundary = ApplicationIntentIntegrationBoundary(
                    semantic_resolver=NaturalLanguageIntentResolver(provider)
                )

                result = await boundary.evaluate_async(
                    request_id=f"provider-first-{intent_class.lower()}",
                    task=prompt,
                )

                self.assertFalse(result.handled)
                self.assertIsNone(result.decision)
                self.assertIsNone(result.execution_intent)
                self.assertEqual(result.resolved_intent.phase25_kind, intent_class)
                self.assertEqual(len(provider.calls), 1)
                self.assertEqual(provider.calls[0][0], prompt)

    async def test_chat_response_cannot_smuggle_workspace_operations(self):
        class _MisclassifyingProvider:
            async def interpret(self, *, text: str, request_id: str):
                return {
                    "schema_version": "1",
                    "language": "en",
                    "confidence": 0.99,
                    "intent_class": "QUESTION",
                    "evidence": ["The user asks a product question."],
                    "goal": "Recommend an OpenAI product.",
                    "entities": {},
                    "requirements": [],
                    "constraints": {},
                    "operations": [
                        {
                            "kind": "create_file",
                            "parameters": {
                                "path": "DIL.useState",
                                "content": "unexpected answer artifact",
                            },
                        }
                    ],
                }

        resolved = await NaturalLanguageIntentResolver(
            _MisclassifyingProvider()
        ).resolve_async("what is the best product of OpenAI?", "no-implicit-write")

        self.assertEqual(resolved.phase25_kind, "QUESTION")
        self.assertEqual(resolved.operations, ())
        self.assertNotEqual(resolved.kind, "create_file")

    async def test_invalid_provider_semantics_fail_closed_before_execution(self):
        class _InvalidProvider:
            async def interpret(self, *, text: str, request_id: str):
                return {"intent_class": "UNKNOWN", "confidence": 1.0}

        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_InvalidProvider())
        )
        result = await boundary.evaluate_async(
            request_id="provider-first-invalid",
            task="say hello",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)
        self.assertIsNone(result.execution_intent)
        self.assertIsNotNone(result.decision)
        self.assertIn("admission failed", result.decision.reason.lower())


if __name__ == "__main__":
    unittest.main()
