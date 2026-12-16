import unittest

from agent.computer_use.application_intent import (
    application_id_for_name,
    latest_user_turn,
    press_key_requires_stronger_confirmation,
    proposal_matches_focus_intent,
    proposal_matches_import_intent,
    proposal_matches_launch_intent,
    proposal_matches_observation_intent,
    proposal_matches_press_key_intent,
    proposal_matches_running_application_discovery_intent,
    requested_application,
    requested_compound_interaction_application,
    requested_focus_application,
    requested_import_application,
    requested_observation_application,
    requested_press_key_intent,
    requested_running_application_discovery,
    requested_task_postcondition,
)


class ApplicationIntentBindingTests(unittest.TestCase):
    def test_resolves_persian_calculator_alias(self):
        prompt = "User: ماشین حساب را باز کن\n\nCOMPUTER USE OUTPUT CONTRACT"
        self.assertEqual(requested_application(prompt), "calculator")
        self.assertTrue(proposal_matches_launch_intent(prompt, "Calculator"))

    def test_resolves_persian_text_editor_request(self):
        prompt = "User: برنامه ویرایش متن را باز کن"
        self.assertEqual(requested_application(prompt), "textedit")
        self.assertEqual(
            application_id_for_name("ویرایش متن"),
            "com.apple.TextEdit",
        )
        self.assertTrue(
            proposal_matches_launch_intent(prompt, "com.apple.TextEdit")
        )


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

    def test_resolves_persian_compound_launch_before_interaction(self):
        prompt = "User: TextEdit را باز کن و داخل آن بنویس سلام"
        self.assertEqual(requested_application(prompt), "textedit")
        self.assertTrue(proposal_matches_launch_intent(prompt, "TextEdit"))
        self.assertFalse(proposal_matches_launch_intent(prompt, "Calculator"))

    def test_resolves_english_compound_launch_before_interaction(self):
        prompt = "User: Open TextEdit and type hello"
        self.assertEqual(requested_application(prompt), "textedit")
        self.assertTrue(proposal_matches_launch_intent(prompt, "TextEdit"))

    def test_compound_launch_still_rejects_application_substitution(self):
        prompt = "User: برنامه TextEdit را باز کن و داخل آن بنویس سلام"
        self.assertFalse(proposal_matches_launch_intent(prompt, "Calculator"))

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



    def test_resolves_explicit_focus_application(self):
        prompt = "User: focus TextEdit"
        self.assertEqual(requested_focus_application(prompt), "textedit")
        self.assertTrue(proposal_matches_focus_intent(prompt, "TextEdit"))

    def test_resolves_persian_focus_application(self):
        prompt = "User: برنامه ماشین حساب را فعال کن"
        self.assertEqual(requested_focus_application(prompt), "calculator")
        self.assertTrue(proposal_matches_focus_intent(prompt, "Calculator"))

    def test_focus_does_not_accept_launch_or_observation_intent(self):
        self.assertFalse(proposal_matches_focus_intent("User: open TextEdit", "TextEdit"))
        self.assertFalse(proposal_matches_focus_intent("User: inspect TextEdit UI", "TextEdit"))

    def test_compound_launch_and_focus_requires_both_verbs_and_same_target(self):
        prompt = "User: Open Calculator and then focus it"
        self.assertEqual(requested_focus_application(prompt), "calculator")
        self.assertTrue(proposal_matches_launch_intent(prompt, "Calculator"))
        self.assertTrue(proposal_matches_focus_intent(prompt, "Calculator"))
        self.assertFalse(proposal_matches_focus_intent(prompt, "TextEdit"))
        self.assertFalse(proposal_matches_focus_intent("User: open Calculator", "Calculator"))
        self.assertFalse(proposal_matches_focus_intent("User: launch Calculator and inspect it", "Calculator"))

    def test_persian_compound_launch_and_focus_binds_same_application(self):
        prompt = "User: برنامه ماشین حساب را باز کن و فوکوس کن"
        self.assertEqual(requested_focus_application(prompt), "calculator")
        self.assertTrue(proposal_matches_launch_intent(prompt, "Calculator"))
        self.assertTrue(proposal_matches_focus_intent(prompt, "Calculator"))
        self.assertFalse(proposal_matches_focus_intent(prompt, "TextEdit"))

    def test_persian_launch_focus_and_type_binds_read_only_observation_to_same_app(self):
        prompt = (
            "User: برنامه TextEdit را باز کن و داخل پنجره برنامه "
            "focus کن و بنوی سلام"
        )
        self.assertEqual(requested_application(prompt), "textedit")
        self.assertEqual(requested_focus_application(prompt), "textedit")
        self.assertEqual(
            requested_compound_interaction_application(prompt),
            "textedit",
        )
        self.assertTrue(proposal_matches_launch_intent(prompt, "TextEdit"))
        self.assertTrue(proposal_matches_focus_intent(prompt, "TextEdit"))
        self.assertTrue(
            proposal_matches_observation_intent(prompt, "com.apple.TextEdit")
        )
        self.assertFalse(
            proposal_matches_observation_intent(prompt, "com.apple.Safari")
        )
        # Observation/focus preconditions must not masquerade as proof that
        # the multi-step Task (including typing) has completed.
        self.assertIsNone(requested_task_postcondition(prompt))

    def test_focus_rejects_mismatched_and_ambiguous_targets(self):
        self.assertFalse(proposal_matches_focus_intent("User: focus TextEdit", "Calculator"))
        self.assertFalse(proposal_matches_focus_intent("User: focus TextEdit and Calculator", "TextEdit"))

    def test_resolves_explicit_observation_application(self):
        prompt = "User: read the text in TextEdit"
        self.assertEqual(requested_observation_application(prompt), "textedit")
        self.assertTrue(proposal_matches_observation_intent(prompt, "com.apple.TextEdit"))

    def test_resolves_persian_observation_application(self):
        prompt = "User: متن برنامه TextEdit را بخوان"
        self.assertEqual(requested_observation_application(prompt), "textedit")
        self.assertTrue(proposal_matches_observation_intent(prompt, "com.apple.TextEdit"))

    def test_resolves_explicit_visual_studio_code_bundle_observation(self):
        prompt = (
            "User: Observe the currently visible UI text in Visual Studio Code "
            "(application bundle ID: com.microsoft.VSCode).\n\n"
            "This is a strictly read-only observation request.\n\n"
            "Do not launch, activate, focus, click, type, press keys, or modify any application.\n\n"
            "Do not switch windows or change the active application.\n\n"
            "If the visible UI text cannot be observed without activating or focusing the application, "
            "stop and report that observation is unavailable.\n\n"
            "Return only the text actually captured by the trusted local observation mechanism."
        )
        self.assertEqual(requested_observation_application(prompt), "visual studio code")
        self.assertTrue(
            proposal_matches_observation_intent(prompt, "com.microsoft.VSCode")
        )
        self.assertFalse(
            proposal_matches_observation_intent(prompt, "com.apple.TextEdit")
        )

    def test_observation_rejects_wrong_bundle_and_untrusted_window_selector(self):
        prompt = "User: inspect TextEdit UI"
        self.assertFalse(proposal_matches_observation_intent(prompt, "com.apple.calculator"))
        self.assertFalse(proposal_matches_observation_intent(prompt, "com.apple.TextEdit", "some-window"))

    def test_observation_rejects_focus_or_launch_intent(self):
        self.assertFalse(proposal_matches_observation_intent("User: focus TextEdit", "com.apple.TextEdit"))
        self.assertFalse(proposal_matches_observation_intent("User: open TextEdit", "com.apple.TextEdit"))

    def test_observation_is_allowed_as_prerequisite_for_explicit_compound_interaction(self):
        self.assertTrue(proposal_matches_observation_intent(
            "User: TextEdit را باز کن و داخل آن بنویس سلام",
            "com.apple.TextEdit",
        ))
        self.assertTrue(proposal_matches_observation_intent(
            "User: Open TextEdit and type hello",
            "com.apple.TextEdit",
        ))
        self.assertTrue(proposal_matches_observation_intent(
            "User: در TextEdit بنویس سلام",
            "com.apple.TextEdit",
        ))
        self.assertTrue(proposal_matches_observation_intent(
            "User: Type hello in TextEdit",
            "com.apple.TextEdit",
        ))
        self.assertFalse(proposal_matches_observation_intent(
            "User: Open TextEdit and type hello",
            "com.apple.calculator",
        ))
        self.assertFalse(proposal_matches_observation_intent(
            "User: Open TextEdit and type hello",
            "com.apple.TextEdit",
            "model-selected-window",
        ))


    def test_press_key_binds_exact_key_and_application(self):
        prompt = "User: press Tab in TextEdit"
        self.assertEqual(requested_press_key_intent(prompt), ("tab", "textedit"))
        self.assertTrue(proposal_matches_press_key_intent(prompt, "TAB", "TextEdit"))
        self.assertFalse(proposal_matches_press_key_intent(prompt, "return", "TextEdit"))
        self.assertFalse(proposal_matches_press_key_intent(prompt, "tab", "Calculator"))

    def test_press_key_resolves_persian_explicit_request(self):
        self.assertEqual(
            requested_press_key_intent("User: کلید Enter را در TextEdit فشار بده"),
            ("enter", "textedit"),
        )

    def test_press_key_rejects_shortcuts_ambiguous_and_non_key_intent(self):
        for prompt in (
            "User: press Command+Q in TextEdit",
            "User: press Tab",
            "User: maybe press Tab in TextEdit",
            "User: press Tab in TextEdit and Calculator",
            "User: press Tab in TextEdit or Calculator",
            "User: press Tab in TextEdit, Calculator",
            "User: کلید Tab را در TextEdit و Calculator فشار بده",
        ):
            with self.subTest(prompt=prompt):
                self.assertIsNone(requested_press_key_intent(prompt))
                self.assertFalse(proposal_matches_press_key_intent(prompt, "tab", "TextEdit"))

    def test_import_intent_requires_explicit_import_and_target(self):
        prompt = "User: import this into TextEdit"
        self.assertEqual(requested_import_application(prompt), "textedit")
        self.assertTrue(proposal_matches_import_intent(prompt, "TextEdit"))
        self.assertFalse(proposal_matches_import_intent(prompt, "Preview"))
        self.assertIsNone(requested_import_application("User: open TextEdit"))
        self.assertIsNone(requested_import_application("User: import this"))
    def test_rejects_backslash_path_based_application_substitution(self):
        self.assertFalse(
            proposal_matches_launch_intent(
                "User: open Calculator",
                r"\\Applications\\TextEdit.app",
            )
        )

    def test_global_running_application_discovery_requires_explicit_inventory_intent(self):
        prompt = (
            "User: فقط فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده آن‌ها را "
            "با استفاده از مشاهده متنی macOS Accessibility ارائه کن. هیچ برنامه‌ای را باز یا "
            "فعال نکن، کلیک یا تایپ نکن و هیچ اسکرین‌شات یا محتوای تصویری دریافت یا ارسال نکن."
        )
        self.assertTrue(requested_running_application_discovery(prompt))
        self.assertTrue(proposal_matches_running_application_discovery_intent(prompt))
        self.assertTrue(requested_running_application_discovery(
            "User: List running applications and visible window titles."
        ))

    def test_global_running_application_discovery_rejects_generic_or_targeted_intent(self):
        for prompt in (
            "User: show me what's on my screen",
            "User: inspect TextEdit UI",
            "User: open TextEdit and list running applications and visible window titles",
            "User: list running applications",
            "User: list running applications and visible window titles for TextEdit",
            "User: list running applications and visible window titles in TextEdit",
            "User: list running applications and visible window titles for TextEdit. Do not open it.",
            "User: فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده برای TextEdit",
            "User: فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده در TextEdit",
            "User: فهرست برنامه‌های در حال اجرا و عنوان پنجره‌های قابل مشاهده برای TextEdit. هیچ برنامه‌ای را باز نکن.",
        ):
            with self.subTest(prompt=prompt):
                self.assertFalse(requested_running_application_discovery(prompt))

    def test_task_postconditions_are_derived_only_for_exact_supported_app_intents(self):
        self.assertEqual(
            application_id_for_name("TextEdit"),
            "com.apple.TextEdit",
        )
        self.assertEqual(
            requested_task_postcondition("Open TextEdit"),
            {
                "condition": "application_running",
                "application_id": "com.apple.TextEdit",
            },
        )
        self.assertEqual(
            requested_task_postcondition(
                "Observe the visible UI text in TextEdit."
            ),
            {
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
                "required_tool": "observe_application",
            },
        )
        self.assertEqual(
            requested_task_postcondition("User: Focus TextEdit"),
            {
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
            },
        )
        self.assertEqual(
            requested_task_postcondition("Launch TextEdit and focus it"),
            {
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
            },
        )
        self.assertIsNone(requested_task_postcondition("Open Preview"))
        self.assertIsNone(requested_task_postcondition("Open TextEdit and type hello"))
        self.assertIsNone(requested_task_postcondition(
            "برنامه TextEdit را باز کن و داخل پنجره برنامه focus کن و بنوی سلام"
        ))
        self.assertIsNone(requested_task_postcondition("Open TextEdit and open Safari"))
        self.assertIsNone(requested_task_postcondition("Focus TextEdit and open Safari"))
        self.assertIsNone(
            requested_task_postcondition(
                "Observe the visible UI text in TextEdit and summarize it"
            )
        )
        self.assertIsNone(
            requested_task_postcondition(
                "Observe the visible UI text in TextEdit. Then open Safari."
            )
        )
        self.assertIsNone(requested_task_postcondition("Do something useful"))

    def test_context_sensitive_keys_require_stronger_confirmation(self):
        for key in ("return", "enter", "delete", "backspace"):
            with self.subTest(key=key):
                self.assertTrue(press_key_requires_stronger_confirmation(key))
        for key in ("tab", "escape", "space", "left"):
            with self.subTest(key=key):
                self.assertFalse(press_key_requires_stronger_confirmation(key))


if __name__ == "__main__":
    unittest.main()
