import unittest
from unittest.mock import patch

from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy, ComputerUseRequest


class MacOSAdapterCapabilityMatrixTests(unittest.TestCase):
    SUPPORTED = {
        ComputerUseAction.LAUNCH_APPLICATION,
        ComputerUseAction.FOCUS_APPLICATION,
        ComputerUseAction.CLOSE_APPLICATION,
        ComputerUseAction.OBSERVE_UI_TEXT,
        ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS,
        ComputerUseAction.CLICK,
        ComputerUseAction.TYPE_TEXT,
        ComputerUseAction.PRESS_KEY,
        ComputerUseAction.RUN_PROCESS,
    }

    UNSUPPORTED = {
        ComputerUseAction.FIND_WINDOW,
        ComputerUseAction.DOUBLE_CLICK,
        ComputerUseAction.HOTKEY,
        ComputerUseAction.SCROLL,
        ComputerUseAction.DRAG,
        ComputerUseAction.WAIT_FOR,
        ComputerUseAction.READ_SCREEN,
    }

    def test_supported_capabilities_are_reported_deterministically(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            self.assertEqual(
                {action for action in ComputerUseAction if adapter.supports(action)},
                self.SUPPORTED,
            )

    def test_import_payload_is_not_advertised_without_transfer_configuration(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            self.assertFalse(adapter.supports(ComputerUseAction.IMPORT_PAYLOAD))

    def test_import_payload_is_advertised_when_transfer_is_configured(self):
        adapter = MacOSComputerAdapter(payload_transfer=object())
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            self.assertTrue(adapter.supports(ComputerUseAction.IMPORT_PAYLOAD))

    def test_unsupported_capabilities_fail_closed(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            for action in self.UNSUPPORTED:
                result = adapter.execute(action, {}, 5)
                self.assertFalse(result.success, action.value)
                self.assertIn("not implemented", result.message)

    def test_non_macos_support_is_false_for_every_capability(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Linux"):
            self.assertTrue(all(not adapter.supports(action) for action in ComputerUseAction))


class MacOSAdapterInputHardeningTests(unittest.TestCase):
    def test_timeout_rejects_bool_and_out_of_range_values(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            self.assertFalse(
                adapter.execute(ComputerUseAction.CLICK, {"x": 1, "y": 2}, True).success
            )
            self.assertFalse(
                adapter.execute(ComputerUseAction.CLICK, {"x": 1, "y": 2}, 0).success
            )
            self.assertFalse(
                adapter.execute(ComputerUseAction.CLICK, {"x": 1, "y": 2}, 121).success
            )

    def test_parameters_must_be_a_dictionary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.CLICK, [], 5)
        self.assertFalse(result.success)
        self.assertIn("parameters", result.message)

    def test_engine_never_dispatches_native_input_outside_durable_operation_execution(self):
        adapter = MacOSComputerAdapter()
        policy = ComputerUsePolicy(
            allowed_actions=frozenset({
                ComputerUseAction.CLICK,
                ComputerUseAction.PRESS_KEY,
                ComputerUseAction.TYPE_TEXT,
            }),
            max_timeout_seconds=30,
        )
        engine = ComputerUseEngine(adapter, policy)
        requests = (
            ComputerUseRequest(ComputerUseAction.CLICK, {"target": {
                "observation_ref": "obs", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "checkbox",
            }}),
            ComputerUseRequest(ComputerUseAction.PRESS_KEY, {"target": {
                "observation_ref": "obs", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "field",
            }, "key": "tab"}),
            ComputerUseRequest(ComputerUseAction.TYPE_TEXT, {
                "observation_ref": "obs", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "field",
            }),
        )
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter, "execute", wraps=adapter.execute
        ) as dispatch:
            for request in requests:
                with self.subTest(action=request.action):
                    result = engine.execute(request)
                    self.assertFalse(result.success)
                    self.assertIn("admitted durable Operation", result.message)
        dispatch.assert_not_called()

    def test_engine_rejects_unsupported_capability_before_adapter_execution(self):
        adapter = MacOSComputerAdapter()
        policy = ComputerUsePolicy(
            allowed_actions=frozenset({ComputerUseAction.DOUBLE_CLICK}),
            max_timeout_seconds=30,
        )
        engine = ComputerUseEngine(adapter, policy)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter, "execute", wraps=adapter.execute
        ) as execute:
            result = engine.execute(
                ComputerUseRequest(
                    action=ComputerUseAction.DOUBLE_CLICK,
                    parameters={"x": 1, "y": 2},
                    timeout_seconds=5,
                )
            )
        self.assertFalse(result.success)
        execute.assert_not_called()
        self.assertIn("unsupported", result.message)


if __name__ == "__main__":
    unittest.main()
