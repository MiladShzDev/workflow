import subprocess
import unittest
from unittest.mock import patch

from agent.computer_use.discovery import (
    ApplicationDescriptor,
    ApplicationDiscoveryRequest,
    ComputerDiscoveryEngine,
    DiscoveryLimits,
    WindowDiscoveryRequest,
)
from agent.computer_use.macos_discovery import MacOSComputerDiscoveryAdapter


class ComputerUseDiscoveryContractTests(unittest.TestCase):
    def test_application_discovery_is_bounded(self):
        class Adapter:
            platform = "test"

            def list_applications(self, request, limits, timeout_seconds):
                return tuple(
                    ApplicationDescriptor(str(i), f"Application {i}")
                    for i in range(limits.max_applications)
                )

            def list_windows(self, request, limits, timeout_seconds):
                return ()

        result = ComputerDiscoveryEngine(
            Adapter(),
            DiscoveryLimits(max_applications=2),
        ).list_applications(ApplicationDiscoveryRequest())
        self.assertEqual(len(result), 2)

    def test_engine_rejects_invalid_timeout(self):
        class Adapter:
            platform = "test"

            def list_applications(self, request, limits, timeout_seconds):
                self.fail("adapter must not be called")

            def list_windows(self, request, limits, timeout_seconds):
                self.fail("adapter must not be called")

        with self.assertRaises(ValueError):
            ComputerDiscoveryEngine(Adapter()).list_applications(
                ApplicationDiscoveryRequest(),
                31,
            )

    def test_engine_rejects_empty_window_application_id(self):
        class Adapter:
            platform = "test"

            def list_applications(self, request, limits, timeout_seconds):
                return ()

            def list_windows(self, request, limits, timeout_seconds):
                self.fail("adapter must not be called")

        with self.assertRaises(ValueError):
            ComputerDiscoveryEngine(Adapter()).list_windows(WindowDiscoveryRequest(""))

    def test_macos_discovery_uses_argument_vector(self):
        adapter = MacOSComputerDiscoveryAdapter()
        completed = type(
            "Completed",
            (),
            {
                "returncode": 0,
                "stdout": "Calculator\tcom.apple.Calculator\t123\n",
                "stderr": "",
            },
        )()
        malicious_selector = 'Calculator"; invalid'
        with patch(
            "agent.computer_use.macos_discovery.platform.system",
            return_value="Darwin",
        ), patch(
            "agent.computer_use.macos_discovery.subprocess.run",
            return_value=completed,
        ) as run:
            result = adapter.list_applications(
                ApplicationDiscoveryRequest(name=malicious_selector),
                DiscoveryLimits(),
                5,
            )
        self.assertEqual(result, ())
        argv = run.call_args.args[0]
        self.assertEqual(argv[0:2], ["osascript", "-e"])
        self.assertIn("--", argv)
        self.assertIn(malicious_selector, argv)
        self.assertNotIn(malicious_selector, argv[2])

    def test_macos_window_discovery_is_bounded_and_deterministic(self):
        adapter = MacOSComputerDiscoveryAdapter()
        process_result = type(
            "Completed",
            (),
            {
                "returncode": 0,
                "stdout": "Calculator\t123\n",
                "stderr": "",
            },
        )()
        window_result = type(
            "Completed",
            (),
            {
                "returncode": 0,
                "stdout": "Second Window\nFirst Window\n\n",
                "stderr": "",
            },
        )()
        with patch(
            "agent.computer_use.macos_discovery.platform.system",
            return_value="Darwin",
        ), patch(
            "agent.computer_use.macos_discovery.subprocess.run",
            side_effect=[process_result, window_result],
        ):
            result = adapter.list_windows(
                WindowDiscoveryRequest("com.apple.Calculator"),
                DiscoveryLimits(max_windows=1),
                5,
            )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].title, "First Window")

    def test_macos_focused_window_filter_fails_closed(self):
        adapter = MacOSComputerDiscoveryAdapter()
        with patch(
            "agent.computer_use.macos_discovery.platform.system",
            return_value="Darwin",
        ), patch(
            "agent.computer_use.macos_discovery.subprocess.run",
        ) as run:
            with self.assertRaises(ValueError):
                adapter.list_windows(
                    WindowDiscoveryRequest("com.apple.Calculator", focused_only=True),
                    DiscoveryLimits(),
                    5,
                )
        run.assert_not_called()

    def test_macos_discovery_timeout_is_translated(self):
        adapter = MacOSComputerDiscoveryAdapter()
        with patch(
            "agent.computer_use.macos_discovery.platform.system",
            return_value="Darwin",
        ), patch(
            "agent.computer_use.macos_discovery.subprocess.run",
            side_effect=subprocess.TimeoutExpired(["osascript"], 5),
        ):
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                adapter.list_applications(
                    ApplicationDiscoveryRequest(),
                    DiscoveryLimits(),
                    5,
                )

    def test_macos_non_macos_fails_closed(self):
        adapter = MacOSComputerDiscoveryAdapter()
        with patch(
            "agent.computer_use.macos_discovery.platform.system",
            return_value="Linux",
        ):
            with self.assertRaises(RuntimeError):
                adapter.list_applications(ApplicationDiscoveryRequest(), DiscoveryLimits(), 5)


if __name__ == "__main__":
    unittest.main()
