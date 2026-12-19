import asyncio
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.openvino_pypi_acquisition import (
    OpenVinoPyPiReleaseSet,
    OpenVinoPyPiWheel,
)
from agent.inference.openvino_runtime_candidate import OpenVinoDirectUpstreamCandidate
from agent.inference.runtime_catalog import RuntimeCatalogCandidate
from agent.inference.runtime_consent_provider import (
    RuntimeConsentCandidateProvider,
    RuntimeConsentCandidateProviderError,
    _safe_runtime_install_failure_code,
)
from agent.inference.runtime_consent_workflow import RuntimeConsentIdentity
from agent.inference.runtime_packages import PlatformTarget
from tests.test_runtime_consent_workflow import direct_upstream_review


class RuntimeConsentCandidateProviderTests(unittest.TestCase):
    def test_safe_diffusers_install_failure_code_preserves_allowlisted_reason(self):
        for reason in (
            "diffusers_wheelhouse_storage_unavailable",
            "offline_runtime_xpc_helper_unavailable",
            "runtime_upstream_download_failed",
        ):
            with self.subTest(reason=reason):
                self.assertEqual(
                    _safe_runtime_install_failure_code(RuntimeError(reason)),
                    reason,
                )

    def test_safe_diffusers_install_failure_code_redacts_untrusted_exception_text(self):
        self.assertEqual(
            _safe_runtime_install_failure_code(
                RuntimeError("/Users/private/path with token=secret")
            ),
            "runtime_install_failed_after_approval_consumed",
        )

    def test_safe_diffusers_install_failure_code_follows_exception_chain(self):
        outer = RuntimeError("opaque wrapper")
        outer.__cause__ = RuntimeError("diffusers_wheelhouse_acquisition_timeout")
        self.assertEqual(
            _safe_runtime_install_failure_code(outer),
            "diffusers_wheelhouse_acquisition_timeout",
        )
    def test_diffusers_candidate_accepts_linux_cuda_and_macos_arm64_metal(self):
        python_environment = SimpleNamespace(
            implementation="cpython",
            version=f"{sys.version_info.major}.{sys.version_info.minor}",
            wheels=(SimpleNamespace(filename="sample_pkg-1.2.3-py3-none-any.whl"),),
        )
        package = SimpleNamespace(
            probe_policy=object(),
            python_environment=python_environment,
        )
        candidate = SimpleNamespace(
            runtime_id="diffusers",
            target=("linux", "x86_64", "cuda", "generic"),
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        self.assertTrue(RuntimeConsentCandidateProvider._candidate_installable(candidate))

        candidate.target = ("darwin", "arm64", "metal", "macos-arm64")
        self.assertTrue(RuntimeConsentCandidateProvider._candidate_installable(candidate))

        package.python_environment = None
        self.assertFalse(RuntimeConsentCandidateProvider._candidate_installable(candidate))

        package.python_environment = python_environment
        for unsupported_target in (
            ("darwin", "arm64", "cpu", "generic"),
            ("darwin", "x86_64", "metal", "macos-arm64"),
            ("linux", "x86_64", "cpu", "generic"),
            ("windows", "x86_64", "cpu", "generic"),
        ):
            with self.subTest(target=unsupported_target):
                candidate.target = unsupported_target
                self.assertFalse(
                    RuntimeConsentCandidateProvider._candidate_installable(candidate)
                )

    def test_python_environment_candidate_fails_closed_on_windows(self):
        package = SimpleNamespace(
            probe_policy=object(),
            python_environment=SimpleNamespace(
                implementation="cpython",
                version=f"{sys.version_info.major}.{sys.version_info.minor}",
                wheels=(SimpleNamespace(filename="sample_pkg-1.2.3-py3-none-any.whl"),),
            ),
        )
        candidate = SimpleNamespace(
            runtime_id="sample-python-runtime",
            target=("windows", "x86_64", "cpu", "generic"),
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        with patch("agent.inference.runtime_consent_provider.os.name", "nt"):
            self.assertFalse(RuntimeConsentCandidateProvider._candidate_installable(candidate))

    def test_python_environment_candidate_rejects_incompatible_wheel_tags(self):
        package = SimpleNamespace(
            probe_policy=object(),
            python_environment=SimpleNamespace(
                implementation="cpython",
                version=f"{sys.version_info.major}.{sys.version_info.minor}",
                wheels=(
                    SimpleNamespace(
                        filename="sample_pkg-1.2.3-py2-none-any.whl"
                    ),
                ),
            ),
        )
        candidate = SimpleNamespace(
            runtime_id="sample-python-runtime",
            target=("linux", "x86_64", "cpu", "generic"),
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        self.assertFalse(RuntimeConsentCandidateProvider._candidate_installable(candidate))

    def test_python_environment_candidate_requires_exact_host_interpreter_minor(self):
        package = SimpleNamespace(
            probe_policy=object(),
            python_environment=SimpleNamespace(
                implementation="cpython",
                version="3.0",
                wheels=(SimpleNamespace(filename="sample_pkg-1.2.3-py3-none-any.whl"),),
            ),
        )
        candidate = SimpleNamespace(
            runtime_id="sample-python-runtime",
            target=("linux", "x86_64", "cpu", "generic"),
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        self.assertFalse(RuntimeConsentCandidateProvider._candidate_installable(candidate))

    def test_direct_upstream_review_is_available_without_signed_manifest_and_resolves_exact_identity(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        reviewed = direct_upstream_review()

        async def exercise():
            with (
                patch.object(
                    provider,
                    "_resolve_reviews",
                    side_effect=RuntimeConsentCandidateProviderError(
                        "runtime_acquisition_config_unavailable"
                    ),
                ),
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=reviewed),
                ),
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ),
                patch.object(
                    provider,
                    "_resolve_stable_diffusion_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ),
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=None),
                ),
            ):
                reviews = await provider.list_reviews()
                current = await provider.resolve_current(reviewed.identity)
                changed = await provider.resolve_current(
                    RuntimeConsentIdentity(
                        manifest_sequence=None,
                        manifest_sha256=None,
                        candidate_fingerprint="f" * 64,
                        runtime_id="openvino",
                        version=reviewed.identity.version,
                        target=reviewed.identity.target,
                        source_kind="direct_upstream_pypi",
                        upstream_source="https://pypi.org",
                        wheelhouse_fingerprint=reviewed.identity.wheelhouse_fingerprint,
                        python_version=reviewed.identity.python_version,
                    )
                )
                return reviews, current, changed

        reviews, current, changed = asyncio.run(exercise())
        self.assertEqual(reviews, (reviewed,))
        self.assertEqual(current, reviewed)
        self.assertIsNone(changed)

    def test_diffusers_card_review_uses_signed_and_official_pypi_candidates(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        diffusers_review = SimpleNamespace(
            identity=SimpleNamespace(runtime_id="diffusers")
        )
        unrelated_review = SimpleNamespace(
            identity=SimpleNamespace(runtime_id="openvino")
        )
        direct_review = SimpleNamespace(
            identity=SimpleNamespace(runtime_id="diffusers")
        )

        async def exercise():
            with (
                patch.object(
                    provider,
                    "_resolve_reviews",
                    return_value=(diffusers_review, unrelated_review),
                ) as signed_resolver,
                patch.object(
                    provider,
                    "_resolve_diffusers_direct_review",
                    new=AsyncMock(return_value=direct_review),
                ) as diffusers_resolver,
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=None),
                ) as openvino_resolver,
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=None),
                ) as mlx_resolver,
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ) as llama_resolver,
            ):
                reviews = await provider.list_reviews_for_runtime("diffusers")

            signed_resolver.assert_called_once_with()
            diffusers_resolver.assert_awaited_once_with()
            openvino_resolver.assert_not_awaited()
            mlx_resolver.assert_not_awaited()
            llama_resolver.assert_not_awaited()
            return reviews

        self.assertEqual(
            asyncio.run(exercise()),
            (diffusers_review, direct_review),
        )

    def test_diffusers_card_review_fails_closed_when_signed_catalog_unavailable(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")

        async def exercise():
            with (
                patch.object(
                    provider,
                    "_resolve_diffusers_direct_review",
                    new=AsyncMock(return_value=None),
                ) as diffusers_resolver,
                patch.object(
                    provider,
                    "_resolve_reviews",
                    side_effect=RuntimeConsentCandidateProviderError(
                        "runtime_acquisition_config_unavailable"
                    ),
                ),
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=None),
                ) as openvino_resolver,
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=None),
                ) as mlx_resolver,
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ) as llama_resolver,
            ):
                reviews = await provider.list_reviews_for_runtime("diffusers")

            diffusers_resolver.assert_awaited_once_with()
            openvino_resolver.assert_not_awaited()
            mlx_resolver.assert_not_awaited()
            llama_resolver.assert_not_awaited()
            return reviews

        self.assertEqual(asyncio.run(exercise()), ())

    def test_llama_cpp_card_review_skips_unrelated_upstream_resolvers(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        signed = object()
        direct = object()

        async def exercise():
            with (
                patch.object(provider, "_resolve_reviews", return_value=(signed,)),
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=direct),
                ) as llama_resolver,
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=None),
                ) as openvino_resolver,
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=None),
                ) as mlx_resolver,
            ):
                reviews = await provider.list_reviews_for_runtime("llama.cpp-cli")
            llama_resolver.assert_awaited_once_with()
            openvino_resolver.assert_not_awaited()
            mlx_resolver.assert_not_awaited()
            return reviews

        self.assertEqual(asyncio.run(exercise()), (signed, direct))

    def test_stable_diffusion_cpp_card_review_skips_unrelated_upstream_resolvers(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        signed = object()
        direct = object()

        async def exercise():
            with (
                patch.object(provider, "_resolve_reviews", return_value=(signed,)),
                patch.object(
                    provider,
                    "_resolve_stable_diffusion_cpp_direct_review",
                    new=AsyncMock(return_value=direct),
                ) as stable_diffusion_cpp_resolver,
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=None),
                ) as openvino_resolver,
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=None),
                ) as mlx_resolver,
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ) as llama_resolver,
            ):
                reviews = await provider.list_reviews_for_runtime("stable-diffusion.cpp")
            stable_diffusion_cpp_resolver.assert_awaited_once_with()
            openvino_resolver.assert_not_awaited()
            mlx_resolver.assert_not_awaited()
            llama_resolver.assert_not_awaited()
            return reviews

        self.assertEqual(asyncio.run(exercise()), (signed, direct))

    def test_comfyui_card_review_uses_only_signed_candidates(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        comfyui = SimpleNamespace(
            identity=SimpleNamespace(runtime_id="comfyui")
        )
        unrelated = SimpleNamespace(
            identity=SimpleNamespace(runtime_id="diffusers")
        )

        async def exercise():
            with (
                patch.object(
                    provider,
                    "_resolve_reviews",
                    return_value=(comfyui, unrelated),
                ) as signed_resolver,
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=None),
                ) as openvino_resolver,
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=None),
                ) as mlx_resolver,
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ) as llama_resolver,
                patch.object(
                    provider,
                    "_resolve_stable_diffusion_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ) as stable_diffusion_resolver,
            ):
                reviews = await provider.list_reviews_for_runtime("comfyui")

            signed_resolver.assert_called_once_with()
            openvino_resolver.assert_not_awaited()
            mlx_resolver.assert_not_awaited()
            llama_resolver.assert_not_awaited()
            stable_diffusion_resolver.assert_not_awaited()
            return reviews

        self.assertEqual(asyncio.run(exercise()), (comfyui,))

    def test_direct_review_re_resolves_pypi_and_revalidates_existing_wheelhouse(self):
        reviewed = direct_upstream_review()
        wheels = tuple(
            OpenVinoPyPiWheel(
                project=item.project,
                version=item.version,
                filename=item.filename,
                url=item.artifact_url,
                size_bytes=item.size_bytes,
                sha256=item.sha256,
                requires_python=">=3.11",
                requires_dist=(),
            )
            for item in reviewed.package_artifacts
        )
        release_set = OpenVinoPyPiReleaseSet(
            python_version=reviewed.identity.python_version,
            wheels=wheels,
            wheelhouse_fingerprint=reviewed.identity.wheelhouse_fingerprint,
        )
        candidate = OpenVinoDirectUpstreamCandidate(
            python_version=reviewed.identity.python_version,
            wheelhouse_id=reviewed.identity.wheelhouse_fingerprint,
            packages=tuple(
                (item.project, item.version, item.size_bytes, item.sha256)
                for item in reviewed.package_artifacts
            ),
            candidate_fingerprint=reviewed.identity.candidate_fingerprint,
        )
        with tempfile.TemporaryDirectory() as temporary:
            app_state_root = Path(temporary)
            wheelhouse_root = app_state_root / "openvino-wheelhouses"
            wheelhouse_root.mkdir(mode=0o700)
            (wheelhouse_root / release_set.wheelhouse_fingerprint).mkdir(mode=0o700)
            provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
            with (
                patch(
                    "agent.inference.runtime_consent_provider.sys.version_info",
                    SimpleNamespace(major=3, minor=11),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=SimpleNamespace(app_state_root=app_state_root),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=SimpleNamespace(os_name="macos", architecture="arm64"),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect",
                    return_value=PlatformTarget("darwin", "arm64", "cpu", "macos-arm64"),
                ),
                patch(
                    "agent.inference.openvino_pypi_acquisition.OpenVinoPyPiReleaseResolver.resolve",
                    new=AsyncMock(return_value=release_set),
                ) as resolve,
                patch(
                    "agent.inference.openvino_runtime_candidate.OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse",
                    return_value=candidate,
                ) as verify,
                patch(
                    "agent.inference.runtime_consent_provider.ManagedRuntimeRegistry.list",
                    return_value=[],
                ),
            ):
                result = asyncio.run(provider._resolve_openvino_direct_review())

        self.assertEqual(result, reviewed)
        resolve.assert_awaited_once_with(
            os_name="darwin",
            architecture="arm64",
            python_version=reviewed.identity.python_version,
            python_implementation="cpython",
        )
        verify.assert_called_once()
        self.assertEqual(verify.call_args.kwargs["wheelhouse_root"], wheelhouse_root)

    def test_direct_upstream_approval_dispatches_without_signed_manifest_prerequisites(self):
        reviewed = direct_upstream_review()
        decision = SimpleNamespace(
            action="approve",
            identity=reviewed.identity,
            consumed=False,
            usable_approval=True,
            installed_version=None,
        )
        decision_store = SimpleNamespace(get=lambda _decision_id: decision)
        with tempfile.TemporaryDirectory() as temporary:
            storage = SimpleNamespace(
                app_state_root=Path(temporary),
                runtime_root=Path(temporary) / "runtimes",
            )
            provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
            installed = (SimpleNamespace(runtime_id="openvino", version="2026.4.1"),)
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch(
                    "agent.inference.runtime_consent_workflow.RuntimeConsentDecisionStore",
                    return_value=decision_store,
                ),
                patch.object(
                    provider,
                    "_install_openvino_approved",
                    return_value=installed,
                ) as install,
                patch.object(provider, "_ensure_acquisition_context") as signed_context,
            ):
                result = asyncio.run(
                    provider.install_approved("a" * 32)
                )

        self.assertEqual(result, installed)
        install.assert_called_once_with(
            "a" * 32,
            decision_store=decision_store,
            decision=decision,
            storage=storage,
            checkpoint=None,
            cancelled=None,
        )
        signed_context.assert_not_called()

    def test_empty_release_config_fails_closed_without_network_or_state_creation(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        with (
            patch.dict("os.environ", {"MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}"}, clear=False),
            patch.object(
                provider,
                "_resolve_openvino_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_llama_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_stable_diffusion_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_mlx_lm_direct_review",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_missing_release_config_fails_closed(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        with (
            patch.dict("os.environ", {}, clear=True),
            patch.object(
                provider,
                "_resolve_llama_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_stable_diffusion_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_debug_mode_rejects_non_development_trust_domain(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        config = {
            "schema_version": 1,
            "manifest_endpoint": "https://runtime.example.test/manifest",
            "allowed_hosts": ["runtime.example.test"],
            "trust_store": {
                "schema_version": 1,
                "trust_domain": "myagent-production",
                "keys": [{
                    "key_id": "debug",
                    "algorithm": "Ed25519",
                    "public_key": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
                }],
                "revoked_key_ids": [],
            },
        }
        with patch.dict(
            "os.environ",
            {
                "MYAGENT_RUNTIME_DEBUG_MODE": "1",
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": json.dumps(config),
            },
            clear=True,
        ):
            status = provider.acquisition_status()

        self.assertFalse(status["enabled"])
        self.assertEqual(status["reason_code"], "RUNTIME_DEBUG_TRUST_DOMAIN_NOT_ISOLATED")


    def test_duplicate_keys_in_release_config_are_rejected(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        raw = '{"schema_version":1,"schema_version":1}'
        with (
            patch.dict("os.environ", {"MYAGENT_RUNTIME_ACQUISITION_CONFIG": raw}, clear=False),
            patch.object(
                provider,
                "_resolve_openvino_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_llama_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_stable_diffusion_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_mlx_lm_direct_review",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_missing_release_bundle_version_fails_closed(self):
        provider = RuntimeConsentCandidateProvider(app_version=None)
        with (
            patch.dict("os.environ", {"MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}"}, clear=False),
            patch.object(
                provider,
                "_resolve_openvino_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_llama_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_stable_diffusion_cpp_direct_review",
                new=AsyncMock(return_value=None),
            ),
            patch.object(
                provider,
                "_resolve_mlx_lm_direct_review",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_adapter_capabilities_are_registered_dynamically(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0", capabilities=())
        provider.register_runtime_capabilities(("gguf-inference", "video-generation"))
        self.assertEqual(
            provider._capabilities,
            ("gguf-inference", "video-generation"),
        )

    def test_invalid_provider_capability_set_is_rejected(self):
        with self.assertRaises(ValueError):
            RuntimeConsentCandidateProvider(
                app_version="0.1.0",
                capabilities=("Invalid Capability",),
            )

    def test_model_format_inspectors_must_be_a_tuple(self):
        with self.assertRaises(TypeError):
            RuntimeConsentCandidateProvider(
                app_version="0.1.0",
                model_format_inspectors=[],
            )

    def test_activation_lookup_returns_only_exact_current_trusted_candidate(self):
        target = ("darwin", "arm64", "metal", "macos-arm64")
        package = SimpleNamespace(
            required_capabilities=("gguf-inference",),
            probe_policy=object(),
        )
        candidate = RuntimeCatalogCandidate(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
            target=target,
            manifest_sequence=9,
            manifest_sha256="a" * 64,
            candidate_fingerprint="b" * 64,
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        other = RuntimeCatalogCandidate(
            runtime_id="llama.cpp-cli",
            version="1.0.0",
            target=target,
            manifest_sequence=8,
            manifest_sha256="c" * 64,
            candidate_fingerprint="d" * 64,
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with patch.object(
            provider,
            "_load_trusted_catalog",
            return_value=(object(), PlatformTarget(*target), SimpleNamespace(candidates=(other, candidate)), object()),
        ) as load_catalog:
            resolved = provider.resolve_trusted_candidate("llama.cpp-cli", "2.0.0")

        self.assertIs(resolved, candidate)
        load_catalog.assert_called_once_with()

    def test_probe_policy_lookup_requires_exact_signed_artifact_identity(self):
        target = ("darwin", "arm64", "metal", "macos-arm64")
        signed_policy = object()
        package = SimpleNamespace(
            runtime_id="llama.cpp-common",
            version="1.2.3",
            target=target,
            archive=SimpleNamespace(sha256="a" * 64),
            entrypoint=SimpleNamespace(path="bin/common"),
            probe_policy=signed_policy,
        )
        candidate = RuntimeCatalogCandidate(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
            target=target,
            manifest_sequence=9,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            package=SimpleNamespace(),
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        record = SimpleNamespace(
            runtime_id="llama.cpp-common",
            version="1.2.3",
            target=PlatformTarget(*target),
            package_sha256="a" * 64,
            manifest_sequence=9,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            entrypoint="bin/common",
        )
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with patch.object(
            provider,
            "_load_trusted_catalog",
            return_value=(
                object(),
                PlatformTarget(*target),
                SimpleNamespace(candidates=(candidate,)),
                object(),
            ),
        ) as load_catalog:
            self.assertIs(provider.resolve_trusted_probe_policy(record), signed_policy)
        load_catalog.assert_called_once_with()

    def test_probe_policy_lookup_rejects_manifest_or_artifact_drift(self):
        target = ("darwin", "arm64", "metal", "macos-arm64")
        package = SimpleNamespace(
            runtime_id="llama.cpp-common",
            version="1.2.3",
            target=target,
            archive=SimpleNamespace(sha256="a" * 64),
            entrypoint=SimpleNamespace(path="bin/common"),
            probe_policy=object(),
        )
        candidate = RuntimeCatalogCandidate(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
            target=target,
            manifest_sequence=9,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            package=SimpleNamespace(),
            dependency_closure=(package,),
            review_metadata_complete=True,
        )
        record = SimpleNamespace(
            runtime_id="llama.cpp-common",
            version="1.2.3",
            target=PlatformTarget(*target),
            package_sha256="d" * 64,
            manifest_sequence=9,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            entrypoint="bin/common",
        )
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with (
            patch.object(
                provider,
                "_load_trusted_catalog",
                return_value=(
                    object(),
                    PlatformTarget(*target),
                    SimpleNamespace(candidates=(candidate,)),
                    object(),
                ),
            ),
            self.assertRaisesRegex(
                RuntimeConsentCandidateProviderError,
                "runtime_probe_signed_package_identity_unavailable",
            ),
        ):
            provider.resolve_trusted_probe_policy(record)

    def test_activation_lookup_rejects_candidate_not_in_current_trusted_catalog(self):
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with (
            patch.object(
                provider,
                "_load_trusted_catalog",
                return_value=(object(), PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
                              SimpleNamespace(candidates=()), object()),
            ),
            self.assertRaisesRegex(
                RuntimeConsentCandidateProviderError,
                "runtime_trusted_candidate_unavailable",
            ),
        ):
            provider.resolve_trusted_candidate("llama.cpp-cli", "9.9.9")

    def test_activation_lookup_rejects_invalid_identity_without_catalog_access(self):
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with (
            patch.object(provider, "_load_trusted_catalog") as load_catalog,
            self.assertRaisesRegex(
                RuntimeConsentCandidateProviderError,
                "runtime_candidate_identity_invalid",
            ),
        ):
            provider.resolve_trusted_candidate(" ", "1.0.0")
        load_catalog.assert_not_called()

    def test_activation_lookup_fails_closed_without_release_configuration(self):
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with (
            patch.dict("os.environ", {}, clear=True),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            provider.resolve_trusted_candidate("llama.cpp-cli", "1.0.0")

    def test_model_compatibility_uses_only_signed_exact_candidate_profiles(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            model_path = root / "model.gguf"
            architecture = b"llama"
            key = b"general.architecture"
            metadata = (
                struct.pack("<Q", len(key)) + key
                + struct.pack("<I", 8)
                + struct.pack("<Q", len(architecture)) + architecture
            )
            model_path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + metadata)
            target = ("darwin", "arm64", "metal", "macos-arm64")
            compatibility = SimpleNamespace(
                formats=("gguf",),
                architectures=("llama",),
                tasks=("text_generation",),
                capabilities=("model.format.gguf", "model.task.text_generation"),
            )
            package = SimpleNamespace(model_compatibility=compatibility, probe_policy=object())
            candidate = RuntimeCatalogCandidate(
                runtime_id="runtime.test",
                version="1.2.3",
                target=target,
                manifest_sequence=7,
                manifest_sha256="b" * 64,
                candidate_fingerprint="c" * 64,
                package=package,
                dependency_closure=(package,),
                review_metadata_complete=True,
            )
            storage = SimpleNamespace(model_root=root)
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch.object(
                    provider,
                    "_load_trusted_catalog",
                    return_value=(
                        object(),
                        PlatformTarget(*target),
                        SimpleNamespace(
                            candidates=(candidate,),
                            manifest_sequence=7,
                            manifest_sha256="b" * 64,
                        ),
                        storage,
                    ),
                ),
            ):
                result = asyncio.run(
                    provider.inspect_model_compatibility(
                        str(model_path),
                        task="text_generation",
                    )
                )

            self.assertEqual(result["compatibility"], "compatible")
            self.assertTrue(result["installable"])
            self.assertEqual(result["candidates"], [{
                "runtime_id": "runtime.test",
                "version": "1.2.3",
                "target": list(target),
                "manifest_sequence": 7,
                "manifest_sha256": "b" * 64,
                "candidate_fingerprint": "c" * 64,
                "compatible": True,
                "installable": True,
                "installability_reason_codes": [],
                "installed": None,
                "active": None,
                "ready": False,
            }])

            non_installable_package = SimpleNamespace(
                model_compatibility=compatibility,
                probe_policy=None,
            )
            non_installable = RuntimeCatalogCandidate(
                runtime_id="runtime.test",
                version="1.3.0",
                target=target,
                manifest_sequence=8,
                manifest_sha256="d" * 64,
                candidate_fingerprint="e" * 64,
                package=non_installable_package,
                dependency_closure=(non_installable_package,),
                review_metadata_complete=True,
            )
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch.object(
                    provider,
                    "_load_trusted_catalog",
                    return_value=(
                        object(),
                        PlatformTarget(*target),
                        SimpleNamespace(
                            candidates=(non_installable,),
                            manifest_sequence=8,
                            manifest_sha256="d" * 64,
                        ),
                        storage,
                    ),
                ),
            ):
                compatible_without_probe = asyncio.run(
                    provider.inspect_model_compatibility(
                        str(model_path),
                        task="text_generation",
                    )
                )
            self.assertEqual(compatible_without_probe["compatibility"], "compatible")
            self.assertEqual(len(compatible_without_probe["candidates"]), 1)
            self.assertFalse(compatible_without_probe["candidates"][0]["installable"])
            self.assertEqual(
                compatible_without_probe["candidates"][0]["installability_reason_codes"],
                ["SIGNED_PROBE_POLICY_MISSING"],
            )

            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch.object(
                    provider,
                    "_load_trusted_catalog",
                    side_effect=RuntimeConsentCandidateProviderError(
                        "runtime_acquisition_configuration_unavailable"
                    ),
                ),
            ):
                unavailable = asyncio.run(
                    provider.inspect_model_compatibility(
                        str(model_path),
                        task="text_generation",
                    )
                )
            self.assertEqual(unavailable["compatibility"], "catalog_unavailable")
            self.assertEqual(
                unavailable["reason_code"],
                "RUNTIME_ACQUISITION_CONFIGURATION_UNAVAILABLE",
            )
            self.assertEqual(unavailable["model"]["architecture"], "llama")
            self.assertFalse(unavailable["installable"])

    def test_candidate_is_not_installable_without_probe_policy_for_entire_closure(self):
        candidate = SimpleNamespace(
            review_metadata_complete=True,
            dependency_closure=(SimpleNamespace(probe_policy=None),),
        )
        self.assertFalse(RuntimeConsentCandidateProvider._candidate_installable(candidate))
        candidate_with_policy = SimpleNamespace(
            review_metadata_complete=True,
            dependency_closure=(SimpleNamespace(probe_policy=object()),),
        )
        self.assertTrue(RuntimeConsentCandidateProvider._candidate_installable(candidate_with_policy))

    def test_install_consumes_fresh_exact_approval_before_invoking_installer(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = ("darwin", "arm64", "metal", "macos-arm64")
            identity = SimpleNamespace(
                runtime_id="runtime.test",
                version="1.2.3",
                target=target,
                manifest_sequence=7,
                manifest_sha256="b" * 64,
                candidate_fingerprint="c" * 64,
                source_kind="signed_manifest_v2",
            )
            decision = SimpleNamespace(
                action="approve",
                consumed=False,
                usable_approval=True,
                identity=identity,
                installed_version=None,
                decision_id="a" * 32,
            )
            candidate = SimpleNamespace(
                runtime_id="runtime.test",
                version="1.2.3",
                target=target,
                manifest_sequence=7,
                manifest_sha256="b" * 64,
                candidate_fingerprint="c" * 64,
                review_metadata_complete=True,
                dependency_closure=(SimpleNamespace(probe_policy=object()),),
            )
            manifest = object()
            config = SimpleNamespace(
                trust_store=object(),
                allowed_hosts=frozenset({"downloads.example.test"}),
                fetch_manifest=lambda: SimpleNamespace(payload=b"signed", envelope={}),
            )
            storage = SimpleNamespace(
                app_state_root=root,
                runtime_root=root / "runtimes",
            )
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
            provider._config = config
            provider._storage = storage
            provider._replay_store = object()
            installed = (SimpleNamespace(runtime_id="runtime.test", version="1.2.3"),)

            with (
                patch("agent.inference.runtime_consent_workflow.RuntimeConsentDecisionStore") as store_type,
                patch("agent.inference.runtime_consent_provider.TrustedRuntimeManifestV2Loader") as loader_type,
                patch("agent.inference.runtime_consent_provider.SystemProfiler") as profiler_type,
                patch("agent.inference.runtime_consent_provider.PlatformCapabilityDetector") as detector_type,
                patch("agent.inference.runtime_consent_provider.TrustedRuntimeCatalogResolver") as resolver_type,
                patch("agent.inference.runtime_registry.ManagedRuntimeRegistry.active", return_value=None),
                patch("agent.inference.runtime_v2_downloader.RuntimeV2ResumableDownloader"),
                patch("agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer") as installer_type,
            ):
                store = store_type.return_value
                store.get.return_value = decision
                store.consume_approval.return_value = SimpleNamespace(consumed=True)
                loader_type.return_value.load_and_verify.return_value = manifest
                profiler_type.return_value.profile_system.return_value = object()
                profiler_type._metal_support.return_value = True
                detector_type.detect_profile.return_value = PlatformTarget(*target)
                resolver_type.return_value.resolve.return_value.candidates = (candidate,)
                installer_type.return_value.install.return_value = installed

                progress = lambda _event: None
                cancellation = lambda: False
                result = asyncio.run(
                    provider.install_approved(
                        "a" * 32,
                        checkpoint=progress,
                        cancelled=cancellation,
                    )
                )

            self.assertEqual(result, installed)
            store.consume_approval.assert_called_once_with(
                "a" * 32,
                identity=identity,
                installed_version=None,
            )
            installer_type.return_value.install.assert_called_once()
            self.assertEqual(
                installer_type.return_value.install.call_args.kwargs["candidate"],
                candidate,
            )
            self.assertEqual(
                installer_type.return_value.install.call_args.kwargs["trusted_manifest"],
                manifest,
            )
            self.assertIs(
                installer_type.return_value.install.call_args.kwargs["checkpoint"],
                progress,
            )
            self.assertIs(
                installer_type.return_value.install.call_args.kwargs["cancelled"],
                cancellation,
            )

    def test_install_rejects_invalid_approval_id_before_loading_release_config(self):
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        with self.assertRaises(RuntimeConsentCandidateProviderError):
            asyncio.run(provider.install_approved("not-an-approval"))



    def test_llama_cpp_direct_release_review_uses_official_repository_and_exact_target(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            profile = object()
            target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
            storage = SimpleNamespace(app_state_root=root, runtime_root=root / "runtimes")
            asset = OfficialReleaseAsset(
                repository="ggml-org/llama.cpp",
                tag_name="b5000",
                release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
                name="llama-b5000-bin-macos-arm64.tar.gz",
                download_url=(
                    "https://github.com/ggml-org/llama.cpp/releases/download/"
                    "b5000/llama-b5000-bin-macos-arm64.tar.gz"
                ),
                size_bytes=4096,
                publisher_sha256=None,
                target_os="darwin",
                target_architecture="arm64",
            )
            acquirer = SimpleNamespace(
                resolve_latest=AsyncMock(return_value=asset)
            )
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=profile,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=target,
                ),
                patch(
                    "agent.inference.runtime_upstream_acquisition.OfficialGitHubRuntimeAcquirer",
                    return_value=acquirer,
                ),
                patch(
                    "agent.inference.runtime_registry.ManagedRuntimeRegistry.list",
                    return_value=[],
                ),
            ):
                review = asyncio.run(provider._resolve_llama_cpp_direct_review())

            self.assertTrue(review.approval_ready)
            self.assertEqual(review.identity.runtime_id, "llama.cpp-cli")
            self.assertEqual(review.identity.source_kind, "direct_upstream_release")
            self.assertEqual(review.identity.release_repository, "ggml-org/llama.cpp")
            acquirer.resolve_latest.assert_awaited_once_with(
                "ggml-org/llama.cpp",
                os_name="darwin",
                architecture="arm64",
            )



    def test_llama_cpp_direct_review_preserves_safe_upstream_failure_code(self):
        from agent.inference.runtime_upstream_acquisition import (
            RuntimeUpstreamAcquisitionError,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            storage = SimpleNamespace(
                app_state_root=root,
                runtime_root=root / "runtimes",
            )
            target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
            acquirer = SimpleNamespace(
                resolve_latest=AsyncMock(
                    side_effect=RuntimeUpstreamAcquisitionError(
                        "runtime_upstream_github_rate_limited"
                    )
                )
            )
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=object(),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=target,
                ),
                patch(
                    "agent.inference.runtime_upstream_acquisition.OfficialGitHubRuntimeAcquirer",
                    return_value=acquirer,
                ),
                self.assertRaisesRegex(
                    RuntimeConsentCandidateProviderError,
                    "runtime_upstream_github_rate_limited",
                ) as raised,
            ):
                asyncio.run(provider._resolve_llama_cpp_direct_review())
            self.assertEqual(
                str(raised.exception),
                "runtime_upstream_github_rate_limited",
            )


    def test_llama_cpp_install_consumes_exact_approval_then_downloads_and_installs(self):
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            download_root = root / "upstream-downloads"
            download_root.mkdir(mode=0o700)
            artifact = download_root / "archive.tar.gz"
            artifact.write_bytes(b"downloaded archive")
            profile = object()
            target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
            storage = SimpleNamespace(app_state_root=root, runtime_root=root / "runtimes")
            asset = OfficialReleaseAsset(
                repository="ggml-org/llama.cpp",
                tag_name="b5000",
                release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
                name="llama-b5000-bin-macos-arm64.tar.gz",
                download_url=(
                    "https://github.com/ggml-org/llama.cpp/releases/download/"
                    "b5000/llama-b5000-bin-macos-arm64.tar.gz"
                ),
                size_bytes=4096,
                publisher_sha256=None,
                target_os="darwin",
                target_architecture="arm64",
            )
            review = RuntimeConsentReview.from_llama_cpp_release_review(
                OfficialRuntimeReleaseReview(asset)
            )
            decision = SimpleNamespace(
                identity=review.identity,
                installed_version=None,
            )
            decision_store = SimpleNamespace(
                consume_approval=lambda *args, **kwargs: SimpleNamespace(consumed=True)
            )
            download_result = {"path": str(artifact)}
            acquirer = SimpleNamespace(
                resolve_latest=AsyncMock(return_value=asset),
                download=AsyncMock(return_value=download_result),
            )
            installed = (SimpleNamespace(runtime_id="llama.cpp-cli", version="b5000"),)
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

            with (
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=profile,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=target,
                ),
                patch(
                    "agent.inference.runtime_registry.ManagedRuntimeRegistry.list",
                    return_value=[],
                ),
                patch(
                    "agent.inference.runtime_upstream_acquisition.OfficialGitHubRuntimeAcquirer",
                    return_value=acquirer,
                ),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
                ) as installer_type,
            ):
                installer_type.return_value.install_llama_cpp_release.return_value = installed
                result = provider._install_llama_cpp_approved(
                    "a" * 32,
                    decision_store=decision_store,
                    decision=decision,
                    storage=storage,
                )

            self.assertEqual(result, installed)
            acquirer.resolve_latest.assert_awaited_once()
            acquirer.download.assert_awaited_once()
            self.assertTrue(acquirer.download.call_args.kwargs["consent"])
            installer_type.return_value.install_llama_cpp_release.assert_called_once()
            self.assertFalse(artifact.exists())

    def test_stable_diffusion_cpp_direct_review_preserves_safe_upstream_failure_code(self):
        from agent.inference.runtime_upstream_acquisition import (
            RuntimeUpstreamAcquisitionError,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            storage = SimpleNamespace(
                app_state_root=root,
                runtime_root=root / "runtimes",
            )
            target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
            acquirer = SimpleNamespace(
                resolve_latest=AsyncMock(
                    side_effect=RuntimeUpstreamAcquisitionError(
                        "runtime_upstream_github_rate_limited"
                    )
                )
            )
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=object(),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=target,
                ),
                patch(
                    "agent.inference.runtime_upstream_acquisition.OfficialGitHubRuntimeAcquirer",
                    return_value=acquirer,
                ),
                self.assertRaisesRegex(
                    RuntimeConsentCandidateProviderError,
                    "runtime_upstream_github_rate_limited",
                ) as raised,
            ):
                asyncio.run(provider._resolve_stable_diffusion_cpp_direct_review())
            self.assertEqual(
                str(raised.exception),
                "runtime_upstream_github_rate_limited",
            )


    def test_stable_diffusion_cpp_install_consumes_exact_approval_then_downloads_and_installs(self):
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            download_root = root / "upstream-downloads"
            download_root.mkdir(mode=0o700)
            artifact = download_root / "release.zip"
            artifact.write_bytes(b"downloaded archive")
            profile = object()
            target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
            storage = SimpleNamespace(app_state_root=root, runtime_root=root / "runtimes")
            asset = OfficialReleaseAsset(
                repository="leejet/stable-diffusion.cpp",
                tag_name="b5000",
                release_url="https://github.com/leejet/stable-diffusion.cpp/releases/tag/b5000",
                name="sd-master-1-bin-Darwin-macOS-27.0-arm64.zip",
                download_url=(
                    "https://github.com/leejet/stable-diffusion.cpp/releases/download/"
                    "b5000/sd-master-1-bin-Darwin-macOS-27.0-arm64.zip"
                ),
                size_bytes=4096,
                publisher_sha256=None,
                target_os="darwin",
                target_architecture="arm64",
            )
            review = RuntimeConsentReview.from_stable_diffusion_cpp_release_review(
                OfficialRuntimeReleaseReview(asset)
            )
            decision = SimpleNamespace(
                identity=review.identity,
                installed_version=None,
            )
            decision_store = SimpleNamespace(
                consume_approval=lambda *args, **kwargs: SimpleNamespace(consumed=True)
            )
            download_result = {"path": str(artifact)}
            acquirer = SimpleNamespace(
                resolve_latest=AsyncMock(return_value=asset),
                download=AsyncMock(return_value=download_result),
            )
            installed = (SimpleNamespace(runtime_id="stable-diffusion.cpp", version="b5000"),)
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

            with (
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=profile,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=target,
                ),
                patch(
                    "agent.inference.runtime_registry.ManagedRuntimeRegistry.list",
                    return_value=[],
                ),
                patch(
                    "agent.inference.runtime_upstream_acquisition.OfficialGitHubRuntimeAcquirer",
                    return_value=acquirer,
                ),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
                ) as installer_type,
            ):
                installer_type.return_value.install_stable_diffusion_cpp_release.return_value = installed
                result = provider._install_stable_diffusion_cpp_approved(
                    "a" * 32,
                    decision_store=decision_store,
                    decision=decision,
                    storage=storage,
                )

            self.assertEqual(result, installed)
            acquirer.resolve_latest.assert_awaited_once()
            acquirer.download.assert_awaited_once()
            self.assertTrue(acquirer.download.call_args.kwargs["consent"])
            installer_type.return_value.install_stable_diffusion_cpp_release.assert_called_once()
            self.assertFalse(artifact.exists())

    def test_llama_cpp_install_preserves_safe_installer_failure_code(self):
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            download_root = root / "upstream-downloads"
            download_root.mkdir(mode=0o700)
            artifact = download_root / "archive.tar.gz"
            artifact.write_bytes(b"downloaded archive")
            target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
            storage = SimpleNamespace(app_state_root=root, runtime_root=root / "runtimes")
            asset = OfficialReleaseAsset(
                repository="ggml-org/llama.cpp",
                tag_name="b5000",
                release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
                name="llama-b5000-bin-macos-arm64.tar.gz",
                download_url=(
                    "https://github.com/ggml-org/llama.cpp/releases/download/"
                    "b5000/llama-b5000-bin-macos-arm64.tar.gz"
                ),
                size_bytes=4096,
                publisher_sha256=None,
                target_os="darwin",
                target_architecture="arm64",
            )
            review = RuntimeConsentReview.from_llama_cpp_release_review(
                OfficialRuntimeReleaseReview(asset)
            )
            decision = SimpleNamespace(
                identity=review.identity,
                installed_version=None,
            )
            decision_store = SimpleNamespace(
                consume_approval=lambda *args, **kwargs: SimpleNamespace(consumed=True)
            )
            acquirer = SimpleNamespace(
                resolve_latest=AsyncMock(return_value=asset),
                download=AsyncMock(return_value={"path": str(artifact)}),
            )
            provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

            with (
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=object(),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=target,
                ),
                patch(
                    "agent.inference.runtime_registry.ManagedRuntimeRegistry.list",
                    return_value=[],
                ),
                patch(
                    "agent.inference.runtime_upstream_acquisition.OfficialGitHubRuntimeAcquirer",
                    return_value=acquirer,
                ),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
                ) as installer_type,
                self.assertRaises(RuntimeConsentCandidateProviderError) as raised,
            ):
                installer_type.return_value.install_llama_cpp_release.side_effect = (
                    RuntimeError("llama_cpp_archive_validation_failed")
                )
                provider._install_llama_cpp_approved(
                    "a" * 32,
                    decision_store=decision_store,
                    decision=decision,
                    storage=storage,
                )

            self.assertEqual(
                raised.exception.operation_error_code,
                "LLAMA_CPP_ARCHIVE_VALIDATION_FAILED",
            )
            self.assertFalse(artifact.exists())


class DiffusersOfflineConsentProviderTests(unittest.TestCase):
    @staticmethod
    def candidate(*, archive_sha256="e" * 64, candidate_fingerprint="f" * 64):
        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
        )

        return DiffusersOfflineRuntimeCandidate(
            python_version="3.14",
            bundle_fingerprint="1" * 64,
            archive_sha256=archive_sha256,
            archive_size_bytes=2048,
            packages=(
                ("torch", "2.15.0", 100, "a" * 64),
                ("diffusers", "0.43.0", 100, "b" * 64),
                ("transformers", "5.24.1", 100, "c" * 64),
                ("accelerate", "1.16.0", 100, "d" * 64),
            ),
            candidate_fingerprint=candidate_fingerprint,
        )

    def test_offline_review_imports_selected_archive_into_private_store(self):
        candidate = self.candidate()
        storage = SimpleNamespace(app_state_root=Path("/private/app-state"))
        bundle = SimpleNamespace(archive_path=Path("/private/bundles/exact.zip"))
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

        with (
            patch(
                "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ),
            patch.object(provider, "_assert_diffusers_offline_host"),
            patch.object(provider, "_diffusers_offline_installed_version", return_value=None),
            patch(
                "agent.inference.diffusers_offline_bundle_store.DiffusersOfflineBundleStore"
            ) as store_type,
            patch(
                "agent.inference.diffusers_offline_bundle_candidate.DiffusersOfflineRuntimeCandidate.from_verified_bundle",
                return_value=candidate,
            ),
        ):
            store_type.return_value.import_bundle.return_value = bundle
            review = provider._review_diffusers_offline_bundle(
                "/selected/diffusers-release.zip",
                "e" * 64,
            )

        store_type.return_value.import_bundle.assert_called_once_with(
            "/selected/diffusers-release.zip",
            expected_archive_sha256="e" * 64,
        )
        self.assertEqual(review.identity.archive_sha256, "e" * 64)
        self.assertEqual(review.identity.bundle_fingerprint, "1" * 64)
        self.assertFalse(review.approval_ready)

    def test_resolve_current_reverifies_the_exact_stored_archive(self):
        candidate = self.candidate()
        identity = RuntimeConsentIdentity.from_diffusers_offline_candidate(candidate)
        storage = SimpleNamespace(app_state_root=Path("/private/app-state"))
        bundle = SimpleNamespace(archive_path=Path("/private/bundles/exact.zip"))
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

        with (
            patch(
                "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ),
            patch.object(provider, "_assert_diffusers_offline_host"),
            patch.object(provider, "_diffusers_offline_installed_version", return_value=None),
            patch(
                "agent.inference.diffusers_offline_bundle_store.DiffusersOfflineBundleStore"
            ) as store_type,
            patch(
                "agent.inference.diffusers_offline_bundle_candidate.DiffusersOfflineRuntimeCandidate.from_verified_bundle",
                return_value=candidate,
            ),
        ):
            store_type.return_value.verify.return_value = bundle
            review = provider._resolve_offline_diffusers_review(identity)

        store_type.return_value.verify.assert_called_once_with("e" * 64)
        self.assertIsNotNone(review)
        self.assertEqual(review.identity, identity)
        self.assertFalse(review.approval_ready)

    def test_offline_install_reverifies_and_consumes_exact_bundle_approval(self):
        candidate = self.candidate()
        identity = RuntimeConsentIdentity.from_diffusers_offline_candidate(candidate)
        bundle = SimpleNamespace(archive_path=Path("/private/bundles/exact.zip"))
        decision = SimpleNamespace(identity=identity, installed_version=None)
        storage = SimpleNamespace(
            app_state_root=Path("/private/app-state"),
            runtime_root=Path("/private/runtimes"),
        )
        decision_store = SimpleNamespace(
            consume_approval=Mock(return_value=SimpleNamespace(consumed=True))
        )
        installed = (SimpleNamespace(runtime_id="diffusers", version="0.43.0"),)
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

        with (
            patch.object(provider, "_assert_diffusers_offline_host"),
            patch.object(provider, "_diffusers_offline_installed_version", return_value=None),
            patch(
                "agent.inference.diffusers_offline_bundle_store.DiffusersOfflineBundleStore"
            ) as store_type,
            patch(
                "agent.inference.diffusers_offline_bundle_candidate.DiffusersOfflineRuntimeCandidate.from_verified_bundle",
                return_value=candidate,
            ),
            # Simulate a future trusted security-review service clearing the gate.
            patch(
                "agent.inference.runtime_consent_workflow.RuntimeConsentReview.from_diffusers_offline_candidate",
                return_value=SimpleNamespace(
                    identity=identity,
                    approval_ready=True,
                    installed_version=None,
                    is_update=False,
                ),
            ),
            patch(
                "agent.inference.diffusers_offline_xpc_stage.DiffusersOfflineXPCStageClient"
            ) as xpc_client_type,
            patch(
                "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
            ) as installer_type,
        ):
            store_type.return_value.verify.return_value = bundle
            xpc_result = SimpleNamespace(runtime_output=SimpleNamespace())
            xpc_client_type.from_environment.return_value.execute_verified_bundle.return_value = xpc_result
            installer_type.return_value.install_diffusers_offline_runtime_output.return_value = installed
            result = provider._install_diffusers_offline_approved(
                "a" * 32,
                decision_store=decision_store,
                decision=decision,
                storage=storage,
            )

        self.assertEqual(result, installed)
        decision_store.consume_approval.assert_called_once_with(
            "a" * 32,
            identity=identity,
            installed_version=None,
        )
        store_type.return_value.verify.assert_called_once_with("e" * 64)
        xpc_client_type.from_environment.return_value.execute_verified_bundle.assert_called_once_with(
            bundle,
            cancelled=None,
        )
        installer_type.return_value.install_diffusers_offline_runtime_output.assert_called_once_with(
            candidate=candidate,
            archive_path=bundle.archive_path,
            runtime_output=xpc_result.runtime_output,
            checkpoint=None,
            cancelled=None,
        )
        xpc_client_type.from_environment.return_value.discard_install_result.assert_called_once_with(
            xpc_result
        )

    def test_offline_install_stays_blocked_without_security_review(self):
        candidate = self.candidate()
        identity = RuntimeConsentIdentity.from_diffusers_offline_candidate(candidate)
        decision = SimpleNamespace(identity=identity, installed_version=None)
        storage = SimpleNamespace(
            app_state_root=Path("/private/app-state"),
            runtime_root=Path("/private/runtimes"),
        )
        decision_store = SimpleNamespace(consume_approval=Mock())
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

        with (
            patch.object(provider, "_assert_diffusers_offline_host"),
            patch.object(provider, "_diffusers_offline_installed_version", return_value=None),
            patch(
                "agent.inference.diffusers_offline_bundle_store.DiffusersOfflineBundleStore"
            ) as store_type,
            patch(
                "agent.inference.diffusers_offline_bundle_candidate.DiffusersOfflineRuntimeCandidate.from_verified_bundle",
                return_value=candidate,
            ),
            patch(
                "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
            ) as installer_type,
            self.assertRaises(RuntimeConsentCandidateProviderError) as raised,
        ):
            store_type.return_value.verify.return_value = SimpleNamespace(
                archive_path=Path("/private/bundles/exact.zip")
            )
            provider._install_diffusers_offline_approved(
                "a" * 32,
                decision_store=decision_store,
                decision=decision,
                storage=storage,
            )

        self.assertEqual(
            str(raised.exception),
            "diffusers_offline_security_review_required",
        )
        decision_store.consume_approval.assert_not_called()
        installer_type.assert_not_called()

    def test_offline_install_rejects_replaced_archive_before_consuming_approval(self):
        candidate = self.candidate()
        replacement = self.candidate(
            archive_sha256="9" * 64,
            candidate_fingerprint="8" * 64,
        )
        identity = RuntimeConsentIdentity.from_diffusers_offline_candidate(candidate)
        decision = SimpleNamespace(identity=identity, installed_version=None)
        storage = SimpleNamespace(
            app_state_root=Path("/private/app-state"),
            runtime_root=Path("/private/runtimes"),
        )
        decision_store = SimpleNamespace(consume_approval=Mock())
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")

        with (
            patch.object(provider, "_assert_diffusers_offline_host"),
            patch.object(provider, "_diffusers_offline_installed_version", return_value=None),
            patch(
                "agent.inference.diffusers_offline_bundle_store.DiffusersOfflineBundleStore"
            ) as store_type,
            patch(
                "agent.inference.diffusers_offline_bundle_candidate.DiffusersOfflineRuntimeCandidate.from_verified_bundle",
                return_value=replacement,
            ),
            patch(
                "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
            ) as installer_type,
            self.assertRaises(RuntimeConsentCandidateProviderError) as raised,
        ):
            store_type.return_value.verify.return_value = SimpleNamespace(
                archive_path=Path("/private/bundles/replaced.zip")
            )
            provider._install_diffusers_offline_approved(
                "a" * 32,
                decision_store=decision_store,
                decision=decision,
                storage=storage,
            )

        self.assertEqual(str(raised.exception), "runtime_candidate_changed_after_approval")
        decision_store.consume_approval.assert_not_called()
        installer_type.assert_not_called()


    def test_diffusers_pypi_approval_installs_with_local_backend_python(self):
        from agent.inference.diffusers_pypi_acquisition import (
            DiffusersPyPiReleaseSet,
            DiffusersPyPiWheel,
        )
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
        )

        fingerprint = "a" * 64
        package_rows = (
            ("accelerate", "1.16.0", "c" * 64),
            ("diffusers", "0.43.0", "d" * 64),
            ("torch", "2.15.0", "e" * 64),
            ("transformers", "5.24.1", "f" * 64),
        )
        wheels = tuple(
            DiffusersPyPiWheel(
                project=project,
                version=version,
                filename=f"{project}-{version}-py3-none-any.whl",
                url=f"https://files.pythonhosted.org/packages/{project}.whl",
                size_bytes=10,
                sha256=digest,
                requires_python=None,
                requires_dist=(),
            )
            for project, version, digest in package_rows
        )
        release_set = DiffusersPyPiReleaseSet(
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
            wheels=wheels,
            wheelhouse_fingerprint=fingerprint,
        )
        candidate = DiffusersDirectUpstreamCandidate(
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
            wheelhouse_id=fingerprint,
            packages=tuple(
                (project, version, 10, digest)
                for project, version, digest in package_rows
            ),
            candidate_fingerprint="b" * 64,
        )
        identity = RuntimeConsentIdentity.from_diffusers_direct_candidate(candidate)
        decision = SimpleNamespace(identity=identity, installed_version=None)
        app_state = tempfile.TemporaryDirectory(prefix="diffusers-pypi-provider-")
        self.addCleanup(app_state.cleanup)
        storage = SimpleNamespace(
            app_state_root=Path(app_state.name),
            runtime_root=Path(app_state.name) / "runtimes",
        )
        decision_store = SimpleNamespace(
            consume_approval=Mock(return_value=SimpleNamespace(consumed=True))
        )
        installed = (SimpleNamespace(runtime_id="diffusers", version="0.43.0"),)
        provider = RuntimeConsentCandidateProvider(app_version="1.0.0")
        profile = SimpleNamespace(os_name="darwin", architecture="arm64")
        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")

        with (
            patch(
                "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                return_value=profile,
            ),
            patch(
                "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                return_value=True,
            ),
            patch(
                "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                return_value=target,
            ),
            patch(
                "agent.inference.runtime_registry.ManagedRuntimeRegistry.list",
                return_value=[],
            ),
            patch(
                "agent.inference.diffusers_pypi_acquisition.DiffusersPyPiReleaseResolver"
            ) as resolver_type,
            patch.object(
                DiffusersDirectUpstreamCandidate,
                "from_release_set",
                return_value=candidate,
            ),
            patch.object(
                DiffusersDirectUpstreamCandidate,
                "from_acquired_wheelhouse",
                return_value=candidate,
            ),
            patch(
                "agent.inference.runtime_consent_workflow.RuntimeConsentReview.from_diffusers_direct_candidate",
                return_value=SimpleNamespace(
                    identity=identity,
                    approval_ready=True,
                    installed_version=None,
                    is_update=False,
                ),
            ),
            patch(
                "agent.inference.diffusers_wheelhouse_acquisition.DiffusersWheelhouseAcquirer"
            ) as acquirer_type,
            patch(
                "agent.inference.runtime_manifest_v2_installer.RuntimeManifestV2Installer"
            ) as installer_type,
        ):
            resolver_type.return_value.resolve = AsyncMock(return_value=release_set)
            acquirer_type.return_value.acquire = AsyncMock(return_value={})
            installer_type.return_value.install_diffusers_wheelhouse.return_value = installed

            result = provider._install_diffusers_approved(
                "e" * 32,
                decision_store=decision_store,
                decision=decision,
                storage=storage,
            )

        self.assertEqual(result, installed)
        decision_store.consume_approval.assert_called_once_with(
            "e" * 32,
            identity=identity,
            installed_version=None,
        )
        expected_wheelhouse = storage.app_state_root / "diffusers-wheelhouses"
        installer_type.return_value.install_diffusers_wheelhouse.assert_called_once_with(
            candidate=candidate,
            release_set=release_set,
            wheelhouse_root=expected_wheelhouse,
            checkpoint=None,
            cancelled=None,
        )


if __name__ == "__main__":
    unittest.main()
