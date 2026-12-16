import unittest

from agent.inference.multimodal_capabilities import (
    CapabilityEvidence,
    CapabilityEvidenceState,
    CapabilityResolutionError,
    ExecutionScope,
    LocalModelCapabilityProfile,
    LocalModelRef,
    ManualCapabilitySelection,
    MultimodalCapabilityRegistry,
    MultimodalExecutionPolicy,
    MultimodalTask,
    QualityTarget,
    RoutingMode,
)


class MultimodalCapabilityContractTests(unittest.TestCase):
    def setUp(self):
        self.model = LocalModelRef(
            "llama_cpp_gguf", "gemma3_4b", "a" * 64, "b" * 64
        )
        self.registry = MultimodalCapabilityRegistry()

    def test_policy_is_local_manual_highest_quality_without_fallback(self):
        policy = MultimodalExecutionPolicy()
        self.assertIs(policy.scope, ExecutionScope.LOCAL)
        self.assertIs(policy.routing, RoutingMode.MANUAL)
        self.assertIs(policy.quality, QualityTarget.HIGHEST)
        self.assertFalse(policy.allow_remote)
        self.assertFalse(policy.allow_fallback)

    def test_policy_rejects_remote_auto_routing_and_fallback(self):
        with self.assertRaisesRegex(ValueError, "remote_execution_forbidden"):
            MultimodalExecutionPolicy(scope=ExecutionScope.REMOTE)
        with self.assertRaisesRegex(ValueError, "automatic_routing_forbidden"):
            MultimodalExecutionPolicy(routing="automatic")
        with self.assertRaisesRegex(ValueError, "model_fallback_forbidden"):
            MultimodalExecutionPolicy(allow_fallback=True)
        with self.assertRaisesRegex(ValueError, "remote_execution_forbidden"):
            MultimodalExecutionPolicy(allow_remote=True)
        with self.assertRaisesRegex(ValueError, "invalid_execution_policy_flag"):
            MultimodalExecutionPolicy(allow_remote="false")

    def test_resolves_exact_user_selected_verified_capability(self):
        evidence = CapabilityEvidence(
            MultimodalTask.IMAGE_UNDERSTANDING,
            CapabilityEvidenceState.VERIFIED,
            "runtime_probe",
            "probe:request-1:image-understanding",
        )
        self.registry.register(LocalModelCapabilityProfile(self.model, (evidence,)))
        resolved = self.registry.resolve(
            ManualCapabilitySelection(self.model, MultimodalTask.IMAGE_UNDERSTANDING)
        )
        self.assertIs(resolved, evidence)

    def test_declared_capability_is_not_executable(self):
        self.registry.register(
            LocalModelCapabilityProfile(
                self.model,
                (
                    CapabilityEvidence(
                        MultimodalTask.IMAGE_GENERATION,
                        CapabilityEvidenceState.DECLARED,
                        "model_catalog",
                        "catalog:model-1:image-generation",
                    ),
                ),
            )
        )
        with self.assertRaisesRegex(
            CapabilityResolutionError, "selected_model_capability_not_verified"
        ):
            self.registry.resolve(
                ManualCapabilitySelection(self.model, MultimodalTask.IMAGE_GENERATION)
            )

    def test_missing_capability_fails_without_selecting_another_model(self):
        other = LocalModelRef(
            "ollama", "llava_local", "c" * 64, "d" * 64
        )
        self.registry.register(
            LocalModelCapabilityProfile(
                other,
                (
                    CapabilityEvidence(
                        MultimodalTask.IMAGE_UNDERSTANDING,
                        CapabilityEvidenceState.VERIFIED,
                        "ollama_api_show",
                        "probe:ollama:image",
                    ),
                ),
            )
        )
        with self.assertRaisesRegex(
            CapabilityResolutionError, "selected_model_not_registered"
        ):
            self.registry.resolve(
                ManualCapabilitySelection(self.model, MultimodalTask.IMAGE_UNDERSTANDING)
            )

    def test_selected_model_without_requested_capability_fails_closed(self):
        self.registry.register(LocalModelCapabilityProfile(self.model, ()))
        with self.assertRaisesRegex(
            CapabilityResolutionError, "selected_model_lacks_capability"
        ):
            self.registry.resolve(
                ManualCapabilitySelection(self.model, MultimodalTask.IMAGE_EDITING)
            )

    def test_profile_rejects_remote_and_duplicate_evidence(self):
        remote = LocalModelRef(
            "remote_api", "model_x", "e" * 64, "f" * 64, ExecutionScope.REMOTE
        )
        with self.assertRaisesRegex(ValueError, "remote_execution_forbidden"):
            LocalModelCapabilityProfile(remote, ())
        evidence = CapabilityEvidence(
            MultimodalTask.TEXT_GENERATION,
            CapabilityEvidenceState.VERIFIED,
            "local_smoke_test",
            "evidence-1",
        )
        with self.assertRaisesRegex(ValueError, "duplicate_capability_evidence"):
            LocalModelCapabilityProfile(self.model, (evidence, evidence))

    def test_invalid_model_identifiers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid_model_id"):
            LocalModelRef("ollama", "../outside", "a" * 64, "b" * 64)

    def test_model_and_runtime_fingerprints_are_required(self):
        with self.assertRaisesRegex(ValueError, "invalid_runtime_fingerprint"):
            LocalModelRef("ollama", "llava", "", "b" * 64)
        with self.assertRaisesRegex(ValueError, "invalid_model_fingerprint"):
            LocalModelRef("ollama", "llava", "a" * 64, "g" * 64)

    def test_capability_evidence_does_not_transfer_to_revised_model_artifact(self):
        evidence = CapabilityEvidence(
            MultimodalTask.IMAGE_UNDERSTANDING,
            CapabilityEvidenceState.VERIFIED,
            "runtime_probe",
            "probe:vision:1",
        )
        self.registry.register(LocalModelCapabilityProfile(self.model, (evidence,)))
        revised = LocalModelRef(
            "llama_cpp_gguf", "gemma3_4b", "a" * 64, "c" * 64
        )
        with self.assertRaisesRegex(
            CapabilityResolutionError, "selected_model_not_registered"
        ):
            self.registry.resolve(
                ManualCapabilitySelection(revised, MultimodalTask.IMAGE_UNDERSTANDING)
            )

    def test_duplicate_profile_registration_is_rejected(self):
        profile = LocalModelCapabilityProfile(self.model, ())
        self.registry.register(profile)
        with self.assertRaisesRegex(ValueError, "capability_profile_already_registered"):
            self.registry.register(profile)


    def test_registry_merges_distinct_verified_tasks_for_same_exact_model(self):
        generation = CapabilityEvidence(
            MultimodalTask.IMAGE_GENERATION, CapabilityEvidenceState.VERIFIED,
            "successful_local_generation", "generation:one",
        )
        editing = CapabilityEvidence(
            MultimodalTask.IMAGE_EDITING, CapabilityEvidenceState.VERIFIED,
            "successful_local_image_edit", "editing:one",
        )
        self.registry.register(LocalModelCapabilityProfile(self.model, (generation,)))
        self.registry.register(LocalModelCapabilityProfile(self.model, (editing,)))
        self.assertIs(
            self.registry.resolve(ManualCapabilitySelection(
                self.model, MultimodalTask.IMAGE_GENERATION,
            )).task,
            MultimodalTask.IMAGE_GENERATION,
        )
        self.assertIs(
            self.registry.resolve(ManualCapabilitySelection(
                self.model, MultimodalTask.IMAGE_EDITING,
            )).task,
            MultimodalTask.IMAGE_EDITING,
        )

    def test_registry_still_rejects_duplicate_evidence_for_same_task(self):
        evidence = CapabilityEvidence(
            MultimodalTask.IMAGE_EDITING, CapabilityEvidenceState.VERIFIED,
            "successful_local_image_edit", "editing:one",
        )
        self.registry.register(LocalModelCapabilityProfile(self.model, (evidence,)))
        with self.assertRaisesRegex(ValueError, "capability_profile_already_registered"):
            self.registry.register(LocalModelCapabilityProfile(self.model, (evidence,)))


if __name__ == "__main__":
    unittest.main()
