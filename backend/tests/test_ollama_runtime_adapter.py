import asyncio
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.ollama_runtime_adapter import (
    OllamaManagedRuntimeError,
    OllamaManagedRuntimeInferenceAdapter,
    OllamaManagedRuntimeProcess,
)


class _FakeProcess:
    def __init__(self):
        self.pid = 45678
        self.returncode = None
        self.terminate_calls = 0
        self.kill_calls = 0

    async def wait(self):
        return self.returncode

    def terminate(self):
        self.terminate_calls += 1
        self.returncode = 0

    def kill(self):
        self.kill_calls += 1
        self.returncode = -9


class OllamaManagedRuntimeProcessTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        executable_name = "ollama.exe" if os.name == "nt" else "ollama"
        self.executable = Path(self.temp.name) / executable_name
        self.executable.write_bytes(b"test executable")
        if os.name != "nt":
            self.executable.chmod(0o700)

    def tearDown(self):
        self.temp.cleanup()

    async def test_starts_exact_executable_on_loopback_and_reuses_owned_process(self):
        process = _FakeProcess()
        manager = OllamaManagedRuntimeProcess()
        with (
            patch.dict(
                os.environ,
                {
                    "OLLAMA_API_KEY": "must-not-leak",
                    "HTTP_PROXY": "http://proxy.invalid",
                    "OLLAMA_MODELS": "/tmp/ollama-models",
                },
                clear=False,
            ),
            patch(
                (
                    "agent.inference.ollama_runtime_adapter."
                    "asyncio.create_subprocess_exec"
                ),
                new=AsyncMock(return_value=process),
            ) as spawn,
            patch.object(
                manager,
                "_wait_until_ready",
                new=AsyncMock(return_value="0.40.18"),
            ) as ready,
        ):
            base_url = await manager.ensure_started(
                self.executable, expected_version="0.40.18"
            )
            self.assertTrue(base_url.startswith("http://127.0.0.1:"))
            self.assertEqual(
                await manager.ensure_started(
                    self.executable, expected_version="0.40.18"
                ),
                base_url,
            )

        self.assertEqual(spawn.await_count, 1)
        args = spawn.await_args.args
        kwargs = spawn.await_args.kwargs
        self.assertEqual(args, (str(self.executable.resolve()), "serve"))
        self.assertEqual(
            kwargs["env"]["OLLAMA_HOST"], base_url.removeprefix("http://")
        )
        self.assertIs(kwargs["stdout"], subprocess.DEVNULL)
        self.assertIs(kwargs["stderr"], subprocess.DEVNULL)
        self.assertNotIn("OLLAMA_API_KEY", kwargs["env"])
        self.assertNotIn("HTTP_PROXY", kwargs["env"])
        self.assertEqual(kwargs["env"]["OLLAMA_MODELS"], "/tmp/ollama-models")
        self.assertEqual(kwargs["env"]["OLLAMA_MAX_QUEUE"], "2")
        self.assertEqual(kwargs["env"]["OLLAMA_NUM_PARALLEL"], "2")
        self.assertEqual(ready.await_count, 1)
        self.assertEqual(manager.process_id, process.pid)

    async def test_startup_cancellation_reaps_owned_process(self):
        process = _FakeProcess()
        manager = OllamaManagedRuntimeProcess()
        spawn = AsyncMock(return_value=process)
        if os.name == "nt":
            killer = _FakeProcess()
            killer.returncode = 0
            spawn.side_effect = [process, killer]
        with (
            patch(
                (
                    "agent.inference.ollama_runtime_adapter."
                    "asyncio.create_subprocess_exec"
                ),
                new=spawn,
            ),
            patch.object(
                manager,
                "_wait_until_ready",
                new=AsyncMock(side_effect=asyncio.CancelledError),
            ),
        ):
            if os.name == "nt":
                with self.assertRaises(asyncio.CancelledError):
                    await manager.ensure_started(self.executable)
            else:
                with (
                    patch(
                        "agent.inference.ollama_runtime_adapter.os.killpg",
                        side_effect=ProcessLookupError,
                    ),
                    self.assertRaises(asyncio.CancelledError),
                ):
                    await manager.ensure_started(self.executable)
        if os.name != "nt":
            self.assertEqual(process.terminate_calls, 1)
        self.assertIsNone(manager.process_id)

    async def test_health_probe_rejects_wrong_runtime_version(self):
        process = _FakeProcess()
        client = AsyncMock()
        client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value={"version": "0.40.17"}),
        )
        manager_context = AsyncMock()
        manager_context.__aenter__.return_value = client
        manager_context.__aexit__.return_value = False
        manager = OllamaManagedRuntimeProcess()
        with (
            patch(
                "agent.inference.ollama_runtime_adapter.httpx.AsyncClient",
                return_value=manager_context,
            ),
            self.assertRaisesRegex(
                OllamaManagedRuntimeError, "ollama_runtime_version_mismatch"
            ),
        ):
            await manager._wait_until_ready(
                process,
                "http://127.0.0.1:11435",
                expected_version="0.40.18",
            )

    async def test_accepts_executable_through_symlinked_parent_directory(self):
        alias = Path(self.temp.name) / "parent-link"
        try:
            alias.symlink_to(self.temp.name, target_is_directory=True)
        except OSError:
            self.skipTest("directory symlink creation is unavailable on this host")

        resolved = OllamaManagedRuntimeProcess._resolve_executable(
            alias / self.executable.name
        )
        self.assertEqual(resolved, self.executable.resolve())

    async def test_rejects_symlink_executable(self):
        link = Path(self.temp.name) / "ollama-link"
        try:
            link.symlink_to(self.executable)
        except OSError:
            self.skipTest("symlink creation is unavailable on this host")
        manager = OllamaManagedRuntimeProcess()
        with self.assertRaisesRegex(
            OllamaManagedRuntimeError, "ollama_executable_identity_invalid"
        ):
            await manager.ensure_started(link)

    async def test_close_terminates_and_reaps_owned_process_group(self):
        process = _FakeProcess()
        manager = OllamaManagedRuntimeProcess()
        spawn = AsyncMock(return_value=process)
        patches = [
            patch(
                (
                    "agent.inference.ollama_runtime_adapter."
                    "asyncio.create_subprocess_exec"
                ),
                new=spawn,
            ),
            patch.object(manager, "_wait_until_ready", new=AsyncMock()),
        ]
        if os.name == "nt":
            killer = _FakeProcess()
            killer.returncode = 0
            spawn.side_effect = [process, killer]
        else:
            patches.append(patch(
                "agent.inference.ollama_runtime_adapter.os.killpg",
                side_effect=ProcessLookupError,
            ))
        with patches[0], patches[1]:
            if os.name != "nt":
                patches[2].start()
            try:
                await manager.ensure_started(self.executable)
                await manager.close()
            finally:
                if os.name != "nt":
                    patches[2].stop()

        if os.name == "nt":
            self.assertEqual(spawn.await_count, 2)
        else:
            self.assertEqual(process.terminate_calls, 1)
        self.assertIsNone(manager.process_id)


class OllamaManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.adapter = OllamaManagedRuntimeInferenceAdapter()
        self.adapter.process.ensure_started = AsyncMock(
            return_value="http://127.0.0.1:11435"
        )
        self.executable = Path("/trusted/runtime/ollama")

    def test_declares_only_evidenced_text_generation_contract(self):
        self.assertTrue(
            self.adapter.supports(model_format="ollama", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="gguf", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="ollama", task="embeddings")
        )
        self.assertEqual(self.adapter.source_repository, "ollama/ollama")
        self.assertEqual(self.adapter.supported_tasks, ("text_generation",))
        self.assertEqual(
            {
                (target.os_name, target.architecture, target.abi, target.backend)
                for target in self.adapter.supported_host_targets
            },
            {
                ("darwin", "arm64", "generic", "cpu"),
                ("darwin", "arm64", "macos-arm64", "metal"),
                ("darwin", "x86_64", "generic", "cpu"),
                ("windows", "x86_64", "generic", "cpu"),
            },
        )

    def test_registry_resolves_only_exact_declared_host_target(self):
        from agent.inference.runtime_inference_adapters import (
            ManagedRuntimeInferenceAdapterRegistry,
        )

        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(self.adapter)
        self.assertIs(
            registry.resolve_for_host(
                "ollama",
                model_format="ollama",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="metal",
            ),
            self.adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "ollama",
                model_format="ollama",
                task="text_generation",
                os_name="darwin",
                architecture="arm64",
                abi="generic",
                backend="metal",
            )
        )

    async def test_generates_only_after_exact_model_is_found_in_local_inventory(self):
        from agent.inference.ollama_discovery import OllamaDiscoveryService
        from agent.inference.ollama_inference import OllamaInferenceService

        expected = {
            "status": "completed",
            "model_id": "qwen2.5:0.5b",
            "response": "local answer",
            "generation_enabled": True,
        }
        with (
            patch.object(
                OllamaDiscoveryService,
                "list_models",
                new=AsyncMock(return_value=[{"model_id": "qwen2.5:0.5b"}]),
            ) as list_models,
            patch.object(
                OllamaInferenceService,
                "generate",
                new=AsyncMock(return_value=expected),
            ) as generate,
        ):
            result = await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
                options={"max_tokens": 64, "context_size": 2048},
                expected_version="0.40.18",
            )

        self.assertEqual(result, expected)
        self.adapter.process.ensure_started.assert_awaited_once_with(
            self.executable, expected_version="0.40.18"
        )
        list_models.assert_awaited_once()
        generate.assert_awaited_once_with(
            model="qwen2.5:0.5b",
            prompt="hello",
            options={"num_predict": 64, "num_ctx": 2048},
        )

    async def test_maps_inventory_failures_to_stable_error_code(self):
        from agent.inference.ollama_discovery import (
            OllamaDiscoveryError,
            OllamaDiscoveryService,
        )

        with (
            patch.object(
                OllamaDiscoveryService,
                "list_models",
                new=AsyncMock(side_effect=OllamaDiscoveryError("unstable human message")),
            ),
            self.assertRaisesRegex(
                OllamaManagedRuntimeError,
                "ollama_local_model_inventory_failed",
            ),
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
            )

    async def test_request_cancellation_releases_bounded_generation_slot(self):
        from agent.inference.ollama_discovery import OllamaDiscoveryService
        from agent.inference.ollama_inference import OllamaInferenceService

        with (
            patch.object(
                OllamaDiscoveryService,
                "list_models",
                new=AsyncMock(return_value=[{"model_id": "qwen2.5:0.5b"}]),
            ),
            patch.object(
                OllamaInferenceService,
                "generate",
                new=AsyncMock(side_effect=asyncio.CancelledError),
            ),
            self.assertRaises(asyncio.CancelledError),
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
            )
        await asyncio.wait_for(
            self.adapter._generation_semaphore.acquire(), timeout=0.1
        )
        self.adapter._generation_semaphore.release()

    async def test_missing_model_fails_without_generation_or_pull(self):
        from agent.inference.ollama_discovery import OllamaDiscoveryService
        from agent.inference.ollama_inference import OllamaInferenceService

        with (
            patch.object(
                OllamaDiscoveryService,
                "list_models",
                new=AsyncMock(return_value=[]),
            ),
            patch.object(
                OllamaInferenceService,
                "generate",
                new=AsyncMock(),
            ) as generate,
            self.assertRaisesRegex(
                OllamaManagedRuntimeError, "ollama_model_not_installed"
            ),
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
            )
        generate.assert_not_awaited()

    async def test_rejects_invalid_generation_bounds_before_starting_process(self):
        with self.assertRaisesRegex(
            OllamaManagedRuntimeError, "ollama_max_tokens_invalid"
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
                options={"max_tokens": 0},
            )
        self.adapter.process.ensure_started.assert_not_awaited()

    async def test_rejects_cloud_model_in_native_local_driver(self):
        with self.assertRaisesRegex(
            OllamaManagedRuntimeError, "ollama_cloud_model_not_supported"
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="gemma4:cloud",
                prompt="hello",
            )
        self.adapter.process.ensure_started.assert_not_awaited()

    async def test_rejects_generation_when_bounded_capacity_is_full(self):
        self.adapter._generation_semaphore = asyncio.Semaphore(0)
        with self.assertRaisesRegex(
            OllamaManagedRuntimeError, "ollama_generation_capacity_exceeded"
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
            )
        self.adapter.process.ensure_started.assert_awaited_once()

    async def test_rejects_falsey_non_mapping_generation_options(self):
        with self.assertRaisesRegex(
            OllamaManagedRuntimeError, "ollama_generation_options_invalid"
        ):
            await self.adapter.generate_model(
                executable=self.executable,
                model_id="qwen2.5:0.5b",
                prompt="hello",
                options=[],
            )
        self.adapter.process.ensure_started.assert_not_awaited()

    async def test_path_based_generic_contract_fails_closed(self):
        with self.assertRaisesRegex(
            OllamaManagedRuntimeError, "ollama_model_identifier_required"
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=Path("/models/qwen.gguf"),
                prompt="hello",
                options={},
            )


    async def test_health_check_does_not_start_a_stopped_runtime(self):
        health = await self.adapter.health_check(executable=self.executable)
        self.assertFalse(health.healthy)
        self.assertFalse(health.ready)
        self.assertEqual(health.reason_code, "RUNTIME_PROCESS_NOT_STARTED")
        self.adapter.process.ensure_started.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
