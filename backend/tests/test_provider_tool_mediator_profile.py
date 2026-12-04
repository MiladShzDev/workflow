from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_mediator_profile import (
    ProviderToolMediatorProfileError,
    ProviderToolMediatorProfileResolver,
)
from agent.computer_use.session_domain import build_provider_fingerprint
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderDefinition, ProviderType


class _Registry:
    def __init__(self, *definitions):
        self.definitions = {item.id: item for item in definitions}

    def get(self, provider_id):
        return self.definitions.get(provider_id)


class _Manager:
    def __init__(self, *definitions):
        self.runtimes = {
            item.id: DynamicHTTPProvider(item) for item in definitions
        }

    def is_dynamic(self, provider_id):
        return provider_id in self.runtimes

    def get(self, provider_id):
        return self.runtimes.get(provider_id)


class _Secrets:
    def __init__(self, values):
        self.values = values

    def get(self, reference):
        return self.values.get(reference)


def _provider(
    provider_id,
    *,
    model_id="model-v1",
    protocol="openai_chat_completions",
    endpoint=None,
    provider_type=ProviderType.API,
    enabled=True,
    secret_refs=None,
    configuration=None,
):
    if endpoint is None:
        endpoint = (
            "https://example.test/v1/chat/completions"
            if provider_type is ProviderType.API
            else "http://127.0.0.1:11434/api/chat"
        )
    return ProviderDefinition(
        id=provider_id,
        display_name=provider_id,
        provider_type=provider_type,
        endpoint=endpoint,
        capabilities=("text-generation",),
        enabled=enabled,
        configuration=configuration or {
            "protocol": protocol,
            "model_id": model_id,
            **({"model_kind": "ollama"} if provider_type is ProviderType.LOCAL else {}),
        },
        secret_refs=secret_refs or {},
    )


def _primary(mediator_config=None):
    config = {"protocol": "openai_chat_completions", "model_id": "primary-v1"}
    if mediator_config is not None:
        config["computer_use_mediator"] = mediator_config
    return _provider("primary", model_id="primary-v1", configuration=config)


def _selection(*, enabled=True, provider_id="mediator", model_id="mediator-v1", revision="rev-1"):
    return {
        "enabled": enabled,
        "provider_id": provider_id,
        "model_id": model_id,
        "config_revision": revision,
    }


class ProviderToolMediatorProfileTests(unittest.TestCase):
    def _resolve(self, primary, mediator=None, *, credential_resolver=None, session=None):
        definitions = (primary,) if mediator is None else (primary, mediator)
        resolver = ProviderToolMediatorProfileResolver(
            provider_registry=_Registry(*definitions),
            provider_manager=_Manager(*definitions),
            credential_resolver=credential_resolver,
        )
        snapshot = {
            "provider_id": primary.id,
            "model_id": "primary-v1",
            "provider_fingerprint": build_provider_fingerprint(primary, "primary-v1"),
            "status": "active",
            "cancellation_state": "not_cancelled",
        }
        if session:
            snapshot.update(session)
        return resolver.resolve(snapshot)

    def test_absent_or_disabled_configuration_returns_none(self):
        primary = _primary()
        self.assertIsNone(self._resolve(primary))
        disabled_primary = _primary(_selection(enabled=False))
        self.assertIsNone(self._resolve(disabled_primary, _provider("mediator")))

    def test_resolves_exact_separate_mediator_identity(self):
        primary = _primary(_selection())
        mediator = _provider("mediator", model_id="mediator-v1")
        profile = self._resolve(primary, mediator)
        self.assertEqual(profile.role, "mediator")
        self.assertEqual(profile.provider_id, "mediator")
        self.assertEqual(profile.model_id, "mediator-v1")
        self.assertEqual(profile.protocol, "openai_chat_completions")
        self.assertEqual(profile.config_revision, "rev-1")
        self.assertEqual(
            profile.provider_fingerprint,
            build_provider_fingerprint(mediator, "mediator-v1"),
        )
        self.assertTrue(profile.credentials_available)

    def test_same_provider_is_rejected_even_when_model_differs(self):
        primary = _primary(_selection(provider_id="primary", model_id="other"))
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary)

    def test_missing_disabled_or_non_dynamic_mediator_fails_closed(self):
        primary = _primary(_selection())
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary)
        disabled = _provider("mediator", enabled=False)
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, disabled)

    def test_invalid_configuration_shape_and_missing_revision_are_rejected(self):
        for config in (
            {"enabled": True, "provider_id": "mediator", "model_id": "m"},
            {**_selection(), "extra": "not-allowed"},
            {"enabled": "true", **{k: v for k, v in _selection().items() if k != "enabled"}},
        ):
            with self.subTest(config=config), self.assertRaises(ProviderToolMediatorProfileError):
                self._resolve(_primary(config), _provider("mediator"))

    def test_model_ambiguity_and_model_drift_are_rejected(self):
        primary = _primary(_selection())
        ambiguous = _provider(
            "mediator",
            configuration={
                "protocol": "openai_chat_completions",
                "model_id": "mediator-v1",
                "body": {"model": "other-model"},
            },
        )
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, ambiguous)

    def test_unsupported_protocol_and_local_non_ollama_are_rejected(self):
        primary = _primary(_selection())
        unsupported = _provider("mediator", protocol="unknown_protocol")
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, unsupported)
        api_ollama = _provider("mediator", protocol="ollama_chat_v1")
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, api_ollama)
        local_unsupported = _provider(
            "mediator",
            provider_type=ProviderType.LOCAL,
            protocol="openai_chat_completions",
            configuration={
                "protocol": "openai_chat_completions",
                "model_id": "mediator-v1",
                "model_kind": "gguf",
            },
        )
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, local_unsupported)

    def test_ollama_local_mediator_uses_reviewed_protocol(self):
        primary = _primary(_selection())
        mediator = _provider(
            "mediator",
            provider_type=ProviderType.LOCAL,
            model_id="mediator-v1",
            protocol="ollama_chat_v1",
        )
        profile = self._resolve(primary, mediator)
        self.assertEqual(profile.protocol, "ollama_chat_v1")

    def test_configured_credentials_must_resolve_without_exposing_values(self):
        primary = _primary(_selection())
        mediator = _provider("mediator", model_id="mediator-v1", secret_refs={"Authorization": "secret-ref"})
        missing = ProviderCredentialResolver(_Secrets({}))
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, mediator, credential_resolver=missing)

        valid = ProviderCredentialResolver(_Secrets({"secret-ref": "opaque-secret"}))
        profile = self._resolve(primary, mediator, credential_resolver=valid)
        self.assertTrue(profile.credentials_available)
        self.assertFalse(hasattr(profile, "credentials"))

    def test_missing_credential_resolver_rejects_secret_references(self):
        primary = _primary(_selection())
        mediator = _provider("mediator", secret_refs={"Authorization": "secret-ref"})
        with self.assertRaises(ProviderToolMediatorProfileError):
            self._resolve(primary, mediator)

    def test_primary_session_drift_and_cancelled_session_are_rejected(self):
        primary = _primary(_selection())
        mediator = _provider("mediator")
        for override in (
            {"provider_fingerprint": "0" * 64},
            {"status": "completed"},
            {"cancellation_state": "cancel_requested"},
        ):
            with self.subTest(override=override), self.assertRaises(
                ProviderToolMediatorProfileError
            ):
                self._resolve(primary, mediator, session=override)


if __name__ == "__main__":
    unittest.main()
