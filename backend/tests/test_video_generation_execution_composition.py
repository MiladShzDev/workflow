from __future__ import annotations

import asyncio
import unittest

from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.video_generation_execution_composition import (
    VideoGenerationExecutionComposition,
)
from agent.inference.video_generation_execution_contract import (
    VideoGenerationDriverDescriptor,
)


class _TrustedDriver:
    runtime_id = "test-runtime"
    descriptor = VideoGenerationDriverDescriptor(
        driver_id="test-driver",
        runtime_id=runtime_id,
        architectures=("test-architecture",),
        tasks=("text-to-video",),
        modes=("t2v",),
        artifact_formats=("test-format",),
        artifact_roles=("diffusion",),
        host_targets=(
            RuntimeInferenceHostTarget(
                os_name="macos",
                architecture="arm64",
                abi="darwin",
                backend="cpu",
            ),
        ),
        parameter_names=(),
    )

    def supports(self, _request):
        return True

    async def execute(self, _request):
        raise AssertionError("composition tests must not execute a Driver")


class VideoGenerationExecutionCompositionTests(unittest.TestCase):
    def test_registry_is_application_scoped_and_stable(self):
        composition = VideoGenerationExecutionComposition()

        self.assertIs(composition.registry, composition.registry)

    def test_trusted_driver_registration_uses_the_single_registry(self):
        composition = VideoGenerationExecutionComposition()
        driver = _TrustedDriver()

        composition.register_driver(driver)
        with self.assertRaisesRegex(
            ValueError, "video_execution_driver_registration_invalid"
        ):
            composition.register_driver(driver)

    def test_registration_is_rejected_after_startup_seals_composition(self):
        composition = VideoGenerationExecutionComposition()
        composition.seal()

        self.assertTrue(composition.sealed)
        with self.assertRaisesRegex(
            RuntimeError,
            "video_generation_driver_registration_after_startup_forbidden",
        ):
            composition.register_driver(_TrustedDriver())

    def test_product_executor_is_registered_with_driver_before_startup(self):
        composition = VideoGenerationExecutionComposition()
        composition.register_driver(_TrustedDriver())

        async def executor(_common, _parameters, _request):
            return {"status": "completed"}

        composition.register_product_executor("test-driver", executor)
        self.assertIsNotNone(composition.registry.descriptor("test-driver"))

    def test_product_executor_registration_is_rejected_after_startup(self):
        composition = VideoGenerationExecutionComposition()
        composition.register_driver(_TrustedDriver())
        composition.seal()

        async def executor(_common, _parameters, _request):
            return {"status": "completed"}

        with self.assertRaisesRegex(
            RuntimeError,
            "video_generation_driver_registration_after_startup_forbidden",
        ):
            composition.register_product_executor("test-driver", executor)

    def test_product_orchestrator_is_composed_outside_driver(self):
        class ProductDriver(_TrustedDriver):
            def build_product_payload(self, common, parameters):
                return {**common, **parameters}

        composition = VideoGenerationExecutionComposition()
        driver = ProductDriver()
        composition.register_driver(driver)
        received = {}

        async def orchestrator(payload, request_context):
            received["payload"] = payload
            received["request_context"] = request_context
            return {"status": "completed"}

        composition.register_product_orchestrator(
            "test-driver", driver.build_product_payload, orchestrator,
        )
        request_context = object()
        result = asyncio.run(composition.registry.execute_product(
            "test-driver", {"request_id": "request"}, {"frames": 9},
            request_context,
        ))

        self.assertEqual(result["status"], "completed")
        self.assertEqual(received["payload"], {
            "request_id": "request", "frames": 9,
        })
        self.assertIs(received["request_context"], request_context)

    def test_product_orchestrator_rejects_foreign_or_unbound_payload_builder(self):
        class ProductDriver(_TrustedDriver):
            def build_product_payload(self, common, parameters):
                return {**common, **parameters}

        composition = VideoGenerationExecutionComposition()
        registered_driver = ProductDriver()
        foreign_driver = ProductDriver()
        composition.register_driver(registered_driver)

        async def orchestrator(_payload, _request_context):
            return {"status": "completed"}

        with self.assertRaisesRegex(
            ValueError, "video_product_payload_builder_driver_mismatch"
        ):
            composition.register_product_orchestrator(
                "test-driver", foreign_driver.build_product_payload, orchestrator,
            )
        with self.assertRaisesRegex(
            ValueError, "video_product_payload_builder_driver_mismatch"
        ):
            composition.register_product_orchestrator(
                "test-driver",
                lambda common, parameters: {**common, **parameters},
                orchestrator,
            )

    def test_sealing_is_idempotent(self):
        composition = VideoGenerationExecutionComposition()

        composition.seal()
        composition.seal()

        self.assertTrue(composition.sealed)


if __name__ == "__main__":
    unittest.main()
