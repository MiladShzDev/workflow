import unittest
from datetime import datetime, timezone

from agent.domain.models import Task
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.orchestration import (
    ProviderOrchestrationPolicy,
    ProviderRoutingCoordinator,
)
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements


class ProviderRoutingIntegrationTests(unittest.TestCase):
    NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)

    def task(self, task_id: str = "task-1") -> Task:
        return Task(
            id=task_id,
            mission_id="mission-1",
            project_id="project-1",
            title="Implement routing",
            description="Route this task to an eligible provider",
            acceptance_criteria=("A provider session is created",),
        )

    def provider(self, provider_id: str, *, enabled: bool = True) -> ProviderDefinition:
        return ProviderDefinition(
            id=provider_id,
            display_name=provider_id,
            provider_type=ProviderType.API,
            enabled=enabled,
        )

    def profile(self, provider_id: str, *, coding: float = 0.9) -> CapabilityProfile:
        return CapabilityProfile(
            provider_id=provider_id,
            capabilities=("coding",),
            specialization_confidence={"coding": coding},
            modalities=("text",),
            context_capacity=10_000,
            reliability=0.9,
            latency_p50_ms=100.0,
            evidence_count=3,
        )

    def requirements(self, task_id: str = "task-1") -> TaskRoutingRequirements:
        return TaskRoutingRequirements(
            task_id=task_id,
            required_capabilities=("coding",),
        )

    def dependencies(self):
        return ProviderHealthTracker(), ProviderQuotaTracker()

    def test_routable_task_creates_session_from_router_decision(self):
        registry = ProviderRegistry()
        registry.add(self.provider("provider-a"))
        registry.add(self.provider("provider-b"))
        health, quota = self.dependencies()

        result = ProviderRoutingCoordinator().route_and_create_session(
            request_id="request-1",
            task=self.task(),
            requirements=self.requirements(),
            registry=registry,
            profiles={
                "provider-a": self.profile("provider-a", coding=0.8),
                "provider-b": self.profile("provider-b", coding=0.95),
            },
            health=health,
            quota=quota,
            now=self.NOW,
        )

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(
            result.routing_decision.selected_provider_id,
            "provider-b",
        )
        self.assertEqual(result.session.provider_id, "provider-b")
        self.assertEqual(result.session.request_id, "request-1")
        self.assertEqual(result.session.task_id, "task-1")
        self.assertEqual(result.session.attempt_index, 0)
        self.assertEqual(
            result.session_manager.routing_evidence.candidate_provider_ids,
            ("provider-b", "provider-a"),
        )

    def test_blocked_routing_does_not_create_or_guess_a_provider(self):
        registry = ProviderRegistry()
        registry.add(self.provider("disabled", enabled=False))
        health, quota = self.dependencies()

        result = ProviderRoutingCoordinator().route_and_create_session(
            request_id="request-1",
            task=self.task(),
            requirements=self.requirements(),
            registry=registry,
            profiles={"disabled": self.profile("disabled")},
            health=health,
            quota=quota,
            now=self.NOW,
        )

        self.assertFalse(result.routing_decision.routable)
        self.assertEqual(result.routing_decision.blocked_reason, "no_eligible_provider")
        self.assertIsNone(result.session)
        self.assertIsNone(result.session_manager)

    def test_excluded_provider_is_not_selected_for_failover_foundation(self):
        registry = ProviderRegistry()
        registry.add(self.provider("provider-a"))
        registry.add(self.provider("provider-b"))
        health, quota = self.dependencies()

        result = ProviderRoutingCoordinator().route_and_create_session(
            request_id="request-1",
            task=self.task(),
            requirements=self.requirements(),
            registry=registry,
            profiles={
                "provider-a": self.profile("provider-a", coding=0.99),
                "provider-b": self.profile("provider-b", coding=0.8),
            },
            health=health,
            quota=quota,
            orchestration_policy=ProviderOrchestrationPolicy(
                max_provider_attempts=2,
                max_failover_transitions=1,
            ),
            now=self.NOW,
            excluded_provider_ids=frozenset({"provider-a"}),
        )

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(
            result.routing_decision.selected_provider_id,
            "provider-b",
        )
        self.assertNotIn(
            "provider-a",
            tuple(
                candidate.provider_id
                for candidate in result.routing_decision.candidates
            ),
        )

    def test_task_identity_mismatch_is_rejected_before_routing(self):
        registry = ProviderRegistry()
        registry.add(self.provider("provider-a"))
        health, quota = self.dependencies()

        with self.assertRaises(ValueError):
            ProviderRoutingCoordinator().route_and_create_session(
                request_id="request-1",
                task=self.task("task-1"),
                requirements=self.requirements("task-2"),
                registry=registry,
                profiles={"provider-a": self.profile("provider-a")},
                health=health,
                quota=quota,
                now=self.NOW,
            )


if __name__ == "__main__":
    unittest.main()
