from __future__ import annotations

import asyncio
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timezone
from pathlib import Path

from agent.providers.capability_persistence import CapabilityProfileStore
from agent.providers.discovery import CapabilityDiscovery, CapabilityDiscoveryPolicy
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfileBuilder,
    EvidenceSource,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.official_metadata import TrustedOfficialMetadataAdapter
from agent.providers.registry import ProviderRegistry
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from core.agent_container import AgentContainer
from agent.workspace import WorkspaceManager
from agent.process_manager import ProcessManager


class ProviderCapabilityDiscoveryTests(unittest.TestCase):
    def test_probe_and_metadata_conflict_is_deterministic_and_provenance_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "result": '{"capabilities":["research"],"modality":"text"}',
                    "actions": [],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-1",
                        display_name="Provider 1",
                        provider_type=ProviderType.WEB,
                        capabilities=("coding",),
                    ),
                    request_id="discovery-1",
                )
            )

            self.assertEqual(profile.capabilities, ("research",))
            evidence = discovery.load_evidence("provider-1")
            self.assertEqual({item.source for item in evidence}, {
                EvidenceSource.METADATA,
                EvidenceSource.PROBE,
            })
            self.assertTrue(all(item.provenance for item in evidence))

    def test_ensure_profile_creates_durable_empty_profile_without_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")
            discovery = CapabilityDiscovery(store=store)

            profile = discovery.ensure_profile("provider-initial")

            self.assertEqual(profile.provider_id, "provider-initial")
            self.assertEqual(profile.capabilities, ())
            self.assertEqual(profile.evidence_count, 0)
            self.assertEqual(discovery.load("provider-initial"), profile)

    def test_empty_retry_does_not_erase_existing_valid_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")
            evidence = (
                CapabilityEvidence(
                    provider_id="provider-stable",
                    capability="coding",
                    source=EvidenceSource.PROBE,
                    confidence=0.80,
                    observed_at=datetime.now(timezone.utc),
                    evidence_id="stable-evidence",
                    success=True,
                    provenance={"kind": "test"},
                ),
            )
            existing = CapabilityProfileBuilder().build("provider-stable", evidence)
            store.save("provider-stable", evidence, existing)

            async def no_probe(provider_id, prompt, request_id):
                return {"success": False, "result": "", "actions": []}

            discovery = CapabilityDiscovery(store=store, probe=no_probe)
            refreshed = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-stable",
                        display_name="Provider Stable",
                        provider_type=ProviderType.API,
                        endpoint="https://example.test/inference",
                    ),
                    request_id="retry-empty",
                )
            )

            self.assertEqual(refreshed, existing)
            self.assertEqual(discovery.load("provider-stable"), existing)

    def test_probe_placeholder_capability_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "result": '{"capabilities":["..."]}',
                    "actions": [],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-placeholder",
                        display_name="Provider Placeholder",
                        provider_type=ProviderType.WEB,
                    ),
                    request_id="discovery-placeholder",
                )
            )
            self.assertEqual(profile.capabilities, ())
            self.assertEqual(discovery.load_evidence("provider-placeholder"), ())

    def test_probe_mixed_valid_and_placeholder_capabilities_keep_only_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "result": '{"capabilities":["code-generation","...","web research"]}',
                    "actions": [],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-mixed",
                        display_name="Provider Mixed",
                        provider_type=ProviderType.WEB,
                    ),
                    request_id="discovery-mixed",
                )
            )
            self.assertEqual(profile.capabilities, ("code-generation", "web-research"))
            self.assertEqual(
                [item.capability for item in discovery.load_evidence("provider-mixed")],
                ["code-generation", "web-research"],
            )

    def test_probe_actions_are_rejected_without_capability_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "result": '{"capabilities":["coding"]}',
                    "actions": [{"name": "create_file", "parameters": {}}],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-2",
                        display_name="Provider 2",
                        provider_type=ProviderType.WEB,
                    ),
                    request_id="discovery-2",
                )
            )
            self.assertEqual(profile.capabilities, ())
            self.assertEqual(discovery.load_evidence("provider-2"), ())

    def test_probe_accepts_fenced_json_response(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "response": 'Here is the requested JSON:\n\n```json\n{"capabilities":["reasoning","translation"],"modality":"text","context_capacity":null}\n```',
                    "actions": [],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-fenced",
                        display_name="Provider Fenced",
                        provider_type=ProviderType.WEB,
                    ),
                    request_id="discovery-fenced",
                )
            )

            self.assertEqual(profile.capabilities, ("reasoning", "translation"))
            self.assertEqual(profile.evidence_count, 2)

    def test_probe_repairs_trailing_comma_json(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "result": '{"capabilities":["reasoning",],"modality":"text",}',
                    "actions": [],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-repair",
                        display_name="Provider Repair",
                        provider_type=ProviderType.WEB,
                    ),
                    request_id="discovery-repair",
                )
            )

            self.assertEqual(profile.capabilities, ("reasoning",))
            self.assertEqual(profile.evidence_count, 1)

    def test_probe_accepts_response_alias_when_result_is_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")

            async def probe(provider_id, prompt, request_id):
                return {
                    "success": True,
                    "response": '{"capabilities":["analysis"],"modality":"text"}',
                    "actions": [],
                }

            discovery = CapabilityDiscovery(store=store, probe=probe)
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-response-alias",
                        display_name="Provider Response Alias",
                        provider_type=ProviderType.WEB,
                    ),
                    request_id="discovery-response-alias",
                )
            )

            self.assertEqual(profile.capabilities, ("analysis",))
            self.assertEqual(profile.evidence_count, 1)

    def test_default_probe_timeout_exceeds_desktop_observation_budget(self):
        self.assertEqual(
            CapabilityDiscoveryPolicy().timeout_seconds,
            65.0,
        )

    def test_discovery_scheduler_skips_populated_profile(self):
        container = object.__new__(AgentContainer)
        container.capability_discovery = mock.Mock()
        container.capability_discovery.load.return_value = CapabilityProfileBuilder().build(
            "provider-ready",
            (
                CapabilityEvidence(
                    provider_id="provider-ready",
                    capability="coding",
                    source=EvidenceSource.PROBE,
                    confidence=0.80,
                    observed_at=datetime.now(timezone.utc),
                    evidence_id="ready-evidence",
                    success=True,
                    provenance={"kind": "test"},
                ),
            ),
        )
        container._capability_discovery_tasks = {}
        definition = ProviderDefinition(
            id="provider-ready",
            display_name="Provider Ready",
            provider_type=ProviderType.WEB,
        )

        scheduled = container.schedule_provider_capability_discovery(definition)

        self.assertFalse(scheduled)
        self.assertEqual(container._capability_discovery_tasks, {})

    def test_discovery_scheduler_accepts_empty_profile(self):
        async def exercise():
            container = object.__new__(AgentContainer)
            container.capability_discovery = mock.Mock()
            container.capability_discovery.load.return_value = CapabilityProfileBuilder().build(
                "provider-empty",
                (),
            )
            container._capability_discovery_tasks = {}

            async def discover(definition):
                return None

            container.discover_provider_definition = discover
            definition = ProviderDefinition(
                id="provider-empty",
                display_name="Provider Empty",
                provider_type=ProviderType.WEB,
            )

            scheduled = container.schedule_provider_capability_discovery(definition)
            task_count = len(container._capability_discovery_tasks)
            for task in tuple(container._capability_discovery_tasks.values()):
                await task
            return scheduled, task_count

        scheduled, task_count = asyncio.run(exercise())
        self.assertTrue(scheduled)
        self.assertEqual(task_count, 1)

    def test_profile_and_evidence_survive_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capabilities.json"
            store = CapabilityProfileStore(path)
            evidence = (
                CapabilityEvidence(
                    provider_id="provider-3",
                    capability="coding",
                    source=EvidenceSource.PROBE,
                    confidence=0.80,
                    observed_at=datetime.now(timezone.utc),
                    evidence_id="evidence-3",
                    success=True,
                    provenance={"kind": "test"},
                ),
            )
            profile = CapabilityProfileBuilder().build("provider-3", evidence)
            store.save("provider-3", evidence, profile)

            restarted = CapabilityProfileStore(path)
            loaded_evidence, loaded_profile = restarted.load("provider-3")
            self.assertEqual(loaded_evidence, evidence)
            self.assertEqual(loaded_profile, profile)

    def test_production_profiles_are_loaded_from_durable_discovery_store(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")
            evidence = (
                CapabilityEvidence(
                    provider_id="provider-4",
                    capability="coding",
                    source=EvidenceSource.PROBE,
                    confidence=0.80,
                    observed_at=datetime.now(timezone.utc),
                    evidence_id="evidence-4",
                    success=True,
                    modality="text",
                    provenance={"kind": "test"},
                ),
            )
            profile = CapabilityProfileBuilder().build("provider-4", evidence)
            store.save("provider-4", evidence, profile)

            registry = ProviderRegistry()
            registry.add(
                ProviderDefinition(
                    id="provider-4",
                    display_name="Provider 4",
                    provider_type=ProviderType.WEB,
                    capabilities=(),
                )
            )
            boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=WorkspaceManager(),
                process_manager=ProcessManager(),
                provider_registry=registry,
                capability_profile_store=store,
            )
            self.assertEqual(boundary._profiles()["provider-4"], profile)


    def test_trusted_official_metadata_requires_provider_identity_and_exact_domain(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")
            discovery = CapabilityDiscovery(
                store=store,
                official_metadata_adapter=TrustedOfficialMetadataAdapter(),
            )
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-official",
                        display_name="Provider Official",
                        provider_type=ProviderType.WEB,
                        configuration={
                            "official_metadata": {
                                "provider_id": "different-provider",
                                "domain": "official.example",
                                "url": "https://official.example/capabilities.json",
                            }
                        },
                    ),
                    request_id="discovery-official-invalid",
                )
            )
            self.assertEqual(profile.capabilities, ())

    def test_trusted_official_metadata_rejects_unexpected_domain_before_network(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CapabilityProfileStore(Path(directory) / "capabilities.json")
            discovery = CapabilityDiscovery(
                store=store,
                official_metadata_adapter=TrustedOfficialMetadataAdapter(),
            )
            profile = asyncio.run(
                discovery.discover(
                    ProviderDefinition(
                        id="provider-domain",
                        display_name="Provider Domain",
                        provider_type=ProviderType.WEB,
                        configuration={
                            "official_metadata": {
                                "provider_id": "provider-domain",
                                "domain": "official.example",
                                "url": "https://unexpected.example/capabilities.json",
                            }
                        },
                    ),
                    request_id="discovery-official-domain",
                )
            )
            self.assertEqual(profile.capabilities, ())

    def test_trusted_official_metadata_is_normalized_as_provenance_bearing_evidence(self):
        class FakeResponse:
            status_code = 200
            text = '{"provider_id":"provider-official","capabilities":["coding"],"modality":"text","context_capacity":1000}'
            headers = {"date": "Wed, 30 Sep 2026 00:00:00 GMT"}

            def json(self):
                return {
                    "provider_id": "provider-official",
                    "capabilities": ["coding"],
                    "modality": "text",
                    "context_capacity": 1000,
                }

            class URL:
                hostname = "official.example"

            url = URL()

        class FakeClient:
            def __init__(self, *args, **kwargs):
                self.kwargs = kwargs

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

            async def get(self, url):
                return FakeResponse()

        with mock.patch("httpx.AsyncClient", FakeClient):
            adapter = TrustedOfficialMetadataAdapter()
            evidence = asyncio.run(
                adapter.discover(
                    ProviderDefinition(
                        id="provider-official",
                        display_name="Provider Official",
                        provider_type=ProviderType.WEB,
                        configuration={
                            "official_metadata": {
                                "provider_id": "provider-official",
                                "domain": "official.example",
                                "url": "https://official.example/capabilities.json",
                            }
                        },
                    ),
                    request_id="discovery-official-valid",
                )
            )

        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].capability, "coding")
        self.assertEqual(evidence[0].source, EvidenceSource.METADATA)
        self.assertEqual(evidence[0].provenance["kind"], "trusted_official_metadata")

if __name__ == "__main__":
    unittest.main()
