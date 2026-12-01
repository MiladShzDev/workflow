import asyncio
import unittest

from agent.execution.provider_bridge import ProviderBridge
from agent.execution.provider_output_contract import (
    ProviderOutputContract,
    resolve_provider_output_contract,
)
from agent.router.provider_registry import init_registry


class _Provider:
    name = "contract-test"

    def __init__(self, response: str, name: str = "contract-test"):
        self.response = response
        self.name = name
        self.last_prompt = ""

    def status(self):
        return {"connected": True}

    async def send(self, prompt, request_id):
        self.last_prompt = prompt
        begin, end = ProviderBridge._response_markers(request_id)
        return {
            "success": True,
            "provider": self.name,
            "request_id": request_id,
            "response": f"{begin}\n{self.response}\n{end}",
        }


class _Manager:
    def __init__(self, provider):
        self.providers = {provider.name: provider}

    def get(self, name):
        return self.providers.get(name)


class ProviderOutputContractTests(unittest.TestCase):
    def test_resolves_explicit_json_only_request(self):
        contract = resolve_provider_output_contract(
            "Return only valid JSON describing the result."
        )
        self.assertEqual(contract.format, "json")

    def test_resolves_python_source_request(self):
        contract = resolve_provider_output_contract(
            "Write a Python function that adds two numbers."
        )
        self.assertEqual(contract.format, "python")

    def test_python_source_takes_precedence_when_program_emits_json(self):
        contract = resolve_provider_output_contract(
            "Write a Python script that returns JSON to stdout."
        )
        self.assertEqual(contract.format, "python")

    def test_ambiguous_request_keeps_text_contract(self):
        contract = resolve_provider_output_contract(
            "Explain how Python handles JSON values."
        )
        self.assertEqual(contract.format, "text")

    def test_json_contract_accepts_valid_json_and_strips_outer_fence(self):
        contract = ProviderOutputContract(format="json")
        self.assertEqual(
            contract.normalize_and_validate('```json\n{"ok": true}\n```'),
            '{"ok": true}',
        )

    def test_json_contract_rejects_duplicate_object_keys(self):
        contract = ProviderOutputContract(format="json")
        self.assertIsNone(
            contract.normalize_and_validate('{"ok": true, "ok": false}')
        )

    def test_json_contract_rejects_non_standard_numeric_constants(self):
        contract = ProviderOutputContract(format="json")
        self.assertIsNone(contract.normalize_and_validate('{"value": NaN}'))

    def test_explanation_of_json_format_is_not_treated_as_json_output(self):
        contract = resolve_provider_output_contract(
            "Explain the JSON format and when it is useful."
        )
        self.assertEqual(contract.format, "text")

    def test_resolves_explicit_csv_and_xml_only_for_cloud_webview_providers(self):
        self.assertEqual(
            resolve_provider_output_contract(
                "Return only CSV with two columns.", "chatgpt_web"
            ).format,
            "csv",
        )
        self.assertEqual(
            resolve_provider_output_contract(
                "Return only valid XML.", "claude"
            ).format,
            "xml",
        )
        self.assertEqual(
            resolve_provider_output_contract(
                "Return only CSV with two columns.", "local-model"
            ).format,
            "text",
        )

    def test_csv_contract_accepts_rectangular_csv_and_strips_bom_and_fence(self):
        contract = ProviderOutputContract(format="csv")
        self.assertEqual(
            contract.normalize_and_validate("\u0060\u0060\u0060csv\n\ufeffname,score\nAda,10\n\u0060\u0060\u0060"),
            "name,score\nAda,10",
        )

    def test_csv_contract_rejects_ragged_rows_and_malformed_quotes(self):
        contract = ProviderOutputContract(format="csv")
        self.assertIsNone(contract.normalize_and_validate("name,score\nAda"))
        self.assertIsNone(contract.normalize_and_validate('name,score\n"Ada,10'))

    def test_xml_contract_accepts_well_formed_document(self):
        contract = ProviderOutputContract(format="xml")
        self.assertEqual(
            contract.normalize_and_validate("<root><item id='1'>ok</item></root>"),
            "<root><item id='1'>ok</item></root>",
        )

    def test_xml_contract_rejects_malformed_document_and_entity_declarations(self):
        contract = ProviderOutputContract(format="xml")
        self.assertIsNone(contract.normalize_and_validate("<root><item></root>"))
        self.assertIsNone(
            contract.normalize_and_validate(
                '<!DOCTYPE root [<!ENTITY x "unsafe">]><root>&x;</root>'
            )
        )

    def test_xml_contract_rejects_surrounding_prose(self):
        contract = ProviderOutputContract(format="xml")
        self.assertIsNone(
            contract.normalize_and_validate("Here is the XML: <root />")
        )


    def test_json_contract_rejects_surrounding_prose(self):
        contract = ProviderOutputContract(format="json")
        self.assertIsNone(
            contract.normalize_and_validate('Here is the JSON: {"ok": true}')
        )

    def test_json_contract_rejects_python_fence(self):
        contract = ProviderOutputContract(format="json")
        self.assertIsNone(
            contract.normalize_and_validate(
                '```python\n{"ok": true}\n```'
            )
        )

    def test_python_contract_accepts_source_and_strips_outer_fence(self):
        contract = ProviderOutputContract(format="python")
        self.assertEqual(
            contract.normalize_and_validate(
                "```python\ndef add(a, b):\n    return a + b\n```"
            ),
            "def add(a, b):\n    return a + b",
        )

    def test_python_contract_rejects_explanatory_prose(self):
        contract = ProviderOutputContract(format="python")
        self.assertIsNone(
            contract.normalize_and_validate(
                "Here is the function:\ndef add(a, b):\n    return a + b"
            )
        )

    def test_response_bridge_rejects_invalid_json_contract(self):
        provider = _Provider('The answer is {"ok": true}')
        init_registry(_Manager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                provider.name,
                "Return only valid JSON with an ok field.",
                "request-invalid-json-contract",
            )
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_output_contract_violation")
        self.assertEqual(result["result"], "")
        self.assertIn("OUTPUT_FORMAT: JSON", provider.last_prompt)

    def test_response_bridge_returns_valid_csv_artifact(self):
        provider = _Provider("name,score\nAda,10", name="chatgpt_web")
        init_registry(_Manager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                provider.name,
                "Return only CSV with name and score columns.",
                "request-valid-csv-contract",
            )
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "name,score\nAda,10")
        self.assertIn("OUTPUT_FORMAT: CSV", provider.last_prompt)

    def test_response_bridge_keeps_non_cloud_csv_requests_on_text_fallback(self):
        provider = _Provider("Here is the CSV: name,score\\nAda,10")
        init_registry(_Manager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                provider.name,
                "Return only CSV with name and score columns.",
                "request-non-cloud-csv-fallback",
            )
        )
        self.assertTrue(result["success"])
        self.assertIn("Here is the CSV:", result["result"])
        self.assertNotIn("OUTPUT_FORMAT: CSV", provider.last_prompt)

    def test_response_bridge_rejects_invalid_xml_artifact(self):
        provider = _Provider("Here is XML: <root>", name="gemini_web")
        init_registry(_Manager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                provider.name,
                "Return only valid XML.",
                "request-invalid-xml-contract",
            )
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_output_contract_violation")
        self.assertEqual(result["result"], "")
        self.assertIn("OUTPUT_FORMAT: XML", provider.last_prompt)

    def test_response_bridge_returns_valid_python_source_without_fence(self):
        provider = _Provider(
            "```python\ndef add(a, b):\n    return a + b\n```"
        )
        init_registry(_Manager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                provider.name,
                "Write a Python function that adds two numbers.",
                "request-valid-python-contract",
            )
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "def add(a, b):\n    return a + b")
        self.assertIn("OUTPUT_FORMAT: PYTHON_SOURCE", provider.last_prompt)


if __name__ == "__main__":
    unittest.main()
