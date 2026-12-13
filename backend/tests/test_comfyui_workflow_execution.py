from __future__ import annotations

import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from agent.inference.comfyui_artifact_resolver import (
    ComfyUIArtifactError,
    ComfyUIManagedArtifactRecord,
    ComfyUIManagedReference,
)
from agent.inference.comfyui_execution_api import ComfyUIExecutionArtifact
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIWorkflowNode,
    CompiledComfyUIWorkflow,
)
from agent.inference.comfyui_workflow_execution import (
    ComfyUIVideoOutputInspection,
    ComfyUIWorkflowExecutionError,
    ComfyUIWorkflowExecutionService,
)
from agent.inference.video_output_inspector import inspect_video_output


def _mp4_video() -> bytes:
    import struct

    def box(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(payload), kind) + payload

    def fullbox(kind: bytes, payload: bytes) -> bytes:
        return box(kind, b"\x00\x00\x00\x00" + payload)

    ftyp = box(b"ftyp", b"isom" + struct.pack(">I", 0) + b"isom")
    mdat = box(b"mdat", b"x" * 30)
    mvhd = fullbox(
        b"mvhd",
        struct.pack(">IIII", 0, 0, 1000, 375) + b"\x00" * 80,
    )
    mdhd = fullbox(
        b"mdhd",
        struct.pack(">IIII", 0, 0, 1000, 375) + b"\x00" * 4,
    )
    hdlr = fullbox(b"hdlr", struct.pack(">I4s", 0, b"vide") + b"\x00" * 12)
    sample_entry = box(
        b"avc1", b"\x00" * 24 + struct.pack(">HH", 64, 48) + b"\x00" * 8
    )
    stsd = fullbox(b"stsd", struct.pack(">I", 1) + sample_entry)
    stts = fullbox(b"stts", struct.pack(">III", 1, 3, 125))
    stsz = fullbox(b"stsz", struct.pack(">II", 10, 3))
    stbl = box(b"stbl", stsd + stts + stsz)
    minf = box(b"minf", stbl)
    mdia = box(b"mdia", mdhd + hdlr + minf)
    trak = box(b"trak", mdia)
    moov = box(b"moov", mvhd + trak)
    return ftyp + mdat + moov


class ComfyUIWorkflowExecutionServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.reference = ComfyUIManagedReference("model", "model-main")
        self.template = SimpleNamespace(
            task="image",
            workflow_id="image.v1",
            required_node_package_ids=("core-image",),
        )
        self.spec = SimpleNamespace(nodes=(
            ComfyUIWorkflowNode(
                node_id="1",
                class_type="LoadImage",
                inputs={"image": self.reference},
            ),
        ))
        self.compiled = CompiledComfyUIWorkflow(
            workflow_id="image.v1",
            task="image",
            fingerprint="a" * 64,
            package_fingerprints=("b" * 64,),
            output_node_ids=("9",),
            managed_reference_fingerprint="c" * 64,
            _nodes=(("9", "SaveImage", ()),),
        )
        self.artifact = ComfyUIExecutionArtifact(
            node_id="9",
            kind="image",
            filename="result.png",
            media_type="image/png",
            data=b"\x89PNG\r\n\x1a\n" + b"x" * 16,
            sha256=hashlib.sha256(
                b"\x89PNG\r\n\x1a\n" + b"x" * 16
            ).hexdigest(),
        )
        self.catalog = Mock()
        self.catalog.template_catalog.get.return_value = self.template
        self.catalog.node_admission_catalog = object()
        self.catalog.resolve.return_value = SimpleNamespace(
            spec=self.spec,
            admissions={"LoadImage": object()},
            catalog_fingerprint="d" * 64,
        )
        self.package_verifier = Mock()
        self.package_verifier.verify_closure.return_value = {"core-image": object()}
        self.discovery = SimpleNamespace(
            get_node_inventory=AsyncMock(return_value=object()),
            close=AsyncMock(),
        )
        self.artifact_resolver = Mock()
        self.artifact_resolver.resolve.return_value = object()
        self.compiler = Mock()
        self.compiler.compile.return_value = self.compiled
        self.execution = SimpleNamespace(
            execute=AsyncMock(return_value=(self.artifact,)),
            close=AsyncMock(),
        )
        self.service = ComfyUIWorkflowExecutionService(
            catalog=self.catalog,
            package_verifier=self.package_verifier,
            discovery_client=self.discovery,
            artifact_resolver=self.artifact_resolver,
            compiler=self.compiler,
            execution_client=self.execution,
        )

    async def test_executes_only_catalogued_image_template(self):
        result = await self.service.execute(
            template_id="image",
            template_version="1.0.0",
            parameters={"prompt": "a landscape"},
            artifact_records={"model:model-main": object()},
            timeout_seconds=30,
            expected_task="image",
        )
        self.assertEqual(result.task, "image")
        self.assertEqual(result.workflow_fingerprint, "a" * 64)
        self.package_verifier.verify_closure.assert_called_once()
        self.artifact_resolver.resolve.assert_called_once()
        self.execution.execute.assert_awaited_once_with(
            self.compiled, timeout_seconds=30
        )

    async def test_execute_compatible_resolves_from_trusted_model_record(self):
        compatible = SimpleNamespace(
            template_id="image",
            version="1.0.0",
            task="image",
            nodes=(SimpleNamespace(inputs={"model": self.reference}),),
        )
        self.catalog.template_catalog.resolve_compatible.return_value = compatible
        model_record = ComfyUIManagedArtifactRecord(
            reference=self.reference,
            relative_path="model.safetensors",
            size_bytes=32,
            sha256="d" * 64,
            model_category="checkpoints",
            model_architecture="diffusion-transformer",
            artifact_format="safetensors",
        )
        result = await self.service.execute_compatible(
            task="image",
            mode="text_to_image",
            primary_model_reference_id="model-main",
            parameters={"prompt": "a landscape"},
            artifact_records={"model:model-main": model_record},
            timeout_seconds=30,
        )
        self.assertEqual(result.task, "image")
        self.catalog.template_catalog.resolve_compatible.assert_called_once_with(
            model_architecture="diffusion-transformer",
            task="image",
            artifact_format="safetensors",
            mode="text_to_image",
        )

    async def test_execute_compatible_rejects_missing_model_capabilities(self):
        model_record = ComfyUIManagedArtifactRecord(
            reference=self.reference,
            relative_path="model.safetensors",
            size_bytes=32,
            sha256="d" * 64,
            model_category="checkpoints",
        )
        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError, "COMFYUI_MODEL_CAPABILITY_UNAVAILABLE"
        ):
            await self.service.execute_compatible(
                task="image",
                mode="text_to_image",
                primary_model_reference_id="model-main",
                parameters={"prompt": "a landscape"},
                artifact_records={"model:model-main": model_record},
                timeout_seconds=30,
            )
        self.catalog.template_catalog.resolve_compatible.assert_not_called()

    async def test_execute_compatible_rejects_unbound_primary_model(self):
        compatible = SimpleNamespace(
            template_id="image",
            version="1.0.0",
            nodes=(SimpleNamespace(
                inputs={"model": ComfyUIManagedReference("model", "another-model")}
            ),),
        )
        self.catalog.template_catalog.resolve_compatible.return_value = compatible
        model_record = ComfyUIManagedArtifactRecord(
            reference=self.reference,
            relative_path="model.safetensors",
            size_bytes=32,
            sha256="d" * 64,
            model_category="checkpoints",
            model_architecture="diffusion-transformer",
            artifact_format="safetensors",
        )
        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError,
            "COMFYUI_MODEL_NOT_BOUND_TO_WORKFLOW_TEMPLATE",
        ):
            await self.service.execute_compatible(
                task="image",
                mode="text_to_image",
                primary_model_reference_id="model-main",
                parameters={"prompt": "a landscape"},
                artifact_records={"model:model-main": model_record},
                timeout_seconds=30,
            )
        self.execution.execute.assert_not_awaited()

    async def test_video_outputs_are_inspected_by_common_video_contract(self):
        video_data = _mp4_video()
        self.template.task = "video"
        self.template.workflow_id = "video.v1"
        self.compiled = CompiledComfyUIWorkflow(
            workflow_id="video.v1",
            task="video",
            fingerprint="a" * 64,
            package_fingerprints=("b" * 64,),
            output_node_ids=("9",),
            managed_reference_fingerprint="c" * 64,
            _nodes=(("9", "SaveVideo", ()),),
        )
        self.compiler.compile.return_value = self.compiled
        self.artifact = ComfyUIExecutionArtifact(
            node_id="9",
            kind="video",
            filename="result.mp4",
            media_type="video/mp4",
            data=video_data,
            sha256=hashlib.sha256(video_data).hexdigest(),
        )
        self.execution.execute.return_value = (self.artifact,)

        result = await self.service.execute(
            template_id="video",
            template_version="1.0.0",
            parameters={"prompt": "a moving landscape"},
            artifact_records={"model:model-main": object()},
            timeout_seconds=30,
            expected_task="video",
        )

        self.assertEqual(len(result.video_output_inspections), 1)
        inspection = result.video_output_inspections[0]
        self.assertEqual(inspection.container, "mp4")
        self.assertEqual(inspection.codec, "avc1")
        self.assertEqual((inspection.width, inspection.height), (64, 48))
        self.assertEqual(inspection.frame_count, 3)
        self.assertAlmostEqual(inspection.fps, 8.0)
        self.assertAlmostEqual(inspection.duration_seconds, 0.375)

    async def test_rejects_video_formats_without_common_inspector_support(self):
        self.template.task = "video"
        self.template.workflow_id = "video.v1"
        self.compiled = CompiledComfyUIWorkflow(
            workflow_id="video.v1",
            task="video",
            fingerprint="a" * 64,
            package_fingerprints=("b" * 64,),
            output_node_ids=("9",),
            managed_reference_fingerprint="c" * 64,
            _nodes=(("9", "SaveVideo", ()),),
        )
        self.compiler.compile.return_value = self.compiled
        data = b"\x1a\x45\xdf\xa3" + b"x" * 32
        self.artifact = ComfyUIExecutionArtifact(
            node_id="9",
            kind="video",
            filename="result.webm",
            media_type="video/webm",
            data=data,
            sha256=hashlib.sha256(data).hexdigest(),
        )
        self.execution.execute.return_value = (self.artifact,)

        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError,
            "COMFYUI_WORKFLOW_VIDEO_OUTPUT_INVALID",
        ):
            await self.service.execute(
                template_id="video",
                template_version="1.0.0",
                parameters={"prompt": "a moving landscape"},
                artifact_records={"model:model-main": object()},
                timeout_seconds=30,
                expected_task="video",
            )

    def test_video_inspection_evidence_enforces_container_codec_and_decode_contract(self):
        metadata = inspect_video_output(_mp4_video(), media_type="video/mp4")
        valid = ComfyUIVideoOutputInspection.from_metadata(metadata)
        self.assertEqual(valid.container, "mp4")
        self.assertEqual(valid.inspection_level, "container_and_timing")

        invalid_overrides = (
            {"media_type": "video/x-msvideo"},
            {"extension": ".avi"},
            {"codec": "MJPG"},
            {"inspection_level": "decoded_frames"},
            {"frame_decode_status": "complete"},
            {"fps": 24.0},
            {"codec": "unknown"},
            {"frame_count": 1_000_001},
        )
        for override in invalid_overrides:
            with self.subTest(override=override), self.assertRaisesRegex(
                ComfyUIWorkflowExecutionError,
                "COMFYUI_WORKFLOW_VIDEO_INSPECTION_INVALID",
            ):
                ComfyUIVideoOutputInspection.from_metadata(
                    {**metadata, **override}
                )

    def test_video_inspection_evidence_accepts_decoded_avi_contract(self):
        inspection = ComfyUIVideoOutputInspection(
            container="avi",
            media_type="video/x-msvideo",
            extension=".avi",
            codec="MJPG",
            width=640,
            height=480,
            frame_count=3,
            fps=8.0,
            duration_seconds=0.375,
            inspection_level="decoded_frames",
            frame_decode_status="complete",
        )
        self.assertEqual(inspection.frame_decode_status, "complete")

    def test_video_inspection_evidence_rejects_untrusted_metadata_shape(self):
        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError,
            "COMFYUI_WORKFLOW_VIDEO_INSPECTION_INVALID",
        ):
            ComfyUIVideoOutputInspection.from_metadata(None)

        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError,
            "COMFYUI_WORKFLOW_VIDEO_INSPECTION_INVALID",
        ):
            ComfyUIVideoOutputInspection.from_metadata({"container": "mp4"})

    async def test_rejects_task_mismatch_before_package_verification(self):
        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError, "COMFYUI_WORKFLOW_TASK_MISMATCH"
        ):
            await self.service.execute(
                template_id="image",
                template_version="1.0.0",
                parameters={},
                artifact_records={},
                timeout_seconds=30,
                expected_task="video",
            )
        self.package_verifier.verify_closure.assert_not_called()

    async def test_rejects_wrong_kind_or_unbound_output_node(self):
        self.execution.execute.return_value = (
            ComfyUIExecutionArtifact(
                node_id="8",
                kind="image",
                filename="result.png",
                media_type="image/png",
                data=b"\x89PNG\r\n\x1a\n" + b"x" * 16,
                sha256=hashlib.sha256(
                    b"\x89PNG\r\n\x1a\n" + b"x" * 16
                ).hexdigest(),
            ),
        )
        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError,
            "COMFYUI_WORKFLOW_OUTPUT_CONTRACT_INVALID",
        ):
            await self.service.execute(
                template_id="image",
                template_version="1.0.0",
                parameters={},
                artifact_records={"model:model-main": object()},
                timeout_seconds=30,
            )

    async def test_rejects_missing_managed_artifact_record(self):
        self.artifact_resolver.resolve.side_effect = ComfyUIArtifactError(
            "COMFYUI_MANAGED_REFERENCE_UNRESOLVED"
        )
        with self.assertRaisesRegex(
            ComfyUIWorkflowExecutionError,
            "COMFYUI_MANAGED_REFERENCE_UNRESOLVED",
        ):
            await self.service.execute(
                template_id="image",
                template_version="1.0.0",
                parameters={},
                artifact_records={},
                timeout_seconds=30,
            )
        self.execution.execute.assert_not_awaited()

    async def test_closes_owned_clients(self):
        await self.service.close()
        self.discovery.close.assert_awaited_once()
        self.execution.close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
