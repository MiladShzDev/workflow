"""Compose ComfyUI package, workflow, artifact and execution authorities.

The service is model-family neutral: image/video support is supplied only by
versioned application-owned templates and admitted node-package closures.
"""
from __future__ import annotations

import asyncio
import re
from collections.abc import Mapping
from dataclasses import dataclass

from agent.inference.comfyui_artifact_resolver import (
    ComfyUIManagedArtifactRecord,
    ComfyUIManagedArtifactResolver,
    ComfyUIManagedReference,
)
from agent.inference.comfyui_catalog import ComfyUIWorkflowCatalog
from agent.inference.comfyui_execution_api import (
    ComfyUIExecutionApiClient,
    ComfyUIExecutionArtifact,
)
from agent.inference.comfyui_package_verifier import ComfyUINodePackageVerifier
from agent.inference.comfyui_workflow_compiler import (
    CompiledComfyUIWorkflow,
    ComfyUIWorkflowCompiler,
)
from agent.inference.comfyui_api_client import ComfyUIReadOnlyApiClient

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MAX_TIMEOUT_SECONDS = 6 * 60 * 60


class ComfyUIWorkflowExecutionError(RuntimeError):
    """Stable error raised while composing one approved workflow execution."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowExecutionResult:
    """Execution outputs bound to the exact template, catalog and compiled graph."""

    task: str
    workflow_id: str
    workflow_fingerprint: str
    catalog_fingerprint: str
    package_fingerprints: tuple[str, ...]
    artifacts: tuple[ComfyUIExecutionArtifact, ...]

    def __post_init__(self) -> None:
        if (
            self.task not in {"image", "video"}
            or not isinstance(self.workflow_id, str)
            or not self.workflow_id
            or not isinstance(self.workflow_fingerprint, str)
            or _SHA256.fullmatch(self.workflow_fingerprint) is None
            or not isinstance(self.catalog_fingerprint, str)
            or _SHA256.fullmatch(self.catalog_fingerprint) is None
            or not isinstance(self.package_fingerprints, tuple)
            or any(
                not isinstance(item, str) or _SHA256.fullmatch(item) is None
                for item in self.package_fingerprints
            )
            or not isinstance(self.artifacts, tuple)
            or not 1 <= len(self.artifacts) <= 64
            or any(
                not isinstance(item, ComfyUIExecutionArtifact)
                or item.kind != self.task
                for item in self.artifacts
            )
        ):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_RESULT_INVALID"
            )


class ComfyUIWorkflowExecutionService:
    """Run only a catalogued template against verified packages and artifacts."""

    def __init__(
        self,
        *,
        catalog: ComfyUIWorkflowCatalog,
        package_verifier: ComfyUINodePackageVerifier,
        discovery_client: ComfyUIReadOnlyApiClient,
        artifact_resolver: ComfyUIManagedArtifactResolver,
        compiler: ComfyUIWorkflowCompiler,
        execution_client: ComfyUIExecutionApiClient,
    ) -> None:
        required = (
            (catalog, "resolve"),
            (package_verifier, "verify_closure"),
            (discovery_client, "get_node_inventory"),
            (artifact_resolver, "resolve"),
            (compiler, "compile"),
            (execution_client, "execute"),
        )
        if any(not callable(getattr(owner, method, None)) for owner, method in required):
            raise ValueError("comfyui_workflow_execution_composition_invalid")
        if not callable(getattr(getattr(catalog, "template_catalog", None), "get", None)):
            raise ValueError("comfyui_workflow_template_catalog_required")
        if getattr(catalog, "node_admission_catalog", None) is None:
            raise ValueError("comfyui_node_admission_catalog_required")
        self._catalog = catalog
        self._package_verifier = package_verifier
        self._discovery_client = discovery_client
        self._artifact_resolver = artifact_resolver
        self._compiler = compiler
        self._execution_client = execution_client

    @staticmethod
    def _managed_references(spec) -> tuple[ComfyUIManagedReference, ...]:
        references: dict[str, ComfyUIManagedReference] = {}
        nodes = getattr(spec, "nodes", None)
        if not isinstance(nodes, tuple):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_SPEC_INVALID"
            )
        for node in nodes:
            inputs = getattr(node, "inputs", None)
            if not isinstance(inputs, Mapping):
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_SPEC_INVALID"
                )
            for value in inputs.values():
                if isinstance(value, ComfyUIManagedReference):
                    key = f"{value.kind}:{value.reference_id}"
                    references[key] = value
        return tuple(references[key] for key in sorted(references))

    async def execute(
        self,
        *,
        template_id: str,
        template_version: str,
        parameters: Mapping[str, object],
        artifact_records: Mapping[str, ComfyUIManagedArtifactRecord],
        timeout_seconds: int,
        expected_task: str | None = None,
    ) -> ComfyUIWorkflowExecutionResult:
        """Resolve, verify, compile and execute one exact image or video template."""
        if (
            not isinstance(template_id, str)
            or not template_id
            or len(template_id) > 128
            or not isinstance(template_version, str)
            or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", template_version)
            or not isinstance(parameters, Mapping)
            or not isinstance(artifact_records, Mapping)
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= _MAX_TIMEOUT_SECONDS
            or expected_task not in {None, "image", "video"}
        ):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_INPUT_INVALID"
            )
        try:
            template = self._catalog.template_catalog.get(
                template_id, template_version
            )
            if expected_task is not None and template.task != expected_task:
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_TASK_MISMATCH"
                )
            installed = await asyncio.to_thread(
                self._package_verifier.verify_closure,
                self._catalog.node_admission_catalog,
                template.required_node_package_ids,
            )
            inventory = await self._discovery_client.get_node_inventory()
            resolution = self._catalog.resolve(
                template_id,
                template_version,
                parameters,
                inventory=inventory,
                installed_packages=installed,
            )
            references = self._managed_references(resolution.spec)
            resolved_references = await asyncio.to_thread(
                self._artifact_resolver.resolve,
                references=references,
                records=artifact_records,
            )
            compiled = self._compiler.compile(
                resolution.spec,
                inventory=inventory,
                admissions=resolution.admissions,
                managed_references=resolved_references,
            )
            if (
                not isinstance(compiled, CompiledComfyUIWorkflow)
                or compiled.task != template.task
                or compiled.workflow_id != template.workflow_id
            ):
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_COMPILATION_INVALID"
                )
            artifacts = await self._execution_client.execute(
                compiled,
                timeout_seconds=timeout_seconds,
            )
            if (
                not isinstance(artifacts, tuple)
                or not artifacts
                or any(
                    not isinstance(item, ComfyUIExecutionArtifact)
                    or item.node_id not in compiled.output_node_ids
                    or item.kind != template.task
                    for item in artifacts
                )
            ):
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_OUTPUT_CONTRACT_INVALID"
                )
            return ComfyUIWorkflowExecutionResult(
                task=template.task,
                workflow_id=compiled.workflow_id,
                workflow_fingerprint=compiled.fingerprint,
                catalog_fingerprint=resolution.catalog_fingerprint,
                package_fingerprints=compiled.package_fingerprints,
                artifacts=artifacts,
            )
        except ComfyUIWorkflowExecutionError:
            raise
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            code = getattr(exc, "code", None)
            if isinstance(code, str) and re.fullmatch(r"[A-Z0-9_]{1,96}", code):
                raise ComfyUIWorkflowExecutionError(code) from exc
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_FAILED"
            ) from exc
        except Exception as exc:
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_FAILED"
            ) from exc

    async def close(self) -> None:
        """Close only the HTTP clients owned by this execution composition."""
        await self._discovery_client.close()
        await self._execution_client.close()
