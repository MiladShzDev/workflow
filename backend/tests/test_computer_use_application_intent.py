import unittest

from agent.computer_use.application_intent import (
    latest_user_turn,
    proposal_matches_launch_intent,
    requested_application,
)


class ApplicationIntentBindingTests(unittest.TestCase):
    def test_resolves_persian_calculator_alias(self):
        prompt = "User: ماشین حساب را باز کن\n\nCOMPUTER USE OUTPUT CONTRACT"
        self.assertEqual(requested_application(prompt), "calculator")
        self.assertTrue(proposal_matches_launch_intent(prompt, "Calculator"))

    def test_resolves_user_reported_persian_calculator_spelling(self):
        prompt = "User: ماشین جساب را باز کن"
        self.assertEqual(requested_application(prompt), "calculator")
        self.assertFalse(proposal_matches_launch_intent(prompt, "TextEdit"))

    def test_rejects_textedit_for_persian_calculator_request(self):
        prompt = "User: ماشین حساب را باز کن"
        self.assertFalse(proposal_matches_launch_intent(prompt, "TextEdit"))

    def test_resolves_english_launch_request(self):
        self.assertEqual(
            requested_application("User: Please open the Calculator app"),
            "calculator",
        )

    def test_latest_user_turn_wins_over_prior_conversation(self):
        prompt = (
            "User: open TextEdit\n\nAssistant: okay\n\n"
            "User: ماشین حساب را باز کن\n\nCOMPUTER USE OUTPUT CONTRACT"
        )
        self.assertEqual(latest_user_turn(prompt), "ماشین حساب را باز کن")
        self.assertFalse(proposal_matches_launch_intent(prompt, "TextEdit"))
        self.assertTrue(proposal_matches_launch_intent(prompt, "Calculator"))

    def test_unrecognized_or_ambiguous_request_fails_closed(self):
        self.assertIsNone(requested_application("User: do something useful"))
        self.assertFalse(proposal_matches_launch_intent("User: do something useful", "TextEdit"))

    def test_rejects_path_based_application_substitution(self):
        self.assertFalse(
            proposal_matches_launch_intent(
                "User: open Calculator",
                "/Applications/TextEdit.app",
            )
        )


if __name__ == "__main__":
    unittest.main()
