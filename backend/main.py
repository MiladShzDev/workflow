import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel

from agent.inference.bundled_runtime_inference_adapters import (
    build_bundled_runtime_inference_adapters,
)
from agent.inference.cogvideox_video_driver import (
    COGVIDEOX_DRIVER_ID,
    CogVideoXDiffusersVideoDriver,
    resolve_cogvideox_runtime_executable,
)
from agent.inference.cogvideox_video_model import resolve_cogvideox_video_model
from agent.inference.comfyui_execution_api import ComfyUIExecutionApiClient
from agent.inference.comfyui_local_video_composition import (
    build_comfyui_local_video_driver_composition,
)
from agent.inference.comfyui_native_workflow_product import (
    ComfyUINativeWorkflowProductService,
)
from agent.inference.comfyui_user_process_binding import (
    ComfyUIUserProcessBinding,
)
from agent.inference.comfyui_video_api import COMFYUI_VIDEO_DRIVER_ID
from agent.inference.comfyui_video_driver_composition import (
    ComfyUIVideoDriverComposition,
)
from agent.inference.model_format_inspectors import SafeTensorsModelFormatInspector
from agent.inference.runtime_activation_composition import (
    configure_runtime_activation_controller,
)
from agent.inference.runtime_activation_startup import (
    reconcile_stable_diffusion_cpp_at_startup,
    recover_runtime_activation_at_startup,
    recover_runtime_installations_at_startup,
)
from agent.inference.runtime_bootstrap import build_runtime_registry
from agent.inference.runtime_consent_provider import RuntimeConsentCandidateProvider
from agent.inference.runtime_extension_discovery import RuntimeExtensionDiscoveryService
from agent.inference.runtime_extension_official_sources import (
    OfficialLlamaCppRuntimeExtensionConnector,
)
from agent.inference.runtime_extension_release import RuntimeExtensionReleaseConfig
from agent.inference.runtime_extension_resolution import RuntimeSourceConnectorRegistry
from agent.inference.runtime_inference_adapters import (
    GGUFManagedRuntimeInferenceAdapter,
    ManagedRuntimeInferenceAdapterRegistry,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_composition import (
    VideoGenerationExecutionComposition,
)
from agent.inference.video_generation_execution_contract import VideoGenerationDriver
from agent.inference.video_generation_product_service import (
    VideoGenerationProductService,
)
from agent.inference.video_runtime_observability import (
    BoundedVideoRuntimeEventRecorder,
)
from agent.inference.wan_video_driver import (
    WAN_DRIVER_ID,
    WanStableDiffusionCppVideoDriver,
    resolve_wan_video_model,
)
from api.answer_images import router as answer_images_router
from api.chat_assets import router as chat_assets_router
from api.comfyui_native_workflow_product import (
    router as comfyui_native_workflow_product_router,
)
from api.computer_use_approvals import (
    approval_store,
    workspace_operation_store,
)
from api.computer_use_approvals import (
    router as computer_use_approvals_router,
)
from api.computer_use_diagnostics import router as computer_use_diagnostics_router
from api.computer_use_disclosures import router as computer_use_disclosures_router
from api.conversations import router as conversations_router
from api.events import router as events_router
from api.image_generation import router as image_generation_router
from api.metrics import router as metrics_router
from api.native_inference import router as native_inference_router
from api.project import router as project_router
from api.provider_capability_profiles import (
    router as provider_capability_profiles_router,
)
from api.provider_definitions import router as provider_definitions_router
from api.providers import router as providers_router
from api.runtime_activation import router as runtime_activation_router
from api.runtime_consent import router as runtime_consent_router
from api.runtime_discovery import router as runtime_discovery_router
from api.runtime_extensions import router as runtime_extensions_router
from api.task import (
    reconcile_terminal_conversation_turns,
)
from api.task import (
    router as task_router,
)
from api.task import (
    runner as task_runner,
)
from api.video_generation import _safe_runtime_executable
from api.video_generation import _storage as video_generation_storage
from api.video_generation import router as video_generation_router
from api.workspace import router as workspace_router
from core.agent_container import container

logger = logging.getLogger(__name__)


def _resolve_wan_runtime_executable(runtime_identity):
    return _safe_runtime_executable(video_generation_storage(), runtime_identity)


async def _configure_comfyui_user_process_from_environment(_app: FastAPI) -> bool:
    """Attach Product execution to an explicitly selected user-owned ComfyUI PID."""
    raw_process_id = os.environ.get("MYAGENT_COMFYUI_USER_PROCESS_ID")
    raw_port = os.environ.get("MYAGENT_COMFYUI_USER_PORT")
    trusted_local_ack = os.environ.get(
        "MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED"
    )
    if raw_process_id is None and raw_port is None:
        return False
    if (
        raw_process_id is None
        or raw_port is None
        or not raw_process_id.isascii()
        or not raw_process_id.isdecimal()
        or not raw_port.isascii()
        or not raw_port.isdecimal()
        or trusted_local_ack != "1"
    ):
        raise ValueError("comfyui_user_process_environment_invalid")
    if getattr(_app.state, "comfyui_native_workflow_product_service", None) is not None:
        return False
    binding = ComfyUIUserProcessBinding.attach(
        process_id=int(raw_process_id),
        port=int(raw_port),
    )
    await binding.verify_comfyui_api()
    execution_client = ComfyUIExecutionApiClient(
        binding.endpoint,
        process_binding_check=binding.is_bound,
        execution_lease=asyncio.Lock(),
    )
    service = ComfyUINativeWorkflowProductService(
        execution_client=execution_client
    )
    _app.state.comfyui_native_workflow_product_service = service
    _app.state.comfyui_native_workflow_process_binding = binding
    _app.state.comfyui_native_workflow_execution_mode = "user_owned_trusted_local"
    logger.info(
        "Attached ComfyUI native Product API to user-owned loopback process pid=%s port=%s",
        binding.process_id,
        binding.port,
    )
    return True


def _resolve_cogvideox_runtime_executable(runtime_identity):
    return resolve_cogvideox_runtime_executable(
        video_generation_storage(), runtime_identity
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Compose release-owned Runtime activation, recover durable state and own resources."""
    if getattr(_app.state, "comfyui_native_workflow_product_service", None) is None:
        try:
            await _configure_comfyui_user_process_from_environment(_app)
        except (OSError, TypeError, ValueError, RuntimeError) as exc:
            logger.warning(
                "User-owned ComfyUI Product composition unavailable (%s)",
                type(exc).__name__,
            )
    _app.state.video_generation_execution_composition.seal()
    _app.state.video_generation_product_service.seal()
    _app.state.video_generation_execution_lifecycle_started = True
    extension_composition_error = None
    if getattr(_app.state, "runtime_extension_state_store", None) is None:
        try:
            configure_runtime_extension_state_store()
        except (OSError, TypeError, ValueError, RuntimeError) as exc:
            _app.state.runtime_extension_state_store_error = (
                "runtime_extension_state_store_unavailable"
            )
            logger.warning(
                "Runtime Extension state store unavailable (%s)",
                type(exc).__name__,
            )
    if getattr(_app.state, "runtime_extension_host", None) is None:
        raw_extension_config = os.environ.get("MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG")
        if raw_extension_config:
            try:
                configure_release_runtime_extensions()
            except (OSError, TypeError, ValueError, RuntimeError) as exc:
                extension_composition_error = "runtime_extension_release_composition_unavailable"
                logger.warning(
                    "Runtime Extension release composition unavailable (%s)",
                    type(exc).__name__,
                )
        else:
            extension_composition_error = "runtime_extension_trust_config_unavailable"

    composition_error = None
    if getattr(_app.state, "runtime_activation_controller", None) is None:
        try:
            # This is a local-only operation: it requires the release trust config
            # and an already-existing replay checkpoint, and never fetches a manifest.
            target = _app.state.runtime_consent_candidate_provider.activation_target()
            primary_runtime_id = os.environ.get(
                "MYAGENT_PRIMARY_RUNTIME_ID", "llama.cpp-cli"
            )
            if primary_runtime_id not in {"llama.cpp-cli", "ollama"}:
                raise ValueError("unsupported_primary_runtime_id")
            configure_release_runtime_activation(
                target=target,
                primary_runtime_id=primary_runtime_id,
            )
        except (OSError, TypeError, ValueError, RuntimeError) as exc:
            # Keep the rest of Backend available, but lifecycle APIs stay fail-closed.
            composition_error = "release_composition_unavailable"
            logger.warning(
                "Managed runtime release composition unavailable (%s)",
                type(exc).__name__,
            )
    _app.state.runtime_extension_release_status = (
        "configured" if getattr(_app.state, "runtime_extension_host", None) is not None
        else "unavailable"
    )
    _app.state.runtime_extension_release_error = extension_composition_error
    _app.state.runtime_activation_lifecycle_started = True
    container.start_computer_use_payload_resources()
    cleanup_task = None
    try:
        approval_store.recover_interrupted_executions()
        recovered_workspace_operations = workspace_operation_store.recover_interrupted_executions()
        if recovered_workspace_operations:
            logger.info(
                "Workspace Operation lease recovery marked %s expired execution(s) unknown",
                recovered_workspace_operations,
            )
        approval_store.recover_interrupted_operations()
        container.computer_use_session_store.recover_interrupted()
        # Close request lifecycles whose Computer Use Action was in flight at restart.
        container.request_manager.recover_interrupted_requests()
        feedback_recovery = await task_runner.recover_pending_computer_use_feedback()
        logger.info("Computer Use feedback startup recovery: %s", feedback_recovery)
        container.computer_use_disclosure_store.recover_interrupted_releases()
        reconcile_terminal_conversation_turns()
        container.cleanup_expired_computer_use_payloads()

        # Remove only abandoned installer-owned artifacts before lifecycle APIs
        # become available. This requires no trust configuration and provisions nothing.
        await recover_runtime_installations_at_startup(_app)

        # Reconcile only the already-registered official stable-diffusion.cpp release.
        # This is local, bounded and download-free; other Runtime policies are unchanged.
        await reconcile_stable_diffusion_cpp_at_startup(_app)

        # Recovery requires release-owned bounded probes; never infer CLI policy.
        await recover_runtime_activation_at_startup(_app)
        if composition_error is not None:
            _app.state.runtime_activation_recovery_error = composition_error
            _app.state.runtime_activation_recovery_status = "failed"

        async def purge_expired_payloads() -> None:
            while True:
                await asyncio.sleep(30)
                try:
                    container.cleanup_expired_computer_use_payloads()
                    container.computer_use_session_store.expire_due_sessions()
                    asset_manager = getattr(_app.state, "chat_asset_manager", None)
                    if asset_manager is not None:
                        asset_manager.cleanup_expired()
                    extension_reviews = getattr(
                        _app.state, "runtime_extension_review_sessions", None
                    )
                    if extension_reviews is not None:
                        extension_reviews.purge_expired()
                except Exception:
                    logger.exception("Temporary payload expiry sweep failed")

        cleanup_task = asyncio.create_task(purge_expired_payloads())
        yield
    finally:
        try:
            if cleanup_task is not None:
                cleanup_task.cancel()
                try:
                    await cleanup_task
                except asyncio.CancelledError:
                    pass
        finally:
            native_product_service = getattr(
                _app.state, "comfyui_native_workflow_product_service", None
            )
            if native_product_service is not None:
                try:
                    await native_product_service.close()
                except Exception:
                    logger.exception("ComfyUI native Product service cleanup failed")
            comfyui_composition = getattr(
                _app.state, "comfyui_video_driver_composition", None
            )
            if comfyui_composition is not None:
                try:
                    await comfyui_composition.close()
                except Exception:
                    logger.exception("ComfyUI process cleanup failed")
            ollama_adapter = getattr(_app.state, "ollama_runtime_adapter", None)
            close_ollama = getattr(ollama_adapter, "close", None)
            if callable(close_ollama):
                try:
                    await close_ollama()
                except Exception:
                    logger.exception("Managed Ollama process cleanup failed")
            asset_manager = getattr(_app.state, "chat_asset_manager", None)
            if asset_manager is not None:
                asset_manager.close()
            container.close()


app = FastAPI(
    title="MyAgent",
    version="0.1.0",
    lifespan=lifespan,
)

# The sole video Driver registry is composed from trusted Backend code before startup.
app.state.video_runtime_event_recorder = BoundedVideoRuntimeEventRecorder()
app.state.video_generation_execution_composition = VideoGenerationExecutionComposition(
    observer=app.state.video_runtime_event_recorder,
)
app.state.video_generation_product_service = VideoGenerationProductService(
    observer=app.state.video_runtime_event_recorder,
)
app.state.video_generation_execution_registry = (
    app.state.video_generation_execution_composition.registry
)
wan_video_driver = WanStableDiffusionCppVideoDriver(
    runtime_executable_resolver=_resolve_wan_runtime_executable,
    model_resolver=lambda model: resolve_wan_video_model(
        model, video_generation_storage().model_root
    ),
    runtime_resolver_provider=lambda: getattr(
        app.state, "video_runtime_compatibility_resolver", None
    ),
)
app.state.video_generation_execution_composition.register_driver(wan_video_driver)
app.state.video_generation_product_service.register_product_driver(
    app.state.video_generation_execution_registry,
    WAN_DRIVER_ID,
    wan_video_driver.build_product_payload,
    wan_video_driver.execute_product,
)
cogvideox_video_driver = CogVideoXDiffusersVideoDriver(
    runtime_executable_resolver=_resolve_cogvideox_runtime_executable,
    model_resolver=lambda model: resolve_cogvideox_video_model(
        model, video_generation_storage().model_root
    ),
    runtime_resolver_provider=lambda: getattr(
        app.state, "video_runtime_compatibility_resolver", None
    ),
)
app.state.video_generation_execution_composition.register_driver(cogvideox_video_driver)
app.state.video_generation_product_service.register_product_driver(
    app.state.video_generation_execution_registry,
    COGVIDEOX_DRIVER_ID,
    cogvideox_video_driver.build_product_payload,
    cogvideox_video_driver.execute_product,
)
app.state.video_generation_execution_lifecycle_started = False
app.state.comfyui_native_workflow_product_service = None
app.state.comfyui_native_workflow_process_binding = None
app.state.comfyui_native_workflow_execution_mode = "unavailable"

# Resolve only already-present executables for diagnostics. Startup never downloads
# or installs engines; bundled-engine readiness remains fail-closed until verified.
app.state.native_runtime_registry = build_runtime_registry()
# Release composition may inject a controller before lifespan startup.
app.state.runtime_activation_controller = None
app.state.runtime_activation_recovery_error = None
app.state.runtime_activation_recovery_status = "not_configured"
app.state.runtime_activation_lifecycle_started = False
app.state.runtime_extension_host = None
app.state.runtime_extension_state_store = None
app.state.runtime_extension_model_adapter_executor = None
app.state.runtime_extension_trust_domain = None
app.state.runtime_extension_release_status = "not_configured"
app.state.runtime_extension_release_error = None
app.state.runtime_extension_state_store_error = None
# Only app-owned connectors are registered; upstream discovery stays lazy and read-only.
app.state.runtime_extension_source_connectors = RuntimeSourceConnectorRegistry()
app.state.runtime_extension_source_connectors.register(
    OfficialLlamaCppRuntimeExtensionConnector()
)
app.state.runtime_extension_discovery_service = RuntimeExtensionDiscoveryService(
    app.state.runtime_extension_source_connectors
)
# Candidate discovery is lazy: no manifest request or replay-state provisioning at startup.
app.state.runtime_consent_candidate_provider = RuntimeConsentCandidateProvider(
    app_version=os.environ.get("MYAGENT_APP_VERSION"),
    capabilities=(),
)
app.state.comfyui_node_admission_catalog = None
app.state.comfyui_workflow_template_catalog = None
app.state.comfyui_video_driver_composition = None
app.state.comfyui_video_request_factory = None
app.state.comfyui_video_readiness_resolver = None
# Format inspectors are trusted application code and inspect inert metadata only.
# Runtime support is still decided exclusively by the verified signed catalog.
app.state.runtime_consent_candidate_provider.register_model_format_inspector(
    SafeTensorsModelFormatInspector()
)
app.state.managed_runtime_inference_adapters = ManagedRuntimeInferenceAdapterRegistry()
app.state.managed_runtime_inference_adapters.register(
    GGUFManagedRuntimeInferenceAdapter()
)
app.state.ollama_runtime_adapter = None
for _runtime_adapter in build_bundled_runtime_inference_adapters():
    app.state.managed_runtime_inference_adapters.register(_runtime_adapter)
    if getattr(_runtime_adapter, "runtime_id", None) == "ollama":
        app.state.ollama_runtime_adapter = _runtime_adapter
app.state.runtime_consent_candidate_provider.register_runtime_capabilities(
    app.state.managed_runtime_inference_adapters.runtime_capabilities
)


def register_comfyui_node_admission_catalog(catalog) -> None:
    """Register the immutable, release-owned ComfyUI node catalog before startup."""
    from agent.inference.comfyui_catalog import ComfyUINodeAdmissionCatalog

    if app.state.video_generation_execution_lifecycle_started:
        raise RuntimeError("comfyui_node_catalog_registration_after_startup_forbidden")
    if not isinstance(catalog, ComfyUINodeAdmissionCatalog):
        raise TypeError("comfyui_node_admission_catalog_required")
    if app.state.comfyui_node_admission_catalog is not None:
        raise RuntimeError("comfyui_node_admission_catalog_already_registered")
    app.state.comfyui_node_admission_catalog = catalog


def register_comfyui_workflow_template_catalog(catalog) -> None:
    """Register the immutable, release-owned workflow catalog before startup."""
    from agent.inference.comfyui_catalog import ComfyUIWorkflowTemplateCatalog

    if app.state.video_generation_execution_lifecycle_started:
        raise RuntimeError(
            "comfyui_workflow_catalog_registration_after_startup_forbidden"
        )
    if not isinstance(catalog, ComfyUIWorkflowTemplateCatalog):
        raise TypeError("comfyui_workflow_template_catalog_required")
    if app.state.comfyui_workflow_template_catalog is not None:
        raise RuntimeError("comfyui_workflow_template_catalog_already_registered")
    app.state.comfyui_workflow_template_catalog = catalog


def _validate_comfyui_video_template_catalog(node_catalog, template_catalog) -> None:
    """Require at least one exact T2V workflow and its approved package closure."""
    from agent.inference.comfyui_catalog import (
        ComfyUICatalogError,
        ComfyUIWorkflowTemplateCatalog,
    )

    if not isinstance(template_catalog, ComfyUIWorkflowTemplateCatalog):
        raise TypeError("comfyui_workflow_template_catalog_required")
    video_templates = tuple(
        item for item in template_catalog.templates
        if item.task == "video"
        and "text_to_video" in item.modes
        and item.model_architectures
        and item.artifact_formats
    )
    if not video_templates:
        raise RuntimeError("comfyui_video_workflow_template_unavailable")
    try:
        for template in video_templates:
            node_catalog.resolve_package_set(template.required_node_package_ids)
    except ComfyUICatalogError as exc:
        raise RuntimeError(
            "comfyui_video_node_package_closure_unavailable"
        ) from exc


def configure_comfyui_native_workflow_product_service(service):
    """Inject the catalog-neutral ComfyUI Product service before app startup."""
    from agent.inference.comfyui_native_workflow_product import (
        ComfyUINativeWorkflowProductService,
    )

    if app.state.video_generation_execution_lifecycle_started:
        raise RuntimeError(
            "comfyui_native_workflow_product_registration_after_startup_forbidden"
        )
    if app.state.comfyui_native_workflow_product_service is not None:
        raise RuntimeError("comfyui_native_workflow_product_service_already_configured")
    if not isinstance(service, ComfyUINativeWorkflowProductService):
        raise TypeError("comfyui_native_workflow_product_service_required")
    app.state.comfyui_native_workflow_product_service = service
    app.state.comfyui_native_workflow_execution_mode = "injected_process"
    return service


def _bind_comfyui_product_driver(driver) -> None:
    """Expose the registered Managed ComfyUI Driver on the common Product route."""
    app.state.video_generation_product_service.register_product_driver(
        app.state.video_generation_execution_registry,
        COMFYUI_VIDEO_DRIVER_ID,
        driver.build_product_payload,
        driver.execute_product,
    )


def configure_comfyui_local_video_driver(
    *,
    runtime_identity,
    runtime_root,
    executable,
    package_store_root,
    comfyui_data_root,
    model_roots,
    template_catalog,
    artifact_records_factory,
    video_request_factory,
    video_readiness_resolver,
    enable_custom_nodes: bool = False,
    port: int = 8188,
    startup_timeout_seconds: float = 180.0,
):
    """Compose the local ComfyUI process and universal video Driver before startup."""
    if app.state.video_generation_execution_lifecycle_started:
        raise RuntimeError("comfyui_video_driver_registration_after_startup_forbidden")
    if app.state.comfyui_video_driver_composition is not None:
        raise RuntimeError("comfyui_video_driver_already_configured")
    if not callable(video_request_factory):
        raise TypeError("comfyui_video_request_factory_required")
    if not callable(video_readiness_resolver):
        raise TypeError("comfyui_video_readiness_resolver_required")
    catalog = app.state.comfyui_node_admission_catalog
    if catalog is None:
        raise RuntimeError("comfyui_release_node_catalog_not_registered")
    registered_templates = app.state.comfyui_workflow_template_catalog
    if registered_templates is None or template_catalog is not registered_templates:
        raise RuntimeError("comfyui_release_workflow_catalog_not_registered")
    _validate_comfyui_video_template_catalog(catalog, registered_templates)
    composition = build_comfyui_local_video_driver_composition(
        runtime_identity=runtime_identity,
        runtime_root=runtime_root,
        executable=executable,
        package_store_root=package_store_root,
        comfyui_data_root=comfyui_data_root,
        model_roots=model_roots,
        node_admission_catalog=catalog,
        template_catalog=template_catalog,
        artifact_records_factory=artifact_records_factory,
        enable_custom_nodes=enable_custom_nodes,
        port=port,
        startup_timeout_seconds=startup_timeout_seconds,
    )
    app.state.video_generation_execution_composition.register_driver(
        composition.driver
    )
    _bind_comfyui_product_driver(composition.driver)
    app.state.comfyui_video_driver_composition = composition
    app.state.comfyui_video_request_factory = video_request_factory
    app.state.comfyui_video_readiness_resolver = video_readiness_resolver
    return composition.driver


def configure_comfyui_video_driver(
    *,
    runtime_id: str,
    host_targets,
    workflow_execution_service,
    process_supervisor,
    launch_spec_factory,
    artifact_records_factory,
    execution_mode: str,
    video_request_factory,
    video_readiness_resolver,
):
    """Register the universal ComfyUI Driver and its complete product API bridge."""
    if app.state.video_generation_execution_lifecycle_started:
        raise RuntimeError("comfyui_video_driver_registration_after_startup_forbidden")
    if app.state.comfyui_video_driver_composition is not None:
        raise RuntimeError("comfyui_video_driver_already_configured")
    if not callable(video_request_factory):
        raise TypeError("comfyui_video_request_factory_required")
    if not callable(video_readiness_resolver):
        raise TypeError("comfyui_video_readiness_resolver_required")
    catalog = getattr(
        getattr(workflow_execution_service, "_catalog", None),
        "node_admission_catalog",
        None,
    )
    if (
        app.state.comfyui_node_admission_catalog is None
        or catalog is not app.state.comfyui_node_admission_catalog
    ):
        raise RuntimeError("comfyui_release_node_catalog_not_registered")
    template_catalog = getattr(
        getattr(workflow_execution_service, "_catalog", None),
        "template_catalog",
        None,
    )
    if (
        app.state.comfyui_workflow_template_catalog is None
        or template_catalog is not app.state.comfyui_workflow_template_catalog
    ):
        raise RuntimeError("comfyui_release_workflow_catalog_not_registered")
    _validate_comfyui_video_template_catalog(catalog, template_catalog)
    composition = ComfyUIVideoDriverComposition(
        runtime_id=runtime_id,
        host_targets=host_targets,
        workflow_execution_service=workflow_execution_service,
        process_supervisor=process_supervisor,
        launch_spec_factory=launch_spec_factory,
        artifact_records_factory=artifact_records_factory,
        execution_mode=execution_mode,
    )
    app.state.video_generation_execution_composition.register_driver(
        composition.driver
    )
    _bind_comfyui_product_driver(composition.driver)
    app.state.comfyui_video_driver_composition = composition
    app.state.comfyui_video_request_factory = video_request_factory
    app.state.comfyui_video_readiness_resolver = video_readiness_resolver
    return composition.driver


def register_video_generation_driver(driver: VideoGenerationDriver) -> None:
    """Register one trusted application-owned video Driver before Backend startup."""
    if app.state.video_generation_execution_lifecycle_started:
        raise RuntimeError("video_generation_driver_registration_after_startup_forbidden")
    if (
        getattr(getattr(driver, "descriptor", None), "driver_id", None)
        == COMFYUI_VIDEO_DRIVER_ID
    ):
        raise RuntimeError("comfyui_driver_requires_product_composition")
    app.state.video_generation_execution_composition.register_driver(driver)


def register_runtime_extension_source_connector(connector):
    """Register an app-owned official source connector before Backend startup."""
    if app.state.runtime_activation_lifecycle_started:
        raise RuntimeError("runtime_extension_source_registration_after_startup_forbidden")
    return app.state.runtime_extension_source_connectors.register(connector)


def configure_runtime_extension_protocol_dispatch(*, extension_host):
    """Compose Extension dispatch only when release-owned trust inputs are available.

    No Extension trust root is bundled or fabricated by default. The release
    composition layer must construct a verified Host from its dedicated trust
    configuration and call this hook before lifespan startup.
    """
    from agent.inference.managed_storage import ManagedInferenceStorage
    from agent.inference.runtime_extension_composition import (
        configure_runtime_extension_dispatcher,
    )

    storage = ManagedInferenceStorage.from_environment()
    return configure_runtime_extension_dispatcher(
        app,
        app_state_root=storage.app_state_root,
        extension_host=extension_host,
    )


def configure_runtime_extension_state_store():
    """Open the existing Application State Root without provisioning trust or writing state."""
    from agent.inference.managed_storage import ManagedInferenceStorage
    from agent.inference.runtime_extension_runtime import RuntimeExtensionStateStore

    storage = ManagedInferenceStorage.from_environment()
    state_store = RuntimeExtensionStateStore(storage.app_state_root)
    app.state.runtime_extension_state_store = state_store
    return state_store


def configure_release_runtime_extensions():
    """Load only the Runner-injected release trust document and compose the Extension host."""
    raw_config = os.environ.get("MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG")
    if not isinstance(raw_config, str) or not raw_config.strip():
        raise ValueError("runtime_extension_release_trust_config_unavailable")
    debug_mode = os.environ.get("MYAGENT_RUNTIME_DEBUG_MODE") == "1"
    config = RuntimeExtensionReleaseConfig.from_json(raw_config, debug_mode=debug_mode)
    host = config.create_host()
    dispatcher = configure_runtime_extension_protocol_dispatch(extension_host=host)
    from agent.inference.runtime_extension_model_adapter import (
        RuntimeExtensionModelAdapterExecutor,
    )
    from agent.inference.runtime_extension_package_store import (
        RuntimeExtensionPackageStore,
    )

    state_store = app.state.runtime_extension_state_store
    package_store = RuntimeExtensionPackageStore(state_store.app_state_root)
    app.state.runtime_extension_package_store = package_store
    app.state.runtime_extension_model_adapter_executor = RuntimeExtensionModelAdapterExecutor(
        host=host,
        state_store=state_store,
        package_store=package_store,
    )
    app.state.runtime_extension_host = host
    app.state.runtime_extension_descriptor_trust_policy = (
        config.create_descriptor_trust_policy()
        if config.descriptor_publisher_by_key_id else None
    )
    app.state.runtime_extension_trust_domain = config.trust_store.trust_domain
    app.state.runtime_extension_descriptor_trust_status = (
        "configured"
        if app.state.runtime_extension_descriptor_trust_policy is not None
        else "unprovisioned"
    )
    app.state.runtime_extension_release_status = "configured"
    return dispatcher


def configure_release_runtime_activation(
    *,
    target: PlatformTarget,
    primary_runtime_id: str = "llama.cpp-cli",
):
    """Configure the selected primary Runtime using trusted release probe policy.

    The release launcher selects one exact app-supported Runtime identity before
    startup. This does not install or activate it; normal trust/replay and
    activation recovery gates remain mandatory.
    """
    if primary_runtime_id not in {"llama.cpp-cli", "ollama"}:
        raise ValueError("unsupported_primary_runtime_id")
    return configure_runtime_activation_controller(
        app,
        target=target,
        primary_runtime_id=primary_runtime_id,
    )


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: str
    app_bundle_path: str | None = None


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        service="myagent-agent",
        timestamp=datetime.now().isoformat(),
        app_bundle_path=os.environ.get("MYAGENT_APP_BUNDLE_PATH") or None,
    )


@app.get("/api/v1/info")
async def info():
    return {
        "name": "MyAgent",
        "version": "0.1.0",
        "platform": "macOS",
        "agent": "ready",
    }


app.include_router(task_router)
app.include_router(conversations_router)
app.include_router(computer_use_approvals_router)
app.include_router(computer_use_disclosures_router)
app.include_router(computer_use_diagnostics_router)
app.include_router(workspace_router)
app.include_router(providers_router)
app.include_router(project_router)
app.include_router(provider_definitions_router)
app.include_router(provider_capability_profiles_router)
app.include_router(events_router)
app.include_router(metrics_router)
app.include_router(native_inference_router)
app.include_router(runtime_consent_router)
app.include_router(runtime_discovery_router)
app.include_router(runtime_extensions_router)
app.include_router(runtime_activation_router)
app.include_router(chat_assets_router)
app.include_router(answer_images_router)
app.include_router(image_generation_router)
app.include_router(video_generation_router)
app.include_router(comfyui_native_workflow_product_router)
