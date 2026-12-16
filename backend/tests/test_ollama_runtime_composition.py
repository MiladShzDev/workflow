import unittest
from unittest.mock import patch

import main


class OllamaRuntimeCompositionTests(unittest.TestCase):
    def test_release_composition_passes_ollama_primary_runtime(self):
        target = object()
        with patch(
            "main.configure_runtime_activation_controller",
            return_value=object(),
        ) as configure:
            result = main.configure_release_runtime_activation(
                target=target,
                primary_runtime_id="ollama",
            )

        self.assertIs(result, configure.return_value)
        configure.assert_called_once_with(
            main.app,
            target=target,
            primary_runtime_id="ollama",
        )

    def test_release_composition_rejects_unapproved_primary_runtime(self):
        with patch("main.configure_runtime_activation_controller") as configure:
            with self.assertRaisesRegex(ValueError, "unsupported_primary_runtime_id"):
                main.configure_release_runtime_activation(
                    target=object(),
                    primary_runtime_id="arbitrary-runtime",
                )
        configure.assert_not_called()


if __name__ == "__main__":
    unittest.main()
