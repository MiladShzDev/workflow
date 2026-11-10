import unittest
from unittest.mock import patch

from agent.computer_use.operation_models import ComputerUseOperation, OperationValidationError


def proposal():
    return {
        "intent": {"goal": "Create one approved source file", "success_conditions": ["File exists", "Content digest matches"]},
        "scope": {
            "application_targets": ["com.example.editor"],
            "allowed_paths": ["src/main.py"],
            "allowed_effects": ["create_file", "write_exact_content"],
            "allowed_action_types": ["FOCUS_APPLICATION", "TYPE_TEXT"],
            "max_action_count": 8, "deadline_seconds": 180,
        },
        "content_bindings": [{
            "content_id": "source-1", "media_type": "text/x-python", "encoding": "utf-8",
            "byte_length": 12, "sha256": "a" * 64, "binding_mode": "exact",
        }],
        "visual_observation": {"local_capture_allowed": False, "remote_provider_disclosure_allowed": False},
    }


def build(value=None, **identity):
    args = {
        "request_id": "request-1", "conversation_id": "conversation-1",
        "provider_id": "provider-local", "model_id": "model.gguf",
        "workspace_root_id": "workspace-1", "policy_version": "policy-v1",
    }
    args.update(identity)
    return ComputerUseOperation.from_proposal(value or proposal(), **args)


class ComputerUseOperationContractTests(unittest.TestCase):
    def test_canonical_digest_is_stable_for_mapping_order(self):
        second_value = proposal()
        second_value["scope"] = dict(reversed(list(second_value["scope"].items())))
        # Each Operation gets a fresh Backend-owned ID. Hold that identity
        # constant here so this test isolates canonical mapping-order behavior.
        with patch("agent.computer_use.operation_models.secrets.token_hex", return_value="a" * 32):
            first = build()
            second = build(second_value)
        self.assertEqual(first.operation_id, second.operation_id)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.operation_digest, second.operation_digest)

    def test_provider_cannot_supply_backend_owned_fields(self):
        value = proposal()
        value["operation_id"] = "f" * 32
        with self.assertRaises(OperationValidationError):
            build(value)

    def test_workspace_identity_and_provider_binding_are_backend_owned(self):
        op = build(workspace_root_id="trusted-workspace")
        envelope = op.to_dict()
        self.assertEqual(envelope["scope"]["workspace_root_id"], "trusted-workspace")
        self.assertEqual(envelope["provider_binding"], {"provider_id": "provider-local", "model_id": "model.gguf"})

    def test_path_traversal_absolute_and_backslash_paths_are_rejected(self):
        for path in ("../escape.py", "/tmp/escape.py", "src/../escape.py", "src\\escape.py"):
            with self.subTest(path=path):
                value = proposal()
                value["scope"]["allowed_paths"] = [path]
                with self.assertRaises(OperationValidationError):
                    build(value)

    def test_remote_provider_visual_disclosure_is_rejected(self):
        value = proposal()
        value["visual_observation"]["remote_provider_disclosure_allowed"] = True
        with self.assertRaises(OperationValidationError):
            build(value)

    def test_digest_is_bound_to_policy_version(self):
        op = build()
        self.assertTrue(ComputerUseOperation.verify_digest(op.to_dict(), policy_version="policy-v1", expected_digest=op.operation_digest))
        self.assertFalse(ComputerUseOperation.verify_digest(op.to_dict(), policy_version="policy-v2", expected_digest=op.operation_digest))

    def test_bool_is_not_accepted_as_integer_limit(self):
        value = proposal()
        value["scope"]["max_action_count"] = True
        with self.assertRaises(OperationValidationError):
            build(value)


if __name__ == "__main__":
    unittest.main()
