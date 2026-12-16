import tempfile
import unittest
from pathlib import Path

from agent.execution.execution_engine import ExecutionEngine

from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.capability_profile_service import CapabilityProfileService
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.profile_persistence import CapabilityProfileStore
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.routing import TaskRouter, TaskRoutingRequirements


def _provider(provider_id: str) -> ProviderDefinition:
    return ProviderDefinition(
        id=provider_id,
        display_name=provider_id,
        provider_type=ProviderType.WEB,
        capabilities=("text-generation",),
        enabled=True,
    )


class _Registry:
    def __init__(self, providers):
        self._providers = tuple(providers)

    def list(self, *, include_disabled=True):
        return self._providers


class _ProfileService:
    def __init__(self, profiles):
        self._profiles = profiles

    def initialize(self, provider):
        return self._profiles[provider.id]


class GenericTaskRoutingRegressionTests(unittest.TestCase):
    def test_router_selects_highest_specialization_for_simple_prompt_capability(self):
        providers = (_provider("provider-a"), _provider("provider-b"))
        profiles = {
            "provider-a": CapabilityProfile(
                provider_id="provider-a",
                capabilities=("text-generation",),
                specialization_confidence={"text-generation": 0.65},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.99,
                latency_p50_ms=100,
                evidence_count=1,
            ),
            "provider-b": CapabilityProfile(
                provider_id="provider-b",
                capabilities=("text-generation",),
                specialization_confidence={"text-generation": 0.95},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.99,
                latency_p50_ms=100,
                evidence_count=1,
            ),
        }

        decision = TaskRouter().route(
            TaskRoutingRequirements(
                task_id="request-simple",
                required_capabilities=("text-generation",),
                modality="text",
            ),
            providers,
            profiles,
            ProviderHealthTracker(),
            ProviderQuotaTracker(),
        )

        self.assertEqual(decision.selected_provider_id, "provider-b")
        self.assertEqual(
            [candidate.provider_id for candidate in decision.candidates],
            ["provider-b", "provider-a"],
        )

    def test_execution_engine_uses_task_router_for_generic_capability_selection(self):
        providers = (_provider("provider-a"), _provider("provider-b"))
        profiles = {
            "provider-a": CapabilityProfile(
                provider_id="provider-a",
                capabilities=("text-generation",),
                specialization_confidence={"text-generation": 0.60},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.99,
                latency_p50_ms=100,
                evidence_count=1,
            ),
            "provider-b": CapabilityProfile(
                provider_id="provider-b",
                capabilities=("text-generation",),
                specialization_confidence={"text-generation": 0.96},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.99,
                latency_p50_ms=100,
                evidence_count=1,
            ),
        }
        engine = ExecutionEngine(
            orchestrator=None,
            context=None,
            provider_registry=_Registry(providers),
            capability_profile_service=_ProfileService(profiles),
        )

        route = engine._select_provider(
            "text-generation",
            "request-engine-routing",
            0,
            None,
        )

        self.assertEqual(route["provider"], "provider-b")
        self.assertEqual(route["capability"], "text-generation")
        self.assertEqual(
            [candidate["provider"] for candidate in route["candidates"]],
            ["provider-b", "provider-a"],
        )

    def test_capability_profile_bootstraps_text_generation_and_text_modality(self):
        provider = _provider("runtime-provider")

        with tempfile.TemporaryDirectory() as directory:
            service = CapabilityProfileService(
                CapabilityProfileStore(Path(directory) / "profiles.json")
            )
            profile = service.initialize(provider)

        self.assertIn("text-generation", profile.capabilities)
        self.assertEqual(profile.specialization_confidence["text-generation"], 1.0)
        self.assertIn("text", profile.modalities)

        decision = TaskRouter().route(
            TaskRoutingRequirements(
                task_id="request-bootstrap",
                required_capabilities=("text-generation",),
                modality="text",
            ),
            (provider,),
            {"runtime-provider": profile},
            ProviderHealthTracker(),
            ProviderQuotaTracker(),
        )

        self.assertEqual(decision.selected_provider_id, "runtime-provider")
        self.assertEqual(len(decision.candidates), 1)

    def test_multi_task_requirements_route_independently_without_fan_out(self):
        providers = (
            ProviderDefinition(
                id="coding-provider",
                display_name="coding-provider",
                provider_type=ProviderType.WEB,
                capabilities=("coding",),
                enabled=True,
            ),
            ProviderDefinition(
                id="reasoning-provider",
                display_name="reasoning-provider",
                provider_type=ProviderType.WEB,
                capabilities=("reasoning",),
                enabled=True,
            ),
        )
        profiles = {
            "coding-provider": CapabilityProfile(
                provider_id="coding-provider",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.96},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.95,
                latency_p50_ms=100,
                evidence_count=1,
            ),
            "reasoning-provider": CapabilityProfile(
                provider_id="reasoning-provider",
                capabilities=("reasoning",),
                specialization_confidence={"reasoning": 0.97},
                modalities=("text",),
                context_capacity=10000,
                reliability=0.95,
                latency_p50_ms=100,
                evidence_count=1,
            ),
        }
        router = TaskRouter()
        health = ProviderHealthTracker()
        quota = ProviderQuotaTracker()

        coding = router.route(
            TaskRoutingRequirements(
                task_id="task-code",
                required_capabilities=("coding",),
                modality="text",
            ),
            providers,
            profiles,
            health,
            quota,
        )
        reasoning = router.route(
            TaskRoutingRequirements(
                task_id="task-reason",
                required_capabilities=("reasoning",),
                modality="text",
            ),
            providers,
            profiles,
            health,
            quota,
        )

        self.assertEqual(coding.selected_provider_id, "coding-provider")
        self.assertEqual(reasoning.selected_provider_id, "reasoning-provider")
        self.assertEqual(len(coding.candidates), 1)
        self.assertEqual(len(reasoning.candidates), 1)


if __name__ == "__main__":
    unittest.main()
