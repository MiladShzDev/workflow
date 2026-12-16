from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
    ProviderToolCapabilityDeclaration,
    ProviderToolCapabilityError,
    ProviderToolCapabilityNegotiator,
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)


def object_schema():
    return {
        "type": "object",
        "properties": {"target": {"type": "string", "minLength": 1, "maxLength": 64}},
        "required": ["target"],
        "additionalProperties": False,
    }


class ProviderToolCapabilityNegotiationTests(unittest.TestCase):
    def setUp(self):
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one bounded application target",
                input_schema=object_schema(),
            ),
            ProviderToolDefinition.from_trusted(
                name="propose_operation",
                description="Propose a bounded Operation",
                input_schema=object_schema(),
            ),
        ))
        self.profile = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="api_tool_adapter",
            tool_schema_versions={
                "observe_application": "1.0",
                "propose_operation": "1.0",
            },
        )

    def declaration(self, tools):
        return ProviderToolCapabilityDeclaration.from_untrusted({
            "schema_version": "1.0",
            "tools": tools,
        })

    def test_negotiation_intersects_provider_claim_with_trusted_adapter_and_registry(self):
        result = ProviderToolCapabilityNegotiator.negotiate(
            self.profile,
            self.declaration([
                {"name": "observe_application", "schema_version": "1.0"},
                {"name": "propose_operation", "schema_version": "1.0"},
                {"name": "execute_shell", "schema_version": "1.0"},
            ]),
            self.registry,
        )
        self.assertEqual(
            result.advertised_tool_names,
            ("observe_application", "propose_operation"),
        )
        self.assertEqual(result.unsupported_tool_names, ("execute_shell",))
        self.assertEqual(result.incompatible_schema_versions, ())

    def test_provider_cannot_expand_trusted_adapter_capabilities(self):
        narrow_profile = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="api_tool_adapter",
            tool_schema_versions={"observe_application": "1.0"},
        )
        result = ProviderToolCapabilityNegotiator.negotiate(
            narrow_profile,
            self.declaration([
                {"name": "observe_application", "schema_version": "1.0"},
                {"name": "propose_operation", "schema_version": "1.0"},
            ]),
            self.registry,
        )
        self.assertEqual(result.advertised_tool_names, ("observe_application",))
        self.assertEqual(result.unsupported_tool_names, ("propose_operation",))

    def test_schema_version_mismatch_is_reported_and_not_advertised(self):
        result = ProviderToolCapabilityNegotiator.negotiate(
            self.profile,
            self.declaration([
                {"name": "observe_application", "schema_version": "2.0"},
            ]),
            self.registry,
        )
        self.assertEqual(result.advertised_tool_names, ())
        self.assertEqual(
            result.incompatible_schema_versions,
            (("observe_application", "2.0", "1.0"),),
        )

    def test_provider_claim_for_unknown_tool_is_never_advertised(self):
        result = ProviderToolCapabilityNegotiator.negotiate(
            self.profile,
            self.declaration([{"name": "run_shell", "schema_version": "1.0"}]),
            self.registry,
        )
        self.assertEqual(result.advertised_tool_names, ())
        self.assertEqual(result.unsupported_tool_names, ("run_shell",))

    def test_empty_trusted_profile_negotiates_no_tools(self):
        empty = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="api_tool_adapter",
            tool_schema_versions={},
        )
        result = ProviderToolCapabilityNegotiator.negotiate(
            empty,
            self.declaration([{"name": "observe_application", "schema_version": "1.0"}]),
            self.registry,
        )
        self.assertTrue(result.is_empty)
        self.assertEqual(result.advertised_tool_names, ())

    def test_default_empty_registry_cannot_negotiate_tools(self):
        empty_registry = ProviderToolSchemaRegistry()
        with self.assertRaises(ProviderToolCapabilityError):
            ProviderToolCapabilityNegotiator.negotiate(
                self.profile,
                self.declaration([{"name": "observe_application", "schema_version": "1.0"}]),
                empty_registry,
            )

    def test_trusted_profile_registry_schema_disagreement_fails_closed(self):
        wrong_profile = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="api_tool_adapter",
            tool_schema_versions={"observe_application": "2.0"},
        )
        with self.assertRaises(ProviderToolCapabilityError):
            ProviderToolCapabilityNegotiator.negotiate(
                wrong_profile,
                self.declaration([{"name": "observe_application", "schema_version": "2.0"}]),
                self.registry,
            )

    def test_destination_binding_rejects_provider_model_or_endpoint_mismatch(self):
        for values in (
            ("other_provider", "model-v1", "a" * 64),
            ("provider_api", "other-model", "a" * 64),
            ("provider_api", "model-v1", "b" * 64),
        ):
            with self.subTest(values=values), self.assertRaises(ProviderToolCapabilityError):
                self.profile.assert_destination(
                    provider_id=values[0],
                    model_id=values[1],
                    provider_fingerprint=values[2],
                )

    def test_exact_destination_binding_accepts_matching_identity(self):
        self.profile.assert_destination(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
        )

    def test_malformed_or_forged_declarations_fail_closed(self):
        invalid = (
            {},
            {"schema_version": "2.0", "tools": []},
            {"schema_version": "1.0", "tools": [], "provider_id": "attacker"},
            {"schema_version": "1.0", "tools": [{"name": "observe_application"}]},
            {"schema_version": "1.0", "tools": [{"name": "observe_application", "schema_version": "bad"}]},
            {"schema_version": "1.0", "tools": [
                {"name": "observe_application", "schema_version": "1.0"},
                {"name": "observe_application", "schema_version": "1.0"},
            ]},
        )
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ProviderToolCapabilityError):
                ProviderToolCapabilityDeclaration.from_untrusted(value)

    def test_trusted_profile_requires_canonical_immutable_unique_entries(self):
        invalid = (
            [("observe_application", "1.0")],
            (("observe_application", "1.0"), ("observe_application", "1.0")),
            (("propose_operation", "1.0"), ("observe_application", "1.0")),
        )
        for entries in invalid:
            with self.subTest(entries=entries), self.assertRaises(ProviderToolCapabilityError):
                TrustedProviderToolCapabilityProfile(
                    provider_id="provider_api",
                    model_id="model-v1",
                    provider_fingerprint="a" * 64,
                    adapter_id="api_tool_adapter",
                    tool_schema_versions=entries,
                )

    def test_declaration_direct_construction_cannot_bypass_validation(self):
        invalid = (
            [("observe_application", "1.0")],
            (("observe_application", "1.0"), ("observe_application", "1.0")),
            (("observe_application", "bad"),),
        )
        for entries in invalid:
            with self.subTest(entries=entries), self.assertRaises(ProviderToolCapabilityError):
                ProviderToolCapabilityDeclaration(entries)

    def test_provider_id_matches_api_length_bound_without_relaxing_adapter_ids(self):
        for provider_id in ("a" * 100, "local-gguf-" + "x" * 62):
            profile = TrustedProviderToolCapabilityProfile.from_trusted(
                provider_id=provider_id,
                model_id="model-v1",
                provider_fingerprint="a" * 64,
                adapter_id="api_tool_adapter",
                tool_schema_versions={},
            )
            self.assertEqual(profile.provider_id, provider_id)

        for provider_id in ("a" * 101, "Invalid Provider"):
            with self.subTest(provider_id=provider_id), self.assertRaises(ProviderToolCapabilityError):
                TrustedProviderToolCapabilityProfile.from_trusted(
                    provider_id=provider_id,
                    model_id="model-v1",
                    provider_fingerprint="a" * 64,
                    adapter_id="api_tool_adapter",
                    tool_schema_versions={},
                )

        with self.assertRaises(ProviderToolCapabilityError):
            TrustedProviderToolCapabilityProfile.from_trusted(
                provider_id="provider_api",
                model_id="model-v1",
                provider_fingerprint="a" * 64,
                adapter_id="a" * 65,
                tool_schema_versions={},
            )

    def test_provider_may_narrow_support_by_omitting_a_tool(self):
        result = ProviderToolCapabilityNegotiator.negotiate(
            self.profile,
            self.declaration([{"name": "observe_application", "schema_version": "1.0"}]),
            self.registry,
        )
        self.assertEqual(result.advertised_tool_names, ("observe_application",))
        self.assertNotIn("propose_operation", result.advertised_tool_names)

    def test_negotiated_result_is_not_an_execution_authority(self):
        result = ProviderToolCapabilityNegotiator.negotiate(
            self.profile,
            self.declaration([{"name": "observe_application", "schema_version": "1.0"}]),
            self.registry,
        )
        self.assertIsInstance(result, NegotiatedProviderToolCapabilities)
        self.assertFalse(hasattr(result, "dispatch"))
        self.assertFalse(hasattr(result, "execute"))
        self.assertFalse(hasattr(result, "authorize"))


if __name__ == "__main__":
    unittest.main()
