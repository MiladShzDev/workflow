from __future__ import annotations

import asyncio
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.providers.capability_persistence import CapabilityProfileStore
from agent.providers.discovery import CapabilityDiscovery
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfileBuilder,
    EvidenceSource,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.registry import ProviderRegistry
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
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


if __name__ == "__main__":
    unittest.main()
