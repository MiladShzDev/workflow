from agent.semantic.nlu import NaturalLanguageIntentResolver


def test_semantic_payload_diagnostic_identifies_invalid_provider_json():
    payload = {
        "provider": "chatgpt",
        "request_id": "request-1",
        "success": True,
        "response": "{not-json",
    }

    diagnostic = NaturalLanguageIntentResolver._semantic_payload_diagnostic(payload)

    assert diagnostic["failure"] == "provider_response_not_valid_json"
    assert diagnostic["response_length"] == len(payload["response"])


def test_semantic_payload_diagnostic_identifies_invalid_intent_class():
    payload = {
        "provider": "chatgpt",
        "request_id": "request-2",
        "success": True,
        "response": {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "NOT_A_PHASE25_KIND",
            "evidence": ["project request"],
            "goal": "Create a project",
            "entities": {},
            "requirements": [],
            "constraints": {},
            "operations": [
                {
                    "kind": "create_file",
                    "parameters": {"path": "Batch25Acceptance/README.md", "content": "x"},
                    "constraints": {},
                    "depends_on": [],
                }
            ],
        },
    }

    diagnostic = NaturalLanguageIntentResolver._semantic_payload_diagnostic(payload)

    assert diagnostic["failure"] == "intent_class_invalid"
    assert diagnostic["intent_class"] == "NOT_A_PHASE25_KIND"
