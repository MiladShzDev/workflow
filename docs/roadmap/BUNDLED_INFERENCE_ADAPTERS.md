## 2026-11-28 — MLX-LM managed provisioning path source validation PASS (operational smoke pending)

The existing `MlxLmManagedRuntimeInferenceAdapter` now has a dedicated managed provisioning path. The path is scoped to `mlx-lm` on `darwin/arm64/macos-arm64/metal`, using CPython and the exact upstream PyPI wheelhouse dependency closure. It reuses the existing consent, durable operation, managed installer and inactive Runtime Registry publication; it does not create an alternate Python environment outside the managed lifecycle. The adapter's model execution/readiness contract is unchanged.

Developer-reported local Backend validation on `main` at `3204ff1d8ab43659ed7b82484f85dc309a815aa0` passed 116 focused tests, targeted Ruff, compileall and root diff-check. Earlier Desktop focused tests passed 134 cases; analyzer output contained 86 info-level diagnostics and no warning/error diagnostics. This is source-level validation only. A real installed MLX-LM environment, compatible model load, Metal generation and model-backed inference remain unverified.

---

## 2026-11-27 — BentoML and Ray fixed local embeddings drivers (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The registry now contains 28 implemented drivers and two deferred declarations across the unchanged 30 runtime identities. BentoML and Ray each implement only `pytorch` + `embeddings` on Linux x86_64 CPU using an existing app-managed Python environment and a local approved TorchScript encoder directory (`model.pt`, `config.json`, `tokenizer.json`).

- BentoML runs a fixed MYAGENT-owned Service module from a private temporary directory and binds the service to loopback only. User service modules and BentoML model-store/remote references are not admitted.
- Ray starts a fresh local loopback cluster with one CPU and a bounded 100 MiB object store, then runs only a fixed MYAGENT-owned Actor. Remote clusters, user Actor/Worker code and dynamic runtime environments are not admitted.
- Both adapters serialize execution, validate model artifacts and inputs, bound output/deadline, disable CUDA, terminate their owned process groups, expose `embed_text()` and reject generic `generate()`. TorchScript files are executable artifacts and must be approved by the upstream trusted-artifact path before use.

SpeechBrain and ESPnet remain deferred because no safe fixed model/configuration path has been established that avoids their configuration-driven dynamic imports/model-class execution. Focused unit/registry tests, Ruff, compileall, root diff-check, Linux model-backed smoke and API/Desktop dispatch are pending. No Runtime/dependency/model acquisition is part of this Phase-I batch.

