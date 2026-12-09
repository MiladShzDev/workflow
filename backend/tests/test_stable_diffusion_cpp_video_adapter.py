import os
import sys
import tempfile
import unittest
from pathlib import Path

from agent.inference.stable_diffusion_cpp_video_adapter import (
    StableDiffusionCppVideoAdapter,
    StableDiffusionCppVideoError,
)


@unittest.skipIf(os.name == "nt", "POSIX process groups")
class StableDiffusionCppVideoAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.model = self._file("wan.gguf", b"GGUF" + b"x" * 32)
        self.vae = self._file("vae.safetensors", b"x" * 32)
        self.encoder = self._file("umt5.gguf", b"GGUF" + b"x" * 32)
        self.adapter = StableDiffusionCppVideoAdapter()

    def _file(self, name: str, data: bytes) -> Path:
        path = self.root / name
        path.write_bytes(data)
        return path

    def _cli(self, body: str) -> Path:
        path = self._file("sd-cli", f"#!{sys.executable}\nimport sys, time\nif '--list-devices' in sys.argv:\n print('CPU test device')\n raise SystemExit(0)\n{body}\n".encode())
        path.chmod(0o700)
        return path

    async def _run(self, executable: Path, **overrides):
        arguments = {
            "executable": executable,
            "diffusion_model": self.model,
            "vae": self.vae,
            "text_encoder": self.encoder,
            "prompt": "a lovely cat",
            **overrides,
        }
        return await self.adapter.generate_video(**arguments)

    async def _assert_fails(self, code: str, executable: Path, **overrides):
        with self.assertRaises(StableDiffusionCppVideoError) as raised:
            await self._run(executable, **overrides)
        self.assertEqual(raised.exception.code, code)

    async def test_returns_generated_avi(self):
        cli = self._cli(
            "assert sys.argv[1:3] == ['-M', 'vid_gen']\n"
            "assert '-n' in sys.argv and 'gray overall' in sys.argv[sys.argv.index('-n') + 1]\n"
            "assert sys.argv[sys.argv.index('--auto-fit') + 1] == 'on'\n"
            "assert '--offload-to-cpu' not in sys.argv\n"
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb')"
            ".write(b'RIFF0000AVI ' + b'x' * 32)"
        )
        result = await self._run(cli)
        self.assertEqual(result["media_type"], "video/x-msvideo")
        self.assertEqual(result["frame_count"], 33)
        self.assertTrue(result["bytes"].startswith(b"RIFF"))

    async def test_failures_are_reported_with_stable_codes(self):
        await self._assert_fails("EXECUTION_FAILED", self._cli("sys.exit(1)"))
        await self._assert_fails("RESPONSE_INVALID", self._cli("pass"))
        await self._assert_fails(
            "DEADLINE_EXCEEDED", self._cli("time.sleep(30)"), timeout_seconds=1
        )

    async def test_custom_negative_prompt_is_passed_and_null_bytes_rejected(self):
        cli = self._cli(
            "assert sys.argv[sys.argv.index('-n') + 1] == 'avoid rain'
"
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb')"
            ".write(b'RIFF0000AVI ' + b'x' * 32)"
        )
        await self._run(cli, options={"negative_prompt": "avoid rain"})
        with self.assertRaises(StableDiffusionCppVideoError) as raised:
            self.adapter._validate_options("a prompt", {"negative_prompt": "bad\\x00prompt"})
        self.assertEqual(raised.exception.code, "RESPONSE_INVALID")

    async def test_invalid_inputs_are_rejected_before_execution(self):
        cli = self._cli("raise SystemExit('must not run')")
        await self._assert_fails("MODEL_UNAVAILABLE", cli, vae=self.root / "missing.safetensors")
        await self._assert_fails(
            "MODEL_UNAVAILABLE", cli, diffusion_model=self._file("bad.gguf", b"x" * 32)
        )
        for options in ({"num_frames": 32}, {"width": 500}, {"extra": 1}):
            await self._assert_fails("RESPONSE_INVALID", cli, options=options)


if __name__ == "__main__":
    unittest.main()
