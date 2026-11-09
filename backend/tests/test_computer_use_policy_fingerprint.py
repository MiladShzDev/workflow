import unittest

from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy


class ComputerUsePolicyFingerprintTests(unittest.TestCase):
    def policy(self, **overrides):
        values = {
            "allowed_actions": frozenset({ComputerUseAction.CLICK, ComputerUseAction.TYPE_TEXT}),
            "allow_destructive": False,
            "require_confirmation_for_destructive": True,
            "max_timeout_seconds": 120,
        }
        values.update(overrides)
        return ComputerUsePolicy(**values)

    def test_fingerprint_is_deterministic_and_order_independent(self):
        first = self.policy()
        second = self.policy(
            allowed_actions=frozenset({ComputerUseAction.TYPE_TEXT, ComputerUseAction.CLICK})
        )
        self.assertEqual(first.fingerprint, second.fingerprint)
        self.assertTrue(first.fingerprint.startswith("cup1:"))

    def test_every_policy_field_changes_fingerprint(self):
        baseline = self.policy().fingerprint
        variants = (
            self.policy(allowed_actions=frozenset({ComputerUseAction.CLICK})),
            self.policy(allow_destructive=True),
            self.policy(require_confirmation_for_destructive=False),
            self.policy(max_timeout_seconds=60),
        )
        for variant in variants:
            with self.subTest(fingerprint=variant.fingerprint):
                self.assertNotEqual(baseline, variant.fingerprint)


if __name__ == "__main__":
    unittest.main()
