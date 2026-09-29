import unittest

from agent.domain.generic_intent import (
    GenericIntentKind,
    GenericIntentRequest,
    GenericIntentResolution,
    GenericIntentResolver,
)
from agent.semantic.nlu import NaturalLanguageIntentResolver


class _Classifier:
    def __init__(self, resolution):
        self.resolution = resolution

    async def classify(self, *, request):
        return self.resolution


class _SemanticInterpreter:
    def __init__(self, payload):
        self.payload = payload

    async def interpret(self, *, text, request_id):
        return self.payload


class GenericIntentResolutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_five_canonical_kinds_are_admitted(self):
        for kind in GenericIntentKind:
            confidence = 1.0 if kind is not GenericIntentKind.AMBIGUOUS else 0.0
            project_candidate = "alpha" if kind is GenericIntentKind.PROJECT else None
            evidence = ("semantic_goal",) if kind is not GenericIntentKind.AMBIGUOUS else ()
            resolution = GenericIntentResolution(
                request_id="r-1",
                intent_kind=kind,
                confidence=confidence,
                evidence=evidence,
                classifier_id="test",
                normalized_objective="objective",
                project_candidate=project_candidate,
            )
            self.assertEqual(resolution.intent_kind, kind)

    async def test_classifier_admits_all_five_kinds_through_resolver(self):
        for kind in GenericIntentKind:
            confidence = 1.0 if kind is not GenericIntentKind.AMBIGUOUS else 0.0
            project_candidate = "alpha" if kind is GenericIntentKind.PROJECT else None
            evidence = ("goal",) if kind is not GenericIntentKind.AMBIGUOUS else ()
            resolution = GenericIntentResolution(
                request_id="r-1",
                intent_kind=kind,
                confidence=confidence,
                evidence=evidence,
                classifier_id="test",
                normalized_objective="objective",
                project_candidate=project_candidate,
            )
            resolver = GenericIntentResolver(classifier=_Classifier(resolution))
            result = await resolver.resolve(
                request=GenericIntentRequest(request_id="r-1", text="arbitrary domain request")
            )
            self.assertEqual(result.intent_kind, kind)

    async def test_malformed_classifier_output_is_rejected(self):
        resolver = GenericIntentResolver(classifier=_Classifier({"intent_kind": "PROJECT"}))
        with self.assertRaises(ValueError):
            await resolver.resolve(
                request=GenericIntentRequest(request_id="r-1", text="build anything")
            )


    async def test_provider_backed_semantic_resolution_admits_all_five_kinds(self):
        payloads = {
            "PROJECT": {
                "language": "en",
                "confidence": 0.95,
                "intent_kind": "PROJECT",
                "goal": "Build a language learning product",
                "entities": {"project_name": "language-learning"},
                "requirements": ["user accounts"],
                "constraints": {},
                "operations": [],
            },
            "TASK": {
                "language": "en",
                "confidence": 0.95,
                "intent_kind": "TASK",
                "goal": "Update one configuration file",
                "entities": {},
                "requirements": [],
                "constraints": {},
                "operations": [{"kind": "write_file", "parameters": {}}],
            },
            "CHAT": {
                "language": "en",
                "confidence": 0.95,
                "intent_kind": "CHAT",
                "goal": "Discuss the project",
                "entities": {},
                "requirements": [],
                "constraints": {},
                "operations": [],
            },
            "QUESTION": {
                "language": "en",
                "confidence": 0.95,
                "intent_kind": "QUESTION",
                "goal": "Explain the deployment model",
                "entities": {},
                "requirements": [],
                "constraints": {},
                "operations": [],
            },
            "AMBIGUOUS": {
                "language": "en",
                "confidence": 0.0,
                "intent_kind": "AMBIGUOUS",
                "goal": "Build something",
                "entities": {},
                "requirements": [],
                "constraints": {},
                "operations": [],
            },
        }
        for expected, payload in payloads.items():
            semantic_resolver = NaturalLanguageIntentResolver(
                interpreter=_SemanticInterpreter(payload)
            )
            resolver = GenericIntentResolver(semantic_resolver=semantic_resolver)
            result = await resolver.resolve(
                request=GenericIntentRequest(
                    request_id="r-1",
                    text="arbitrary request",
                )
            )
            self.assertEqual(result.intent_kind.value, expected)

    async def test_unprefixed_project_request_with_create_file_operation_is_project(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "goal": "create a generic software project that produces an acceptance file",
            "entities": {
                "project_type": "generic software project",
                "file": {
                    "path": "phase25_acceptance.txt",
                    "content": "PHASE25-GENERIC-DESKTOP-ACCEPTANCE",
                },
            },
            "requirements": ["produce phase25_acceptance.txt"],
            "constraints": {"workspace": "current workspace"},
            "operations": [
                {
                    "kind": "create_file",
                    "parameters": {
                        "path": "phase25_acceptance.txt",
                        "content": "PHASE25-GENERIC-DESKTOP-ACCEPTANCE",
                    },
                }
            ],
        }
        semantic_resolver = NaturalLanguageIntentResolver(
            interpreter=_SemanticInterpreter(payload)
        )
        resolver = GenericIntentResolver(semantic_resolver=semantic_resolver)
        result = await resolver.resolve(
            request=GenericIntentRequest(
                request_id="r-project-file",
                text=(
                    "Create a generic software project that produces a file named "
                    "phase25_acceptance.txt in the current workspace."
                ),
            )
        )
        self.assertEqual(result.intent_kind, GenericIntentKind.PROJECT)
        self.assertGreaterEqual(result.confidence, 0.70)
        self.assertIn("request_project_signal", result.evidence)
        self.assertTrue(result.project_candidate)

    async def test_plain_create_file_request_remains_task(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "goal": "create a file",
            "entities": {"file_name": "example.txt"},
            "requirements": [],
            "constraints": {},
            "operations": [
                {
                    "kind": "create_file",
                    "parameters": {
                        "path": "example.txt",
                        "content": "hello",
                    },
                }
            ],
        }
        semantic_resolver = NaturalLanguageIntentResolver(
            interpreter=_SemanticInterpreter(payload)
        )
        resolver = GenericIntentResolver(semantic_resolver=semantic_resolver)
        result = await resolver.resolve(
            request=GenericIntentRequest(
                request_id="r-task-file",
                text="Create a file named example.txt containing hello.",
            )
        )
        self.assertEqual(result.intent_kind, GenericIntentKind.TASK)

    async def test_provider_backed_malformed_payload_fails_closed(self):
        semantic_resolver = NaturalLanguageIntentResolver(
            interpreter=_SemanticInterpreter({"intent_kind": "NOT_A_CANONICAL_KIND"})
        )
        resolver = GenericIntentResolver(semantic_resolver=semantic_resolver)
        with self.assertRaises(ValueError):
            await resolver.resolve(
                request=GenericIntentRequest(request_id="r-1", text="arbitrary request")
            )

    async def test_provider_low_confidence_project_fails_closed_to_ambiguous(self):
        payload = {
            "language": "en",
            "confidence": 0.69,
            "intent_kind": "PROJECT",
            "goal": "Build a research tool",
            "entities": {"project_name": "research-tool"},
            "requirements": [],
            "constraints": {},
            "operations": [],
        }
        semantic_resolver = NaturalLanguageIntentResolver(
            interpreter=_SemanticInterpreter(payload)
        )
        resolver = GenericIntentResolver(semantic_resolver=semantic_resolver)
        result = await resolver.resolve(
            request=GenericIntentRequest(
                request_id="r-1",
                text="Create a research tool for a new domain",
            )
        )
        self.assertEqual(result.intent_kind, GenericIntentKind.AMBIGUOUS)
        self.assertEqual(result.confidence, 0.0)

    async def test_provider_project_admission_is_domain_neutral(self):
        payload = {
            "language": "en",
            "confidence": 0.91,
            "intent_kind": "PROJECT",
            "goal": "Build a marine logistics simulator",
            "entities": {"project_name": "marine-logistics"},
            "requirements": ["route planning"],
            "constraints": {},
            "operations": [],
        }
        semantic_resolver = NaturalLanguageIntentResolver(
            interpreter=_SemanticInterpreter(payload)
        )
        resolver = GenericIntentResolver(semantic_resolver=semantic_resolver)
        result = await resolver.resolve(
            request=GenericIntentRequest(
                request_id="r-1",
                text="Build a marine logistics simulator",
            )
        )
        self.assertEqual(result.intent_kind, GenericIntentKind.PROJECT)
        self.assertEqual(result.project_candidate, "marine-logistics")

    async def test_low_confidence_project_fails_closed(self):
        classifier = _Classifier(
            GenericIntentResolution.__new__(GenericIntentResolution)
        )
        # Constructing an invalid PROJECT must itself fail closed.
        with self.assertRaises(ValueError):
            GenericIntentResolution(
                request_id="r-1",
                intent_kind=GenericIntentKind.PROJECT,
                confidence=0.69,
                evidence=("goal",),
                classifier_id="test",
                normalized_objective="build something",
                project_candidate="alpha",
            )

    async def test_classifier_cannot_change_request_identity(self):
        resolution = GenericIntentResolution(
            request_id="other",
            intent_kind=GenericIntentKind.TASK,
            confidence=1.0,
            evidence=("operation",),
            classifier_id="test",
            normalized_objective="run task",
        )
        resolver = GenericIntentResolver(classifier=_Classifier(resolution))
        with self.assertRaises(ValueError):
            await resolver.resolve(
                request=GenericIntentRequest(
                    request_id="r-1",
                    text="do this task",
                )
            )

    async def test_explicit_project_prefix_is_compatible(self):
        resolution = await GenericIntentResolver().resolve(
            request=GenericIntentRequest(
                request_id="r-1",
                text="project: Build a language-learning app",
            )
        )
        self.assertEqual(resolution.intent_kind, GenericIntentKind.PROJECT)
        self.assertEqual(resolution.confidence, 1.0)
        self.assertEqual(resolution.classifier_id, "explicit-prefix")

    async def test_explicit_mission_prefix_maps_to_project(self):
        resolution = await GenericIntentResolver().resolve(
            request=GenericIntentRequest(
                request_id="r-1",
                text="mission: Build a research dashboard",
            )
        )
        self.assertEqual(resolution.intent_kind, GenericIntentKind.PROJECT)

    async def test_classifier_result_is_revalidated(self):
        resolution = GenericIntentResolution(
            request_id="r-1",
            intent_kind=GenericIntentKind.PROJECT,
            confidence=1.0,
            evidence=("goal",),
            classifier_id="test",
            normalized_objective="build app",
            project_candidate="alpha",
        )
        resolver = GenericIntentResolver(classifier=_Classifier(resolution))
        result = await resolver.resolve(
            request=GenericIntentRequest(request_id="r-1", text="build app")
        )
        self.assertEqual(result.project_candidate, "alpha")


if __name__ == "__main__":
    unittest.main()
