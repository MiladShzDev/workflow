import unittest
from pathlib import Path


class SoftwareFactoryE2ECompositionContractTests(unittest.TestCase):
    def setUp(self):
        self.path = (
            Path(__file__).parents[2]
            / "docs/backend/SOFTWARE_FACTORY_E2E_COMPOSITION_CONTRACT.md"
        )

    def test_contract_exists_and_defines_bounded_slice(self):
        self.assertTrue(self.path.is_file())
        content = self.path.read_text(encoding="utf-8")
        for required in (
            "Current Gap",
            "Canonical Slice",
            "Authority Rule",
            "Recovery Semantics",
            "Batch 12 Acceptance Gate",
            "scheduler",
            "new executor",
        ):
            self.assertIn(required, content)

    def test_contract_is_one_task_and_stops_after_recovery(self):
        content = self.path.read_text(encoding="utf-8")
        self.assertIn("one Task", content)
        self.assertIn("does not automatically restart execution", content)


if __name__ == "__main__":
    unittest.main()
