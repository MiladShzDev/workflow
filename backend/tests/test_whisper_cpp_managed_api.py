import hashlib
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.local_client_auth import require_local_desktop_client
from api.native_inference import router


@asynccontextmanager
async def _lease(runtime):
    yield runtime


class WhisperCppManagedApiTests(unittest.TestCase):
    def setUp(self):
        self.host_support_patch = patch(
            "api.native_inference._whisper_cpp_host_supported", return_value=True
        )
        self.host_support_patch.start()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.model = self.root / "ggml-base.bin"
        self.model.write_bytes(b"verified-model-fixture")
        self.digest = hashlib.sha256(self.model.read_bytes()).hexdigest()
        self.record = SimpleNamespace(
            runtime_id="whisper.cpp",
            version="1.9.5",
            target=SimpleNamespace(
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="cpu",
            ),
            candidate_fingerprint="a" * 64,
        )
        self.executable = self.root / "whisper-cli"
        self.executable.write_bytes(b"runtime")
        self.adapter = SimpleNamespace(
            transcribe=AsyncMock(return_value={
                "status": "completed",
                "text": "hello world",
                "segments": [{"text": "hello world", "timestamps": {}}],
                "task": "automatic_speech_recognition",
            })
        )
        self.controller = SimpleNamespace(
            active_runtime=lambda: (self.record, self.executable),
            execution_lease=lambda: _lease((self.record, self.executable)),
        )
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.app.state.runtime_activation_recovery_status = "active"
        self.app.state.runtime_activation_controller = self.controller
        self.app.state.managed_runtime_inference_adapters = SimpleNamespace(
            resolve_for_host_with_reason=lambda *args, **kwargs: (self.adapter, None)
        )
        self.client = TestClient(self.app)
        self.inventory = {
            "source_kind": "managed_model_store",
            "models": [{
                "model_id": "ggerganov/whisper.cpp@" + "b" * 40 + "#ggml-base.bin",
                "path": str(self.model),
                "sha256": self.digest,
                "size_bytes": self.model.stat().st_size,
                "source_repository": "ggerganov/whisper.cpp",
                "source_revision": "b" * 40,
                "artifact_id": "ggml-base.bin",
                "package_id": "whisper-model-package",
                "format": "whisper",
                "task": "automatic_speech_recognition",
            }],
        }

    def tearDown(self):
        self.temp.cleanup()
        self.host_support_patch.stop()

    def test_authenticated_managed_route_dispatches_through_active_runtime_lease(self):
        with patch(
            "api.native_inference.list_managed_whisper_models",
            new_callable=AsyncMock,
            return_value=self.inventory,
        ):
            response = self.client.post(
                "/api/v1/native-inference/whisper/transcribe-managed",
                data={"model_id": self.inventory["models"][0]["model_id"], "language": "en"},
                files={"audio": ("sample.wav", b"RIFF-audio-fixture", "audio/wav")},
            )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["text"], "hello world")
        self.assertEqual(body["runtime_id"], "whisper.cpp")
        self.assertEqual(body["model_source"]["sha256"], self.digest)
        self.adapter.transcribe.assert_awaited_once()
        kwargs = self.adapter.transcribe.await_args.kwargs
        self.assertEqual(kwargs["model_path"], self.model)
        self.assertEqual(kwargs["language"], "en")
        self.assertEqual(kwargs["threads"], 4)
        self.assertEqual(kwargs["audio_path"].suffix, ".wav")

    def test_model_digest_mismatch_fails_before_driver_dispatch(self):
        self.inventory["models"][0]["sha256"] = "0" * 64
        with patch(
            "api.native_inference.list_managed_whisper_models",
            new_callable=AsyncMock,
            return_value=self.inventory,
        ):
            response = self.client.post(
                "/api/v1/native-inference/whisper/transcribe-managed",
                data={"model_id": self.inventory["models"][0]["model_id"]},
                files={"audio": ("sample.wav", b"RIFF-audio-fixture", "audio/wav")},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MANAGED_WHISPER_MODEL_DIGEST_MISMATCH",
        )
        self.adapter.transcribe.assert_not_awaited()

    def test_unrelated_active_runtime_is_rejected(self):
        self.controller.active_runtime = lambda: (
            SimpleNamespace(
                runtime_id="ollama",
                version="1.0.0",
                target=self.record.target,
                candidate_fingerprint="c" * 64,
            ),
            self.executable,
        )
        with patch(
            "api.native_inference.list_managed_whisper_models",
            new_callable=AsyncMock,
            return_value=self.inventory,
        ):
            response = self.client.post(
                "/api/v1/native-inference/whisper/transcribe-managed",
                data={"model_id": self.inventory["models"][0]["model_id"]},
                files={"audio": ("sample.wav", b"RIFF-audio-fixture", "audio/wav")},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "ACTIVE_RUNTIME_IS_NOT_WHISPER_CPP")
        self.adapter.transcribe.assert_not_awaited()

    def test_unsupported_host_is_rejected_before_inventory_or_driver(self):
        with patch(
            "api.native_inference._whisper_cpp_host_supported",
            return_value=False,
        ), patch(
            "api.native_inference.list_managed_whisper_models",
            new_callable=AsyncMock,
        ) as inventory:
            response = self.client.post(
                "/api/v1/native-inference/whisper/transcribe-managed",
                data={"model_id": self.inventory["models"][0]["model_id"]},
                files={"audio": ("sample.wav", b"RIFF-audio-fixture", "audio/wav")},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "WHISPER_CPP_HOST_TARGET_UNSUPPORTED",
        )
        inventory.assert_not_awaited()
        self.adapter.transcribe.assert_not_awaited()

    def test_unsupported_audio_extension_is_rejected(self):
        with patch(
            "api.native_inference.list_managed_whisper_models",
            new_callable=AsyncMock,
            return_value=self.inventory,
        ):
            response = self.client.post(
                "/api/v1/native-inference/whisper/transcribe-managed",
                data={"model_id": self.inventory["models"][0]["model_id"]},
                files={"audio": ("sample.m4a", b"audio", "audio/mp4")},
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "WHISPER_AUDIO_FORMAT_UNSUPPORTED")
        self.adapter.transcribe.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
