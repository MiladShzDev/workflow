from __future__ import annotations

import asyncio
import hashlib
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, patch

from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoRuntimeIdentity,
)
from agent.inference.wan_video_driver import (
    UMT5_FILENAME,
    UMT5_REPOSITORY,
    UMT5_SOURCE,
    WAN_DRIVER_ID,
    WAN_HOST_TARGET,
    WAN_MODE,
    WAN_PLATFORM_TARGET,
    WAN_REPOSITORY,
    WAN_RUNTIME_ID,
    WAN_VAE_FILENAME,
    WanStableDiffusionCppVideoDriver,
    WanVideoPackageError,
    has_exact_wan_component_source,
    has_verified_wan_component,
    record_wan_component_provenance,
    resolve_wan_video_model,
)


class _FakeAdapter:
    def __init__(self) -> None:
        self.calls = []

    async def generate_video(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "bytes": b"V" * 32,
            "media_type": "video/x-msvideo",
            "width": 480,
            "height": 864,
            "frame_count": 33,
            "fps": 16.0,
            "diagnostics": {
                "effective_settings": {"cpu_threads": kwargs["cpu_threads"]},
                "actual_backend_status": "unverified",
                "device_selection_status": "unverified",
            },
        }


class _FakeScheduler:
    def __init__(self) -> None:
        self.calls = []

    async def execute(self, *, request_id, profile, operation, stage_requirements):
        self.calls.append((request_id, profile, stage_requirements))
        return await operation(1800, "low", 2, ())


class WanVideoDriverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.revision = "a" * 40
        self.encoder_revision = "b" * 40
        self.package = self.root / "off-grid-ai--Wan2.2-TI2V-5B-GGUF"
        self.package.mkdir()
        self.primary_name = "Wan2.2-TI2V-5B-Q4_K_S.gguf"
        self.primary = self.package / self.primary_name
        self.vae = self.package / WAN_VAE_FILENAME
        self.encoder_root = self.root / "video-components" / "umt5-pinned"
        self.encoder_root.mkdir(parents=True)
        self.encoder = self.encoder_root / UMT5_FILENAME
        self.primary.write_bytes(b"wan primary model fixture")
        self.vae.write_bytes(b"wan vae fixture")
        self.encoder.write_bytes(b"umt5 text encoder fixture")
        self._write_package_markers()
        self._write_encoder_provenance()
        self.model_entry = {
            "model_id": f"{WAN_REPOSITORY}:{self.primary_name}",
            "path": str(self.primary),
            "source": {
                "kind": "hugging_face",
                "model_id": WAN_REPOSITORY,
                "revision": self.revision,
                "trust_tier": "user_supplied",
                "artifact_id": self.primary_name,
            },
        }
        self.resolution = resolve_wan_video_model(self.model_entry, self.root)
        self.executable = self.root / "sd-cli"
        self.executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.executable.chmod(0o755)

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def _record(path: Path, name: str) -> dict:
        payload = path.read_bytes()
        return {
            "filename": name,
            "path": str(path),
            "size_bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "git_sha1": None,
        }

    def _write_package_markers(self) -> None:
        records = [
            self._record(self.primary, self.primary_name),
            self._record(self.vae, WAN_VAE_FILENAME),
        ]
        source_records = [
            {
                "filename": item["filename"],
                "sha256": item["sha256"],
                "git_sha1": None,
                "size_bytes": item["size_bytes"],
            }
            for item in records
        ]
        package_manifest = {
            "repo_id": WAN_REPOSITORY,
            "revision": self.revision,
            "package_type": "gguf",
            "model_metadata": {"pipeline_tag": "text-to-video"},
            "files": source_records,
        }
        completion = {
            "repo_id": WAN_REPOSITORY,
            "revision": self.revision,
            "package_type": "gguf",
            "files": records,
            "status": "downloaded_digest_verified_and_gguf_validated",
            "package_complete": True,
        }
        (self.package / ".myagent-package.json").write_text(
            json.dumps(package_manifest), encoding="utf-8"
        )
        (self.package / ".myagent-package-complete.json").write_text(
            json.dumps(completion), encoding="utf-8"
        )

    def _write_encoder_provenance(self) -> None:
        payload = self.encoder.read_bytes()
        record = {
            "role": "text_encoder",
            "repo_id": UMT5_REPOSITORY,
            "revision": self.encoder_revision,
            "filename": UMT5_FILENAME,
            "source_path": UMT5_SOURCE,
            "relative_path": self.encoder.relative_to(self.root).as_posix(),
            "size_bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
        folder = self.root / "video-components"
        (folder / ".myagent-component-provenance.json").write_text(
            json.dumps({"schema_version": 1, "artifacts": [record]}),
            encoding="utf-8",
        )

    def _request(self) -> VideoExecutionRequest:
        return VideoExecutionRequest(
            request_id="wan-driver-test",
            runtime_id=WAN_RUNTIME_ID,
            host_target=WAN_HOST_TARGET,
            model=self.resolution.model,
            mode=WAN_MODE,
            prompt="A quiet coastal landscape",
            parameters={
                "width": 480,
                "height": 864,
                "num_frames": 33,
                "steps": 20,
                "cfg_scale": 6.0,
                "fps": 16,
                "seed": 42,
                "negative_prompt": "",
                "resource_profile": "quiet",
            },
            artifacts=self.resolution.execution_artifacts(),
            timeout_seconds=6 * 60 * 60,
            runtime_identity=VideoRuntimeIdentity(
                runtime_id=WAN_RUNTIME_ID,
                version="2.4.1",
                target=WAN_PLATFORM_TARGET,
                candidate_fingerprint="d" * 64,
                package_sha256="b" * 64,
                manifest_sequence=17,
                manifest_sha256="c" * 64,
            ),
        )

    def test_exact_completed_model_and_sidecars_resolve(self) -> None:
        self.assertTrue(self.resolution.ready)
        self.assertEqual(self.resolution.model.architecture, "wan22_ti2v")
        self.assertEqual(
            {item.role for item in self.resolution.execution_artifacts()},
            {"primary_model", "vae", "text_encoder"},
        )
        self.assertTrue(all(
            item.package_root == self.root
            for item in self.resolution.execution_artifacts()
        ))

    def test_loose_or_unpinned_model_file_is_rejected(self) -> None:
        with self.assertRaises(WanVideoPackageError) as raised:
            resolve_wan_video_model(
                {"model_id": self.model_entry["model_id"], "path": str(self.primary)},
                self.root,
            )
        self.assertEqual(raised.exception.code, "WAN_MODEL_IDENTITY_UNVERIFIED")

    def test_missing_umt5_provenance_blocks_readiness(self) -> None:
        (self.root / "video-components" / ".myagent-component-provenance.json").unlink()
        with self.assertRaises(WanVideoPackageError) as raised:
            resolve_wan_video_model(self.model_entry, self.root)
        self.assertEqual(raised.exception.code, "WAN_COMPONENT_PROVENANCE_MISSING")

    def test_sidecar_digest_drift_blocks_model_resolution(self) -> None:
        self.encoder.write_bytes(b"umt5 text encoder fixTure")
        with self.assertRaises(WanVideoPackageError) as raised:
            resolve_wan_video_model(self.model_entry, self.root)
        self.assertEqual(raised.exception.code, "MODEL_COMPONENT_DIGEST_MISMATCH")

    def test_dependency_plan_requires_exact_source_revision_and_digest(self) -> None:
        encoder_source = {
            "role": "text_encoder",
            "repo_id": UMT5_REPOSITORY,
            "revision": self.encoder_revision,
            "filename": UMT5_FILENAME,
            "source_path": UMT5_SOURCE,
            "size_bytes": self.encoder.stat().st_size,
            "sha256": hashlib.sha256(self.encoder.read_bytes()).hexdigest(),
        }
        self.assertTrue(has_exact_wan_component_source(self.root, encoder_source))
        self.assertFalse(has_exact_wan_component_source(
            self.root, {**encoder_source, "revision": "c" * 40}
        ))
        vae_source = {
            "role": "vae",
            "repo_id": WAN_REPOSITORY,
            "revision": self.revision,
            "filename": WAN_VAE_FILENAME,
            "source_path": WAN_VAE_FILENAME,
            "size_bytes": self.vae.stat().st_size,
            "sha256": hashlib.sha256(self.vae.read_bytes()).hexdigest(),
        }
        self.assertTrue(has_exact_wan_component_source(self.root, vae_source))

    def test_component_provenance_is_written_only_for_verified_download_result(self) -> None:
        folder = self.root / "video-components" / "new-pinned-revision"
        folder.mkdir()
        path = folder / UMT5_FILENAME
        payload = b"new pinned encoder bytes"
        path.write_bytes(payload)
        digest = hashlib.sha256(payload).hexdigest()
        record_wan_component_provenance(self.root, {
            "repo_id": UMT5_REPOSITORY,
            "revision": self.encoder_revision,
            "filename": UMT5_FILENAME,
            "source_path": UMT5_SOURCE,
            "expected_sha256": digest,
            "model_store_root": str(folder),
            "result": {
                "status": "downloaded_and_digest_verified",
                "model_id": UMT5_REPOSITORY,
                "revision": self.encoder_revision,
                "artifact_filename": UMT5_FILENAME,
                "path": str(path),
                "size_bytes": len(payload),
                "sha256": digest,
            },
        })
        self.assertTrue(has_verified_wan_component(self.root, "text_encoder", path))

    def test_inventory_matcher_requires_exact_wan_identity_and_video_capability(self) -> None:
        driver = WanStableDiffusionCppVideoDriver()
        self.assertTrue(driver.matches_inventory_model({
            "model_id": (
                f"{WAN_REPOSITORY}:Wan2.2-TI2V-5B-Q4_K_S.gguf"
            ),
            "detected_capabilities": ["video-generation"],
        }))
        self.assertFalse(driver.matches_inventory_model({
            "model_id": (
                f"{WAN_REPOSITORY}:Wan2.2-TI2V-5B-Q4_K_S.gguf"
            ),
            "detected_capabilities": ["text-generation"],
        }))
        self.assertFalse(driver.matches_inventory_model({
            "model_id": "community/unverified-wan-model",
            "detected_capabilities": ["video-generation"],
        }))

    def test_product_execution_requires_application_composed_dependencies(self) -> None:
        from agent.inference.video_generation_product_orchestration import (
            VideoGenerationProductError,
        )

        driver = WanStableDiffusionCppVideoDriver()
        with self.assertRaisesRegex(
            VideoGenerationProductError,
            "VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE",
        ):
            asyncio.run(driver.execute_product(None, object()))

    def test_driver_rejects_other_host_or_mode(self) -> None:
        driver = WanStableDiffusionCppVideoDriver(
            adapter=_FakeAdapter(),
            scheduler=_FakeScheduler(),
            runtime_executable_resolver=lambda _identity: self.executable,
        )
        request = self._request()
        self.assertTrue(driver.descriptor.matches(request))
        self.assertTrue(driver.supports(request))
        other_host_target = RuntimeInferenceHostTarget(
            "linux", "x86_64", "generic", "cpu"
        )
        other_host = replace(
            request,
            host_target=other_host_target,
            runtime_identity=replace(
                request.runtime_identity,
                target=PlatformTarget("linux", "x86_64", "cpu", "generic"),
            ),
        )
        self.assertFalse(driver.supports(other_host))
        other_mode = replace(request, mode="image_to_video")
        self.assertFalse(driver.supports(other_mode))
        invalid_parameters = replace(
            request,
            parameters={**dict(request.parameters), "width": 257},
        )
        self.assertFalse(driver.supports(invalid_parameters))
        self.assertEqual(driver.descriptor.driver_id, WAN_DRIVER_ID)

    def test_driver_dispatches_once_and_preserves_result_provenance(self) -> None:
        adapter = _FakeAdapter()
        scheduler = _FakeScheduler()
        driver = WanStableDiffusionCppVideoDriver(
            adapter=adapter,
            scheduler=scheduler,
            runtime_executable_resolver=lambda _identity: self.executable,
        )
        request = self._request()
        result = asyncio.run(driver.execute(request))
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual(len(scheduler.calls), 1)
        self.assertEqual(result.driver_id, WAN_DRIVER_ID)
        self.assertEqual(result.runtime_id, WAN_RUNTIME_ID)
        self.assertEqual(result.runtime_identity, request.runtime_identity)
        self.assertEqual(result.model, request.model)
        self.assertEqual(result.artifact_fingerprint, request.artifact_fingerprint)
        self.assertEqual(result.data, b"V" * 32)
        self.assertEqual(result.diagnostics["actual_backend_status"], "unverified")


class WanChatPreflightContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_readiness_declares_versioned_profile_schema(self) -> None:
        with patch(
            "agent.inference.wan_video_driver.resolve_video_driver_readiness",
            new=AsyncMock(return_value={}),
        ) as resolve:
            await WanStableDiffusionCppVideoDriver().resolve_readiness({})
        self.assertEqual(
            resolve.await_args.kwargs["preflight"]["profile_schema"],
            "video_generation_profile_v1",
        )

if __name__ == "__main__":
    unittest.main()
