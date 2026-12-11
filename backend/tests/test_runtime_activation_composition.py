from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.runtime_activation_composition import (
    build_runtime_activation_controller,
    configure_runtime_activation_controller,
)
from agent.inference.runtime_consent_provider import (
    RuntimeConsentCandidateProvider,
    RuntimeConsentCandidateProviderError,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_probe_callbacks import RuntimeProbeCallbacks
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
)


class RuntimeActivationCompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state_root = Path(self.temp.name)
        self.runtime_root = self.state_root / "runtimes"
        self.runtime_root.mkdir(mode=0o700)
        self.provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        self.provider._config = object()
        self.provider._storage = SimpleNamespace(
            app_state_root=self.state_root,
            runtime_root=self.runtime_root,
        )
        self.provider._replay_store = object()
        self.target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        self.video_driver_registry = VideoGenerationExecutionRegistry()

    def test_builder_composes_shared_registry_and_provider_lookup_without_fetch(self):
        with patch.object(self.provider, "_load_trusted_catalog") as fetch_catalog:
            controller = build_runtime_activation_controller(
                candidate_provider=self.provider,
                target=self.target,
                video_driver_registry=self.video_driver_registry,
            )

        fetch_catalog.assert_not_called()
        self.assertIs(controller._closure_resolver.registry, controller._manager.registry)
        lookup = controller._closure_resolver._candidate_lookup
        self.assertIs(lookup.__self__, self.provider)
        self.assertIs(lookup.__func__, RuntimeConsentCandidateProvider.resolve_trusted_candidate)
        self.assertIsInstance(controller._health_check.__self__, RuntimeProbeCallbacks)
        self.assertIsInstance(controller._capability_probe.__self__, RuntimeProbeCallbacks)
        self.assertIs(
            controller._health_check.__self__,
            controller._capability_probe.__self__,
        )
        self.assertIs(
            controller._health_check.__self__._policy_lookup._policy_lookup.__self__,
            self.provider,
        )
        self.assertEqual(controller.status()["recovery_status"], "not_run")
        video_resolver = controller.video_runtime_compatibility_resolver
        self.assertIs(video_resolver._registry, controller._manager.registry)
        self.assertIs(video_resolver._closure_resolver, controller._closure_resolver)
        self.assertIs(
            video_resolver._probes,
            controller._health_check.__self__,
        )
        self.assertIs(video_resolver._drivers, self.video_driver_registry)

    def test_configure_installs_controller_only_after_successful_composition(self):
        app = SimpleNamespace(
            state=SimpleNamespace(
                runtime_consent_candidate_provider=self.provider,
                video_generation_execution_registry=self.video_driver_registry,
                runtime_activation_controller=None,
                runtime_activation_recovery_error="previous_error",
            )
        )
        controller = configure_runtime_activation_controller(
            app,
            target=self.target,
        )

        self.assertIs(app.state.runtime_activation_controller, controller)
        self.assertIs(
            app.state.video_runtime_compatibility_resolver,
            controller.video_runtime_compatibility_resolver,
        )
        self.assertIsNone(app.state.runtime_activation_recovery_error)

    def test_missing_release_configuration_fails_closed_and_leaves_app_unconfigured(self):
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        app = SimpleNamespace(
            state=SimpleNamespace(
                runtime_consent_candidate_provider=provider,
                video_generation_execution_registry=self.video_driver_registry,
                runtime_activation_controller=None,
                runtime_activation_recovery_error=None,
            )
        )
        with (
            patch.dict("os.environ", {}, clear=True),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            configure_runtime_activation_controller(
                app,
                target=self.target,
            )

        self.assertIsNone(app.state.runtime_activation_controller)

    def test_configure_rejects_calls_after_lifespan_start(self):
        app = SimpleNamespace(
            state=SimpleNamespace(
                runtime_consent_candidate_provider=self.provider,
                runtime_activation_controller=None,
                runtime_activation_lifecycle_started=True,
            )
        )
        with self.assertRaisesRegex(
            RuntimeError,
            "runtime_activation_composition_after_startup_forbidden",
        ):
            configure_runtime_activation_controller(
                app,
                target=self.target,
            )
        self.assertIsNone(app.state.runtime_activation_controller)

    def test_configure_rejects_replacing_existing_controller(self):
        existing = object()
        app = SimpleNamespace(
            state=SimpleNamespace(
                runtime_consent_candidate_provider=self.provider,
                runtime_activation_controller=existing,
                runtime_activation_lifecycle_started=False,
            )
        )
        with self.assertRaisesRegex(
            RuntimeError,
            "runtime_activation_controller_already_configured",
        ):
            configure_runtime_activation_controller(
                app,
                target=self.target,
            )
        self.assertIs(app.state.runtime_activation_controller, existing)

    def test_activation_target_uses_local_host_profile_without_manifest_fetch(self):
        profile = SimpleNamespace(os_name="Darwin", architecture="arm64")
        with (
            patch.object(self.provider, "_load_trusted_catalog") as fetch_catalog,
            patch(
                "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                return_value=profile,
            ),
            patch(
                "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                return_value=True,
            ),
        ):
            target = self.provider.activation_target()

        fetch_catalog.assert_not_called()
        self.assertEqual(target, PlatformTarget("darwin", "arm64", "metal", "macos-arm64"))

    def test_builder_uses_trusted_manifest_policy_lookup_without_fetching_during_composition(self):
        with patch.object(self.provider, "resolve_trusted_probe_policy") as lookup:
            controller = build_runtime_activation_controller(
                candidate_provider=self.provider,
                target=self.target,
                video_driver_registry=self.video_driver_registry,
            )
        lookup.assert_not_called()
        self.assertIsInstance(controller._health_check.__self__, RuntimeProbeCallbacks)


if __name__ == "__main__":
    unittest.main()
