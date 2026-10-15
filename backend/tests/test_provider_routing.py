import unittest
from datetime import datetime, timedelta, timezone

from agent.providers.health import ProviderFailureKind, ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.routing import (
    RoutingPolicy,
    TaskRouter,
    TaskRoutingRequirements,
)


class TaskRoutingContractTests(unittest.TestCase):
    NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)

    def provider(self, provider_id, *, enabled=True):
        return ProviderDefinition(
            id=provider_id,
            display_name=provider_id,
            provider_type=ProviderType.API,
            enabled=enabled,
        )

    def profile(
        self,
        provider_id,
        *,
        coding=0.9,
        research=0.0,
        reliability=0.9,
        latency=100.0,
        modalities=("text",),
        context=10000,
    ):
        values = {}
        if coding:
            values["coding"] = coding
        if research:
            values["research"] = research
        return CapabilityProfile(
            provider_id=provider_id,
            capabilities=tuple(sorted(values)),
            specialization_confidence=values,
            modalities=modalities,
            context_capacity=context,
            reliability=reliability,
            latency_p50_ms=latency,
            evidence_count=3,
        )

    def router(self):
        return TaskRouter(), ProviderHealthTracker(), ProviderQuotaTracker()

    def requirements(self, **kwargs):
        values = {
            "task_id": "task-1",
            "required_capabilities": ("coding",),
        }
        values.update(kwargs)
        return TaskRoutingRequirements(**values)

    def test_routes_by_capability_health_quota_and_deterministic_score(self):
        router, health, quota = self.router()
        providers = [self.provider("p2"), self.provider("p1")]
        profiles = {
            "p1": self.profile("p1", coding=0.95, reliability=0.80, latency=120),
            "p2": self.profile("p2", coding=0.93, reliability=0.99, latency=20),
        }

        decision = router.route(
            self.requirements(),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
        )

        self.assertTrue(decision.routable)
        self.assertEqual(decision.selected_provider_id, "p2")
        self.assertEqual(tuple(c.provider_id for c in decision.candidates), ("p2", "p1"))
        self.assertTrue(all(candidate.reasons for candidate in decision.candidates))

    def test_health_and_quota_states_exclude_candidates(self):
        router, health, quota = self.router()
        providers = [self.provider("active"), self.provider("limited"), self.provider("cooldown")]
        profiles = {
            provider_id: self.profile(provider_id)
            for provider_id in ("active", "limited", "cooldown")
        }
        health.record_failure(
            "limited",
            ProviderFailureKind.RATE_LIMIT,
            now=self.NOW,
        )
        health.record_failure(
            "cooldown",
            ProviderFailureKind.QUOTA,
            now=self.NOW,
        )
        quota.update(
            "active",
            remaining=0,
            limit=10,
            reset_at=self.NOW + timedelta(minutes=5),
            now=self.NOW,
        )

        decision = router.route(
            self.requirements(),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
        )

        self.assertFalse(decision.routable)
        self.assertEqual(decision.blocked_reason, "no_eligible_provider")

    def test_modality_context_reliability_and_latency_are_hard_requirements(self):
        router, health, quota = self.router()
        providers = [
            self.provider("wrong-modality"),
            self.provider("small-context"),
            self.provider("unreliable"),
            self.provider("slow"),
            self.provider("eligible"),
        ]
        profiles = {
            "wrong-modality": self.profile("wrong-modality", modalities=("image",)),
            "small-context": self.profile("small-context", context=100),
            "unreliable": self.profile("unreliable", reliability=0.4),
            "slow": self.profile("slow", latency=1000),
            "eligible": self.profile("eligible", latency=100),
        }

        decision = router.route(
            self.requirements(
                modality="text",
                min_context_capacity=500,
                min_reliability=0.8,
                max_latency_ms=500,
            ),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
        )

        self.assertEqual(decision.selected_provider_id, "eligible")
        self.assertEqual(len(decision.candidates), 1)

    def test_required_capabilities_are_all_hard_requirements(self):
        router, health, quota = self.router()
        providers = [
            self.provider("partial"),
            self.provider("complete"),
        ]
        profiles = {
            "partial": self.profile("partial", coding=0.9, research=0.0),
            "complete": self.profile("complete", coding=0.9, research=0.8),
        }

        decision = router.route(
            self.requirements(required_capabilities=("coding", "research")),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
        )

        self.assertEqual(decision.selected_provider_id, "complete")
        self.assertEqual(
            tuple(candidate.provider_id for candidate in decision.candidates),
            ("complete",),
        )

    def test_code_generation_and_coding_are_routing_aliases(self):
        router, health, quota = self.router()

        for index, (required_capability, declared_capability) in enumerate((
            ("coding", "code-generation"),
            ("code-generation", "coding"),
        )):
            with self.subTest(
                required_capability=required_capability,
                declared_capability=declared_capability,
            ):
                provider_id = f"provider-{index}"
                profile = CapabilityProfile(
                    provider_id=provider_id,
                    capabilities=(declared_capability,),
                    specialization_confidence={declared_capability: 0.9},
                    modalities=("text",),
                    context_capacity=10_000,
                    reliability=0.9,
                    latency_p50_ms=100.0,
                    evidence_count=1,
                )

                decision = router.route(
                    self.requirements(
                        required_capabilities=(required_capability,),
                    ),
                    [self.provider(provider_id)],
                    {provider_id: profile},
                    health,
                    quota,
                    now=self.NOW,
                )

                self.assertEqual(decision.selected_provider_id, provider_id)

    def test_code_execution_does_not_satisfy_coding_requirement(self):
        router, health, quota = self.router()
        provider_id = "execution-only"
        profile = CapabilityProfile(
            provider_id=provider_id,
            capabilities=("code-execution",),
            specialization_confidence={"code-execution": 0.9},
            modalities=("text",),
            context_capacity=10_000,
            reliability=0.9,
            latency_p50_ms=100.0,
            evidence_count=1,
        )

        decision = router.route(
            self.requirements(required_capabilities=("coding",)),
            [self.provider(provider_id)],
            {provider_id: profile},
            health,
            quota,
            now=self.NOW,
        )

        self.assertFalse(decision.routable)
        self.assertEqual(decision.blocked_reason, "no_eligible_provider")

    def test_disabled_provider_and_missing_profile_are_not_candidates(self):
        router, health, quota = self.router()
        providers = [self.provider("disabled", enabled=False), self.provider("missing")]
        profiles = {"disabled": self.profile("disabled")}

        decision = router.route(
            self.requirements(),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
        )

        self.assertFalse(decision.routable)

    def test_tie_break_is_provider_id_not_input_order(self):
        router, health, quota = self.router()
        providers = [self.provider("p2"), self.provider("p1")]
        profiles = {
            "p1": self.profile("p1", coding=0.9, reliability=0.9, latency=100),
            "p2": self.profile("p2", coding=0.9, reliability=0.9, latency=100),
        }

        decision = router.route(
            self.requirements(complexity=0.0),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
            policy=RoutingPolicy(
                capability_weight=1.0,
                reliability_weight=0.0,
                latency_weight=0.0,
            ),
        )

        self.assertEqual(decision.selected_provider_id, "p1")

    def test_excluded_provider_ids_are_removed_before_scoring(self):
        router, health, quota = self.router()
        providers = [self.provider("p1"), self.provider("p2")]
        profiles = {
            "p1": self.profile("p1", coding=0.99),
            "p2": self.profile("p2", coding=0.80),
        }

        decision = router.route(
            self.requirements(),
            providers,
            profiles,
            health,
            quota,
            now=self.NOW,
            excluded_provider_ids=frozenset({"p1"}),
        )

        self.assertEqual(decision.selected_provider_id, "p2")
        self.assertEqual(
            tuple(candidate.provider_id for candidate in decision.candidates),
            ("p2",),
        )

    def test_duplicate_provider_ids_are_rejected(self):
        router, health, quota = self.router()
        provider = self.provider("p1")
        with self.assertRaises(ValueError):
            router.route(
                self.requirements(),
                [provider, provider],
                {"p1": self.profile("p1")},
                health,
                quota,
                now=self.NOW,
            )

    def test_requirements_are_bounded_and_validated(self):
        with self.assertRaises(ValueError):
            self.requirements(required_capabilities=())
        with self.assertRaises(ValueError):
            self.requirements(required_capabilities=("coding", "coding"))
        with self.assertRaises(ValueError):
            self.requirements(complexity=1.1)
        with self.assertRaises(ValueError):
            self.requirements(min_reliability=-0.1)
        with self.assertRaises(ValueError):
            self.requirements(max_latency_ms=-1)


if __name__ == "__main__":
    unittest.main()
