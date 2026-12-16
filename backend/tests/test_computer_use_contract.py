import unittest

from agent.computer_use import (
    ComputerUseAction,
    ComputerUseEngine,
    ComputerUsePolicy,
    ComputerUseRequest,
    ComputerUseResult,
    UnsupportedPlatformAdapter,
)


class ComputerUseContractTests(unittest.TestCase):
    def setUp(self):
        self.policy = ComputerUsePolicy(
            allowed_actions=frozenset({
                ComputerUseAction.LAUNCH_APPLICATION,
                ComputerUseAction.CLICK,
                ComputerUseAction.TYPE_TEXT,
                ComputerUseAction.READ_SCREEN,
            })
        )
        self.engine = ComputerUseEngine(UnsupportedPlatformAdapter(), self.policy)

    def test_unsupported_platform_fails_closed(self):
        result = self.engine.execute(
            ComputerUseRequest(ComputerUseAction.LAUNCH_APPLICATION, {"application": "VS Code"})
        )
        self.assertFalse(result.success)
        self.assertIn("unsupported on platform", result.message)

    def test_policy_rejects_legacy_image_read_screen(self):
        result = self.engine.execute(
            ComputerUseRequest(ComputerUseAction.READ_SCREEN)
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Image-valued READ_SCREEN is forbidden by the text-only Computer Use contract",
        )

    def test_policy_rejects_timeout_outside_boundary(self):
        result = self.engine.execute(
            ComputerUseRequest(ComputerUseAction.CLICK, timeout_seconds=121)
        )
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Computer-use timeout is outside the allowed range")

    def test_destructive_action_requires_explicit_policy_and_confirmation(self):
        policy = ComputerUsePolicy(
            allowed_actions=frozenset({ComputerUseAction.CLOSE_APPLICATION}),
            allow_destructive=True,
        )
        engine = ComputerUseEngine(UnsupportedPlatformAdapter(), policy)
        result = engine.execute(
            ComputerUseRequest(
                ComputerUseAction.CLOSE_APPLICATION,
                destructive=True,
                confirmation_required=False,
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Destructive computer-use action requires confirmation")

    def test_adapter_never_receives_rejected_request(self):
        class RecordingAdapter(UnsupportedPlatformAdapter):
            def __init__(self):
                self.executed = False

            def supports(self, action):
                return True

            def execute(self, action, parameters, timeout_seconds):
                self.executed = True
                return ComputerUseResult(True, "ok")

        adapter = RecordingAdapter()
        engine = ComputerUseEngine(adapter, self.policy)
        result = engine.execute(ComputerUseRequest(ComputerUseAction.READ_SCREEN))
        self.assertFalse(result.success)
        self.assertFalse(adapter.executed)


if __name__ == "__main__":
    unittest.main()
