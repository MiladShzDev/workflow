import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference.inspector import ModelInspector
from agent.inference.model_runtime_compatibility import (
    CapabilityRequirement,
    CompatibilityStatus,
    ModelCapabilityRequirements,
    ModelRuntimeCompatibilityError,
    ModelRuntimeInspection,
    ModelRuntimeInspector,
    ModelTask,
    RuntimeCapabilityProfile,
    RuntimeCompatibilityResolver,
    UnsupportedModelState,
)
from agent.inference.models import ModelFormat
from agent.inference.runtime_packages import PlatformTarget


def _gguf_string(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack("<Q", len(encoded)) + encoded


def _gguf_model(*, architecture: str | None = "llama") -> bytes:
    entries = []
    if architecture is not None:
        entries.append(
            _gguf_string("general.architecture")
            + struct.pack("<I", 8)
            + _gguf_string(architecture)
        )
    return b"GGUF" + struct.pack("<IQQ", 3, 0, len(entries)) + b"".join(entries)


class ModelRuntimeCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name) / "models"
        self.root.mkdir()
        self.model_path = self.root / "model.gguf"
        self.model_path.write_bytes(_gguf_model())
        self.target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        self.inspector = ModelRuntimeInspector(ModelInspector([self.root]))

    def tearDown(self):
        self.temp.cleanup()

    def _profile(self, **overrides):
        values = {
            "runtime_id": "engine.test",
            "target": self.target,
            "supported_formats": frozenset({ModelFormat.GGUF}),
            "supported_architectures": frozenset({"llama"}),
            "supported_tasks": frozenset({ModelTask.TEXT_GENERATION}),
            "capabilities": frozenset({
                "model.format.gguf",
                "model.task.text_generation",
            }),
        }
        values.update(overrides)
        return RuntimeCapabilityProfile(**values)

    def _model(self, task=ModelTask.TEXT_GENERATION):
        return self.inspector.inspect(str(self.model_path), task=task)

    def test_inspects_gguf_and_derives_explicit_requirements(self):
        result = self._model()
        self.assertTrue(result.requirements_complete)
        self.assertEqual(result.metadata_architecture, "llama")
        self.assertEqual(result.requirements.model_format, ModelFormat.GGUF)
        self.assertEqual(result.requirements.task, ModelTask.TEXT_GENERATION)
        self.assertEqual(
            {item.capability_id for item in result.requirements.capabilities},
            {"model.format.gguf", "model.task.text_generation"},
        )

    def test_accepts_an_extensible_task_identifier_without_a_central_allowlist(self):
        result = self._model(task="video_generation")
        self.assertTrue(result.requirements_complete)
        self.assertEqual(result.requirements.task.value, "video_generation")

    def test_uses_injected_format_inspector_for_a_new_format(self):
        model_path = self.root / "model.custommodel"
        model_path.write_bytes(b"opaque model package")

        class CustomFormatInspector:
            format_id = "custommodel"

            def inspect(self, path, inspection, *, task):
                if task is None:
                    return ModelRuntimeInspection(
                        inspection, None, None, None, "MODEL_TASK_UNDECLARED"
                    )
                return ModelRuntimeInspection(
                    inspection,
                    "custom_arch",
                    ModelCapabilityRequirements(
                        model_format=ModelFormat("custommodel"),
                        architecture="custom_arch",
                        task=task,
                        capabilities=(
                            CapabilityRequirement("model.format.custommodel"),
                            CapabilityRequirement(f"model.task.{task.value}"),
                        ),
                    ),
                    None,
                    "MODEL_REQUIREMENTS_RESOLVED",
                )

        inspector = ModelRuntimeInspector(
            ModelInspector([self.root]),
            format_inspectors=(CustomFormatInspector(),),
        )
        result = inspector.inspect(str(model_path), task="video_generation")
        self.assertTrue(result.requirements_complete)
        self.assertEqual(result.requirements.model_format.value, "custommodel")
        self.assertEqual(result.requirements.task.value, "video_generation")

    def test_safetensors_adapter_resolves_open_task_from_validated_metadata(self):
        import json
        import struct
        from agent.inference.model_format_inspectors import SafeTensorsModelFormatInspector

        model_path = self.root / "model.safetensors"
        header = json.dumps({
            "weight": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}
        }, separators=(",", ":")).encode("utf-8")
        model_path.write_bytes(struct.pack("<Q", len(header)) + header + b"1234")
        (self.root / "config.json").write_text(
            json.dumps({"architectures": ["VideoTransformerV2"]}),
            encoding="utf-8",
        )
        inspector = ModelRuntimeInspector(
            ModelInspector([self.root]),
            format_inspectors=(SafeTensorsModelFormatInspector(),),
        )
        result = inspector.inspect(str(model_path), task="video_generation")
        self.assertTrue(result.requirements_complete)
        self.assertEqual(result.requirements.model_format, ModelFormat.SAFETENSORS)
        self.assertEqual(result.requirements.architecture, "VideoTransformerV2")
        self.assertEqual(result.requirements.task.value, "video_generation")

    def test_safetensors_adapter_rejects_malformed_header(self):
        from agent.inference.model_format_inspectors import SafeTensorsModelFormatInspector

        model_path = self.root / "broken.safetensors"
        model_path.write_bytes(b"not-a-safetensors-file")
        inspector = ModelRuntimeInspector(
            ModelInspector([self.root]),
            format_inspectors=(SafeTensorsModelFormatInspector(),),
        )
        result = inspector.inspect(str(model_path), task="video_generation")
        self.assertFalse(result.requirements_complete)
        self.assertEqual(result.reason_code, "SAFETENSORS_HEADER_INVALID")

    def test_task_is_never_guessed_from_model_architecture(self):
        result = self._model(task=None)
        self.assertIsNone(result.requirements)
        self.assertIsNone(result.unsupported_state)
        self.assertEqual(result.reason_code, "MODEL_TASK_UNDECLARED")

    def test_rejects_unapproved_model_path_before_metadata_parsing(self):
        outside = Path(self.temp.name) / "outside.gguf"
        outside.write_bytes(_gguf_model())
        result = self.inspector.inspect(str(outside), task=ModelTask.TEXT_GENERATION)
        self.assertEqual(result.unsupported_state, UnsupportedModelState.INSPECTION_REJECTED)
        self.assertEqual(result.reason_code, "PATH_OUTSIDE_APPROVED_ROOT")

    def test_reports_safetensors_as_unsupported_without_deserialization(self):
        path = self.root / "model.safetensors"
        path.write_bytes(b"not deserialized")
        result = self.inspector.inspect(str(path), task=ModelTask.TEXT_GENERATION)
        self.assertEqual(result.unsupported_state, UnsupportedModelState.UNSUPPORTED_FORMAT)
        self.assertEqual(result.reason_code, "MODEL_FORMAT_NOT_INSPECTABLE")

    def test_reports_onnx_as_unsupported_without_runtime_import(self):
        path = self.root / "model.onnx"
        path.write_bytes(b"not parsed")
        result = self.inspector.inspect(str(path), task=ModelTask.TEXT_GENERATION)
        self.assertEqual(result.unsupported_state, UnsupportedModelState.UNSUPPORTED_FORMAT)

    def test_reports_missing_architecture_as_unsupported(self):
        self.model_path.write_bytes(_gguf_model(architecture=None))
        result = self._model()
        self.assertEqual(
            result.unsupported_state, UnsupportedModelState.ARCHITECTURE_UNDECLARED
        )

    def test_rejects_malformed_architecture_metadata(self):
        self.model_path.write_bytes(_gguf_model(architecture="bad architecture"))
        result = self._model()
        self.assertEqual(
            result.unsupported_state, UnsupportedModelState.INVALID_ARCHITECTURE
        )
        self.assertEqual(result.reason_code, "MODEL_ARCHITECTURE_INVALID")

    def test_reports_malformed_gguf_metadata_as_unsupported(self):
        self.model_path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + b"bad")
        result = self._model()
        self.assertEqual(result.unsupported_state, UnsupportedModelState.INVALID_METADATA)

    def test_resolves_exact_runtime_profile(self):
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[self._profile()]
        )
        self.assertEqual(result.status, CompatibilityStatus.COMPATIBLE)
        self.assertEqual(tuple(item.runtime_id for item in result.compatible_profiles), ("engine.test",))

    def test_preserves_multiple_compatible_candidates_without_selecting_one(self):
        second = self._profile(runtime_id="engine.second")
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target,
            runtime_profiles=[self._profile(), second],
        )
        self.assertEqual(result.status, CompatibilityStatus.COMPATIBLE)
        self.assertEqual(len(result.compatible_profiles), 2)

    def test_requires_exact_os_architecture_backend_and_abi(self):
        mismatched = self._profile(
            target=PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        )
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[mismatched]
        )
        self.assertEqual(result.status, CompatibilityStatus.NO_COMPATIBLE_RUNTIME)
        self.assertEqual(
            result.rejected_profiles[0].reason_codes,
            ("PLATFORM_ARCHITECTURE_ABI_MISMATCH",),
        )

    def test_each_platform_identity_dimension_must_match(self):
        targets = (
            PlatformTarget("windows", "arm64", "cpu", "generic"),
            PlatformTarget("darwin", "x86_64", "cpu", "generic"),
            PlatformTarget("darwin", "arm64", "metal", "generic"),
            PlatformTarget("darwin", "arm64", "cpu", "different-abi"),
        )
        for target in targets:
            with self.subTest(target=target):
                result = RuntimeCompatibilityResolver().resolve(
                    self._model(), host_target=self.target,
                    runtime_profiles=[self._profile(target=target)],
                )
                self.assertEqual(
                    result.rejected_profiles[0].reason_codes,
                    ("PLATFORM_ARCHITECTURE_ABI_MISMATCH",),
                )

    def test_rejects_unsupported_model_format(self):
        profile = self._profile(supported_formats=frozenset({ModelFormat.ONNX}))
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[profile]
        )
        self.assertIn("MODEL_FORMAT_UNSUPPORTED", result.rejected_profiles[0].reason_codes)

    def test_rejects_unsupported_model_architecture(self):
        profile = self._profile(supported_architectures=frozenset({"mistral"}))
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[profile]
        )
        self.assertIn(
            "MODEL_ARCHITECTURE_UNSUPPORTED", result.rejected_profiles[0].reason_codes
        )

    def test_rejects_unsupported_task(self):
        profile = self._profile(supported_tasks=frozenset({ModelTask.EMBEDDINGS}))
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[profile]
        )
        self.assertIn("MODEL_TASK_UNSUPPORTED", result.rejected_profiles[0].reason_codes)

    def test_rejects_missing_capability_requirements(self):
        profile = self._profile(capabilities=frozenset({"model.format.gguf"}))
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[profile]
        )
        self.assertIn("REQUIRED_CAPABILITY_MISSING", result.rejected_profiles[0].reason_codes)

    def test_returns_unsupported_model_state_without_considering_runtimes(self):
        unsupported = self._model(task=None)
        result = RuntimeCompatibilityResolver().resolve(
            unsupported, host_target=self.target, runtime_profiles=[self._profile()]
        )
        self.assertEqual(result.status, CompatibilityStatus.REQUIREMENTS_INCOMPLETE)
        self.assertEqual(result.reason_code, "MODEL_TASK_UNDECLARED")
        self.assertFalse(result.compatible_profiles)

    def test_reports_no_runtime_candidates(self):
        result = RuntimeCompatibilityResolver().resolve(
            self._model(), host_target=self.target, runtime_profiles=[]
        )
        self.assertEqual(result.status, CompatibilityStatus.NO_COMPATIBLE_RUNTIME)
        self.assertEqual(result.reason_code, "NO_RUNTIME_CANDIDATES")

    def test_rejects_malformed_capability_requirement(self):
        with self.assertRaises(ModelRuntimeCompatibilityError):
            CapabilityRequirement("Not A Capability")

    def test_rejects_invalid_runtime_profile_types(self):
        with self.assertRaises(ModelRuntimeCompatibilityError):
            RuntimeCompatibilityResolver().resolve(
                self._model(), host_target=self.target, runtime_profiles=[object()]
            )


if __name__ == "__main__":
    unittest.main()
