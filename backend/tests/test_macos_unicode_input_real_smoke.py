import os
import platform
import unittest

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction
from agent.process_manager import ProcessManager


@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_UNICODE_INPUT") == "1",
    "set MYAGENT_REAL_UNICODE_INPUT=1 to insert the Unicode smoke string into frontmost TextEdit",
)
class MacOSUnicodeInputRealSmokeTests(unittest.TestCase):
    """Opt-in real Unicode insertion; open a blank TextEdit document first."""

    def setUp(self):
        if platform.system() != "Darwin":
            self.skipTest("real Unicode input smoke test requires macOS")
        self.process_manager = ProcessManager()
        self.adapter = MacOSComputerAdapter(process_manager=self.process_manager)
        focus = self.adapter.execute(
            ComputerUseAction.FOCUS_APPLICATION,
            {"application": "TextEdit"},
            15,
        )
        self.assertTrue(focus.success, focus.message)

    def test_non_frontmost_target_fails_closed(self):
        token = self.process_manager.set_request_id("manual-cu-unicode-negative")
        try:
            result = self.adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "must not reach Finder", "target_application": "Finder"},
                30,
            )
        finally:
            self.process_manager.reset_request_id(token)

        self.assertFalse(result.success)

    def test_unknown_target_fails_closed(self):
        token = self.process_manager.set_request_id("manual-cu-unicode-unknown")
        try:
            result = self.adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {
                    "text": "must not reach another application",
                    "target_application": "MyAgentUnknownApplication",
                },
                30,
            )
        finally:
            self.process_manager.reset_request_id(token)

        self.assertFalse(result.success)

    def test_dispatches_unicode_only_to_a_focused_editable_textedit(self):
        text = "سلام 👋 e\u0301 — € £ 漢字"
        token = self.process_manager.set_request_id("manual-cu-unicode-smoke")
        try:
            result = self.adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": text, "target_application": "TextEdit"},
                30,
            )
        finally:
            self.process_manager.reset_request_id(token)

        self.assertFalse(result.success, result.message)
        self.assertEqual(
            result.data["verification"]["status"],
            "dispatch_unverified",
        )
        self.assertIn("separate OBSERVE_UI_TEXT proposal", result.message)
        self.assertEqual(
            result.data["verification"]["method"],
            "system_events_frontmost_check_coregraphics_unicode_event",
        )
        self.assertEqual(
            result.data["verification"]["target_application"],
            "TextEdit",
        )


if __name__ == "__main__":
    unittest.main()
