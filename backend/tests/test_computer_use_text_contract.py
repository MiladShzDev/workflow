import unittest

from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy, ComputerUseRequest, ComputerUseResult
from agent.computer_use.text_contract import (
    ObservedUIElement,
    TextObservationRequest,
    TextObservationResult,
    TextObservationStatus,
    validate_text_only_payload,
)


class TextOnlyBoundaryTests(unittest.TestCase):
    def test_accepts_bounded_structured_text(self):
        validate_text_only_payload({
            "action": "type_text",
            "parameters": {"text": "سلام 👋", "target_application": "TextEdit"},
            "timeout_seconds": 10,
        })

    def test_rejects_media_fields_recursively(self):
        for key in ("image", "images", "image_base64", "screenshot", "audio", "video", "attachments", "media_url"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    validate_text_only_payload({"action": "click", "metadata": {key: "opaque"}})

    def test_computer_use_request_rejects_media_fields(self):
        with self.assertRaises(ValueError):
            ComputerUseRequest(
                action=ComputerUseAction.CLICK,
                parameters={"image_base64": "AAAA"},
            )

    def test_computer_use_result_rejects_media_fields(self):
        with self.assertRaises(ValueError):
            ComputerUseResult(success=True, message="ok", data={"screenshot": "opaque"})

    def test_observe_ui_text_action_is_available_as_text_only_contract(self):
        self.assertEqual(ComputerUseAction.OBSERVE_UI_TEXT.value, "observe_ui_text")

    def test_observe_ui_text_can_be_allowlisted_by_policy(self):
        policy = ComputerUsePolicy(allowed_actions=frozenset({ComputerUseAction.OBSERVE_UI_TEXT}))
        request = ComputerUseRequest(
            action=ComputerUseAction.OBSERVE_UI_TEXT,
            parameters={"application_id": "com.apple.TextEdit"},
        )
        self.assertIsNone(policy.validate(request))

    def test_read_screen_is_denied_even_when_allowlisted(self):
        policy = ComputerUsePolicy(allowed_actions=frozenset({ComputerUseAction.READ_SCREEN}))
        error = policy.validate(ComputerUseRequest(action=ComputerUseAction.READ_SCREEN))
        self.assertEqual(
            error,
            "Image-valued READ_SCREEN is forbidden by the text-only Computer Use contract",
        )

    def test_rejects_media_mime_type_and_generic_base64_field(self):
        for payload in (
            {"mime_type": "image/png"},
            {"mime_type": "image/png; charset=binary"},
            {"content_type": "application/pdf"},
            {"content_type": "application/octet-stream"},
            {"base64": "AAAA"},
            {"media_base64": "AAAA"},
            {"metadata": {"content_type": "video/mp4"}},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    validate_text_only_payload(payload)

    def test_accepts_text_mime_type(self):
        validate_text_only_payload({"mime_type": "text/plain; charset=utf-8"})

    def test_rejects_media_data_uri(self):
        with self.assertRaises(ValueError):
            validate_text_only_payload({"content": "data:image/png;base64,AAAA"})

    def test_rejects_binary_values(self):
        with self.assertRaises(ValueError):
            validate_text_only_payload({"content": b"not text"})

    def test_rejects_non_finite_numbers(self):
        with self.assertRaises(ValueError):
            validate_text_only_payload({"value": float("nan")})

    def test_rejects_excessive_nesting(self):
        value = {}
        cursor = value
        for _ in range(10):
            cursor["nested"] = {}
            cursor = cursor["nested"]
        with self.assertRaises(ValueError):
            validate_text_only_payload(value)

    def test_rejects_oversized_payload(self):
        with self.assertRaises(ValueError):
            validate_text_only_payload({"text": "x" * 17000})


class TextObservationContractTests(unittest.TestCase):
    def test_request_defaults_are_bounded(self):
        request = TextObservationRequest(application_id="com.apple.TextEdit")
        self.assertEqual(request.timeout_seconds, 15)
        self.assertEqual(request.max_text_chars, 16384)
        self.assertEqual(request.max_elements, 256)

    def test_request_rejects_invalid_limits(self):
        with self.assertRaises(ValueError):
            TextObservationRequest(application_id="TextEdit", timeout_seconds=31)
        with self.assertRaises(ValueError):
            TextObservationRequest(application_id="TextEdit", max_elements=257)

    def test_result_serializes_only_textual_metadata(self):
        result = TextObservationResult(
            status=TextObservationStatus.COMPLETE,
            application_id="com.apple.TextEdit",
            window_id="window-1",
            observed_at="2026-11-04T12:00:00Z",
            text="Document title",
            elements=(ObservedUIElement(
                element_id="element-1",
                role="text_field",
                label="Document",
                value="Hello",
                enabled=True,
                focused=True,
            ),),
        )
        payload = result.to_model_payload()
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["text"], "Document title")
        self.assertEqual(payload["elements"][0]["value"], "Hello")
        self.assertNotIn("image", payload)
        self.assertNotIn("screenshot", payload)


    def test_process_identity_must_be_complete(self):
        with self.assertRaisesRegex(ValueError, "process identity must be complete"):
            TextObservationResult(
                status=TextObservationStatus.COMPLETE,
                application_id="com.apple.TextEdit",
                window_id="window-1",
                observed_at="2026-11-05T10:00:00Z",
                process_id=4321,
            )

    def test_actionable_element_requires_ax_identifier(self):
        with self.assertRaisesRegex(ValueError, "unique AX identifier"):
            ObservedUIElement(
                element_id="path.0.1",
                role="AXButton",
                identity_stable=True,
            )

    def test_serialization_preserves_process_and_ax_identity_metadata(self):
        result = TextObservationResult(
            status=TextObservationStatus.COMPLETE,
            application_id="com.apple.TextEdit",
            window_id="window-1",
            observed_at="2026-11-05T10:00:00Z",
            process_id=4321,
            process_instance_id="4321:1793872800000",
            elements=(ObservedUIElement(
                element_id="save-button",
                role="AXButton",
                ax_identifier="save-button",
                identity_stable=True,
            ),),
        )
        payload = result.to_model_payload()
        self.assertEqual(payload["process_id"], 4321)
        self.assertEqual(payload["process_instance_id"], "4321:1793872800000")
        self.assertTrue(payload["elements"][0]["identity_stable"])
        self.assertEqual(payload["elements"][0]["ax_identifier"], "save-button")

    def test_unsupported_observation_is_explicit_and_empty(self):
        result = TextObservationResult(
            status=TextObservationStatus.UNSUPPORTED,
            application_id="com.example.app",
            window_id=None,
            observed_at="2026-11-04T12:00:00+00:00",
        )
        self.assertEqual(result.to_model_payload()["status"], "unsupported")

    def test_unsupported_observation_cannot_smuggle_content(self):
        with self.assertRaises(ValueError):
            TextObservationResult(
                status=TextObservationStatus.UNAVAILABLE,
                application_id="com.example.app",
                window_id=None,
                observed_at="2026-11-04T12:00:00+00:00",
                text="fallback content",
            )

    def test_rejects_timezone_naive_timestamp(self):
        with self.assertRaises(ValueError):
            TextObservationResult(
                status=TextObservationStatus.COMPLETE,
                application_id="com.example.app",
                window_id=None,
                observed_at="2026-11-04T12:00:00",
            )


if __name__ == "__main__":
    unittest.main()
