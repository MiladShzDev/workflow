import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.application_intent import (
    application_id_for_name,
    installed_application_catalog_size,
    installed_application_name_is_ambiguous,
    proposal_matches_launch_intent,
    replace_installed_application_catalog,
)
from agent.computer_use.installed_application_catalog import (
    refresh_installed_application_catalog,
    scan_installed_applications,
)
from agent.semantic.analyzer import SemanticAnalyzer


class InstalledApplicationCatalogTests(unittest.TestCase):
    def tearDown(self):
        replace_installed_application_catalog(())

    def test_scans_bundle_metadata_without_reading_application_contents(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / "Applications" / "Example Editor.app"
            info = bundle / "Contents" / "Info.plist"
            info.parent.mkdir(parents=True)
            info.write_bytes(
                plistlib.dumps(
                    {
                        "CFBundleIdentifier": "com.example.editor",
                        "CFBundleDisplayName": "Example Editor",
                    }
                )
            )

            applications = scan_installed_applications(
                (root,),
                timeout_seconds=2,
            )

        self.assertEqual(
            [(item.name, item.bundle_id) for item in applications],
            [("Example Editor", "com.example.editor")],
        )
        self.assertFalse(hasattr(applications[0], "window_titles"))

    def test_ignores_bundles_without_valid_bundle_identifiers(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / "Broken.app"
            info = bundle / "Contents" / "Info.plist"
            info.parent.mkdir(parents=True)
            info.write_bytes(plistlib.dumps({"CFBundleIdentifier": "../invalid"}))

            applications = scan_installed_applications((root,), timeout_seconds=2)

        self.assertEqual(applications, ())

    def test_catalog_resolves_exact_installed_names_and_bundle_ids(self):
        replace_installed_application_catalog(
            (("Example Editor", "com.example.editor"),)
        )

        self.assertEqual(
            application_id_for_name("Example Editor"),
            "com.example.editor",
        )
        self.assertEqual(
            application_id_for_name("com.example.editor"),
            "com.example.editor",
        )
        self.assertTrue(
            proposal_matches_launch_intent(
                "User: open Example Editor",
                "com.example.editor",
            )
        )
        intent = SemanticAnalyzer().analyze("open Example Editor")
        self.assertEqual(
            intent.operations[0].parameters["parameters"]["application"],
            "com.example.editor",
        )
        self.assertEqual(installed_application_catalog_size(), 1)
        self.assertIsNone(application_id_for_name("Unknown Editor"))

    def test_catalog_ambiguity_overrides_static_aliases(self):
        replace_installed_application_catalog(
            (
                ("Calculator", "com.apple.calculator"),
                ("Calculator", "com.example.calculator"),
            )
        )

        self.assertIsNone(application_id_for_name("Calculator"))
        self.assertTrue(installed_application_name_is_ambiguous("Calculator"))

    def test_empty_refresh_does_not_clear_existing_catalog(self):
        replace_installed_application_catalog(
            (("Example Editor", "com.example.editor"),)
        )
        with (
            patch(
                "agent.computer_use.installed_application_catalog.scan_installed_applications",
                return_value=(),
            ),
            self.assertRaises(RuntimeError),
        ):
            refresh_installed_application_catalog()

        self.assertEqual(
            application_id_for_name("Example Editor"),
            "com.example.editor",
        )

    def test_ambiguous_installed_display_names_fail_closed(self):
        replace_installed_application_catalog(
            (
                ("Duplicate Name", "com.example.first"),
                ("Duplicate Name", "com.example.second"),
            )
        )

        self.assertIsNone(application_id_for_name("Duplicate Name"))
        self.assertEqual(installed_application_catalog_size(), 2)
        self.assertTrue(installed_application_name_is_ambiguous("Duplicate Name"))
        self.assertFalse(installed_application_name_is_ambiguous("com.example.first"))


if __name__ == "__main__":
    unittest.main()
