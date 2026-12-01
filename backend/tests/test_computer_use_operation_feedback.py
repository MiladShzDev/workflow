import unittest

from agent.computer_use.operation_feedback import (
    OperationFeedbackError,
    build_approval_rejection_feedback,
    validate_approval_rejection_feedback,
)


class ApprovalRejectionFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.session = {
            "session_id": "a" * 32,
            "request_id": "request-feedback-rejection",
            "conversation_id": "b" * 32,
            "provider_id": "provider-original",
            "model_id": "model-original",
            "provider_fingerprint": "c" * 64,
            "policy_fingerprint": "d" * 64,
        }
        self.operation = {
            "operation_id": "e" * 32,
            "operation_digest": "f" * 64,
            "request_id": self.session["request_id"],
            "conversation_id": self.session["conversation_id"],
            "provider_id": self.session["provider_id"],
            "model_id": self.session["model_id"],
            "status": "rejected",
            "decision_at": "2026-11-30T12:00:00+00:00",
        }

    def test_builds_minimal_digest_bound_user_rejection_projection(self):
        feedback = build_approval_rejection_feedback(self.session, self.operation)
        self.assertEqual(feedback["outcome"], "approval_rejected")
        self.assertEqual(feedback["decision"], "rejected")
        self.assertEqual(feedback["operation_id"], self.operation["operation_id"])
        self.assertNotIn("reason", feedback)
        self.assertNotIn("action_outcomes", feedback)
        validate_approval_rejection_feedback(
            feedback,
            session=self.session,
            operation_id=self.operation["operation_id"],
            operation_digest=self.operation["operation_digest"],
        )

    def test_rejects_tampered_digest_and_identity(self):
        feedback = build_approval_rejection_feedback(self.session, self.operation)
        tampered = dict(feedback)
        tampered["provider_id"] = "different-provider"
        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                tampered,
                session=self.session,
                operation_id=self.operation["operation_id"],
                operation_digest=self.operation["operation_digest"],
            )

        tampered = dict(feedback)
        tampered["feedback_digest"] = "0" * 64
        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                tampered,
                session=self.session,
                operation_id=self.operation["operation_id"],
                operation_digest=self.operation["operation_digest"],
            )

    def test_rejects_custom_mapping_feedback_before_field_access(self):
        class UntrustedFeedback(dict):
            def get(self, key, default=None):
                raise AssertionError("custom feedback accessor executed")

        feedback = build_approval_rejection_feedback(self.session, self.operation)
        untrusted = UntrustedFeedback(feedback)
        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                untrusted,
                session=self.session,
                operation_id=self.operation["operation_id"],
                operation_digest=self.operation["operation_digest"],
            )

    def test_builder_rejects_custom_source_snapshot_containers(self):
        class UntrustedDict(dict):
            def get(self, key, default=None):
                raise AssertionError("custom source accessor executed")

        with self.assertRaises(OperationFeedbackError):
            build_approval_rejection_feedback(
                UntrustedDict(self.session),
                self.operation,
            )

        with self.assertRaises(OperationFeedbackError):
            build_approval_rejection_feedback(
                self.session,
                UntrustedDict(self.operation),
            )

    def test_validator_rejects_custom_session_and_identity_arguments(self):
        class UntrustedDict(dict):
            def get(self, key, default=None):
                raise AssertionError("custom Session accessor executed")

        class UntrustedString(str):
            pass

        feedback = build_approval_rejection_feedback(self.session, self.operation)
        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                feedback,
                session=UntrustedDict(self.session),
                operation_id=self.operation["operation_id"],
                operation_digest=self.operation["operation_digest"],
            )

        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                feedback,
                session=self.session,
                operation_id=UntrustedString(self.operation["operation_id"]),
                operation_digest=self.operation["operation_digest"],
            )

        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                feedback,
                session=self.session,
                operation_id=self.operation["operation_id"],
                operation_digest=UntrustedString(self.operation["operation_digest"]),
            )

    def test_rejects_nested_non_json_feedback_value(self):
        feedback = build_approval_rejection_feedback(self.session, self.operation)
        feedback["decision_at"] = object()
        with self.assertRaises(OperationFeedbackError):
            validate_approval_rejection_feedback(
                feedback,
                session=self.session,
                operation_id=self.operation["operation_id"],
                operation_digest=self.operation["operation_digest"],
            )

    def test_does_not_confuse_rejection_with_execution_failure(self):
        operation = dict(self.operation)
        operation["status"] = "failed"
        with self.assertRaises(OperationFeedbackError):
            build_approval_rejection_feedback(self.session, operation)


if __name__ == "__main__":
    unittest.main()
