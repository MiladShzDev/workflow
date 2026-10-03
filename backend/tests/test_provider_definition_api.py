import unittest
from unittest import mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

import api.provider_definitions as provider_api
from agent.providers.persistence import ProviderStore
from agent.providers.registry import ProviderRegistry


class ProviderDefinitionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)
        self.original_registry = provider_api.registry
        provider_api.registry = ProviderRegistry(
            ProviderStore(f"{self._temporary_directory.name}/providers.json")
        )
        app = FastAPI()
        app.include_router(provider_api.router)
        self.client = TestClient(app)

    def tearDown(self) -> None:
        provider_api.registry = self.original_registry

    def test_empty_install_state(self) -> None:
        response = self.client.get("/api/v1/provider-definitions")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"providers": []})

    def test_create_update_disable_reorder_and_delete(self) -> None:
        base = "/api/v1/provider-definitions"
        response = self.client.post(base, json={
            "id": "google_ai_studio",
            "display_name": "Google AI Studio",
            "provider_type": "web",
            "endpoint": "https://aistudio.google.com",
            "capabilities": ["chat"],
            "configuration": {"model": "default"},
        })
        self.assertEqual(response.status_code, 201)

        response = self.client.patch(f"{base}/google_ai_studio", json={"display_name": "AI Studio"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "AI Studio")

        response = self.client.post(f"{base}/google_ai_studio/disable")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enabled"])
        self.assertEqual(self.client.get(f"{base}?include_disabled=false").json(), {"providers": []})

        response = self.client.post(f"{base}/reorder", json={"provider_ids": ["google_ai_studio"]})
        self.assertEqual(response.status_code, 200)

        response = self.client.delete(f"{base}/google_ai_studio")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get(base).json(), {"providers": []})

    def test_create_initializes_profile_and_schedules_discovery(self) -> None:
        base = "/api/v1/provider-definitions"
        with (
            mock.patch.object(
                provider_api.container,
                "ensure_provider_capability_profile",
            ) as ensure_profile,
            mock.patch.object(
                provider_api.container,
                "schedule_provider_capability_discovery",
            ) as schedule,
        ):
            response = self.client.post(base, json={
                "id": "new-provider",
                "display_name": "New Provider",
                "provider_type": "api",
                "endpoint": "https://example.test/inference",
            })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(ensure_profile.call_args.args[0].id, "new-provider")
        self.assertEqual(schedule.call_args.args[0].id, "new-provider")

    def test_capability_profile_endpoint_retries_when_profile_is_empty(self) -> None:
        base = "/api/v1/provider-definitions"
        empty_profile = provider_api.CapabilityProfile(
            provider_id="profile-provider",
            capabilities=(),
            specialization_confidence={},
            modalities=(),
            context_capacity=None,
            reliability=0.0,
            latency_p50_ms=None,
            evidence_count=0,
        )
        with (
            mock.patch.object(
                provider_api.container.capability_discovery,
                "load",
                side_effect=(empty_profile, empty_profile),
            ),
            mock.patch.object(
                provider_api.container,
                "ensure_provider_capability_profile",
            ) as ensure_profile,
            mock.patch.object(
                provider_api.container,
                "schedule_provider_capability_discovery",
            ) as schedule,
        ):
            response = self.client.post(base, json={
                "id": "profile-provider",
                "display_name": "Profile Provider",
                "provider_type": "api",
                "endpoint": "https://example.test/inference",
            })
        self.assertEqual(response.status_code, 201)

        with mock.patch.object(provider_api.container, "schedule_provider_capability_discovery") as schedule:
            response = self.client.get(f"{base}/profile-provider/capability-profile")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["profile"]["provider_id"],
            "profile-provider",
        )
        ensure_profile.assert_called_once()
        schedule.assert_called_once()

    def test_web_interaction_configuration_round_trips_for_arbitrary_provider(self) -> None:
        base = "/api/v1/provider-definitions"
        configuration = {
            "web_interaction": {
                "version": 1,
                "input_selectors": ["textarea[data-composer]"],
                "submit_selectors": ["button[data-send]"],
                "submit_action": "click",
                "response_selectors": ["article[data-response]"],
                "response_mode": "last_visible_text",
            }
        }
        response = self.client.post(
            base,
            json={
                "id": "north-star",
                "display_name": "North Star",
                "provider_type": "web",
                "endpoint": "https://provider.example/chat",
                "configuration": configuration,
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json()["configuration"]["web_interaction"],
            configuration["web_interaction"],
        )

        listed = self.client.get(base).json()["providers"]
        self.assertEqual(
            listed[0]["configuration"]["web_interaction"],
            configuration["web_interaction"],
        )

    def test_behavioral_web_interaction_profile_round_trips_for_calibrated_provider(self) -> None:
        base = "/api/v1/provider-definitions"
        configuration = {
            "web_interaction": {
                "version": 2,
                "discovery": "behavioral",
                "input_selectors": ["textarea[data-composer]"],
                "submit_selectors": ["button[data-send]"],
                "submit_action": "click",
                "response_selectors": ["article[data-response]"],
                "response_mode": "last_visible_text",
                "confidence": 1.0,
                "evidence": {
                    "user_action_observed": True,
                    "response_transition_observed": True,
                },
            }
        }
        response = self.client.post(
            base,
            json={
                "id": "calibrated-provider",
                "display_name": "Calibrated Provider",
                "provider_type": "web",
                "endpoint": "https://provider.example/chat",
                "configuration": configuration,
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json()["configuration"]["web_interaction"]["version"],
            2,
        )
        self.assertEqual(
            response.json()["configuration"]["web_interaction"]["discovery"],
            "behavioral",
        )

    def test_extractor_behavioral_profile_persists_on_patch_and_round_trips(self) -> None:
        base = "/api/v1/provider-definitions"
        created = self.client.post(
            base,
            json={
                "id": "extractor-provider",
                "display_name": "Extractor Provider",
                "provider_type": "web",
                "endpoint": "https://provider.example/chat",
                "configuration": {"model": "default"},
            },
        )
        self.assertEqual(created.status_code, 201)

        profile = {
            "version": 2,
            "discovery": "extractor_behavioral",
            "input_selectors": ["textarea[data-composer]"],
            "submit_selectors": ["button[data-send]"],
            "submit_action": "click",
            "response_selectors": ["article[role=\"article\"]"],
            "response_mode": "last_visible_text",
            "confidence": 0.9,
            "evidence": {
                "user_action_observed": True,
                "response_transition_observed": True,
                "extractor_snapshot": True,
            },
        }
        response = self.client.patch(
            f"{base}/extractor-provider",
            json={"configuration": {"web_interaction": profile}},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json()["configuration"]["web_interaction"]["discovery"],
            "extractor_behavioral",
        )

        listed = self.client.get(base).json()["providers"]
        saved = next(provider for provider in listed if provider["id"] == "extractor-provider")
        self.assertEqual(saved["configuration"]["web_interaction"], profile)

    def test_invalid_behavioral_web_interaction_profile_fails_closed(self) -> None:
        response = self.client.post(
            "/api/v1/provider-definitions",
            json={
                "id": "invalid-calibration",
                "display_name": "Invalid Calibration",
                "provider_type": "web",
                "endpoint": "https://provider.example/chat",
                "configuration": {
                    "web_interaction": {
                        "version": 2,
                        "discovery": "behavioral",
                        "input_selectors": ["textarea[data-composer]"],
                        "submit_selectors": ["button[data-send]"],
                        "submit_action": "click",
                        "response_selectors": ["article[data-response]"],
                        "response_mode": "last_visible_text",
                        "confidence": 1.5,
                        "evidence": {},
                    }
                },
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            self.client.get("/api/v1/provider-definitions").json(),
            {"providers": []},
        )

    def test_invalid_web_interaction_configuration_fails_closed(self) -> None:
        response = self.client.post(
            "/api/v1/provider-definitions",
            json={
                "id": "invalid-web",
                "display_name": "Invalid Web",
                "provider_type": "web",
                "endpoint": "https://provider.example/chat",
                "configuration": {
                    "web_interaction": {
                        "version": 1,
                        "input_selectors": [],
                        "submit_selectors": ["button[data-send]"],
                        "submit_action": "click",
                        "response_selectors": ["article[data-response]"],
                        "response_mode": "last_visible_text",
                    }
                },
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            self.client.get("/api/v1/provider-definitions").json(),
            {"providers": []},
        )

    def test_unsupported_custom_runtime_is_rejected_before_persistence(self) -> None:
        response = self.client.post("/api/v1/provider-definitions", json={
            "id": "custom-provider",
            "display_name": "Custom Provider",
            "provider_type": "custom",
            "endpoint": "https://example.test/inference",
        })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            self.client.get("/api/v1/provider-definitions").json(),
            {"providers": []},
        )

    def test_secret_like_configuration_is_rejected(self) -> None:
        response = self.client.post("/api/v1/provider-definitions", json={
            "id": "secret-provider",
            "display_name": "Secret Provider",
            "provider_type": "api",
            "configuration": {"api_key": "do-not-store"},
        })
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