Official API references: [BentoML Services](https://docs.bentoml.com/en/latest/build-with-bentoml/services.html), [Ray Actors](https://docs.ray.io/en/latest/ray-core/actors.html), [Ray init](https://docs.ray.io/en/latest/ray-core/api/doc/ray.init.html).

---

## 2026-11-27 — Triton ONNX embeddings driver (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Implemented `TritonManagedInferenceAdapter` for the narrow `onnx` + `embeddings` contract on `linux/x86_64/generic/cpu`. It accepts a single local `model.onnx` file, requires the installed Triton server binary and ONNX Runtime backend, builds a temporary repository itself, starts the single-model repository in static `--model-control-mode=none` over HTTP loopback, validates the model configuration and masked-pools `last_hidden_state`. Input is limited to bounded `input_ids` and `attention_mask`; custom/user repositories and `config.pbtxt`, Python/custom backends, external network endpoints, GPU, and generic `generate()` are not admitted. The model is expected to be app-approved before it reaches the adapter; provenance is not re-verified here. Local unit tests, Ruff, compileall and diff-check are pending, as are Linux model-backed smoke and API/Desktop task dispatch. Registry: 28 implemented / 2 deferred.

Official API references: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_repository.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_configuration.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/backend/docs/python_based_backends.html.

Remaining deferred: SpeechBrain and ESPnet model/config loading can introduce dynamic import/class execution. BentoML and Ray are now implemented only through fixed MYAGENT-owned TorchScript embeddings entrypoints; arbitrary user Services, Actors and Workers remain unsupported.

---

## 2026-11-27 — TensorRT static-engine CUDA image-classification driver (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a deliberately narrow TensorRT driver for one prebuilt local engine plan and one static image input/output contract on Linux x86_64 CUDA. It uses TensorRT named tensor I/O and `execute_async_v3`, PyTorch-owned CUDA buffers, a fixed child entrypoint, and explicit preprocessing/output metadata. It does not build engines, load custom plugin libraries, execute arbitrary workflows, or claim text generation/object detection. Dynamic shapes and multi-input/multi-output engines fail closed. The serialized plan is executable content: the caller must supply only an engine that has already passed the app's trusted model-artifact approval path. The adapter itself does not verify signatures/provenance. Developer-reported macOS source validation passed: 48 focused adapter/registry tests, targeted Ruff, targeted compileall and root `git diff --check`. API/Desktop dispatch and real CUDA model smoke remain pending. Official API: https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/python-api-docs.html.

The registry now contains 25 source-specific drivers and 5 fail-closed declarations across the unchanged 30 identities. Remaining declarations: SpeechBrain, ESPnet, Triton Inference Server, BentoML and Ray. ComfyUI now supports a narrowly scoped local `.safetensors` text-to-image path on Linux x86_64 CUDA using only fixed built-in core nodes; no caller workflow or external custom node is loaded. Its task-specific entrypoint is `generate_image()` and generic `generate()` remains unsupported. Local validation and real model-backed CUDA smoke are pending.

---

## 2026-11-27 — NeMo Speech local CPU ASR adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added `NemoSpeechManagedInferenceAdapter` for the exact `nemo` + `automatic_speech_recognition` contract on `linux/x86_64/generic/cpu`. It requires an existing app-managed Python venv with NeMo Speech and PyTorch, one local `.nemo` archive with root/nested `model_config.yaml` and `model_weights.ckpt` members, and one local 16 kHz mono uncompressed PCM WAV input. The adapter validates the archive member table without extracting it, rejects absolute/traversal paths, symlinks, hardlinks, special files and excessive archive/file sizes, and validates WAV channel/rate/sample-width/duration before dispatch. The fixed child entrypoint uses `nemo.collections.asr.models.ASRModel.restore_from(restore_path=..., map_location='cpu')`, `eval()` and `transcribe(audio=[...], batch_size=1)`. CUDA is disabled, Hugging Face/Transformers offline flags are set, and execution is serialized with bounded output/deadline and process-group cleanup on cancellation. Health checks prove imports and CPU-only device selection, not model readiness. No model download, package installation, TTS, speaker recognition, generic text generation, GPU, macOS/Windows/ARM, training or runtime provisioning is included. Focused local unittest, Ruff, compileall and diff-check are pending; model-specific Linux CPU ASR smoke remains unverified.

Official API references: https://docs.nvidia.com/nemo/speech/nightly/asr/inference.html and https://docs.nvidia.com/nemo/speech/nightly/core/api.html.

Follow-up commits: NeMo catalog format `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`; registry metadata and import-order corrections `acbf920097901b927dcd8b68fec50d19f258b4a2`, `aa35330a4ea5e6ec7758fff5e09996e044177467`; regression assertions and dispatch coverage `00b9fc4b6acd24b5d639f5b3207ea8e997f625f3`, `d039764d187890a21b5b0ef6641574049b9cf1ad`, `8df4ad76e9441196664167a857ec247c04137a37`; source hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8`, `de74dff450d68fe7cd0552cbd6f3e18f3d03377e`, `c1cd2f3e6689ac202bcaccaec8795f3495e664ae`, `20648774b0077220029129a587eac7f92ec9ca88`.

The registry now contains 23 implemented source-specific drivers and 7 fail-closed declarations across 30 identities.

## 2026-11-27 — PaddlePaddle combined-model image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddlePaddleManagedInferenceAdapter` for the official Paddle Inference combined-model layout on `linux/x86_64/generic/cpu`. The supported slice is deliberately narrow: local `inference.pdmodel` + `inference.pdiparams` plus `myagent-paddle-inference.json`, with an explicit image input/output name, NCHW dimensions, RGB/BGR preprocessing, mean/std/scale, output activation and optional labels. It uses the documented `paddle.inference.Config` / `create_predictor` / tensor-handle flow, leaves GPU disabled, applies a bounded CPU thread count and returns finite top-k classification scores. Model traversal, symlinks, file count/aggregate size, manifest schema, image bytes/pixel count, output size, deadline and concurrency are bounded; the child process is offline, isolated and cancellation-safe. Generic text generation, detection, training, GPU, macOS/Windows and arbitrary Paddle dynamic-graph loading remain unsupported and fail closed. No package/model acquisition or installation is performed. Registry inventory is now 22 implemented drivers and 8 deferred declarations across the unchanged 30 catalog identities. Developer-reported validation: 34/34 focused tests PASS, compileall PASS and git diff --check PASS. Initial Ruff reported SIM113, corrected with enumerate() in commit 5a158a6ff11792b555ad49f213167fdacbe23057; targeted Ruff rerun passed. Developer-reported final validation: 34/34 focused tests passed, Ruff passed, compileall passed and git diff --check passed. Real Linux CPU model-backed classification, model/preprocessing compatibility, dependency availability, Desktop integration and operational acceptance remain unverified.

Official API basis: https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/Config/ModelConfig.html, https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/create_predictor.html and https://paddle-inference-docs.readthedocs.io/en/master/quick_start/python_demo.html.

Source commits: adapter `f9f6b65928e81d6c8074ebe62015124bcbdc3c7b`, registry `184f1c7b33d3a1ebdb797f9d3f8305f56f84cf6f`, tests `0ba2129c83fb30fecf42d132ecc178ecd3c37803`, source hardening `44dc7d9ab2e35a92886dadadedcb982a073632e3` and `af13adf3dfc8c1a95dc0916a5b05d8554ea80904`, catalog regression `aeae7a13a9bcb777e76acc334386711e22c9ea15`.

## 2026-11-27 — PaddleNLP local text-embeddings adapter (FOCUSED SOURCE VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddleNlpManagedInferenceAdapter` for local PaddleNLP `paddle` model artifacts and the `embeddings` task on the exact `linux/x86_64/generic/cpu` target. It uses the documented PaddleNLP `AutoTokenizer` / `AutoModel` local-directory APIs, requires `model_config.json`, `model_state.pdparams`, `tokenizer_config.json` and at least one local tokenizer vocabulary asset, forces Paddle CPU execution, performs attention-mask mean pooling, and returns a finite bounded vector. Model metadata, tokenizer/model files, aggregate directory size, file count and symlink traversal are preflighted. Execution is offline, isolated in an app-managed Python venv subprocess, serialized, output/deadline bounded and cancellation-safe. Generation-only options are rejected rather than being represented as embedding controls. Health checks verify imports and CPU device selection only; they do not establish model readiness. No package/model acquisition, dependency installation, model conversion, GPU target or training support is included. The 30-entry catalog now has 21 implemented drivers and 9 fail-closed declarations. Developer-reported macOS validation passed: 30/30 bundled-adapter tests, targeted Ruff and targeted compileall. Repository diff-check was not reported; real Linux model-backed embedding and vector-quality smoke remain unverified.

Official API basis: https://paddlenlp.readthedocs.io/en/stable/_modules/paddlenlp/transformers/auto/modeling.html and https://paddlenlp.readthedocs.io/en/stable/source/paddlenlp.transformers.auto.tokenizer.html.

## 2026-11-27 — PyTorch TorchScript BERT-style embeddings adapter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a narrow PyTorch text-embedding driver for local TorchScript BERT-style encoders on macOS arm64 CPU. It requires an existing app-managed Python environment with PyTorch and Tokenizers, plus local `model.pt` (TorchScript archive), `config.json` and `tokenizer.json`. Preflight bounds model/config/tokenizer size and file count, rejects symlinks, validates JSON metadata and checks the TorchScript ZIP structure. Execution loads only with `torch.jit.load(..., map_location="cpu")`, requires a fixed two- or three-tensor forward signature (input IDs, attention mask, optional token types), uses `torch.inference_mode()`, forces CPU execution, and returns finite float rank-2 pooled or rank-3 attention-mask mean-pooled embeddings. Generation-only controls and unsupported graph signatures fail closed. The exact target is `darwin/arm64/macos-arm64/cpu`; no GPU/MPS, Linux, Windows, state-dict/pickle, generic PyTorch or training support is claimed. The unchanged 30-entry registry now has 19 implemented drivers and 11 fail-closed declarations. Local unittest, Ruff, compileall and root diff-check are pending. Real TorchScript model-backed embedding, tokenizer/model compatibility, vector quality, dependency provisioning, Desktop integration and operational acceptance remain open.

Official API basis: `torch.jit.load` supports loading a ScriptModule with explicit CPU `map_location`; `torch.inference_mode()` is used for inference. PyTorch's official installation guidance supports macOS and Apple Silicon arm64 packages. References: https://pytorch.org/get-started/locally/ and https://docs.pytorch.org/docs/stable/generated/torch.load.html (weights-only deserialization guidance; this adapter does not use `torch.load`).

## 2026-11-27 — TensorFlow Lite BERT-style embeddings adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a narrow TensorFlow Lite text-embedding driver for local BERT-style TFLite encoders on macOS arm64 CPU. It requires an existing app-managed Python environment with TensorFlow and Tokenizers, plus local root-level `model.tflite`, `config.json` and `tokenizer.json`. The model must be a TFLite FlatBuffer (`TFL3`) with static rank-2 token inputs named for input IDs, attention mask and optionally token types; input tensors must be int32/int64, and the selected output must be a finite float rank-2 pooled vector or rank-3 token representation. Rank-3 outputs are attention-mask mean pooled. Dynamic sequence shapes, unsupported input names/dtypes, quantized outputs, and unsupported generation-only controls fail closed. The interpreter is invoked with an explicit CPU-only environment, bounded thread count, serialized execution, offline process isolation and deadline/output/model limits. Health probing checks TensorFlow/Tokenizers imports and CPU device availability, not model readiness. The exact target is `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, SavedModel, generic TFLite, vision/audio or text-generation support is claimed. The unchanged 30-entry registry now has 18 implemented drivers and 12 fail-closed declarations. Developer-reported focused local validation passed: 34/34 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real model-backed embedding, tokenizer/model compatibility, vector quality, dependency provisioning, Desktop integration and operational acceptance remain open.

Official API basis: TensorFlow Lite Python Interpreter (`allocate_tensors`, input/output details, `invoke`, `get_tensor`): https://www.tensorflow.org/api_docs/python/tf/lite/Interpreter. TensorFlow 2.21.0 publishes macOS arm64 CPU wheels for CPython 3.10–3.13: https://pypi.org/project/tensorflow/2.21.0/.

## 2026-11-27 — MediaPipe TextEmbedder TFLite CPU adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a source-specific MediaPipe TextEmbedder adapter for local TFLite text embeddings on macOS arm64 CPU. It requires an existing app-managed Python venv with MediaPipe Tasks and a local root-level `model.tflite` artifact (or a selected `.tflite` file). The adapter explicitly selects MediaPipe's CPU delegate, calls the documented `TextEmbedder.create_from_options()` / `embed()` API, returns the first floating-point embedding, validates the TFLite FlatBuffer identifier and finite bounded output, runs offline, serializes inference, and bounds prompt/model/output/deadline. It rejects non-default generation-only controls rather than implying that token/thread/context options apply to embeddings. The declared target is only `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, image/audio, object detection or generic TFLite execution is claimed. Health checks verify imports and CPU delegate availability, not model readiness. The registry now has 17 implemented drivers and 13 fail-closed declarations across the unchanged 30-entry catalog. Model metadata/tokenizer compatibility and real embedding quality require a model-backed smoke test. No package, model or Runtime is downloaded or installed. Developer-reported macOS focused validation passed: 35/35 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real model-backed TFLite embedding, model/tokenizer compatibility, embedding quality, provisioning, Desktop integration and operational acceptance remain unverified.

Official API basis: https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python, https://developers.google.com/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder and https://developers.google.com/edge/api/mediapipe/python/mp/tasks/BaseOptions. MediaPipe's Python Tasks setup guide lists macOS Apple Silicon support and Python 3.9–3.14: https://developers.google.com/edge/mediapipe/solutions/setup_python.

## 2026-11-27 — ONNX Runtime CPU embeddings driver (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `OnnxRuntimeManagedInferenceAdapter` for local BERT-style ONNX text embeddings on Linux x86_64 CPU only. The driver requires an existing app-managed Python venv with ONNX Runtime, NumPy and Hugging Face Tokenizers, plus root-level `model.onnx`, `tokenizer.json` and `config.json`. It uses an explicit CPUExecutionProvider and admits only rank-2 int64 token inputs with a rank-3 float hidden-state output; attention-mask mean pooling produces the embedding vector. Offline execution, bounded model/prompt/token/output/deadline limits, serialized inference and process-group cancellation cleanup are enforced. Health probing checks imports and CPU provider availability, not model readiness.

The adapter supports `embeddings` and the normalized `feature_extraction` metadata alias, accepts the managed dispatch's common bounded options and rejects nonzero GPU layers. It does not claim arbitrary ONNX graph execution, text generation, vision/audio tasks, GPU, Windows/macOS, model conversion, package/model acquisition or Runtime provisioning. Model-specific graph compatibility and real embedding smoke remain acceptance gates. The registry now contains 16 implemented adapters and 14 fail-closed declarations across the unchanged 30-entry catalog. Developer-reported macOS focused validation PASS: 38/38 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real Linux model-backed embedding smoke and embedding quality remain pending; no operational acceptance is claimed. Official references: https://onnxruntime.ai/docs/api/python/api_summary and https://huggingface.co/docs/tokenizers/main/api/encoding.

---

## 2026-11-27 — ExecuTorch local PTE LLM-runner driver (LOCAL VALIDATION PENDING)

Added and registered `ExecuTorchManagedRuntimeInferenceAdapter` for the exact `executorch` + `text_generation` contract on Linux x86_64 CPU. It uses the upstream ExecuTorch Python LLM Runner bindings (`MultimodalRunner`, `GenerationConfig`, `make_text_input`) from an already-provisioned app-managed Python virtual environment, and accepts only a local root-level `model.pte` plus exactly one root-level `tokenizer.json` or `tokenizer.model`. The fixed entrypoint uses the documented text-input `generate_text` API, disables echo, runs offline, bounds prompt/output/deadline/model traversal and serializes execution; owned process groups are terminated and reaped on timeout/cancellation. Health probing verifies runner binding imports only and does not claim model readiness. The LLM Runner Python/C++ APIs are experimental upstream; `.pte` export, tokenizer compatibility, delegate/operator closure and model-specific CPU compatibility must be established by the model package and real smoke. This slice does not build a C++ runner, export/convert models, install Python bindings, acquire models or provision a Runtime. No macOS, Windows, ARM, GPU or accelerator target is claimed. Focused local unittest, Ruff and compileall validation are pending; no PASS is claimed. Official API references: https://github.com/pytorch/executorch/blob/main/extension/llm/runner/README.md and https://docs.pytorch.org/executorch/stable/llm/run-with-c-plus-plus.html.

---

## 2026-11-27 — DeepSpeed Phase-I single-GPU CUDA adapter (LOCAL VALIDATION PENDING)

Added and registered DeepSpeedManagedRuntimeInferenceAdapter for local Safetensors text generation on Linux x86_64 CUDA. The driver uses an app-managed Python venv, the existing offline Transformers loading path, and DeepSpeed init_inference with tensor parallel size 1 and kernel injection. It is intentionally limited to GPT-2, GPT-Neo and GPT-J causal-LM architecture identifiers documented for DeepSpeed kernel injection; unsupported architectures fail closed. It requires local config.json, tokenizer.json and one Safetensors file or a validated sharded Safetensors index, disables remote model code and network-backed model resolution, caps prompt length at 8192 tokens and requires prompt plus requested output to fit the model context window; generation/output/deadline/concurrency remain bounded, and reaps its owned subprocess group on timeout/cancellation. Health probing verifies DeepSpeed/Transformers/Accelerate/PyTorch imports and CUDA device availability only; it does not claim model readiness. The catalog retains all 30 identities and adds Safetensors to DeepSpeed's declared format metadata. No package, model or Runtime provisioning is included. No CPU, macOS, Windows, ARM, multi-GPU, training or non-GPT-2-family support is claimed. Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. Upstream API references: https://www.deepspeed.ai/tutorials/inference-tutorial/ and https://deepspeed.readthedocs.io/en/stable/inference-init.html.

---
## 2026-11-27 — TensorRT-LLM Phase-I offline CUDA adapter (LOCAL VALIDATION PENDING)

Added and registered `TensorRtLlmManagedRuntimeInferenceAdapter` for local safetensors text generation on Linux x86_64 CUDA. It uses the current TensorRT-LLM Python `LLM` / `SamplingParams` API with the PyTorch backend, because the upstream 1.2 release removed the legacy TensorRT execution backend. The driver requires an app-managed Python venv and root-level `config.json`, `tokenizer.json`, and either one `model.safetensors` file or a validated sharded safetensors index. It pins model/tokenizer paths locally, sets `trust_remote_code=False`, forces offline Hugging Face behavior, disables TensorRT-LLM usage telemetry, caps prompt length at 8192 tokens and requires prompt plus requested output to fit the model context window; generation/output/deadline/concurrency remain bounded and terminates the owned process group on timeout/cancellation. Health probing checks package imports and CUDA availability only; it does not claim model readiness. No package installation, model download, engine build, HTTP serving or Runtime provisioning is included. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. The Backend declaration and Desktop catalog format metadata now both expose `safetensors` rather than the removed legacy `tensorrt` checkpoint format; the 30 catalog identities and UI layout remain unchanged. Focused adapter and registry tests are authored; developer-local unittest, Ruff and compileall are pending, so no PASS is claimed. Upstream API references: https://nvidia.github.io/TensorRT-LLM/llm-api/ and https://nvidia.github.io/TensorRT-LLM/examples/llm_inference.html; release migration: https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/release-notes.md.


## 2026-11-27 — SGLang offline CUDA source-specific adapter (LOCAL VALIDATION PENDING)

Added and registered `SglangManagedRuntimeInferenceAdapter` for offline local safetensors text generation on Linux x86_64 CUDA only. It requires an app-managed Python venv, root-level config/tokenizer artifacts and a single safetensors file or validated sharded safetensors index. The fixed subprocess entrypoint uses the documented SGLang offline `sglang.Engine` API, disables remote model code, pins model/tokenizer to the local directory, and bounds prompt, generation, static GPU-memory fraction, output, deadline and concurrency. Health probing checks SGLang/PyTorch imports and CUDA availability without claiming model readiness. Timeout/cancellation terminates and reaps the owned process group. No HTTP server, package installation, model download or Runtime provisioning is included. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. Focused tests are authored; developer-local unittest, Ruff and compileall are pending. Official API references: https://github.com/sgl-project/sglang/blob/main/docs/docs/basic_usage/offline_engine_api.mdx and https://github.com/sgl-project/sglang/blob/main/docs/docs/basic_usage/sampling_params.mdx.
## 2026-11-27 — vLLM CUDA source-specific adapter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added and registered VllmManagedRuntimeInferenceAdapter for local safetensors text generation on Linux x86_64 CUDA only. It requires an app-managed Python venv, config.json, tokenizer.json and either a root-level model.safetensors or a validated root-level sharded safetensors index. The offline entrypoint uses the documented vLLM LLM and SamplingParams APIs, pins tokenizer/model to the local path, sets trust_remote_code=False, load_format="safetensors" and generation_config="vllm", and bounds prompt, token count, sampling, GPU memory utilization, output bytes and execution deadline. The health probe verifies vLLM/PyTorch imports and CUDA availability but does not claim model readiness. Timeout/cancellation terminates the owned process group. It does not serve HTTP, download models, install packages or provision a Runtime. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. Focused adapter/registry tests are authored; local unittest, Ruff and compileall are pending. The adapter preserves an explicitly empty CUDA_VISIBLE_DEVICES mask and maps timeout failures into the shared deadline taxonomy. Upstream API references: https://docs.vllm.ai/en/stable/examples/basic/offline_inference/, https://docs.vllm.ai/en/stable/getting_started/quickstart/ and https://docs.vllm.ai/en/stable/configuration/engine_args/.

## Transformers managed-environment dependency

The managed environment must include Accelerate because the model-loading entrypoint uses low_cpu_mem_usage=True; the health probe verifies that import. Focused local validation passed: 25/25 tests, Ruff clean and compileall clean. Model-backed inference remains unverified.

## 2026-11-27 — Transformers CPU source-specific adapter (FOCUSED LOCAL VALIDATION PASS)

Added and registered TransformersManagedRuntimeInferenceAdapter for local safetensors causal-LM text generation on Linux x86_64 CPU only. It requires an app-managed Python venv, config.json, tokenizer.json and either one root-level model.safetensors or a root-level model.safetensors.index.json whose shard references are validated. It uses the upstream AutoTokenizer / AutoModelForCausalLM.from_pretrained API with local_files_only=True, trust_remote_code=False and use_safetensors=True; pickle weights and symlinked model artifacts are rejected. Generation is CPU-only, offline, serialized and bounded by input/output/deadline controls with process-group cleanup. No other Transformers tasks, host targets, package installation or model acquisition are claimed. Focused developer-local validation passed: 25/25 tests, targeted Ruff clean and targeted compileall without diagnostics. Upstream API references: https://huggingface.co/docs/transformers/en/model_doc/auto and https://huggingface.co/docs/transformers/en/models.

## 2026-11-27 — MLC-LLM focused source validation PASS

Developer-local focused validation passed: 23/23 adapter and registry unittest cases, targeted Ruff (All checks passed!) and targeted compileall (no diagnostics). This validates the source-specific adapter and registry contract only; real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain open. The adapter remains limited to precompiled MLC models on Linux x86_64 CPU. No provisioning or model acquisition is included.

## 2026-11-27 — MLC-LLM focused source validation PASS

Developer-local focused validation passed: 23/23 adapter and registry unittest cases, targeted Ruff (`All checks passed!`) and targeted compileall (no diagnostics). This validates the source-specific adapter and registry contract only; real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain open. The adapter remains limited to precompiled MLC models on Linux x86_64 CPU. No provisioning or model acquisition is included.

# Phase I — Adapter Implementation / Phase II — Runtime Acquisition

**Current focus:** Phase I — Adapter Implementation.  
**Governing decision:** [ADR-123](../architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).

Phase I is strictly the inference-adapter layer: shared registry/lifecycle, source-specific drivers, verified task/format/host support, health/readiness, deadlines, cancellation, failure taxonomy and source-specific tests. No Runtime download, extraction, installation, environment provisioning, dependency installation, activation or rollback is part of Phase I.

Phase II owns official-source resolution, candidate review/consent, artifact verification, dependency closure, managed provisioning/installation, Registry publication, activation, health/capability probes and rollback/recovery. Existing acquisition code is preserved as Phase-II infrastructure and must not be called from Phase-I adapter registration or dispatch.

**Main-branch status (2026-11-27):** 30 identities are registered. Sixteen have source-specific inference drivers (`llama.cpp-cli`, `ollama`, `whisper.cpp`, `faster-whisper`, `mlx-lm`, `openvino`, `onnxruntime`, `onnxruntime-genai`, `piper`, `mlc-llm`, `transformers`, `vllm`, `sglang`, `tensorrt-llm`, `deepspeed`, `executorch`); 14 remain fail-closed declarations. Their descriptor state is `adapter_state=deferred`, reason `source_specific_inference_driver_not_implemented`, compatibility state `adapter_not_implemented`, and failure code `ADAPTER_NOT_IMPLEMENTED`. No unsupported task, format or host target is inferred. This does not claim Phase I complete.

The Faster-Whisper non-venv interpreter regression and Ruff findings were corrected on `main`; developer-local focused validation subsequently passed (20 tests: 19 passed, one opt-in real-model smoke skipped; targeted Ruff clean). Real model transcription remains unverified. The 30-entry Desktop catalog, cards and UI are outside this scope and remain unchanged.

## 2026-11-27 — MLC-LLM precompiled CPU source-specific driver (FOCUSED LOCAL VALIDATION PASS)

Added and registered `MlcLlmManagedRuntimeInferenceAdapter` for `mlc` + `text_generation` on Linux x86_64 CPU only. It requires an app-managed Python venv, root-level `mlc-chat-config.json` and exactly one root-level precompiled `.so` model library; the adapter passes the explicit library to `MLCEngine` and sets `device="cpu"` so Phase-I dispatch does not invoke MLC model compilation or model acquisition. The driver runs offline, bounds prompt/options/output/deadline, serializes generation, and terminates its owned process group on timeout/cancellation. It does not download a model, compile a model library, install a package or provision a Runtime. No macOS/Windows/ARM/GPU target is claimed. Focused adapter/registry validation passed locally: 23/23 tests, targeted Ruff clean and targeted compileall without diagnostics. This is not real model-backed inference or operational acceptance. Upstream API references: https://llm.mlc.ai/docs/deploy/python_engine.html and https://llm.mlc.ai/docs/install/mlc_llm.html.

## 2026-11-27 — Piper TTS source-specific driver (FOCUSED LOCAL VALIDATION PASS)

Added and registered `PiperManagedRuntimeInferenceAdapter` for the exact `onnx` + `text_to_speech` contract on Linux x86_64 CPU, based on the upstream desktop Linux amd64 CLI distribution and documented stdin / `--model` / `--output_file` interface. The adapter requires an existing executable, a local ONNX voice and adjacent `.onnx.json` config; validates bounded text, speaker ID, WAV output and deadline; serializes synthesis; and terminates its owned process group on timeout/cancellation. It does not download voices, install packages or provision a Runtime. No macOS, Windows, ARM desktop or accelerator support is claimed. Developer-local focused validation passed: 20/20 unittest cases, targeted Ruff clean and targeted compileall without diagnostics. This does not validate real model-backed synthesis or operational readiness. Upstream CLI reference: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md.

---

## 2026-11-27 — ONNX Runtime GenAI source-specific driver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added and registered `onnxruntime-genai` as a text-generation adapter using the upstream Python GenAI API inside an app-managed Python virtual environment. The driver accepts the dedicated `onnx-genai` format only, validates `genai_config.json` + `model.onnx` + `tokenizer.json` model artifacts, runs offline, bounds inputs/output/deadline, serializes generation and reaps its child process group on timeout/cancellation. The only declared host target is macOS arm64 / `macos-arm64` / CPU, matching the upstream macOS ARM64 wheel availability. The API remains preview and the driver is not considered operationally accepted until local source tests and real model-backed smoke are complete.

No generic ONNX graph support, vision/audio tasks, Windows/Linux, CUDA, DirectML, Metal, package acquisition, installation or model download is included. Source commits: `d7f39cfdaba9bc7e1591c9aa34fd3faee9b8f2e5`, `ec896b055bbc698e9e6d0fe58feafcff65a27f86`, `1af5852e0e74c98c522b97bd274310b993c3eacb`, `588bc950ee59cb0003fd8b30da4627080bcb129d` (duplicate-declaration correction). Test commits: `0984beebea8c4d5165502ddf5ca40a551751f10c`, `b731ec5e9f26e5ac5728053367ae188dca9c99e1`. Local unittest, Ruff, compileall and real model-backed smoke are pending.

## 2026-11-27 — Phase-I registry admission hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
## 2026-11-27 — ONNX Runtime GenAI model-root validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The ONNX Runtime GenAI preflight now requires all three artifacts at the model-directory root and parses `genai_config.json` and `tokenizer.json` as JSON objects with respective 4 MiB and 64 MiB read limits. Nested artifacts no longer satisfy the model contract. Added regressions for nested-only files, malformed/non-object metadata and oversized configuration. Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`; test commits: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`. Local unittest, Ruff and compileall remain pending; no PASS is claimed.


Hardened `ManagedRuntimeInferenceAdapterRegistry.register()` so invalid or contradictory adapter metadata is rejected before registration. The registry now requires an actual boolean implementation state, normalized unique tuple declarations for capabilities/formats/tasks, and a stable deferred reason for non-executable declarations. Deferred declarations cannot expose supported formats, tasks or host targets; implemented adapters cannot carry a deferred reason. Added focused regression cases for invalid booleans, missing/malformed reasons, malformed capability tuples and deferred declarations that advertise support.

This is a structural registry-contract hardening slice. The four pre-existing drivers and 24 remaining fail-closed declarations are unchanged; ONNX Runtime GenAI is added as the sixth implemented driver. No acquisition, installation, Desktop UI or catalog change is included. Local unittest, Ruff and compileall validation are pending; no PASS is claimed.

## 2026-11-27 — OpenVINO PyPI pinned wheel metadata resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a read-only resolver for the OpenVINO GenAI PyPI distribution on macOS arm64 CPU. It resolves the exact release set openvino==2026.4.1, openvino-genai==2026.4.1.0 and openvino-tokenizers==2026.4.1.0 for CPython 3.11–3.14, validates exact wheel tags and PyPI/file-host metadata, and records size/SHA-256 claims. PyPI publisher metadata is not a MYAGENT trust statement; the resolver never downloads or installs packages and always returns installable=false and dependency_closure_complete=false. Full dependency closure, verified acquisition, isolated venv provisioning, UMRP candidate/consent/install integration, activation, Desktop workflow and real model smoke remain open. Focused local validation is pending. Official basis: OpenVINO 2026 PyPI install docs (macOS CPU-only) and PyPI release files for OpenVINO, GenAI and Tokenizers.

---

## 2026-11-27 — OpenVINO GenAI CPU driver source slice (LOCAL VALIDATION PENDING)

Added and registered OpenVinoManagedRuntimeInferenceAdapter for OpenVINO GenAI text generation on the exact darwin/arm64/macos-arm64/cpu host target. The driver requires an app-managed Python venv and a converted model directory containing config.json, OpenVINO IR XML and weights; rejects symlinks and bounds model file count/size. It invokes a fixed openvino_genai.LLMPipeline entrypoint and extracts the current DecodedResults.texts output without a shell, runs offline with bounded prompt/token/output/deadline handling and process-group cleanup, and serializes inference. Its device inventory reads Core.available_devices from the installed OpenVINO plugins and only enables CPU on this macOS target. Generic ONNX graph execution, macOS GPU/NPU, package provisioning, model conversion, Desktop installation and real model smoke are not included.

Official constraints: OpenVINO's PyPI Python distribution supports macOS x86_64/arm64 but macOS inference is CPU-only; GenAI text generation uses LLMPipeline. References: https://docs.openvino.ai/2026/get-started/install-openvino/install-openvino-pip.html and https://docs.openvino.ai/2026/openvino-workflow-generative/inference-with-genai.html.

Source commits: 03c241597658523c55de463df82a420a45b9dd92, 32556f5a01cf2c81407e7f9d7fc00694b493a50a, afd19c1e9e821774104556f94f9bafdf75711dbd, 23e0e5f7468cb747a2fdf0deac9d8d2b99ce5ebb, 1ff3ab0d7b2706fb6569838aa858b2a8b9d549dd, 8b1dfc8ffac4b0fb377cde059d3e59858559bba9, 7bd6bc0a358b6681bd725e7f3de27ddf181d37b1, 67add27b0a587f94c90a146dddefc8906e5461b7, dbfb5deecc39e9964d6be30786941471ef574a49, 08a708af4a15a114be9610ec06e1aaa91c131984, 6727c7cfca2775f3fa6d38d43c972d2872ca2158, 58139afdcab2bbe20f44cb0e687b1623240ae0c3, 19a50b6e98a419aa6cf95e3b973367905a7f9b18, abf677ac19c3c537a374e1704186f533f4d1b194 and 84923905e1e81893ccd452e162748b1fb3bc24f2 and 2c45647b73cbf6852bbd3bd682e26ccc2d150584. Local tests, Ruff and compileall are pending; managed OpenVINO model inventory/provisioning, Desktop installation and real model smoke remain separate gates. See docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — MLX-LM isolated Apple-Silicon driver source slice (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

Implemented and registered `MlxLmManagedRuntimeInferenceAdapter` for the exact `mlx` + `text_generation` contract on `darwin/arm64/macos-arm64/metal`. It requires a Python virtual environment marker, disables user-site and Hugging Face network access, validates a managed model directory, executes a fixed `mlx_lm.load/generate` Python entrypoint without a shell, and bounds output, generation settings, managed model size/file count and deadline with process-group cleanup, and serializes generation to one in-flight process. Focused tests cover registry target selection, venv/model rejection, options, argv and response parsing; the bundled registry regression also now reflects the existing executable Whisper ASR driver.

This is the inference-driver source slice only. The isolated environment still needs to be provisioned through the managed install lifecycle, Desktop must expose the corresponding install/review path, and a real Apple-Silicon model generation smoke is required. Developer-local focused Backend validation passed: 13/13 tests, targeted Ruff clean and targeted compileall without diagnostics. Real package provisioning and model generation smoke remain pending; no operational acceptance is claimed.

---

## 2026-11-26 — Managed Whisper catalog acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The exact official `ggerganov/whisper.cpp` model detail is now classified as `whisper_cpp` only with pinned ASR task metadata. Root-level `ggml-*.bin` artifacts expose verified size/digest metadata; Desktop requires explicit selection of one file and submits it through the existing managed package task. Completed packages refresh the dedicated verified Whisper inventory. Local Backend/Dart validation and real transcription smoke remain pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — whisper.cpp Desktop ASR interaction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing Backend ASR route and Desktop service methods are now connected to a screen-level workflow. The Native Inference screen refreshes the verified Whisper model inventory, allows explicit model and local audio selection, gates dispatch on the exact active `whisper.cpp` Runtime, and renders transcript/error feedback. The panel only uses already-managed verified models; the later 2026-11-26 managed Whisper catalog acquisition handoff entry supersedes the earlier model-acquisition limitation. No alternate downloader, model store, Runtime installer or activation path was introduced.

Developer-local Flutter format, focused widget tests, analyzer and real model-backed transcription smoke remain pending. This closes only the source implementation of the Desktop interaction layer; it does not mark whisper.cpp operationally accepted.

---

## 2026-11-26 — Batch 2 first implementation slice: whisper.cpp ASR driver (INITIAL SOURCE STATE; SUPERSEDED BY LATER API/DESKTOP INTEGRATION)

Added a source-specific `WhisperCppManagedRuntimeInferenceAdapter` for the pinned upstream `ggml-org/whisper.cpp` source (`v1.9.5`, commit `d1be6fde11ac6e0407606b4e42fe72d34add8037` from the checked-in macOS build lock). It uses the official CLI's fixed `--model`, `--file`, `--output-json`, `--output-file`, `--no-prints`, `--threads` and `--language` contract; bounds audio/model/result sizes and execution deadline; validates the JSON transcription; and terminates/reaps its owned process on timeout or cancellation.

The only declared target is macOS arm64 CPU, matching the current checked-in build-lock target (macOS 15+). No Windows, Metal, CoreML, CUDA or other accelerator support is claimed. The driver accepts only a resolved GGML `.bin` model and WAV/MP3/FLAC/OGG audio. It does not download models or accept arbitrary CLI arguments.

**Initial integration boundary:** at the first driver-only commit, `execution_ready=False` deliberately kept Registry dispatch closed. The later ASR API and Desktop integration entries in this roadmap supersede that initial state. Runtime installation, Desktop model-acquisition handoff, local validation and real transcription smoke remain separate gates.

Source commits: `7d2b560f9488782bae472d14446d19a98a11c917`, `4477ef32f231d5b937dd904c02427c47efefa07b`, `fbf07f4426a70a046b8ea2d900f092f4901b49c3`, `ce2083ccdc44d95f08a8e02f13ff42a58bfa50e3`, `aaa1433d10b8174b4bb4b3fa06a4f1f71bdea572`, `fef1d58fa48af41a43726fd95ceef50c26709e48`, `a27509e274a706d34543372dc244c8d5fab9a458`, `7cb813d683039f66c563a91d7e893017a5a2b35b`, `a25cb31feff8d3d1cea49fca24ffd962f1dc0080`.

Official CLI contract reference: https://github.com/ggml-org/whisper.cpp/blob/master/examples/cli/README.md. Exact source pin and platform baseline: `desktop/macos/InferenceEngines/build-lock.json`.

**Validation:** pending developer-local macOS execution. No test, Ruff, compileall, installation, model-specific readiness or real ASR smoke PASS is claimed.

---

## 2026-11-26 — Batch 1 shared health/readiness, failure taxonomy and deadline/cancellation contract (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS)

The existing managed registry now has bounded adapter-owned health probes, explicit runtime-versus-model readiness, stable resolution/failure categories, and a shared 1–1800 second deadline helper. Generic managed inference accepts optional `timeout_seconds` (default 600; range 1–1800); managed Ollama accepts 1–600 seconds (default 600), matching its inference client limit. Deadline expiry maps to HTTP 504 / `DEADLINE_EXCEEDED`. Cancellation remains cancellation and is propagated to driver cleanup. llama.cpp now has a bounded `--version` health probe; Ollama health inspection probes only its existing owned loopback service and never starts it. An adapter without a health probe reports unknown/unready. A healthy runtime still reports model readiness as unknown until a model-specific probe is executed.

This closes the shared contract implementation and its focused source-level validation on macOS: 129 unittest tests, targeted Ruff, compileall and root `git diff --check` passed against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`. It does not claim model-specific readiness, real installed-runtime smoke, Windows execution, new host support, or completion of the 30-driver roadmap. Full command evidence is in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 first target: managed native Ollama driver (SOURCE COMMITTED; FOCUSED MACOS SOURCE VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The existing managed adapter registry now composes a source-specific `ollama` driver alongside `llama.cpp-cli`. The driver starts only the exact executable returned by the trusted active Runtime controller using fixed argv (`ollama serve`), a filtered environment, a dynamically selected loopback port and a bounded `/api/version` readiness probe. It owns the process group through Backend shutdown, bounds concurrent generation to two requests, and uses the existing local request cancellation path.

The new authenticated `POST /api/v1/native-inference/ollama/generate-managed` route requires the exact active Runtime ID `ollama`, an execution lease and an exact host-target match. The release composition selects its primary Runtime before startup with trusted `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the default remains `llama.cpp-cli`. Model identity is an Ollama model tag, not a filesystem path. The driver checks the local `/api/tags` inventory before generation, rejects cloud tags, and never invokes model pull. Only text generation is supported in this slice; vision and embeddings remain deferred.

Host gates follow official upstream documentation: macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). Metal is declared only for macOS arm64; CUDA, Vulkan and other GPU backends are not declared. Official references: https://github.com/ollama/ollama/blob/main/docs/macos.mdx and https://github.com/ollama/ollama/blob/main/docs/windows.mdx.

Runtime acquisition, model download, installation, activation/recovery provisioning and real inference smoke remain separate gates. This source batch does not download or install any executable, package, model or dependency. Focused developer-local macOS source validation passed: the earlier Ollama-specific suite recorded 156 tests PASS, and the Batch 1 regression suite also re-exercised the Ollama adapter/API tests as part of 129 tests PASS. Ruff, compileall and root diff-check passed on the Batch 1 source HEAD. Real installed-runtime inference smoke remains pending.

---

## 2026-11-26 — Declaration registry focused validation PASS

Developer-provided macOS validation against `ab3b2782575eca252369bd6cbbaf6275c13f100b` (`main`): 16 focused Backend unit tests passed; targeted Ruff passed; targeted compileall completed without diagnostics; the 30-entry Desktop runtime catalog parsed as valid JSON; repository-root `git diff --check` passed. This validates only registry/declaration semantics and catalog consistency. The 29 non-llama.cpp records remain fail-closed declarations, not executable drivers; Windows validation and real runtime inference are not established.

---

## Clarification — project metadata is not implemented capability (2026-11-26)

The deferred adapter declarations expose the catalog values as declared_formats and declared_tasks only. They do not populate supported_formats or supported_tasks, their supports() method returns false, and registry resolution remains unavailable. This is intentional: upstream catalog metadata is not evidence that a specific MYAGENT driver implements a task or accepts a model format. The remaining 25 projects remain declarations awaiting concrete drivers and source-specific tests; Ollama has a separate source-specific text-generation driver.

---

## 2026-11-26 — Batch 1 adapter declaration registry (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing ManagedRuntimeInferenceAdapterRegistry now registers one explicit app-owned adapter declaration for each of the 29 non-llama.cpp catalog projects, alongside the existing llama.cpp-cli adapter. The Desktop catalog maps those 29 project cards to stable managed runtime IDs. Registry descriptors expose source repository, declared formats/tasks, exact host targets and an explicit adapter execution state.

The remaining 25 declarations are deliberately NOT executable drivers: execution_ready is false, resolve() fails closed with ADAPTER_NOT_IMPLEMENTED, and direct generate() returns the same stable failure. Their descriptor state is adapter_state=deferred and deferred_reason=source_specific_inference_driver_not_implemented. Empty supported format/task declarations remain unsupported. No OS/architecture/ABI/backend target is claimed. No executable, library, package, model or dependency is downloaded or installed in Phase I.

Source commits: d5e9ba8695b2bcbaddb21cae05f078b8d74fd7f3; 188f458164e1425e631ac325b13476769d8be8db; 707e90e3d25e56d4de18d3ca8a0412be56eade80; 24a4d5a96a5507c9be54a983ae3855b0dc73ac3d; d67dd64db5cc200d5a429c9564793dec69ac0a70; bd45929b93a69bc17a1e0d99d072a3cb5383d2a2.

Validation: focused unittest, Ruff, compileall and root git diff --check are pending developer-local execution. This batch establishes explicit adapter declarations only; it does not complete native execution adapters or claim any new runtime is installable, compatible, installed, active or ready.

---

## 2026-11-26 — Batch 1 started: exact native host-target registry

Source implementation now adds a typed `RuntimeInferenceHostTarget` (OS, architecture, ABI, backend), validates adapter-declared target tuples during trusted registration, includes declared targets in adapter descriptors, and adds `resolve_for_host()` for exact model/task/host matching. Existing `resolve()` behavior and llama.cpp adapter registration remain backward-compatible. The existing llama.cpp adapter intentionally declares no new host tuple, so this slice does not infer Windows/macOS ABI/backend support.

Source commits: registry `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`; tests `4110678c6e0cde3492c77264ee20a5636c0d039d`; public exports `647036b3c10246712e1003b25108db585c2da025`.

**Validation:** developer-local macOS focused source validation PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b` (129 tests, targeted Ruff, compileall and root `git diff --check`). Batch 1 source validation is closed; real runtime smoke and Windows execution remain pending. No new runtime support beyond the implemented source drivers is claimed.

---
# Bundled Native Inference Adapters — Implementation Roadmap

**Target:** Windows + macOS; native local inference execution.
**Architecture:** ADR-121 and `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`.
**Current status (superseded by ADR-123):** the registry contains 30 identities; five have source-specific drivers (llama.cpp-cli, Ollama, whisper.cpp, MLX-LM and OpenVINO), while 25 remain fail-closed declarations. The shared lifecycle contract and initial driver slices exist. Phase I remains open for the remaining source-specific adapter classifications/drivers and per-host acceptance. No install or real-inference smoke is inferred from source registration.

## Baseline

- Desktop catalog: 30 upstream project identities.
- Existing managed inference adapter: `llama.cpp-cli` only.
- Remaining catalog entries without a registered adapter: 29.
- The catalog includes frameworks, serving/workflow/distributed systems and training tasks as well as inference runtimes. Those identities require an explicit local inference contract; training-only capability is not inference.
- Windows and macOS support must be established separately for each runtime and host target. Unsupported combinations remain unavailable.

## Batches

1. **Adapter contract and registry foundation:** evolve the existing `ManagedRuntimeInferenceAdapterRegistry` contract compatibly; add typed target/capability descriptors, stable failure codes, health/readiness and cancellation contracts; retain llama.cpp behavior.
2. **First approved source-specific targets:** implement Ollama, whisper.cpp, OpenVINO and MLX-LM using the exact constraints and acceptance gates in `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`; do not flatten their service, ASR, device/plugin or Apple-Silicon package models into one generic adapter.
3. **Remaining speech and media projects:** add ASR/TTS/image/video paths with task-specific bounded payload contracts.
4. **Accelerator runtimes:** add Metal/CUDA/TensorRT and other acceleration only with real host probes and official distribution evidence.
5. **Frameworks and local serving:** implement concrete locally owned inference execution where appropriate; do not claim training or distributed orchestration as inference support.
6. **Desktop integration and acceptance:** show truthful adapter/compatibility/install/active/ready states and connect the existing model compatibility, consent, install and activation lifecycle.

## Acceptance gates per adapter

- Exact upstream project and runtime identity; verified distribution and licensing.
- Declared Windows/macOS target support (OS, architecture, ABI, backend) backed by official source evidence.
- Model format and inference task compatibility enforced in code, not copied from catalog metadata.
- App-owned executable/library resolution; no arbitrary shell, command, URL or model metadata execution.
- Bounded input/output, deadline, concurrency, resource policy, cancellation and process cleanup.
- Health/readiness and structured error/reason codes.
- Unit/regression tests plus developer-local real runtime smoke on each claimed platform.
- Existing managed lifecycle preserved, including signed Manifest v2 and ADR-120 exact upstream candidate provenance, explicit consent, install, activation, rollback and generation verification.

## Current gate

Batch 1's source implementation and focused macOS source-level validation are complete. This does not establish Windows validation or a real installed-runtime smoke test. Next on the approved roadmap: Batch 2 source-specific targets (Ollama follow-through, whisper.cpp, OpenVINO and MLX-LM) under their official runtime constraints. GitHub Actions is not acceptance evidence.

**No completion claim:** this roadmap does not mark any of the 29 currently unregistered projects as implemented, installed, active or ready.

## 2026-11-26 — whisper.cpp managed ASR dispatch source slice (LOCAL VALIDATION PENDING)

The source-specific whisper.cpp adapter is now dispatchable only through the authenticated POST /api/v1/native-inference/whisper/transcribe-managed route. The route requires the exact active signed Runtime ID whisper.cpp, a matching declared host tuple, the Runtime activation execution lease, and a model selected by opaque model ID from the app-managed inventory. It re-hashes the selected model against the digest recorded by the completed download manifest before dispatch.

The existing Hugging Face model-package downloader now has a narrow whisper_cpp package type. It accepts exactly one .bin artifact from ggerganov/whisper.cpp, pinned to a 40-character revision and source metadata tagged automatic_speech_recognition. Only a completed digest-verified package is exposed by GET /api/v1/native-inference/whisper/models. The route stages WAV/MP3/FLAC/OGG uploads in an app-owned temporary directory, caps audio at 100 MiB, and applies bounded language/thread/deadline settings. Cancellation reaches the adapter, which terminates and reaps its owned process group.

The Desktop service now exposes managed Whisper model inventory and transcription calls, and its existing model-package task method accepts the dedicated package type. This is a Backend/service integration slice, not yet a complete Native Inference screen workflow.

Remaining gates: developer-local focused validation; actual signed Runtime package acquisition/install/activation; real model download and audio transcription smoke on macOS arm64 CPU; packaged Desktop UX; Windows and accelerator targets remain unsupported. Do not treat source implementation as operational acceptance.

The whisper.cpp adapter serializes transcription to one in-flight process per adapter instance, preventing concurrent model loads from exhausting local memory.

## 2026-11-27 — Diffusers CogVideoX offline video adapter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added and registered `DiffusersVideoGenerationAdapter` for one narrow source-specific path: local CogVideoX text-to-video using an already-provisioned Diffusers/PyTorch environment on Linux x86_64 CUDA. The driver pins the pipeline class to `CogVideoXPipeline`, loads only from the selected local model directory with Hugging Face offline flags and `local_files_only=True`, requires Safetensors weights, and does not permit arbitrary pipeline classes, remote model code, Hub identifiers, downloads or provisioning. It validates the model root and bounds prompt length, frame count (4n+1, at most 49), inference steps, guidance scale, FPS, seed, deadline and MP4 output size. It serializes generation, owns and reaps the child process group on timeout/cancellation, and validates the MP4 `ftyp` signature before returning bytes to its caller.

The declared host target is only `linux/x86_64/generic/cuda`; CPU, macOS/MPS, Windows and other accelerators are not claimed. This is an adapter-level output contract only: the existing ChatAssetManager remains image-only, so a video-specific Chat asset persistence/API integration is still required before generated MP4s become ordinary saveable Chat assets. Focused local unittest, Ruff, compileall and root diff-check are pending; real CogVideoX model-backed generation and operational acceptance are unverified. Registry inventory is now 20 implemented drivers and 10 fail-closed declarations across the unchanged 30 identities.

Official API basis: https://huggingface.co/docs/diffusers/main/using-diffusers/cogvideox and https://huggingface.co/docs/diffusers/main/en/using-diffusers/text-img2vid.
