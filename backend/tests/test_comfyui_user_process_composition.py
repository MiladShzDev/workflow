from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI

import main
from agent.inference.comfyui_native_workflow_product import (
    ComfyUINativeWorkflowProductService,
)


class FakeExecutionClient:
    async def execute_prompt_graph(self, *args, **kwargs):
        return ()

    async def close(self):
        return None


class FakeUserProcessBinding:
    process_id = 4321
    port = 8188
    endpoint = "http://127.0.0.1:8188"

    def __init__(self):
        self.probed = False

    async def verify_comfyui_api(self):
        self.probed = True

    def is_bound(self):
        return True


class ComfyUIUserProcessCompositionTests(unittest.IsolatedAsyncioTestCase):
    async def test_environment_composes_product_service_for_selected_process(self):
        app = FastAPI()
        app.state.comfyui_native_workflow_product_service = None
        binding = FakeUserProcessBinding()
        execution_client = FakeExecutionClient()
        with (
            patch.dict(
                os.environ,
                {
                    "MYAGENT_COMFYUI_USER_PROCESS_ID": "4321",
                    "MYAGENT_COMFYUI_USER_PORT": "8188",
                    "MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED": "1",
                },
            ),
            patch.object(
                main.ComfyUIUserProcessBinding,
                "attach",
                return_value=binding,
            ),
            patch.object(
                main,
                "ComfyUIExecutionApiClient",
                return_value=execution_client,
            ),
        ):
            configured = await main._configure_comfyui_user_process_from_environment(
                app
            )

        self.assertTrue(configured)
        self.assertTrue(binding.probed)
        self.assertIsInstance(
            app.state.comfyui_native_workflow_product_service,
            ComfyUINativeWorkflowProductService,
        )
        self.assertIs(app.state.comfyui_native_workflow_process_binding, binding)
        self.assertEqual(
            app.state.comfyui_native_workflow_execution_mode,
            "user_owned_trusted_local",
        )

    async def test_absent_environment_keeps_product_service_unconfigured(self):
        app = FastAPI()
        app.state.comfyui_native_workflow_product_service = None
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(main.ComfyUIUserProcessBinding, "attach") as attach,
        ):
            configured = await main._configure_comfyui_user_process_from_environment(
                app
            )
        self.assertFalse(configured)
        attach.assert_not_called()
        self.assertIsNone(app.state.comfyui_native_workflow_product_service)

    async def test_trusted_local_acknowledgement_is_mandatory(self):
        app = FastAPI()
        app.state.comfyui_native_workflow_product_service = None
        with (
            patch.dict(
                os.environ,
                {
                    "MYAGENT_COMFYUI_USER_PROCESS_ID": "4321",
                    "MYAGENT_COMFYUI_USER_PORT": "8188",
                },
                clear=True,
            ),
            self.assertRaisesRegex(
                ValueError, "comfyui_user_process_environment_invalid"
            ),
        ):
            await main._configure_comfyui_user_process_from_environment(app)

    async def test_partial_environment_is_rejected(self):
        app = FastAPI()
        app.state.comfyui_native_workflow_product_service = None
        with (
            patch.dict(
                os.environ,
                {
                    "MYAGENT_COMFYUI_USER_PROCESS_ID": "4321",
                },
                clear=True,
            ),
            self.assertRaisesRegex(
                ValueError, "comfyui_user_process_environment_invalid"
            ),
        ):
            await main._configure_comfyui_user_process_from_environment(app)


if __name__ == "__main__":
    unittest.main()
