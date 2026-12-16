import asyncio
import os
import struct
import sys
import tempfile
import threading
import time
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from agent.inference.stable_diffusion_cpp_video_adapter import (
    StableDiffusionCppVideoAdapter,
    StableDiffusionCppVideoError,
)
from agent.inference.video_resource_planner import (
    VideoComputeBackend,
    VideoPipelineStage,
    VideoStagePlan,
)


def _avi(
    width: int = 480, height: int = 832, fps: int = 16,
    frames: int = 33, movi_frames: int | None = None,
) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        padding = b"\x00" if len(payload) & 1 else b""
        return tag + struct.pack("<I", len(payload)) + payload + padding

    def list_chunk(kind: bytes, *children: bytes) -> bytes:
        return chunk(b"LIST", kind + b"".join(children))

    main_header = struct.pack(
        "<14I", 1_000_000 // fps, 0, 0, 0, frames, 0, 1, 0,
        width, height, 0, 0, 0, 0,
    )
    stream_header = struct.pack(
        "<4s4sIHH8I4h", b"vids", b"MJPG", 0, 0, 0,
        0, 1, fps, 0, frames, 0, 0, 0, 0, 0, width, height,
    )
    bitmap_header = struct.pack(
        "<IiiHH4sIiiII", 40, width, height, 1, 24, b"MJPG", 0, 0, 0, 0, 0,
    )
    headers = list_chunk(
        b"hdrl",
        chunk(b"avih", main_header),
        list_chunk(
            b"strl",
            chunk(b"strh", stream_header),
            chunk(b"strf", bitmap_header),
        ),
    )
    frame_count = frames if movi_frames is None else movi_frames
    frame_buffer = BytesIO()
    Image.new("RGB", (width, height), (128, 128, 128)).save(
        frame_buffer, format="JPEG", quality=75,
    )
    jpeg_frame = frame_buffer.getvalue()
    frame_chunks = tuple(chunk(b"00dc", jpeg_frame) for _ in range(frame_count))
    body = b"AVI " + headers + list_chunk(b"movi", *frame_chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body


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
            "stage_plan": tuple(
                VideoStagePlan(stage, VideoComputeBackend.CPU, 512, None, "TEST_CPU")
                for stage in (
                    VideoPipelineStage.MODEL_LOAD,
                    VideoPipelineStage.TEXT_ENCODING,
                    VideoPipelineStage.LATENT_INITIALIZATION,
                    VideoPipelineStage.DENOISING,
                    VideoPipelineStage.FRAME_DECODE,
                    VideoPipelineStage.VIDEO_ENCODING,
                )
            ),
            **overrides,
        }
        return await self.adapter.generate_video(**arguments)

    async def _assert_fails(self, code: str, executable: Path, **overrides):
        with self.assertRaises(StableDiffusionCppVideoError) as raised:
            await self._run(executable, **overrides)
        self.assertEqual(raised.exception.code, code)

    async def test_rejects_unqualified_accelerator_stage_plans_before_cli_execution(self):
        cli = self._cli("raise SystemExit('must not execute')")
        stages = (
            VideoPipelineStage.MODEL_LOAD,
            VideoPipelineStage.TEXT_ENCODING,
            VideoPipelineStage.LATENT_INITIALIZATION,
            VideoPipelineStage.DENOISING,
            VideoPipelineStage.FRAME_DECODE,
            VideoPipelineStage.VIDEO_ENCODING,
        )
        for backend in (VideoComputeBackend.METAL, VideoComputeBackend.ANE):
            for target_stage in stages:
                with self.subTest(backend=backend, stage=target_stage):
                    stage_plan = tuple(
                        VideoStagePlan(
                            stage,
                            backend if stage is target_stage else VideoComputeBackend.CPU,
                            0 if stage is target_stage else 512,
                            None,
                            "UNQUALIFIED_ACCELERATOR" if stage is target_stage else "TEST_CPU",
                        )
                        for stage in stages
                    )
                    await self._assert_fails(
                        "TASK_UNSUPPORTED",
                        cli,
                        stage_plan=stage_plan,
                    )

    async def test_rejects_noncanonical_stage_plans_before_cli_execution(self):
        cli = self._cli("raise SystemExit('must not execute')")
        canonical = tuple(
            VideoStagePlan(stage, VideoComputeBackend.CPU, 512, None, "TEST_CPU")
            for stage in (
                VideoPipelineStage.MODEL_LOAD,
                VideoPipelineStage.TEXT_ENCODING,
                VideoPipelineStage.LATENT_INITIALIZATION,
                VideoPipelineStage.DENOISING,
                VideoPipelineStage.FRAME_DECODE,
                VideoPipelineStage.VIDEO_ENCODING,
            )
        )
        invalid_plans = (
            list(canonical),
            canonical[:-1],
            (canonical[1], canonical[0], *canonical[2:]),
            (*canonical, canonical[-1]),
        )
        for stage_plan in invalid_plans:
            with self.subTest(stage_plan=stage_plan):
                await self._assert_fails(
                    "RESPONSE_INVALID",
                    cli,
                    stage_plan=stage_plan,
                )

    async def test_frame_inspection_runs_off_loop_and_is_reaped_on_cancellation(self):
        output = self.root / "inspection.avi"
        output.write_bytes(_avi())
        request = {
            "width": 480, "height": 832, "num_frames": 33, "fps": 16,
        }
        finished = threading.Event()
        metadata = {
            "width": 480, "height": 832, "frame_count": 33,
            "fps_numerator": 16, "fps_denominator": 1,
        }

        def slow_inspector(_data, *, media_type=None):
            time.sleep(0.05)
            finished.set()
            return metadata

        with patch(
            "agent.inference.stable_diffusion_cpp_video_adapter.inspect_video_output",
            side_effect=slow_inspector,
        ):
            task = asyncio.create_task(self.adapter._read_video(output, request))
            await asyncio.sleep(0)
            self.assertFalse(task.done(), "frame inspection blocked the event loop")
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

        self.assertTrue(finished.is_set(), "inspection worker was not reaped on cancellation")

    async def test_streams_real_denoising_step_progress_without_capturing_unbounded_output(self):
        cli = self._cli(
            "import sys\n"
            "print('step 1/20', file=sys.stderr, flush=True)\n"
            "print('step 10/20', file=sys.stderr, flush=True)\n"
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write(" + repr(_avi()) + ")"
        )
        progress = []
        await self._run(cli, progress_callback=lambda value, stage: progress.append((value, stage)))
        self.assertIn((9, "denoising"), progress)
        self.assertIn((48, "denoising"), progress)
        self.assertEqual(progress[-1], (95, "output_inspection"))

    async def test_returns_generated_avi_with_measured_stream_metadata(self):
        cli = self._cli(
            "assert sys.argv[sys.argv.index('-M') + 1] == 'vid_gen'\n"
            "assert '-n' in sys.argv and 'gray overall' in sys.argv[sys.argv.index('-n') + 1]\n"
            "assert '--auto-fit' not in sys.argv\n"
            "assert sys.argv[sys.argv.index('--threads') + 1] == '1'\n"
            "assert sys.argv[sys.argv.index('--backend') + 1] == "
            "'diffusion=cpu,te=cpu,vae=cpu'\n"
            "assert sys.argv[sys.argv.index('--params-backend') + 1] == "
            "'diffusion=cpu,te=cpu,vae=cpu'\n"
            "assert '--offload-to-cpu' not in sys.argv\n"
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write(" + repr(_avi()) + ")"
        )
        result = await self._run(cli)
        self.assertEqual(result["media_type"], "video/x-msvideo")
        self.assertEqual(result["frame_count"], 33)
        self.assertEqual(result["duration_seconds"], 33 / 16)
        self.assertEqual((result["width"], result["height"]), (480, 832))
        self.assertEqual(result["fps"], 16)
        self.assertTrue(result["bytes"].startswith(b"RIFF"))
        diagnostics = result["diagnostics"]
        self.assertEqual(diagnostics["planned_backend"], "cpu")
        self.assertEqual(diagnostics["actual_backend_status"], "unverified")
        self.assertIn("ACTUAL_BACKEND_UNVERIFIED", diagnostics["warnings"])
        self.assertIsNone(diagnostics["actual_backend"])
        self.assertNotIn("a lovely cat", repr(diagnostics))
        self.assertEqual(diagnostics["device_selection_status"], "unverified")
        self.assertGreaterEqual(diagnostics["output_inspection_elapsed_seconds"], 0.0)
        self.assertEqual(diagnostics["stage_timing_status"], "unavailable_monolithic_cli")
        self.assertEqual(diagnostics["peak_memory_bytes"], None)
        self.assertEqual(diagnostics["output_inspection"]["decoded_frame_count"], 33)
        self.assertAlmostEqual(diagnostics["output_inspection"]["mean_red"], 128.0, delta=2.0)
        self.assertEqual(
            diagnostics["output_inspection"]["visual_content_signal"], "gray_near_uniform",
        )
        self.assertIn("OUTPUT_NEAR_UNIFORM_VISUAL_SIGNAL", diagnostics["warnings"])

    async def test_quiet_profile_runs_cli_with_lower_process_priority(self):
        cli = self._cli(
            "import os\n"
            "assert os.nice(0) >= 10\n"
            "assert sys.argv[sys.argv.index('--threads') + 1] == '3'\n"
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write(" + repr(_avi()) + ")"
        )
        result = await self._run(cli, process_priority="low", cpu_threads=3)
        self.assertEqual(result["frame_count"], 33)

    async def test_rejects_invalid_cpu_thread_budget_before_execution(self):
        cli = self._cli("raise SystemExit('must not run')")
        for value in (True, 0, -1, 4097):
            with self.subTest(value=value):
                await self._assert_fails("RUNTIME_UNAVAILABLE", cli, cpu_threads=value)

    async def test_rejects_avi_whose_stream_metadata_differs_from_request(self):
        cli = self._cli(
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write("
            + repr(_avi(width=640))
            + ")"
        )
        await self._assert_fails("RESPONSE_INVALID", cli)

    async def test_rejects_avi_with_missing_video_frame_chunks(self):
        cli = self._cli(
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write("
            + repr(_avi(movi_frames=32))
            + ")"
        )
        await self._assert_fails("RESPONSE_INVALID", cli)

    async def test_rejects_avi_with_inconsistent_main_and_stream_frame_counts(self):
        malformed = bytearray(_avi())
        main_header_offset = 12 + 12 + 8
        struct.pack_into("<I", malformed, main_header_offset + 16, 32)
        cli = self._cli(
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write("
            + repr(bytes(malformed))
            + ")"
        )
        await self._assert_fails("RESPONSE_INVALID", cli)

    async def test_cancellation_terminates_cli_process_and_cleans_temporary_directory(self):
        marker = self.root / "active-process.txt"
        cli = self._cli(
            "import os\n"
            "from pathlib import Path\n"
            + "Path(" + repr(str(marker)) + ").write_text("
            + "f'{os.getpid()}|{os.environ[\"TMPDIR\"]}')\n"
            + "time.sleep(30)"
        )
        task = asyncio.create_task(self._run(cli))
        for _ in range(200):
            if marker.exists():
                break
            await asyncio.sleep(0.01)
        self.assertTrue(marker.exists(), "CLI did not publish its process marker")
        process_id_text, temporary_directory = marker.read_text().split("|", 1)
        process_id = int(process_id_text)

        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

        self.assertFalse(Path(temporary_directory).exists())
        with self.assertRaises(ProcessLookupError):
            os.kill(process_id, 0)

    async def test_failures_are_reported_with_stable_codes(self):
        await self._assert_fails("EXECUTION_FAILED", self._cli("sys.exit(1)"))
        await self._assert_fails("RESPONSE_INVALID", self._cli("pass"))
        await self._assert_fails(
            "DEADLINE_EXCEEDED", self._cli("time.sleep(30)"), timeout_seconds=1
        )

    async def test_custom_negative_prompt_is_passed_and_null_bytes_rejected(self):
        cli = self._cli(
            "assert sys.argv[sys.argv.index('-n') + 1] == 'avoid rain'\n"
            "open(sys.argv[sys.argv.index('-o') + 1], 'wb').write(" + repr(_avi()) + ")"
        )
        await self._run(cli, options={"negative_prompt": "avoid rain"})
        with self.assertRaises(StableDiffusionCppVideoError) as raised:
            self.adapter._validate_options("a prompt", {"negative_prompt": "bad\x00prompt"})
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
