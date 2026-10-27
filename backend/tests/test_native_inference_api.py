import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime import RuntimeRegistry
from agent.inference.system_profiler import SystemProfiler
from api.native_inference import router


class RuntimeArtifactTransportTests(unittest.TestCase):
    def setUp(self):
        from pathlib import Path
        import tempfile

        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.destination = Path(self._temp.name) / "artifact.bin"
        self.item = SimpleNamespace(artifact_url="https://runtime.example/artifact.bin")

    def test_content_length_mismatch_rejects_before_writing_artifact(self):
        from api.native_inference import _download_runtime_artifact_to_file

        class Response:
            status = 200
            headers = {"Content-Length": "5"}

            def geturl(self):
                return "https://runtime.example/artifact.bin"

            def read(self, _size):
                raise AssertionError("body must not be read when declared size mismatches")

            def close(self):
                pass

        class Opener:
            def open(self, _request, timeout):
                return Response()

        with self.assertRaisesRegex(RuntimeError, "runtime_artifact_size_mismatch"):
            _download_runtime_artifact_to_file(
                self.item, 4, self.destination, lambda: None,
                {"runtime.example"}, Opener()
            )
        self.assertFalse(self.destination.exists())

    def test_oversized_stream_removes_partial_artifact(self):
        from api.native_inference import _download_runtime_artifact_to_file

        class Response:
            status = 200
            headers = {"Content-Length": "4"}

            def __init__(self):
                self.calls = 0

            def geturl(self):
                return "https://runtime.example/artifact.bin"

            def read(self, _size):
                self.calls += 1
                return b"12345" if self.calls == 1 else b""

            def close(self):
                pass

        class Opener:
            def open(self, _request, timeout):
                return Response()

        with self.assertRaisesRegex(RuntimeError, "runtime_artifact_size_mismatch"):
            _download_runtime_artifact_to_file(
                self.item, 4, self.destination, lambda: None,
                {"runtime.example"}, Opener()
            )
        self.assertFalse(self.destination.exists())

    def test_read_timeout_removes_partial_artifact(self):
        from api.native_inference import _download_runtime_artifact_to_file

        self_url = self.item.artifact_url

        class Response:
            status = 200
            headers = {"Content-Length": "4"}

            def geturl(self):
                return self_url

            def read(self, _size):
                raise TimeoutError("read timed out")

            def close(self):
                pass

        class Opener:
            def open(self, _request, timeout):
                assert timeout == 60
                return Response()

        with self.assertRaises(TimeoutError):
            _download_runtime_artifact_to_file(
                self.item, 4, self.destination, lambda: None,
                {"runtime.example"}, Opener()
            )
        self.assertFalse(self.destination.exists())

    def test_redirect_response_is_rejected_and_partial_artifact_removed(self):
        from api.native_inference import _download_runtime_artifact_to_file

        class Response:
            status = 200
            headers = {"Content-Length": "4"}

            def geturl(self):
                return "https://other.example/artifact.bin"

            def read(self, _size):
                return b"data"

            def close(self):
                pass

        class Opener:
            def open(self, _request, timeout):
                return Response()

        with self.assertRaisesRegex(RuntimeError, "runtime_artifact_redirect_rejected"):
            _download_runtime_artifact_to_file(
                self.item, 4, self.destination, lambda: None,
                {"runtime.example"}, Opener()
            )
        self.assertFalse(self.destination.exists())

    def test_midstream_read_error_removes_partial_artifact(self):
        from api.native_inference import _download_runtime_artifact_to_file

        self_url = self.item.artifact_url

        class Response:
            status = 200
            headers = {"Content-Length": "4"}

            def __init__(self):
                self.calls = 0

            def geturl(self):
                return self_url

            def read(self, _size):
                self.calls += 1
                if self.calls == 1:
                    return b"ab"
                raise OSError("connection reset")

            def close(self):
                pass

        class Opener:
            def open(self, _request, timeout):
                return Response()

        with self.assertRaises(OSError):
            _download_runtime_artifact_to_file(
                self.item, 4, self.destination, lambda: None,
                {"runtime.example"}, Opener()
            )
        self.assertFalse(self.destination.exists())


    def test_open_failure_removes_partial_artifact(self):
        from urllib.error import URLError
        from api.native_inference import _download_runtime_artifact_to_file

        self.destination.write_bytes(b"partial")

        class Opener:
            def open(self, _request, timeout):
                assert timeout == 60
                raise URLError("connection failed")

        with self.assertRaisesRegex(RuntimeError, "runtime_artifact_download_failed"):
            _download_runtime_artifact_to_file(
                self.item, 4, self.destination, lambda: None,
                {"runtime.example"}, Opener()
            )
        self.assertFalse(self.destination.exists())

    def test_redirect_handler_refuses_redirect(self):
        from urllib.request import Request
        from api.native_inference import _NoRuntimeRedirects

        request = Request(self.item.artifact_url)
        handler = _NoRuntimeRedirects()
        self.assertIsNone(
            handler.redirect_request(
                request, None, 302, "Found", {}, "https://other.example/artifact.bin"
            )
        )


    def test_real_socket_redirect_is_not_followed(self):
        """Verify urllib's redirect policy against a live local HTTP socket."""
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from threading import Thread
        from urllib.error import HTTPError
        from urllib.request import build_opener
        from api.native_inference import _NoRuntimeRedirects

        hits = {"redirect": 0, "target": 0}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/start":
                    hits["redirect"] += 1
                    self.send_response(302)
                    self.send_header("Location", "/target")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                elif self.path == "/target":
                    hits["target"] += 1
                    payload = b"must-not-be-fetched"
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                else:
                    self.send_error(404)

            def log_message(self, _format, *_args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)

        opener = build_opener(_NoRuntimeRedirects())
        url = f"http://127.0.0.1:{server.server_port}/start"
        with self.assertRaises(HTTPError) as caught:
            opener.open(url, timeout=2)

        try:
            self.assertEqual(caught.exception.code, 302)
            self.assertEqual(hits, {"redirect": 1, "target": 0})
        finally:
            caught.exception.close()

