"""Trusted Local composition for the universal ComfyUI video Driver.

All Runtime, catalog, model-inventory and artifact authorities remain injected
from application-owned configuration. This module only wires the existing
ComfyUI process/workflow components to one fixed loopback endpoint.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agent.inference.comfyui_api_client import ComfyUIReadOnlyApiClient
from agent.inference.comfyui_artifact_resolver import ComfyUIManagedArtifactResolver
from agent.inference.comfyui_catalog import (
    ComfyUINodeAdmissionCatalog,
    ComfyUIWorkflowCatalog,
    ComfyUIWorkflowTemplateCatalog,
)
from agent.inference.comfyui_execution_api import ComfyUIExecutionApiClient
from agent.inference.comfyui_local_process_host import ComfyUILocalProcessHost
from agent.inference.comfyui_package_verifier import ComfyUINodePackageVerifier
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessLaunchSpec,
    ComfyUIProcessSupervisor,
)
from agent.inference.comfyui_video_driver_composition import (
    ComfyUIVideoDriverComposition,
)
from agent.inference.comfyui_workflow_compiler import ComfyUIWorkflowCompiler
from agent.inference.comfyui_workflow_execution import (
    ComfyUIWorkflowExecutionService,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoRuntimeIdentity,
)


class ComfyUILocalCompositionError(ValueError):
    """Stable configuration failure for Trusted Local ComfyUI composition."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def build_comfyui_local_video_driver_composition(
    *,
    runtime_identity: VideoRuntimeIdentity,
    runtime_root: Path,
    executable: Path,
    package_store_root: Path,
    comfyui_data_root: Path,
    model_roots: tuple[Path, ...],
    node_admission_catalog: ComfyUINodeAdmissionCatalog,
    template_catalog: ComfyUIWorkflowTemplateCatalog,
    artifact_records_factory: Callable[[VideoExecutionRequest], Any],
    enable_custom_nodes: bool = False,
    port: int = 8188,
    startup_timeout_seconds: float = 180.0,
) -> ComfyUIVideoDriverComposition:
    """Build one fixed-endpoint local process/workflow/Driver composition.

    Runtime identity and immutable catalogs must come from the existing
    application Runtime and catalog authorities. No model or package trust
    records are created here. The caller supplies the managed-inventory
    resolver; request paths are never accepted as artifact records.
    """
    if (
        not isinstance(runtime_identity, VideoRuntimeIdentity)
        or not isinstance(runtime_root, Path)
        or not isinstance(executable, Path)
        or not isinstance(package_store_root, Path)
        or not isinstance(comfyui_data_root, Path)
        or not isinstance(model_roots, tuple)
        or any(not isinstance(item, Path) for item in model_roots)
        or not isinstance(node_admission_catalog, ComfyUINodeAdmissionCatalog)
        or not isinstance(template_catalog, ComfyUIWorkflowTemplateCatalog)
        or not callable(artifact_records_factory)
        or type(enable_custom_nodes) is not bool
        or isinstance(port, bool)
        or not isinstance(port, int)
        or not 1024 <= port <= 65535
        or isinstance(startup_timeout_seconds, bool)
        or not isinstance(startup_timeout_seconds, (int, float))
        or not 1 <= startup_timeout_seconds <= 600
    ):
        raise ComfyUILocalCompositionError(
            "COMFYUI_LOCAL_COMPOSITION_CONFIGURATION_INVALID"
        )

    host_target = RuntimeInferenceHostTarget(
        runtime_identity.target.os_name,
        runtime_identity.target.architecture,
        runtime_identity.target.abi,
        runtime_identity.target.backend,
    )
    host = ComfyUILocalProcessHost(
        port=port,
        startup_timeout_seconds=float(startup_timeout_seconds),
    )
    supervisor = ComfyUIProcessSupervisor(host)
    endpoint = host.endpoint
    if endpoint is None:
        raise ComfyUILocalCompositionError(
            "COMFYUI_LOCAL_COMPOSITION_ENDPOINT_UNAVAILABLE"
        )

    discovery_client = ComfyUIReadOnlyApiClient(endpoint)
    execution_client = ComfyUIExecutionApiClient(
        endpoint,
        owned_process_check=supervisor.is_owned_process,
        execution_lease=asyncio.Lock(),
    )
    catalog = ComfyUIWorkflowCatalog(
        node_admission_catalog=node_admission_catalog,
        template_catalog=template_catalog,
    )
    workflow_service = ComfyUIWorkflowExecutionService(
        catalog=catalog,
        package_verifier=ComfyUINodePackageVerifier(package_store_root),
        discovery_client=discovery_client,
        artifact_resolver=ComfyUIManagedArtifactResolver(comfyui_data_root),
        compiler=ComfyUIWorkflowCompiler(),
        execution_client=execution_client,
    )

    def launch_spec_factory(request: VideoExecutionRequest) -> ComfyUIProcessLaunchSpec:
        identity = request.runtime_identity
        if identity != runtime_identity or request.runtime_id != runtime_identity.runtime_id:
            raise ComfyUILocalCompositionError(
                "COMFYUI_LOCAL_RUNTIME_IDENTITY_MISMATCH"
            )
        template = template_catalog.resolve_compatible(
            model_architecture=request.model.architecture,
            task="video",
            artifact_format=request.model.artifact_format,
            mode=request.mode,
        )
        package_plan = node_admission_catalog.resolve_package_set(
            template.required_node_package_ids
        )
        package_ids = tuple(
            sorted(item.package_id for item in package_plan.packages)
        )
        return ComfyUIProcessLaunchSpec(
            runtime_version=runtime_identity.version,
            runtime_fingerprint=runtime_identity.candidate_fingerprint,
            package_set_fingerprint=package_plan.plan_fingerprint,
            executable=executable,
            runtime_root=runtime_root,
            package_store_root=package_store_root,
            comfyui_data_root=comfyui_data_root,
            model_roots=model_roots,
            package_ids=package_ids,
            enable_custom_nodes=enable_custom_nodes,
            execution_mode="trusted_local",
        )

    try:
        return ComfyUIVideoDriverComposition(
            runtime_id=runtime_identity.runtime_id,
            host_targets=(host_target,),
            workflow_execution_service=workflow_service,
            process_supervisor=supervisor,
            launch_spec_factory=launch_spec_factory,
            artifact_records_factory=artifact_records_factory,
            execution_mode="trusted_local",
        )
    except Exception:
        # Construction has not launched ComfyUI, but owned HTTP clients still
        # need deterministic cleanup if a binding invariant rejects composition.
        async def close_clients() -> None:
            await execution_client.close()
            await discovery_client.close()

        try:
            asyncio.get_running_loop().create_task(close_clients())
        except RuntimeError:
            asyncio.run(close_clients())
        raise
