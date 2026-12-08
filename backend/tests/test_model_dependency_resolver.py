import unittest

from agent.inference.model_dependency_resolver import architecture_rule_names


class ModelDependencyResolverTests(unittest.TestCase):
    def test_exact_repository_rule_resolves_wan_components(self):
        self.assertEqual(
            architecture_rule_names("off-grid-ai/Wan2.2-TI2V-5B-GGUF", None),
            ("vae", "text_encoder"),
        )

    def test_architecture_rule_resolves_known_wan_family(self):
        self.assertEqual(
            architecture_rule_names("publisher/model", "wan2.2_ti2v"),
            ("vae", "text_encoder"),
        )

    def test_unknown_architecture_does_not_guess(self):
        self.assertEqual(
            architecture_rule_names("publisher/model", "unknown_transformer"),
            (),
        )


if __name__ == "__main__":
    unittest.main()
