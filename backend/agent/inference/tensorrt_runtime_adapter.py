"""Offline TensorRT CUDA image-classification driver for trusted local engine plans."""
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


class TensorRTRuntimeError(RuntimeError):
    """A bounded TensorRT model, environment, or execution failure."""

    code = "TENSORRT_EXECUTION_FAILED"


class TensorRTManagedInferenceAdapter:
    """Classify images with a prebuilt, app-approved TensorRT engine on Linux CUDA."""

    runtime_id = "tensorrt"
    source_repository = "NVIDIA/TensorRT"
    runtime_capabilities = (
        "tensorrt-serialized-engine",
        "image-classification",
        "cuda",
    )
    supported_formats = ("tensorrt",)
    supported_tasks = ("image_classification",)
    declared_formats = ("onnx", "tensorrt")
    declared_tasks = ("text_generation", "image_classification", "object_detection")
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda"),
    )
    execution_ready = True

    _MAX_ENGINE_BYTES = 4 * 1024 * 1024 * 1024
    _MAX_IMAGE_BYTES = 20 * 1024 * 1024
    _MAX_MANIFEST_BYTES = 64 * 1024
    _MAX_RESULT_BYTES = 1024 * 1024
    _MAX_CLASSES = 100_000
    _SCRIPT = (
        "import json,sys\n"
        "import numpy as np\n"
        "import torch\n"
        "import tensorrt as trt\n"
        "from PIL import Image\n"
        "model_dir,image_path,output_path,top_k=sys.argv[1:5]\n"
        "with open(model_dir+'/myagent-tensorrt-inference.json',encoding='utf-8') as f: m=json.load(f)\n"
        "logger=trt.Logger(trt.Logger.ERROR)\n"
        "runtime=trt.Runtime(logger)\n"
        "with open(model_dir+'/model.plan','rb') as f: plan=f.read()\n"
        "engine=runtime.deserialize_cuda_engine(plan)\n"
        "if engine is None: raise RuntimeError('tensorrt_engine_deserialization_failed')\n"
        "context=engine.create_execution_context()\n"
        "if context is None: raise RuntimeError('tensorrt_context_creation_failed')\n"
        "inputs=[]; outputs=[]\n"
        "for i in range(engine.num_io_tensors):\n"
        " name=engine.get_tensor_name(i); mode=engine.get_tensor_mode(name)\n"
        " (inputs if mode==trt.TensorIOMode.INPUT else outputs).append(name)\n"
        "if inputs!=[m['input_name']] or outputs!=[m['output_name']]: raise ValueError('tensorrt_model_io_mismatch')\n"
        "input_name,output_name=inputs[0],outputs[0]\n"
        "for name in (input_name,output_name):\n"
        " if engine.get_tensor_format(name)!=trt.TensorFormat.LINEAR or engine.get_tensor_location(name)!=trt.TensorLocation.DEVICE: raise ValueError('tensorrt_tensor_layout_unsupported')\n"
        "input_shape=tuple(engine.get_tensor_shape(input_name)); output_shape=tuple(engine.get_tensor_shape(output_name))\n"
        "if any(int(x)<=0 for x in input_shape+output_shape): raise ValueError('tensorrt_dynamic_shape_unsupported')\n"
        "if int(np.prod(output_shape))>100000: raise ValueError('tensorrt_output_shape_too_large')\n"
        "if len(input_shape)!=4 or input_shape[0]!=1: raise ValueError('tensorrt_input_shape_unsupported')\n"
        "layout=m['layout']; channels=input_shape[1] if layout=='NCHW' else input_shape[3]; height=input_shape[2] if layout=='NCHW' else input_shape[1]; width=input_shape[3] if layout=='NCHW' else input_shape[2]\n"
        "if channels!=3 or width!=m['input_width'] or height!=m['input_height']: raise ValueError('tensorrt_input_shape_mismatch')\n"
        "dtype_map={trt.DataType.FLOAT:torch.float32,trt.DataType.HALF:torch.float16}\n"
        "in_dtype=engine.get_tensor_dtype(input_name); out_dtype=engine.get_tensor_dtype(output_name)\n"
        "if in_dtype not in dtype_map or out_dtype not in dtype_map: raise ValueError('tensorrt_tensor_dtype_unsupported')\n"
        "Image.MAX_IMAGE_PIXELS=40000000\n"
        "with Image.open(image_path) as source:\n"
        " if source.width*source.height>40000000: raise ValueError('tensorrt_image_too_large')\n"
        " image=source.convert('RGB').resize((width,height),Image.BILINEAR)\n"
        " arr=np.asarray(image,dtype=np.float32)/float(m['scale'])\n"
        " arr=(arr-np.asarray(m['mean'],dtype=np.float32))/np.asarray(m['std'],dtype=np.float32)\n"
        " if m['channel_order']=='BGR': arr=arr[:,:,::-1]\n"
        " arr=np.transpose(arr,(2,0,1))[None,...] if layout=='NCHW' else arr[None,...]\n"
        " arr=np.ascontiguousarray(arr)\n"
        "if not torch.cuda.is_available(): raise RuntimeError('tensorrt_cuda_unavailable')\n"
        "x=torch.from_numpy(arr).to(device='cuda',dtype=dtype_map[in_dtype])\n"
        "y=torch.empty(output_shape,device='cuda',dtype=dtype_map[out_dtype])\n"
        "if not context.set_tensor_address(input_name,x.data_ptr()) or not context.set_tensor_address(output_name,y.data_ptr()): raise RuntimeError('tensorrt_tensor_binding_failed')\n"
        "stream=torch.cuda.Stream()\n"
        "with torch.cuda.stream(stream):\n"
        " if not context.execute_async_v3(stream.cuda_stream): raise RuntimeError('tensorrt_execution_failed')\n"
        "stream.synchronize()\n"
        "scores=y.detach().float().cpu().numpy().reshape(-1).astype(np.float64)\n"
        "if scores.size<1 or scores.size>100000 or not np.isfinite(scores).all(): raise ValueError('tensorrt_output_invalid')\n"
        "if m['output_activation']=='logits':\n"
        " scores=scores-np.max(scores); scores=np.exp(scores); scores=scores/np.sum(scores)\n"
        "elif np.any(scores<0) or not np.isclose(float(np.sum(scores)),1.0,rtol=1e-3,atol=1e-3): raise ValueError('tensorrt_probabilities_invalid')\n"
        "k=min(int(top_k),scores.size); order=np.argsort(scores)[::-1][:k]\n"
        "labels=m.get('labels',[])\n"
        "if labels and len(labels)!=scores.size: raise ValueError('tensorrt_label_count_mismatch')\n"
        "predictions=[{'class_id':int(i),'label':labels[int(i)] if labels else None,'score':float(scores[int(i)])} for i in order]\n"
        "with open(output_path,'w',encoding='utf-8') as f: json.dump({'predictions':predictions,'class_count':int(scores.size)},f,allow_nan=False)\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,torch,tensorrt as trt\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'tensorrt':getattr(trt,'__version__','unknown'),"
        "'cuda_available':bool(torch.cuda.is_available())}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "tensorrt" and task == "image_classification"

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "linux"
            and platform.machine().lower() in {"x86_64", "amd64"}
        )

    @staticmethod
    def _interpreter(executable: Path) -> Path:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or os.name == "nt"
        ):
            raise TensorRTRuntimeError("tensorrt_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise TensorRTRuntimeError("tensorrt_isolated_interpreter_required")
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise TensorRTRuntimeError("tensorrt_isolated_interpreter_required") from exc

    @classmethod
    def _manifest(cls, path: Path) -> dict[str, Any]:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > cls._MAX_MANIFEST_BYTES:
            raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise TensorRTRuntimeError("tensorrt_manifest_invalid") from exc
        required = {
            "input_name", "output_name", "input_width", "input_height",
            "mean", "std", "scale", "channel_order", "output_activation", "layout",
        }
        if not isinstance(value, dict) or not required.issubset(value) or set(value) - required - {"labels"}:
            raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        for key in ("input_name", "output_name"):
            if not isinstance(value[key], str) or not value[key] or len(value[key]) > 128:
                raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        for key in ("input_width", "input_height"):
            item = value[key]
            if isinstance(item, bool) or not isinstance(item, int) or not 16 <= item <= 2048:
                raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        for key in ("mean", "std"):
            items = value[key]
            if not isinstance(items, list) or len(items) != 3 or any(
                isinstance(x, bool) or not isinstance(x, (int, float))
                or not math.isfinite(float(x)) or abs(x) > 10_000 for x in items
            ):
                raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        if any(float(x) <= 0 for x in value["std"]):
            raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        scale = value["scale"]
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not 1 <= scale <= 255 or not math.isfinite(float(scale)):
            raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        if (
            not isinstance(value["channel_order"], str)
            or value["channel_order"] not in {"RGB", "BGR"}
            or not isinstance(value["output_activation"], str)
            or value["output_activation"] not in {"probabilities", "logits"}
            or not isinstance(value["layout"], str)
            or value["layout"] not in {"NCHW", "NHWC"}
        ):
            raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        labels = value.get("labels", [])
        if not isinstance(labels, list) or len(labels) > cls._MAX_CLASSES or any(
            not isinstance(x, str) or len(x) > 512 for x in labels
        ):
            raise TensorRTRuntimeError("tensorrt_manifest_invalid")
        return value

    @classmethod
    def _model_directory(cls, model_path: Path) -> tuple[Path, dict[str, Any]]:
        if not isinstance(model_path, Path) or not model_path.is_absolute() or model_path.is_symlink():
            raise TensorRTRuntimeError("tensorrt_model_directory_invalid")
        try:
            root = model_path.resolve(strict=True)
            if not root.is_dir():
                raise TensorRTRuntimeError("tensorrt_model_directory_invalid")
            entries = tuple(root.iterdir())
            if len(entries) != 2 or any(item.is_symlink() or not item.is_file() for item in entries):
                raise TensorRTRuntimeError("tensorrt_model_layout_invalid")
            if {item.name for item in entries} != {"model.plan", "myagent-tensorrt-inference.json"}:
                raise TensorRTRuntimeError("tensorrt_model_layout_invalid")
            total = sum(item.stat().st_size for item in entries)
            if total > cls._MAX_ENGINE_BYTES + cls._MAX_MANIFEST_BYTES:
                raise TensorRTRuntimeError("tensorrt_model_too_large")
            engine = root / "model.plan"
            if engine.is_symlink() or not engine.is_file() or not 1 <= engine.stat().st_size <= cls._MAX_ENGINE_BYTES:
                raise TensorRTRuntimeError("tensorrt_engine_artifact_invalid")
            manifest = cls._manifest(root / "myagent-tensorrt-inference.json")
            return root, manifest
        except TensorRTRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise TensorRTRuntimeError("tensorrt_model_directory_invalid") from exc

    @staticmethod
    def _environment() -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": os.environ.get("HOME", "/tmp"),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES", "0"),
            "OMP_NUM_THREADS": "2",
            "MKL_NUM_THREADS": "2",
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

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        process = None
        try:
            if not self._host_supported():
                raise TensorRTRuntimeError("tensorrt_host_unsupported")
            interpreter = self._interpreter(executable) if isinstance(executable, Path) else None
            if interpreter is None:
                raise TensorRTRuntimeError("tensorrt_interpreter_invalid")
            process = await asyncio.create_subprocess_exec(
                str(interpreter), "-c", self._HEALTH_SCRIPT,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, cwd=str(interpreter.parent),
                env=self._environment(), start_new_session=True,
            )
            await asyncio.wait_for(process.wait(), timeout=10.0)
            if process.returncode != 0:
                raise TensorRTRuntimeError("tensorrt_health_probe_failed")
        except TimeoutError:
            if process is not None:
                await self._terminate(process)
            return RuntimeInferenceHealth(self.runtime_id, False, False, "HEALTH_CHECK_TIMEOUT")
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError, TensorRTRuntimeError):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "HEALTH_CHECK_FAILED")
        return RuntimeInferenceHealth(self.runtime_id, True, True, "RUNTIME_HEALTHY_MODEL_NOT_PROBED")

    async def classify_image(
        self,
        *,
        executable: Path,
        model_path: Path,
        image_bytes: bytes,
        top_k: int = 5,
        timeout_seconds: float = 300.0,
    ) -> dict[str, Any]:
        if not isinstance(image_bytes, bytes) or not 1 <= len(image_bytes) <= self._MAX_IMAGE_BYTES:
            raise TensorRTRuntimeError("tensorrt_image_invalid")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 100:
            raise TensorRTRuntimeError("tensorrt_top_k_invalid")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 600
            or not math.isfinite(float(timeout_seconds))
        ):
            raise TensorRTRuntimeError("tensorrt_deadline_invalid")
        if not self._host_supported():
            raise TensorRTRuntimeError("tensorrt_host_unsupported")
        interpreter = self._interpreter(executable)
        model, _ = self._model_directory(model_path)

        async with self._semaphore:
            with tempfile.TemporaryDirectory(prefix="myagent-tensorrt-") as temporary:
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
                    raise TensorRTRuntimeError("tensorrt_inference_timeout") from exc
                except asyncio.CancelledError:
                    if process is not None:
                        await self._terminate(process)
                    raise
                except (OSError, ValueError, asyncio.SubprocessError) as exc:
                    if process is not None:
                        await self._terminate(process)
                    raise TensorRTRuntimeError("tensorrt_process_start_failed") from exc
                if process.returncode != 0:
                    raise TensorRTRuntimeError("tensorrt_inference_failed")
                try:
                    if output_path.is_symlink() or not output_path.is_file() or output_path.stat().st_size > self._MAX_RESULT_BYTES:
                        raise TensorRTRuntimeError("tensorrt_response_invalid")
                    result = json.loads(output_path.read_text(encoding="utf-8"))
                except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                    raise TensorRTRuntimeError("tensorrt_response_invalid") from exc
                predictions = result.get("predictions") if isinstance(result, dict) else None
                class_count = result.get("class_count") if isinstance(result, dict) else None
                if (
                    not isinstance(predictions, list)
                    or not predictions
                    or len(predictions) > top_k
                    or isinstance(class_count, bool)
                    or not isinstance(class_count, int)
                    or not 1 <= class_count <= self._MAX_CLASSES
                ):
                    raise TensorRTRuntimeError("tensorrt_response_invalid")
                seen: set[int] = set()
                previous = 1.0
                for item in predictions:
                    if (
                        not isinstance(item, dict)
                        or isinstance(item.get("class_id"), bool)
                        or not isinstance(item.get("class_id"), int)
                        or not 0 <= item["class_id"] < class_count
                        or item["class_id"] in seen
                        or isinstance(item.get("score"), bool)
                        or not isinstance(item.get("score"), (int, float))
                        or not 0 <= item["score"] <= 1
                        or not math.isfinite(float(item["score"]))
                        or (
                            item.get("label") is not None
                            and not isinstance(item.get("label"), str)
                        )
                        or float(item["score"]) > previous
                    ):
                        raise TensorRTRuntimeError("tensorrt_response_invalid")
                    seen.add(item["class_id"])
                    previous = float(item["score"])
                return {
                    "status": "completed",
                    "task": "image_classification",
                    "runtime_id": self.runtime_id,
                    "predictions": predictions,
                    "class_count": class_count,
                    "generation_enabled": False,
                }

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise TensorRTRuntimeError("tensorrt_image_input_required")
