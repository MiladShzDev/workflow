"""Offline Paddle Inference CPU image-classification driver for local combined models."""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import signal
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class PaddlePaddleRuntimeError(RuntimeError):
    """A bounded Paddle Inference model, environment, or execution failure."""

    code = "PADDLEPADDLE_EXECUTION_FAILED"


class PaddlePaddleManagedInferenceAdapter:
    """Run a local Paddle combined image-classification model on Linux x86_64 CPU."""

    runtime_id = "paddlepaddle"
    source_repository = "PaddlePaddle/Paddle"
    runtime_capabilities = (
        "paddle-inference-combined-model",
        "image-classification",
        "cpu",
    )
    supported_formats = ("paddle",)
    supported_tasks = ("image_classification",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_MODEL_BYTES = 32 * 1024 * 1024 * 1024
    _MAX_MODEL_FILES = 10_000
    _MAX_IMAGE_BYTES = 20 * 1024 * 1024
    _MAX_MANIFEST_BYTES = 64 * 1024
    _MAX_RESULT_BYTES = 1024 * 1024
    _MAX_LABELS = 100_000
    _SCRIPT = (
        "import json,sys\n"
        "import numpy as np\n"
        "from PIL import Image\n"
        "import paddle.inference as paddle_infer\n"
        "model_dir,image_path,output_path=sys.argv[1:4]\n"
        "with open(model_dir+'/myagent-paddle-inference.json',encoding='utf-8') as f: m=json.load(f)\n"
        "cfg=paddle_infer.Config(model_dir+'/inference.pdmodel',model_dir+'/inference.pdiparams')\n"
        "cfg.set_cpu_math_library_num_threads(2)\n"
        "cfg.disable_glog_info()\n"
        "predictor=paddle_infer.create_predictor(cfg)\n"
        "input_names=predictor.get_input_names(); output_names=predictor.get_output_names()\n"
        "if m['input_name'] not in input_names or m['output_name'] not in output_names: raise ValueError('paddlepaddle_model_io_mismatch')\n"
        "Image.MAX_IMAGE_PIXELS=40000000\n"
        "with Image.open(image_path) as source:\n"
        " if source.width*source.height>40000000: raise ValueError('paddlepaddle_image_too_large')\n"
        " image=source.convert('RGB').resize((m['input_width'],m['input_height']),Image.BILINEAR)\n"
        "arr=np.asarray(image,dtype=np.float32)/float(m['scale'])\n"
        "arr=(arr-np.asarray(m['mean'],dtype=np.float32))/np.asarray(m['std'],dtype=np.float32)\n"
        "if m['channel_order']=='BGR': arr=arr[:,:,::-1]\n"
        "arr=np.transpose(arr,(2,0,1))[None,...].copy()\n"
        "handle=predictor.get_input_handle(m['input_name']); handle.reshape(list(arr.shape)); handle.copy_from_cpu(arr)\n"
        "predictor.run(); raw=np.asarray(predictor.get_output_handle(m['output_name']).copy_to_cpu(),dtype=np.float64)\n"
        "if raw.size<1 or raw.size>100000 or not np.isfinite(raw).all(): raise ValueError('paddlepaddle_output_invalid')\n"
        "scores=raw.reshape(-1)\n"
        "if m['output_activation']=='logits':\n"
        " scores=scores-np.max(scores); scores=np.exp(scores); scores=scores/np.sum(scores)\n"
        "elif np.any(scores<0) or not np.isclose(float(np.sum(scores)),1.0,rtol=1e-3,atol=1e-3): raise ValueError('paddlepaddle_probabilities_invalid')\n"
        "k=int(sys.argv[4]); order=np.argsort(scores)[::-1][:k]\n"
        "labels=m.get('labels',[])\n"
        "if labels and len(labels)!=scores.size: raise ValueError('paddlepaddle_label_count_mismatch')\n"
        "predictions=[{'class_id':int(i),'label':labels[int(i)] if labels else None,'score':float(scores[int(i)])} for i in order]\n"
        "with open(output_path,'w',encoding='utf-8') as f: json.dump({'predictions':predictions,'class_count':int(scores.size)},f,allow_nan=False)\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,paddle,numpy,PIL\n"
        "import paddle.inference as paddle_infer\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'paddle':getattr(paddle,'__version__','unknown'),"
        "'inference':hasattr(paddle_infer,'create_predictor'),"
        "'numpy':getattr(numpy,'__version__','unknown'),"
        "'pillow':getattr(PIL,'__version__','unknown')}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "paddle" and task == "image_classification"

    @staticmethod
    def _host_supported() -> bool:
        return platform.system().lower() == "linux" and platform.machine().lower() in {
            "x86_64", "amd64"
        }

    @staticmethod
    def _interpreter(executable: Path) -> Path:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or os.name == "nt"
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            venv_config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or venv_config.is_symlink()
                or not venv_config.is_file()
            ):
                raise PaddlePaddleRuntimeError(
                    "paddlepaddle_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise PaddlePaddleRuntimeError(
                "paddlepaddle_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _manifest(cls, path: Path) -> dict[str, Any]:
        if (
            path.is_symlink()
            or not path.is_file()
            or path.stat().st_size > cls._MAX_MANIFEST_BYTES
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid") from exc
        required = {
            "input_name", "output_name", "input_width", "input_height",
            "mean", "std", "scale", "channel_order", "output_activation",
        }
        if (
            not isinstance(value, dict)
            or not required.issubset(value)
            or set(value) - required - {"labels"}
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        for key in ("input_name", "output_name"):
            if (
                not isinstance(value[key], str)
                or not value[key]
                or len(value[key]) > 128
            ):
                raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        for key in ("input_width", "input_height"):
            number = value[key]
            if (
                isinstance(number, bool)
                or not isinstance(number, int)
                or not 16 <= number <= 2048
            ):
                raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        for key in ("mean", "std"):
            items = value[key]
            if (
                not isinstance(items, list) or len(items) != 3
                or any(
                    isinstance(x, bool)
                    or not isinstance(x, (int, float))
                    or abs(x) > 10_000
                    or not math.isfinite(float(x))
                    for x in items
                )
            ):
                raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        if any(float(item) <= 0 for item in value["std"]):
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        scale = value["scale"]
        if (
            isinstance(scale, bool)
            or not isinstance(scale, (int, float))
            or not 1 <= scale <= 255
            or not math.isfinite(float(scale))
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        if (
            value["channel_order"] not in {"RGB", "BGR"}
            or value["output_activation"] not in {"probabilities", "logits"}
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        labels = value.get("labels", [])
        if (
            not isinstance(labels, list)
            or len(labels) > cls._MAX_LABELS
            or any(not isinstance(x, str) or len(x) > 512 for x in labels)
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_manifest_invalid")
        return value

    @classmethod
    def _model_directory(cls, model_path: Path) -> tuple[Path, dict[str, Any]]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_model_directory_invalid")
        try:
            root = model_path.resolve(strict=True)
            if not root.is_dir():
                raise PaddlePaddleRuntimeError("paddlepaddle_model_directory_invalid")
            total = 0
            count = 0
            for item in root.rglob("*"):
                count += 1
                if count > cls._MAX_MODEL_FILES:
                    raise PaddlePaddleRuntimeError("paddlepaddle_model_too_large")
                if item.is_symlink():
                    raise PaddlePaddleRuntimeError("paddlepaddle_model_symlink_rejected")
                if item.is_file():
                    total += item.stat().st_size
                    if total > cls._MAX_MODEL_BYTES:
                        raise PaddlePaddleRuntimeError("paddlepaddle_model_too_large")
            for name in ("inference.pdmodel", "inference.pdiparams"):
                item = root / name
                if item.is_symlink() or not item.is_file() or item.stat().st_size < 1:
                    raise PaddlePaddleRuntimeError("paddlepaddle_model_artifacts_invalid")
            manifest = cls._manifest(root / "myagent-paddle-inference.json")
            return root, manifest
        except PaddlePaddleRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise PaddlePaddleRuntimeError("paddlepaddle_model_directory_invalid") from exc

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        process = None
        try:
            if not self._host_supported():
                raise PaddlePaddleRuntimeError("paddlepaddle_host_unsupported")
            interpreter = self._interpreter(executable) if isinstance(executable, Path) else None
            if interpreter is None:
                raise PaddlePaddleRuntimeError("paddlepaddle_interpreter_invalid")
            process = await asyncio.create_subprocess_exec(
                str(interpreter), "-c", self._HEALTH_SCRIPT,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, cwd=str(interpreter.parent),
                env=self._environment(), start_new_session=True,
            )
            await asyncio.wait_for(process.wait(), timeout=8.0)
            if process.returncode != 0:
                raise PaddlePaddleRuntimeError("paddlepaddle_health_probe_failed")
        except TimeoutError:
            if process is not None:
                await self._terminate(process)
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "HEALTH_CHECK_TIMEOUT"
            )
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError, PaddlePaddleRuntimeError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "HEALTH_CHECK_FAILED"
            )
        return RuntimeInferenceHealth(
            self.runtime_id, True, True, "RUNTIME_HEALTHY_MODEL_NOT_PROBED"
        )

    @staticmethod
    def _environment() -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": os.environ.get("HOME", "/tmp"),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "OMP_NUM_THREADS": "2",
            "MKL_NUM_THREADS": "2",
            "OPENBLAS_NUM_THREADS": "1",
            "CUDA_VISIBLE_DEVICES": "",
            "FLAGS_use_gpu": "0",
            "FLAGS_enable_pir_api": "0",
        }

    @staticmethod
    async def _terminate(process: asyncio.subprocess.Process) -> None:
        if process.returncode is not None:
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            await asyncio.wait_for(process.wait(), timeout=2.0)
        except TimeoutError:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await process.wait()

    async def classify_image(
        self,
        *,
        executable: Path,
        model_path: Path,
        image_bytes: bytes,
        top_k: int = 5,
        timeout_seconds: float = 300.0,
    ) -> dict[str, Any]:
        if not self._host_supported():
            raise PaddlePaddleRuntimeError("paddlepaddle_host_unsupported")
        interpreter = self._interpreter(executable)
        model, manifest = self._model_directory(model_path)
        del manifest
        if (
            not isinstance(image_bytes, bytes)
            or not 1 <= len(image_bytes) <= self._MAX_IMAGE_BYTES
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_image_invalid")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 100:
            raise PaddlePaddleRuntimeError("paddlepaddle_top_k_invalid")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 600
            or not math.isfinite(float(timeout_seconds))
        ):
            raise PaddlePaddleRuntimeError("paddlepaddle_deadline_invalid")

        async with self._semaphore:
            with tempfile.TemporaryDirectory(prefix="myagent-paddle-") as temporary:
                root = Path(temporary)
                image_path = root / "input.image"
                output_path = root / "result.json"
                image_path.write_bytes(image_bytes)
                process = None
                try:
                    process = await asyncio.create_subprocess_exec(
                        str(interpreter), "-c", self._SCRIPT,
                        str(model), str(image_path), str(output_path), str(top_k),
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, cwd=str(interpreter.parent),
                        env=self._environment(), start_new_session=True,
                    )
                    await asyncio.wait_for(process.wait(), timeout=float(timeout_seconds))
                except TimeoutError as exc:
                    if process is not None:
                        await self._terminate(process)
                    raise PaddlePaddleRuntimeError("paddlepaddle_inference_timeout") from exc
                except asyncio.CancelledError:
                    if process is not None:
                        await self._terminate(process)
                    raise
                except (OSError, ValueError, asyncio.SubprocessError) as exc:
                    if process is not None:
                        await self._terminate(process)
                    raise PaddlePaddleRuntimeError("paddlepaddle_process_start_failed") from exc
                if process.returncode != 0:
                    raise PaddlePaddleRuntimeError("paddlepaddle_inference_failed")
                try:
                    if output_path.is_symlink() or not output_path.is_file() or output_path.stat().st_size > self._MAX_RESULT_BYTES:
                        raise PaddlePaddleRuntimeError("paddlepaddle_response_invalid")
                    result = json.loads(output_path.read_text(encoding="utf-8"))
                except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                    raise PaddlePaddleRuntimeError("paddlepaddle_response_invalid") from exc
                predictions = result.get("predictions") if isinstance(result, dict) else None
                class_count = result.get("class_count") if isinstance(result, dict) else None
                if (
                    not isinstance(predictions, list)
                    or not predictions
                    or len(predictions) > top_k
                    or isinstance(class_count, bool)
                    or not isinstance(class_count, int)
                    or not 1 <= class_count <= 100_000
                ):
                    raise PaddlePaddleRuntimeError("paddlepaddle_response_invalid")
                seen_classes: set[int] = set()
                previous_score = 1.0
                for item in predictions:
                    if (
                        not isinstance(item, dict)
                        or isinstance(item.get("class_id"), bool)
                        or not isinstance(item.get("class_id"), int)
                        or not 0 <= item["class_id"] < class_count
                        or item["class_id"] in seen_classes
                        or isinstance(item.get("score"), bool)
                        or not isinstance(item.get("score"), (int, float))
                        or not 0 <= item["score"] <= 1
                        or not math.isfinite(float(item["score"]))
                        or (
                            item.get("label") is not None
                            and not isinstance(item["label"], str)
                        )
                    ):
                        raise PaddlePaddleRuntimeError("paddlepaddle_response_invalid")
                    score = float(item["score"])
                    if score > previous_score:
                        raise PaddlePaddleRuntimeError("paddlepaddle_response_invalid")
                    seen_classes.add(item["class_id"])
                    previous_score = score
                return {
                    "status": "completed",
                    "task": "image_classification",
                    "runtime_id": self.runtime_id,
                    "predictions": predictions,
                    "class_count": class_count,
                    "generation_enabled": False,
                }

    async def generate(
        self, *, executable: Path, model_path: Path, prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise PaddlePaddleRuntimeError("paddlepaddle_image_input_required")
