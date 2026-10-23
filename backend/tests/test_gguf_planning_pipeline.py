import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference import ModelInspector, ResourcePlanner, SystemProfile
from agent.inference.gguf_parser import GGUFParseError
from agent.inference.gguf_planning import GGUFPlanningService


def _string(value: str) -> bytes:
    data = value.encode("utf-8")
    return struct.pack("<Q", len(data)) + data


def _scalar(key: str, value: int) -> bytes:
    return _string(key) + struct.pack("<I", 4) + struct.pack("<I", value)


def _model_bytes(context: int = 8192) -> bytes:
    entries = [
        _string("general.architecture") + struct.pack("<I", 8) + _string("llama"),
        _scalar("llama.context_length", context),
        _scalar("llama.block_count", 32),
    ]
    return b"GGUF" + struct.pack("<IQQ", 3, 0, len(entries)) + b"".join(entries)


class GGUFPlanningPipelineTests(unittest.TestCase):
    def test_inspects_parses_and_estimates_from_approved_root(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model_path = root / "model.gguf"
            model_path.write_bytes(_model_bytes())
            profile = SystemProfile("darwin", "arm64", 32 * 1024**3, 24 * 1024**3)
            result = GGUFPlanningService(ModelInspector([root])).inspect_and_estimate(
                str(model_path), profile
            )
            self.assertEqual(result.metadata.context_length, 8192)
            self.assertEqual(result.metadata.block_count, 32)
            self.assertEqual(result.estimate.estimated_context_bytes, 4 * 1024**3)
            self.assertTrue(result.estimate.is_advisory)

    def test_rejects_outside_root_before_parsing(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "approved"
            root.mkdir()
            outside = base / "outside.gguf"
            outside.write_bytes(_model_bytes())
            with self.assertRaisesRegex(GGUFParseError, "PATH_OUTSIDE_APPROVED_ROOT"):
                GGUFPlanningService(ModelInspector([root])).inspect_and_estimate(
                    str(outside), SystemProfile("darwin", "arm64", 16, 8)
                )

    def test_rejects_non_gguf_inspection_candidate(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            model = root / "not-gguf.gguf"
            model.write_bytes(b"not a gguf")
            with self.assertRaises(GGUFParseError):
                GGUFPlanningService(ModelInspector([root])).inspect_and_estimate(
                    str(model), SystemProfile("darwin", "arm64", 16, 8)
                )

    def test_planner_rejects_metadata_for_different_model_path(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            first = root / "first.gguf"
            second = root / "second.gguf"
            first.write_bytes(_model_bytes())
            second.write_bytes(_model_bytes())
            service = GGUFPlanningService(ModelInspector([root]))
            result = service.inspect_and_estimate(
                str(first), SystemProfile("darwin", "arm64", 32 * 1024**3, 24 * 1024**3)
            )
            from dataclasses import replace
            from agent.inference import GGUFMetadataParser
            inspected = ModelInspector([root]).inspect_model(second)
            wrong_metadata = GGUFMetadataParser().parse(second)
            with self.assertRaisesRegex(ValueError, "does not match"):
                ResourcePlanner().estimate_resources(inspected, SystemProfile("darwin", "arm64", 32 * 1024**3, 24 * 1024**3), result.metadata)


if __name__ == "__main__":
    unittest.main()
