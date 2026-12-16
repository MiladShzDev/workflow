import unittest

from agent.computer_use.capability import (
    CapabilityAccessMode,
    CapabilityDescriptor,
    ComputerUseCapabilityAdapter,
)
from agent.computer_use.results import CapabilityResult, CapabilityResultStatus


class CapabilityDescriptorTests(unittest.TestCase):
    def test_descriptor_canonicalizes_operation_and_target_order(self):
        descriptor = CapabilityDescriptor(
            capability_id="workspace.files",
            operations=("write_file", "read_file"),
            target_kinds=("directory", "workspace"),
            access_mode=CapabilityAccessMode.READ_ONLY,
        )

        self.assertEqual(descriptor.operations, ("read_file", "write_file"))
        self.assertEqual(descriptor.target_kinds, ("directory", "workspace"))

    def test_descriptor_is_immutable(self):
        descriptor = CapabilityDescriptor(
            "ui.accessibility",
            ("observe_ui_text",),
            ("application",),
            CapabilityAccessMode.READ_ONLY,
        )
        with self.assertRaises(AttributeError):
            descriptor.capability_id = "process.terminal"

    def test_rejects_invalid_identifiers_and_access_mode(self):
        invalid_values = (
            ("Uppercase", ("read",), ("workspace",), CapabilityAccessMode.READ_ONLY),
            ("workspace.files", ("Read",), ("workspace",), CapabilityAccessMode.READ_ONLY),
            ("workspace.files", ("read",), (), CapabilityAccessMode.READ_ONLY),
            ("workspace.files", ("read", "read"), ("workspace",), CapabilityAccessMode.READ_ONLY),
            ("workspace.files", ("read",), ("workspace",), "read_only"),
        )
        for args in invalid_values:
            with self.subTest(args=args), self.assertRaises(ValueError):
                CapabilityDescriptor(*args)

    def test_rejects_list_instead_of_immutable_tuple(self):
        with self.assertRaisesRegex(ValueError, "operations"):
            CapabilityDescriptor(
                "workspace.files",
                ["read_file"],
                ("workspace",),
                CapabilityAccessMode.READ_ONLY,
            )


class CapabilityAdapterProtocolTests(unittest.TestCase):
    def test_protocol_is_structural_and_has_no_execution_entrypoint(self):
        class StubAdapter:
            adapter_id = "workspace.files"

            @property
            def capabilities(self):
                return (
                    CapabilityDescriptor(
                        "workspace.files",
                        ("read_file",),
                        ("workspace",),
                        CapabilityAccessMode.READ_ONLY,
                    ),
                )

        adapter = StubAdapter()
        self.assertIsInstance(adapter, ComputerUseCapabilityAdapter)
        self.assertFalse(hasattr(adapter, "execute"))
        self.assertFalse(hasattr(ComputerUseCapabilityAdapter, "execute"))


class CapabilityResultTests(unittest.TestCase):
    def test_only_verified_status_reports_verified_success(self):
        verified = CapabilityResult(
            CapabilityResultStatus.SUCCEEDED_VERIFIED,
            "postcondition_verified",
            "The requested state was verified.",
        )
        unverified = CapabilityResult(
            CapabilityResultStatus.SUCCEEDED_UNVERIFIED,
            "dispatch_unverified",
            "The operation was dispatched but not verified.",
        )
        unknown = CapabilityResult(
            CapabilityResultStatus.UNKNOWN,
            "outcome_unknown",
            "The final outcome could not be established.",
        )

        self.assertTrue(verified.succeeded)
        self.assertTrue(verified.verified)
        self.assertFalse(unverified.succeeded)
        self.assertTrue(unverified.completed)
        self.assertFalse(unverified.verified)
        self.assertFalse(unknown.succeeded)
        self.assertFalse(unknown.completed)
        self.assertFalse(unknown.verified)

    def test_all_non_success_outcomes_remain_non_success(self):
        statuses = (
            CapabilityResultStatus.UNSUPPORTED,
            CapabilityResultStatus.UNAVAILABLE,
            CapabilityResultStatus.REJECTED,
            CapabilityResultStatus.INVALID_REQUEST,
            CapabilityResultStatus.CANCELLED,
            CapabilityResultStatus.TIMED_OUT,
            CapabilityResultStatus.FAILED,
            CapabilityResultStatus.UNKNOWN,
        )
        for status in statuses:
            with self.subTest(status=status):
                result = CapabilityResult(status, "operation_not_completed", "Not completed")
                self.assertFalse(result.succeeded)
                self.assertFalse(result.completed)
                self.assertFalse(result.verified)

    def test_result_data_is_copied_and_top_level_read_only(self):
        source = {"adapter": "workspace.files"}
        result = CapabilityResult(
            CapabilityResultStatus.SUCCEEDED_VERIFIED,
            "read_complete",
            "Read completed and verified.",
            source,
        )

        source["adapter"] = "untrusted.replacement"
        self.assertEqual(result.data["adapter"], "workspace.files")
        with self.assertRaises(TypeError):
            result.data["adapter"] = "mutation"

    def test_rejects_invalid_status_code_message_and_data(self):
        invalid_values = (
            ("succeeded_verified", "ok", "message", {}),
            (CapabilityResultStatus.FAILED, "Bad Code", "message", {}),
            (CapabilityResultStatus.FAILED, "failed", "", {}),
            (CapabilityResultStatus.FAILED, "failed", "message", []),
            (CapabilityResultStatus.FAILED, "failed", "message", {1: "invalid-key"}),
        )
        for args in invalid_values:
            with self.subTest(args=args), self.assertRaises(ValueError):
                CapabilityResult(*args)


if __name__ == "__main__":
    unittest.main()
