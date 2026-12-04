from __future__ import annotations

import pytest

from agent.computer_use.provider_tool_turn import (
    ProviderToolTransportRequest,
    ProviderToolTurnError,
)


def _declaration() -> dict:
    return {
        "type": "function",
        "function": {
            "name": "observe_ui",
            "description": "Observe the current UI",
            "parameters": {
                "type": "object",
                "properties": {"window": {"type": "string"}},
            },
        },
    }


def test_transport_request_isolated_from_input_and_output_mutation() -> None:
    declaration = _declaration()
    request = ProviderToolTransportRequest(
        adapter_id="openai_chat_completions_v1",
        model_id="model-1",
        tool_declarations=(declaration,),
    )

    declaration["function"]["name"] = "mutated_input"
    first_wire = request.to_wire()
    first_wire["tool_declarations"][0]["function"]["parameters"]["properties"]["window"][
        "type"
    ] = "integer"
    exposed = request.tool_declarations
    exposed[0]["function"]["name"] = "mutated_property"

    assert request.to_wire()["tool_declarations"] == [_declaration()]


def test_transport_request_rejects_non_json_declarations() -> None:
    invalid = _declaration()
    invalid["function"]["parameters"]["unexpected"] = float("nan")

    with pytest.raises(ProviderToolTurnError):
        ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="model-1",
            tool_declarations=(invalid,),
        )

    invalid_key = _declaration()
    invalid_key["function"]["parameters"][1] = "not-json-object-key"

    with pytest.raises(ProviderToolTurnError):
        ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="model-1",
            tool_declarations=(invalid_key,),
        )


def test_transport_request_rejects_oversized_declarations() -> None:
    oversized = _declaration()
    oversized["function"]["description"] = "x" * (256 * 1024)

    with pytest.raises(ProviderToolTurnError):
        ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="model-1",
            tool_declarations=(oversized,),
        )



def test_structured_output_transport_isolated_and_requires_openai_schema_mode() -> None:
    response_format = {
        "type": "json_schema",
        "json_schema": {
            "name": "myagent_tool_intent_v1",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"intent": {"anyOf": [{
                    "type": "object",
                    "properties": {"tool_name": {"type": "string"}},
                    "required": ["tool_name"],
                    "additionalProperties": False,
                }]}},
                "required": ["intent"],
                "additionalProperties": False,
            },
        },
    }
    request = ProviderToolTransportRequest(
        adapter_id="openai_chat_completions_v1",
        model_id="model-1",
        tool_declarations=(),
        tool_call_mode="structured_output",
        response_format=response_format,
    )
    response_format["json_schema"]["name"] = "mutated"
    wire = request.to_wire()
    assert wire["response_format"]["json_schema"]["name"] == "myagent_tool_intent_v1"
    assert wire["tool_call_mode"] == "structured_output"
    assert wire["tool_declarations"] == []

    with pytest.raises(ProviderToolTurnError):
        ProviderToolTransportRequest(
            adapter_id="ollama_chat_v1",
            model_id="model-1",
            tool_declarations=(),
            tool_call_mode="structured_output",
            response_format={"type": "json_schema"},
        )

    with pytest.raises(ProviderToolTurnError):
        ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="model-1",
            tool_declarations=(_declaration(),),
            tool_call_mode="structured_output",
            response_format={"type": "json_schema"},
        )
