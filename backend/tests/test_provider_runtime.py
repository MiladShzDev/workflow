import unittest
from datetime import datetime, timezone

from agent.domain.models import Task
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.orchestration import ProviderOrchestrationStatus, ProviderRoutingCoordinator
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements
from agent.providers.runtime import ProviderRuntimeCoordinator


class FakeBridge:
    def __init__(self, response):
        self.response = response
        self.executions = []
        self.cancellations = []

    async def execute(self, provider_name, prompt, request_id):
        self.executions.append((provider_name, prompt, request_id))
        return self.response

    async def cancel(self, request_id):
        self.cancellations.append(request_id)
        return True


class ProviderRuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        registry = ProviderRegistry()
        registry.add(ProviderDefinition("provider-a", "Provider A", ProviderType.API))
        self.outcome = ProviderRoutingCoordinator().route_and_create_session(
            request_id="request-1",
            task=Task(
                id="task-1", mission_id="mission-1", project_id="project-1",
                title="Runtime task", description="Execute one provider task",
                acceptance_criteria=("completed",),
            ),
            requirements=TaskRoutingRequirements("task-1", ("coding",)),
            registry=registry,
            profiles={"provider-a": CapabilityProfile(
                provider_id="provider-a", capabilities=("coding",),
                specialization_confidence={"coding": 0.9}, modalities=("text",),
                context_capacity=1000, reliability=0.9, latency_p50_ms=100,
                evidence_count=1,
            )},
            health=ProviderHealthTracker(), quota=ProviderQuotaTracker(),
            now=datetime(2026, 9, 19, tzinfo=timezone.utc),
        )

    async def test_success_completes_session(self):
        bridge = FakeBridge({"success": True, "result": "done"})
        result = await ProviderRuntimeCoordinator().execute(
            outcome=self.outcome, prompt="do it", bridge=bridge
        )
        self.assertEqual(result.status, ProviderOrchestrationStatus.COMPLETED)
        self.assertEqual(result.attempts[0].provider_id, "provider-a")
        self.assertEqual(bridge.executions, [("provider-a", "do it", "request-1")])

    async def test_bridge_failure_marks_session_failed(self):
        bridge = FakeBridge({"success": False, "reason": "failed"})
        result = await ProviderRuntimeCoordinator().execute(
            outcome=self.outcome, prompt="do it", bridge=bridge
        )
        self.assertEqual(result.status, ProviderOrchestrationStatus.FAILED)
        self.assertEqual(result.attempts[0].terminal_reason, "provider_execution_failed")

    async def test_blocked_outcome_has_no_execution(self):
        blocked = self.outcome.__class__(
            request_id="request-2", task_id="task-2",
            routing_decision=self.outcome.routing_decision.__class__(
                task_id="task-2", selected_provider_id=None, candidates=(),
                blocked_reason="no_eligible_provider",
            ),
        )
        bridge = FakeBridge({"success": True})
        result = await ProviderRuntimeCoordinator().execute(
            outcome=blocked, prompt="do it", bridge=bridge
        )
        self.assertEqual(result.status, ProviderOrchestrationStatus.BLOCKED)
        self.assertEqual(bridge.executions, [])


if __name__ == "__main__":
    unittest.main()
