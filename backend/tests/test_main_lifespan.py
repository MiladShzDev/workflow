import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_runtime_observability import (
    BoundedVideoRuntimeEventRecorder,
)


class ApplicationLifespanTests(unittest.TestCase):
    def test_main_composes_one_bounded_video_runtime_event_recorder(self):
        from main import app

        recorder = app.state.video_runtime_event_recorder
        self.assertIsInstance(recorder, BoundedVideoRuntimeEventRecorder)
        self.assertIs(
            app.state.video_generation_execution_registry._observer,
            recorder,
        )
        self.assertIs(app.state.video_generation_product_service._observer, recorder)

    def test_release_configuration_is_composed_before_startup_recovery(self):
        from main import app

        target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        controller = SimpleNamespace(recover=lambda: "active")

        def configure(*, target, primary_runtime_id):
            self.assertEqual(target, target_expected)
            self.assertEqual(primary_runtime_id, "llama.cpp-cli")
            app.state.runtime_activation_controller = controller

        target_expected = target
        app.state.runtime_activation_controller = None
        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_lifecycle_started = False

        with (
            patch.dict(os.environ, {"MYAGENT_PRIMARY_RUNTIME_ID": "llama.cpp-cli"}),
            patch.object(
                app.state.runtime_consent_candidate_provider,
                "activation_target",
                return_value=target,
            ),
            patch(
                "main.configure_release_runtime_activation", side_effect=configure
            ) as compose,
            patch("main.reconcile_terminal_conversation_turns"),
            patch("main.approval_store.recover_interrupted_executions", return_value=0),
            patch(
                "main.workspace_operation_store.recover_interrupted_executions",
                return_value=0,
            ),
            patch("main.approval_store.recover_interrupted_operations", return_value=0),
            patch("main.container.computer_use_session_store.recover_interrupted"),
            patch("main.container.request_manager.recover_interrupted_requests"),
            patch(
                "main.container.computer_use_disclosure_store.recover_interrupted_releases"
            ),
            patch("main.container.cleanup_expired_computer_use_payloads"),
            patch("main.container.start_computer_use_payload_resources"),
            patch("main.container.close"),
            patch(
                "main.recover_runtime_installations_at_startup", new_callable=AsyncMock
            ),
            TestClient(app),
        ):
            self.assertIs(app.state.runtime_activation_controller, controller)
            self.assertEqual(app.state.runtime_activation_recovery_status, "active")
            self.assertIsNone(app.state.runtime_activation_recovery_error)

        compose.assert_called_once_with(
            target=target, primary_runtime_id="llama.cpp-cli"
        )
        app.state.runtime_activation_controller = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_lifecycle_started = False

    def test_missing_release_inputs_keep_activation_apis_fail_closed(self):
        from main import app

        app.state.runtime_activation_controller = None
        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_lifecycle_started = False

        with (
            patch.object(
                app.state.runtime_consent_candidate_provider,
                "activation_target",
                side_effect=RuntimeError("release inputs unavailable"),
            ),
            patch("main.reconcile_terminal_conversation_turns"),
            patch("main.approval_store.recover_interrupted_executions", return_value=0),
            patch(
                "main.workspace_operation_store.recover_interrupted_executions",
                return_value=0,
            ),
            patch("main.approval_store.recover_interrupted_operations", return_value=0),
            patch("main.container.computer_use_session_store.recover_interrupted"),
            patch("main.container.request_manager.recover_interrupted_requests"),
            patch(
                "main.container.computer_use_disclosure_store.recover_interrupted_releases"
            ),
            patch("main.container.cleanup_expired_computer_use_payloads"),
            patch("main.container.start_computer_use_payload_resources"),
            patch("main.container.close"),
            patch(
                "main.recover_runtime_installations_at_startup", new_callable=AsyncMock
            ),
            TestClient(app),
        ):
            self.assertIsNone(app.state.runtime_activation_controller)
            self.assertEqual(
                app.state.runtime_activation_recovery_error,
                "release_composition_unavailable",
            )
            self.assertEqual(app.state.runtime_activation_recovery_status, "failed")

        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_lifecycle_started = False

    def test_comfyui_product_composition_requires_both_api_resolvers(self):
        import main

        app = main.app
        previous = {
            "lifecycle": app.state.video_generation_execution_lifecycle_started,
            "catalog": app.state.comfyui_node_admission_catalog,
            "template_catalog": app.state.comfyui_workflow_template_catalog,
            "composition": app.state.comfyui_video_driver_composition,
            "request_factory": app.state.comfyui_video_request_factory,
            "readiness_resolver": app.state.comfyui_video_readiness_resolver,
        }

        def restore():
            app.state.video_generation_execution_lifecycle_started = previous[
                "lifecycle"
            ]
            app.state.comfyui_node_admission_catalog = previous["catalog"]
            app.state.comfyui_workflow_template_catalog = previous["template_catalog"]
            app.state.comfyui_video_driver_composition = previous["composition"]
            app.state.comfyui_video_request_factory = previous["request_factory"]
            app.state.comfyui_video_readiness_resolver = previous["readiness_resolver"]

        self.addCleanup(restore)
        from agent.inference.comfyui_catalog import ComfyUINodeAdmissionCatalog

        app.state.video_generation_execution_lifecycle_started = False
        app.state.comfyui_node_admission_catalog = ComfyUINodeAdmissionCatalog(
            "release-node-catalog", "1.0.0", ()
        )
        app.state.comfyui_video_driver_composition = None
        app.state.comfyui_video_request_factory = None
        app.state.comfyui_video_readiness_resolver = None

        with patch("main.build_comfyui_local_video_driver_composition") as build:
            with self.assertRaisesRegex(
                TypeError, "comfyui_video_request_factory_required"
            ):
                main.configure_comfyui_local_video_driver(
                    runtime_identity=object(),
                    runtime_root=object(),
                    executable=object(),
                    package_store_root=object(),
                    comfyui_data_root=object(),
                    model_roots=(),
                    template_catalog=object(),
                    artifact_records_factory=lambda _request: (),
                    video_request_factory=None,
                    video_readiness_resolver=lambda _model: {},
                )
            with self.assertRaisesRegex(
                TypeError, "comfyui_video_readiness_resolver_required"
            ):
                main.configure_comfyui_local_video_driver(
                    runtime_identity=object(),
                    runtime_root=object(),
                    executable=object(),
                    package_store_root=object(),
                    comfyui_data_root=object(),
                    model_roots=(),
                    template_catalog=object(),
                    artifact_records_factory=lambda _request: (),
                    video_request_factory=lambda *_args, **_kwargs: object(),
                    video_readiness_resolver=None,
                )
        build.assert_not_called()

    def test_comfyui_composition_rejects_missing_video_template_catalog(self):
        import main
        from agent.inference.comfyui_catalog import (
            ComfyUINodeAdmissionCatalog,
            ComfyUIWorkflowTemplateCatalog,
        )

        app = main.app
        previous = (
            app.state.video_generation_execution_lifecycle_started,
            app.state.comfyui_node_admission_catalog,
            app.state.comfyui_workflow_template_catalog,
            app.state.comfyui_video_driver_composition,
        )

        def restore():
            app.state.video_generation_execution_lifecycle_started = previous[0]
            app.state.comfyui_node_admission_catalog = previous[1]
            app.state.comfyui_workflow_template_catalog = previous[2]
            app.state.comfyui_video_driver_composition = previous[3]

        self.addCleanup(restore)
        app.state.video_generation_execution_lifecycle_started = False
        app.state.comfyui_node_admission_catalog = ComfyUINodeAdmissionCatalog(
            "release-node-catalog", "1.0.0", ()
        )
        app.state.comfyui_video_driver_composition = None
        app.state.comfyui_workflow_template_catalog = None
        empty_catalog = ComfyUIWorkflowTemplateCatalog("release-workflows", "1.0.0", ())
        main.register_comfyui_workflow_template_catalog(empty_catalog)
        with (
            patch.object(
                ComfyUINodeAdmissionCatalog,
                "resolve_package_set",
                return_value=object(),
            ),
            patch("main.build_comfyui_local_video_driver_composition") as build,
            self.assertRaisesRegex(
                RuntimeError, "comfyui_video_workflow_template_unavailable"
            ),
        ):
            main.configure_comfyui_local_video_driver(
                runtime_identity=object(),
                runtime_root=object(),
                executable=object(),
                package_store_root=object(),
                comfyui_data_root=object(),
                model_roots=(),
                template_catalog=empty_catalog,
                artifact_records_factory=lambda _request: (),
                video_request_factory=lambda *_args, **_kwargs: object(),
                video_readiness_resolver=lambda _model: {"ready": False},
            )
        build.assert_not_called()

    def test_comfyui_composition_registers_driver_and_api_resolvers(self):
        import main
        from agent.inference.comfyui_catalog import (
            ComfyUINodeAdmissionCatalog,
            ComfyUIWorkflowTemplate,
            ComfyUIWorkflowTemplateCatalog,
            ComfyUIWorkflowTemplateNode,
        )

        app = main.app
        previous = {
            "lifecycle": app.state.video_generation_execution_lifecycle_started,
            "catalog": app.state.comfyui_node_admission_catalog,
            "template_catalog": app.state.comfyui_workflow_template_catalog,
            "composition": app.state.comfyui_video_driver_composition,
            "request_factory": app.state.comfyui_video_request_factory,
            "readiness_resolver": app.state.comfyui_video_readiness_resolver,
        }

        def restore():
            app.state.video_generation_execution_lifecycle_started = previous[
                "lifecycle"
            ]
            app.state.comfyui_node_admission_catalog = previous["catalog"]
            app.state.comfyui_workflow_template_catalog = previous["template_catalog"]
            app.state.comfyui_video_driver_composition = previous["composition"]
            app.state.comfyui_video_request_factory = previous["request_factory"]
            app.state.comfyui_video_readiness_resolver = previous["readiness_resolver"]

        self.addCleanup(restore)
        app.state.video_generation_execution_lifecycle_started = False
        app.state.comfyui_node_admission_catalog = ComfyUINodeAdmissionCatalog(
            "release-node-catalog", "1.0.0", ()
        )
        app.state.comfyui_video_driver_composition = None
        app.state.comfyui_workflow_template_catalog = None
        template = ComfyUIWorkflowTemplate(
            template_id="reviewed-video-template",
            version="1.0.0",
            task="video",
            required_node_package_ids=("reviewed-core",),
            parameters=(),
            nodes=(
                ComfyUIWorkflowTemplateNode(
                    node_id="video-output",
                    class_type="VideoOutput",
                    inputs={},
                ),
            ),
            output_node_ids=("video-output",),
            model_architectures=("example-video-architecture",),
            artifact_formats=("safetensors",),
            modes=("text_to_video",),
        )
        template_catalog = ComfyUIWorkflowTemplateCatalog(
            "release-workflows",
            "1.0.0",
            (template,),
        )
        main.register_comfyui_workflow_template_catalog(template_catalog)
        request_factory = lambda *_args, **_kwargs: object()
        readiness_resolver = lambda _model: {"ready": False}

        class DriverProductMethods:
            def build_product_payload(self, common, parameters):
                return common, parameters

            async def execute_product(self, product_request, request_context):
                return {"request": product_request, "context": request_context}

        driver = DriverProductMethods()
        driver.descriptor = SimpleNamespace(driver_id="comfyui-universal-video")
        composition = SimpleNamespace(driver=driver)
        registry = app.state.video_generation_execution_registry

        with (
            patch(
                "main.build_comfyui_local_video_driver_composition",
                return_value=composition,
            ),
            patch.object(
                ComfyUINodeAdmissionCatalog,
                "resolve_package_set",
                return_value=object(),
            ),
            patch.object(
                app.state.video_generation_execution_composition,
                "register_driver",
            ) as register,
            patch.object(
                registry,
                "is_registered_driver_method",
                return_value=True,
            ) as registered_method,
            patch.object(registry, "register_product_executor") as register_product,
        ):
            result = main.configure_comfyui_local_video_driver(
                runtime_identity=object(),
                runtime_root=object(),
                executable=object(),
                package_store_root=object(),
                comfyui_data_root=object(),
                model_roots=(),
                template_catalog=template_catalog,
                artifact_records_factory=lambda _request: (),
                video_request_factory=request_factory,
                video_readiness_resolver=readiness_resolver,
            )

        self.assertIs(result, driver)
        register.assert_called_once_with(driver)
        self.assertEqual(registered_method.call_count, 2)
        registered_method.assert_any_call(
            "comfyui-universal-video", driver.build_product_payload
        )
        registered_method.assert_any_call(
            "comfyui-universal-video", driver.execute_product
        )
        register_product.assert_called_once()
        self.assertIs(app.state.comfyui_video_request_factory, request_factory)
        self.assertIs(app.state.comfyui_video_readiness_resolver, readiness_resolver)
        self.assertIs(app.state.comfyui_video_driver_composition, composition)

    def test_comfyui_workflow_catalog_registration_is_single_and_prestartup(self):
        import main
        from agent.inference.comfyui_catalog import ComfyUIWorkflowTemplateCatalog

        app = main.app
        previous = (
            app.state.video_generation_execution_lifecycle_started,
            app.state.comfyui_workflow_template_catalog,
        )
        self.addCleanup(
            setattr,
            app.state,
            "video_generation_execution_lifecycle_started",
            previous[0],
        )
        self.addCleanup(
            setattr, app.state, "comfyui_workflow_template_catalog", previous[1]
        )
        app.state.video_generation_execution_lifecycle_started = False
        app.state.comfyui_workflow_template_catalog = None
        catalog = ComfyUIWorkflowTemplateCatalog("release-workflows", "1.0.0", ())
        main.register_comfyui_workflow_template_catalog(catalog)
        self.assertIs(app.state.comfyui_workflow_template_catalog, catalog)
        with self.assertRaisesRegex(
            RuntimeError, "comfyui_workflow_template_catalog_already_registered"
        ):
            main.register_comfyui_workflow_template_catalog(catalog)
        app.state.video_generation_execution_lifecycle_started = True
        app.state.comfyui_workflow_template_catalog = None
        with self.assertRaisesRegex(
            RuntimeError,
            "comfyui_workflow_catalog_registration_after_startup_forbidden",
        ):
            main.register_comfyui_workflow_template_catalog(catalog)

    def test_comfyui_composition_rejects_unregistered_workflow_catalog(self):
        import main
        from agent.inference.comfyui_catalog import (
            ComfyUINodeAdmissionCatalog,
            ComfyUIWorkflowTemplateCatalog,
        )

        app = main.app
        previous = (
            app.state.video_generation_execution_lifecycle_started,
            app.state.comfyui_node_admission_catalog,
            app.state.comfyui_workflow_template_catalog,
            app.state.comfyui_video_driver_composition,
        )

        def restore():
            app.state.video_generation_execution_lifecycle_started = previous[0]
            app.state.comfyui_node_admission_catalog = previous[1]
            app.state.comfyui_workflow_template_catalog = previous[2]
            app.state.comfyui_video_driver_composition = previous[3]

        self.addCleanup(restore)
        app.state.video_generation_execution_lifecycle_started = False
        app.state.comfyui_node_admission_catalog = ComfyUINodeAdmissionCatalog(
            "release-node-catalog", "1.0.0", ()
        )
        app.state.comfyui_workflow_template_catalog = ComfyUIWorkflowTemplateCatalog(
            "release-workflows", "1.0.0", ()
        )
        app.state.comfyui_video_driver_composition = None
        unregistered_catalog = ComfyUIWorkflowTemplateCatalog(
            "other-workflows", "1.0.0", ()
        )
        with (
            patch("main.build_comfyui_local_video_driver_composition") as build,
            self.assertRaisesRegex(
                RuntimeError, "comfyui_release_workflow_catalog_not_registered"
            ),
        ):
            main.configure_comfyui_local_video_driver(
                runtime_identity=object(),
                runtime_root=object(),
                executable=object(),
                package_store_root=object(),
                comfyui_data_root=object(),
                model_roots=(),
                template_catalog=unregistered_catalog,
                artifact_records_factory=lambda _request: (),
                video_request_factory=lambda *_args, **_kwargs: object(),
                video_readiness_resolver=lambda _model: {"ready": False},
            )
        build.assert_not_called()

    def test_generic_registration_cannot_bypass_comfyui_composition(self):
        import main

        app = main.app
        previous = app.state.video_generation_execution_lifecycle_started
        app.state.video_generation_execution_lifecycle_started = False
        self.addCleanup(
            setattr, app.state, "video_generation_execution_lifecycle_started", previous
        )
        driver = SimpleNamespace(
            descriptor=SimpleNamespace(driver_id="comfyui-universal-video")
        )
        with self.assertRaisesRegex(
            RuntimeError, "comfyui_driver_requires_product_composition"
        ):
            main.register_video_generation_driver(driver)

    def test_startup_reconciles_recovered_task_conversations(self):
        from main import app

        with (
            patch("main.reconcile_terminal_conversation_turns") as reconcile,
            patch(
                "main.approval_store.recover_interrupted_executions", return_value=0
            ) as recover,
            patch(
                "main.workspace_operation_store.recover_interrupted_executions",
                return_value=0,
            ),
            patch(
                "main.recover_runtime_installations_at_startup", new_callable=AsyncMock
            ),
            TestClient(app),
        ):
            pass

        recover.assert_called_once_with()
        reconcile.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
