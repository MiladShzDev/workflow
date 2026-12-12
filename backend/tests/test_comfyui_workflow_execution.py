from __future__ import annotations

import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from agent.inference.comfyui_artifact_resolver import (
    ComfyUIArtifactError,
    ComfyUIManagedReference,
)
from agent.inference.comfyui_execution_api import ComfyUIExecutionArtifact
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIWorkflowNode,
    CompiledComfyUIWorkflow,
)
from agent.inference.comfyui_workflow_execution import (
    ComfyUIWorkflowExecutionError,
    ComfyUIWorkflowExecutionService,
)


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