class NativeInferenceStatusTests(unittest.TestCase):
    def test_status_reports_runtime_unavailable_without_enabling_acquisition(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)

        response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["runtime"]["supported"])
        self.assertEqual(data["runtime"]["reason_code"], "RUNTIME_NOT_INSTALLED")
        self.assertFalse(data["generation_enabled"])
        self.assertFalse(data["runtime_acquisition_enabled"])
        self.assertEqual(data["runtime_distribution"], {
            "mode": "catalog_download_local_install",
            "install_scope": "user_device",
            "remote_acquisition_enabled": False,
            "local_runtime_configured": False,
            "setup_required": True,
            "setup_reason_code": "LOCAL_RUNTIME_NOT_CONFIGURED",
        })
        self.assertIn("total_ram_bytes", data["system"])
        self.assertIn("available_storage_bytes", data["system"])
        self.assertIn("metal_supported", data["system"])

    def test_status_selects_metal_target_only_with_positive_probe(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        profile = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            total_ram_bytes=16 * 1024**3,
            available_ram_bytes=8 * 1024**3,
            available_storage_bytes=100 * 1024**3,
            accelerator="Apple M-series",
            available_device_memory_bytes=None,
            accelerator_memory_bytes=None,
        )
        with patch.object(SystemProfiler, "profile_system", return_value=profile), patch.object(
            SystemProfiler, "_metal_support", return_value=True
        ), patch("api.native_inference._managed_storage_status", return_value={"ready": True}):
            response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        system = response.json()["system"]
        self.assertTrue(system["metal_supported"])
        self.assertEqual(system["runtime_target"], {
            "os_name": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "abi": "macos-arm64",
            "metal_supported": True,
        })

    def test_status_fails_closed_when_registry_missing(self):
        app = FastAPI()
        app.include_router(router)

        response = TestClient(app, raise_server_exceptions=False).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 500)



    def test_hugging_face_review_returns_metadata_only(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService

        reviewed = {
            "repo_id": "org/model",
            "revision": "a" * 40,
            "filename": "model.gguf",
            "expected_sha256": "b" * 64,
            "license_id": "apache-2.0",
            "review_metadata_complete": True,
            "download_started": False,
            "generation_enabled": False,
        }
        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.return_value = reviewed
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), reviewed)
        review.assert_awaited_once_with("org/model", "a" * 40, "model.gguf")

    def test_hugging_face_review_maps_service_failure_to_502(self):
        from agent.inference.hugging_face_review import (
            HuggingFaceMetadataReviewService,
            HuggingFaceReviewError,
        )

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.side_effect = HuggingFaceReviewError("upstream unavailable")
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"]["code"], "HUGGING_FACE_REVIEW_FAILED")

    def test_hugging_face_review_requires_query_parameters(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review"
            )

        self.assertEqual(response.status_code, 422)
        review.assert_not_awaited()


class OllamaModelPullApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_pull_maps_local_ollama_unavailable_to_503(self):
        from agent.inference.ollama_model_pull import OllamaModelPullError, OllamaModelPullService

        client = self._client()
        with patch.object(
            OllamaModelPullService, "pull", new_callable=AsyncMock,
            side_effect=OllamaModelPullError("ollama_model_pull_unavailable_or_failed"),
        ) as pull:
            response = client.post(
                "/api/v1/native-inference/ollama/pull",
                json={"model": "qwen2.5:0.5b", "consent_granted": True},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "OLLAMA_MODEL_PULL_UNAVAILABLE_OR_FAILED")
        pull.assert_awaited_once_with(model="qwen2.5:0.5b", consent_granted=True)

    def test_pull_rejects_missing_consent_before_service_call(self):
        from agent.inference.ollama_model_pull import OllamaModelPullService

        client = self._client()
        with patch.object(OllamaModelPullService, "pull", new_callable=AsyncMock) as pull:
            response = client.post(
                "/api/v1/native-inference/ollama/pull",
                json={"model": "qwen2.5:0.5b", "consent_granted": False},
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "EXPLICIT_DOWNLOAD_CONSENT_REQUIRED")
        pull.assert_not_awaited()

    def test_pull_reports_separate_ollama_storage_boundary(self):
        from agent.inference.ollama_model_pull import OllamaModelPullService

        client = self._client()
        with patch.object(OllamaModelPullService, "pull", new_callable=AsyncMock) as pull:
            pull.return_value = {
                "status": "completed",
                "model_id": "qwen2.5:0.5b",
                "source_kind": "ollama",
                "download_started": True,
                "model_available": True,
                "generation_enabled": False,
            }
            response = client.post(
                "/api/v1/native-inference/ollama/pull",
                json={"model": "qwen2.5:0.5b", "consent_granted": True},
            )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["storage_owner"], "ollama")
        self.assertEqual(payload["storage_location"], "ollama_daemon_managed")
        self.assertFalse(payload["myagent_model_store_used"])
        self.assertFalse(payload["generation_enabled"])
        pull.assert_awaited_once_with(model="qwen2.5:0.5b", consent_granted=True)

    def test_pull_rejects_unexpected_request_fields(self):
        client = self._client()
        response = client.post(
            "/api/v1/native-inference/ollama/pull",
            json={"model": "qwen2.5:0.5b", "consent_granted": True, "path": "/tmp"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_OLLAMA_PULL_REQUEST")


class LocalGGUFInferenceApiTests(unittest.TestCase):
    def test_generate_gguf_returns_model_response(self):
        from agent.inference.gguf_inference import GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        expected = {
            "status": "completed",
            "model_id": "model.gguf",
            "model_path": "/tmp/model.gguf",
            "model_size_bytes": 100,
            "response": "hello",
            "generation_enabled": True,
            "model_loaded": True,
            "runtime_id": "llama.cpp-cli",
            "runtime_acquisition_enabled": False,
            "max_tokens": 512,
        }
        with patch.object(GGUFInferenceService, "generate", new_callable=AsyncMock) as generate:
            generate.return_value = expected
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        generate.assert_awaited_once_with(
            model_path="/tmp/model.gguf", prompt="hello", max_tokens=512
        )

    def test_generate_gguf_rejects_missing_fields(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        response = TestClient(app).post(
            "/api/v1/native-inference/gguf/generate", json={"prompt": "hello"}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_GGUF_INFERENCE_REQUEST")

    def test_generate_gguf_maps_runtime_missing_to_service_unavailable(self):
        from agent.inference.gguf_inference import GGUFInferenceError, GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        with patch.object(GGUFInferenceService, "generate", new_callable=AsyncMock) as generate:
            generate.side_effect = GGUFInferenceError("llama_cpp_runtime_not_configured")
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "LLAMA_CPP_RUNTIME_NOT_CONFIGURED")


class RuntimeCatalogConfigurationTests(unittest.TestCase):
    def test_catalog_check_fails_closed_when_config_is_missing(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post("/api/v1/native-inference/runtime-catalog/check")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")

    def test_catalog_check_fails_closed_when_config_is_invalid(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(
            os.environ,
            {
                "MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}",
                "MYAGENT_APP_STATE_ROOT": "/tmp",
            },
            clear=True,
        ):
            response = TestClient(app).post("/api/v1/native-inference/runtime-catalog/check")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_CATALOG_CONFIGURATION_INVALID",
        )


class ManagedGGUFModelInventoryTests(unittest.TestCase):
    def test_lists_only_regular_gguf_files_from_managed_store(self):
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / 'models'
            models.mkdir()
            (models / 'downloaded.gguf').write_bytes(b'gguf')
            (models / 'ignore.bin').write_bytes(b'other')
            try:
                (models / 'linked.gguf').symlink_to(models / 'downloaded.gguf')
            except OSError:
                pass
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {'MYAGENT_APP_STATE_ROOT': str(root)}, clear=True):
                response = TestClient(app).get('/api/v1/native-inference/models')
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual([item['model_id'] for item in payload['models']], ['downloaded.gguf'])
            self.assertEqual(payload['models'][0]['size_bytes'], 4)
            self.assertFalse(payload['generation_enabled'])

    def test_model_inventory_uses_default_private_app_root_without_environment_override(self):
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as home:
            app = FastAPI()
            app.include_router(router)
            local_app_data = Path(home) / 'AppData' / 'Local'
            local_app_data.mkdir(parents=True)
            env = {'HOME': home, 'USERPROFILE': home, 'LOCALAPPDATA': str(local_app_data)}
            with patch.dict(os.environ, env, clear=True):
                response = TestClient(app).get('/api/v1/native-inference/models')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['models'], [])
            self.assertFalse(response.json()['generation_enabled'])
            self.assertFalse((Path(home) / '.myagent').exists())


class RuntimeArtifactHttpHeaderValidationTests(unittest.TestCase):
    def test_missing_content_length_is_allowed(self):
        from api.native_inference import _validate_runtime_content_length
        self.assertIsNone(_validate_runtime_content_length(None, 17))

    def test_malformed_content_length_is_rejected(self):
        from api.native_inference import _validate_runtime_content_length
        for value in ("", "abc", "+17", " 17", "17 ", "١٧"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(RuntimeError, "runtime_artifact_content_length_invalid"):
                    _validate_runtime_content_length(value, 17)

    def test_mismatched_content_length_is_rejected(self):
        from api.native_inference import _validate_runtime_content_length
        with self.assertRaisesRegex(RuntimeError, "runtime_artifact_size_mismatch"):
            _validate_runtime_content_length("18", 17)

    def test_exact_content_length_is_accepted(self):
        from api.native_inference import _validate_runtime_content_length
        self.assertIsNone(_validate_runtime_content_length("17", 17))


class RuntimeInstallApiGateTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_runtime_install_requires_explicit_consent(self):
        import os

        client = self._client()
        with patch.dict(os.environ, {}, clear=True):
            response = client.post("/api/v1/native-inference/runtime/install", json={
                "runtime_id": "llama.cpp-cli",
                "version": "1.0.0",
                "candidate_fingerprint": "a" * 64,
                "consent_granted": False,
            })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "EXPLICIT_RUNTIME_CONSENT_REQUIRED")

    def test_runtime_install_fails_closed_without_trusted_catalog_config(self):
        import os

        client = self._client()
        with patch.dict(os.environ, {}, clear=True):
            response = client.post("/api/v1/native-inference/runtime/install", json={
                "runtime_id": "llama.cpp-cli",
                "version": "1.0.0",
                "candidate_fingerprint": "a" * 64,
                "consent_granted": True,
            })
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")



class RuntimeInstallOperationApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_operation_start_fails_closed_without_acquisition_configuration(self):
        import os

        with patch.dict(os.environ, {}, clear=True):
            response = self._client().post(
                "/api/v1/native-inference/runtime/install/operations",
                json={
                    "runtime_id": "llama.cpp-cli",
                    "version": "1.0.0",
                    "candidate_fingerprint": "a" * 64,
                    "consent_granted": True,
                },
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")

    def test_operation_start_rejects_empty_release_configuration_before_queueing(self):
        import os
        from agent.inference.runtime_install_operations import RuntimeInstallOperationManager

        manager = RuntimeInstallOperationManager()
        with patch.dict(os.environ, {
            "MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}",
        }, clear=True), patch(
            "agent.inference.runtime_install_operations.runtime_install_operations",
            manager,
        ), patch.object(manager, "start") as start:
            response = self._client().post(
                "/api/v1/native-inference/runtime/install/operations",
                json={
                    "runtime_id": "llama.cpp-cli",
                    "version": "1.0.0",
                    "candidate_fingerprint": "a" * 64,
                    "consent_granted": True,
                },
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_INSTALL_CONFIGURATION_INVALID",
        )
        start.assert_not_called()

    def test_operation_start_rejects_unknown_request_fields(self):
        response = self._client().post(
            "/api/v1/native-inference/runtime/install/operations",
            json={
                "runtime_id": "llama.cpp-cli",
                "version": "1.0.0",
                "candidate_fingerprint": "a" * 64,
                "consent_granted": True,
                "url": "https://attacker.invalid/runtime.zip",
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_RUNTIME_INSTALL_REQUEST")

    def test_unknown_operation_id_does_not_disclose_operation_state(self):
        from agent.inference.runtime_install_operations import RuntimeInstallOperationManager

        with patch(
            "agent.inference.runtime_install_operations.runtime_install_operations",
            RuntimeInstallOperationManager(),
        ):
            response = self._client().get(
                "/api/v1/native-inference/runtime/install/operations/"
                "00000000-0000-0000-0000-000000000000"
            )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_INSTALL_OPERATION_NOT_FOUND")

    def test_malformed_operation_id_is_not_accepted(self):
        response = self._client().post(
            "/api/v1/native-inference/runtime/install/operations/not-a-uuid/cancel"
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_INSTALL_OPERATION_NOT_FOUND")


class RuntimeSecuritySetupApiTests(unittest.TestCase):
    def test_runtime_security_setup_requires_explicit_consent(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post(
                "/api/v1/native-inference/runtime/security/setup",
                json={"consent_granted": False},
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"]["code"],
            "EXPLICIT_RUNTIME_SECURITY_SETUP_CONSENT_REQUIRED",
        )

    def test_runtime_security_setup_requires_trusted_configuration(self):
        import os

        app = FastAPI()
        app.include_router(router)
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post(
                "/api/v1/native-inference/runtime/security/setup",
                json={"consent_granted": True},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CATALOG_NOT_CONFIGURED")


class PublicModelCatalogApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_hugging_face_catalog_search_is_metadata_only(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = [{"model_id": "org/model", "revision": "a" * 40, "downloads": 120, "likes": 4,
            "pipeline_tag": "text-generation", "license_id": "apache-2.0", "tags": ["gguf"],
            "last_modified": None, "source_url": "https://huggingface.co/org/model",
            "provenance_url": "https://huggingface.co/org/model/commit/" + "a" * 40,
            "trust_tier": "user_supplied", "download_started": False, "generation_enabled": False}]
        with patch.object(HuggingFaceModelCatalog, "search", new_callable=AsyncMock, return_value=expected):
            response = self._client().get("/api/v1/native-inference/hugging-face/catalog/search", params={"q": "small model"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["models"], expected)
        self.assertFalse(response.json()["download_started"])
        self.assertFalse(response.json()["generation_enabled"])

    def test_hugging_face_catalog_search_validates_query(self):
        response = self._client().get("/api/v1/native-inference/hugging-face/catalog/search", params={"q": "x"})
        self.assertEqual(response.status_code, 422)

    def test_hugging_face_catalog_detail_returns_pinned_file_metadata(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = {"model_id": "org/model", "revision": "a" * 40, "license_id": "apache-2.0",
            "pipeline_tag": "text-generation", "description": "test model", "downloads": 120, "likes": 4,
            "tags": ["gguf"], "source_url": "https://huggingface.co/org/model",
            "provenance_url": "https://huggingface.co/org/model/commit/" + "a" * 40,
            "gguf_files": [{"filename": "model.Q4_K_M.gguf", "size_bytes": 1000, "sha256": "b" * 64, "downloadable": True}],
            "trust_tier": "user_supplied", "download_started": False, "generation_enabled": False}
        with patch.object(HuggingFaceModelCatalog, "detail", new_callable=AsyncMock, return_value=expected):
            response = self._client().get("/api/v1/native-inference/hugging-face/catalog/detail", params={"repo_id": "org/model"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["gguf_files"][0]["sha256"], "b" * 64)
        self.assertFalse(response.json()["generation_enabled"])

    def test_recommendations_expose_advisory_resource_fit(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = [{"model_id": "org/model", "revision": "a" * 40,
            "recommended_artifact": {"filename": "model.Q4_K_M.gguf", "size_bytes": 1000, "fits_available_ram": True},
            "resource_estimate_advisory": True, "available_usable_ram_bytes": 1024, "recommended": True,
            "recommendation_reason": "advisory", "popularity_rank_signal": 100}]
        with patch("api.native_inference.SystemProfiler.profile_system", return_value=SimpleNamespace(
            os_name="darwin", architecture="arm64", total_ram_bytes=4096, available_ram_bytes=2048,
            available_storage_bytes=2048, accelerator="Apple M", available_device_memory_bytes=None, accelerator_memory_bytes=None,
        )), patch.object(HuggingFaceModelCatalog, "recommendations", new_callable=AsyncMock, return_value=expected) as recommendations:
            response = self._client().get("/api/v1/native-inference/models/recommendations", params={"q": "small"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["resource_estimate_advisory"])
        self.assertEqual(response.json()["system"]["available_storage_bytes"], 2048)
        recommendations.assert_awaited_once_with(
            "small", total_ram_bytes=4096, available_ram_bytes=2048,
            available_storage_bytes=2048, limit=8,
        )
        self.assertTrue(response.json()["models"][0]["recommended"])

    def test_ollama_public_catalog_is_separate_from_local_model_list(self):
        from agent.inference.model_catalog import OllamaPublicCatalog
        expected = [{"model_id": "llama3.2", "source_kind": "ollama_catalog",
            "source_url": "https://ollama.com/library/llama3.2", "trust_tier": "user_supplied",
            "download_started": False, "generation_enabled": False, "details_available": True}]
        with patch.object(OllamaPublicCatalog, "search", new_callable=AsyncMock, return_value=expected):
            response = self._client().get("/api/v1/native-inference/ollama/catalog/search", params={"q": "llama"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["models"][0]["source_kind"], "ollama_catalog")
        self.assertFalse(response.json()["download_started"])



if __name__ == "__main__":
    unittest.main()
