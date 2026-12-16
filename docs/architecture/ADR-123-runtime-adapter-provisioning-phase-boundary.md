## 2026-11-28 — MLX-LM bounded PyPI dependency index

The MLX-LM dependency resolver no longer enumerates candidate versions from the project-level `/pypi/{project}/json` response, because that response includes the complete release history and can exceed the fixed metadata bound for large projects. It negotiates the PEP 691 JSON Simple API at `/simple/{project}/`, validates the normalized project identity and bounded file list, derives stable candidate versions only from non-yanked wheel filenames, applies the existing PEP 440 constraints, and then retrieves version-specific JSON metadata for the bounded candidate set. The resolver retains an 8 MiB response bound for pinned root-release and dependency version-release metadata, and uses a separate 16 MiB bound for PEP 691 Simple API responses. The 16,384 Simple API file bound, 2,048 version bound, 32 candidate bound, request/deadline limits and fail-closed wheelhouse checks remain enforced. The pinned root release continues to use its version-specific JSON endpoint.

Source and regression fixture are committed to `main`; developer-local validation and a fresh live release-review retry are pending. No wheelhouse acquisition, managed installation, Runtime activation/readiness or inference is claimed.

---

## 2026-11-28 — MLX-LM PyPI release-key parsing hardening

The recursive dependency resolver treats the PyPI `releases` mapping as untrusted metadata. It now parses the dependency's PEP 440 specifiers in a separate validation step, then skips individual release keys that cannot be parsed as PEP 440 versions. A malformed release key is not itself evidence that the dependency constraint is invalid. Invalid constraints continue to fail closed. Stable/prerelease filtering, highest-compatible ordering, the bounded candidate/request limits, wheel tag selection, wheelhouse validation and the Direct Upstream consent/install boundaries are unchanged.

A regression fixture includes an invalid legacy release key alongside a valid compatible release. Source and test changes are committed on `main`; focused local validation is pending. No live acquisition or installation acceptance is claimed by this correction.

---

## 2026-11-28 — ADR-123 Phase II Batch 4: MLX-LM managed wheelhouse strategy (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The MLX-LM source-specific provisioning strategy extends the existing `RuntimeManifestV2Installer`; it does not create a parallel installer. Its exact target is `darwin/arm64/metal`, with CPython 3.14 included in the supported resolver/installer target set. The PyPI resolver computes the active dependency closure, the wheelhouse contract enforces the pinned `mlx-lm==0.32.2` root and compatible binary wheel tags, and acquisition streams exact wheel bytes into private staging before publishing a complete wheelhouse. Downloaded bytes are checked against the per-file SHA-256 values supplied by the freshly resolved PyPI release metadata.

The candidate binds the exact target, Python version and wheelhouse fingerprint. Existing Direct Upstream consent/review and durable install operation are reused. The installer revalidates the candidate and wheelhouse, creates a managed venv, installs only explicit wheel paths offline (`--no-index --no-deps --only-binary=:all:`), verifies the installed package closure and publishes an inactive `mlx-lm` Runtime record atomically through the existing registry transaction/recovery path.

The provenance is deliberately non-signed: `source_kind=direct_upstream_pypi`; Manifest sequence/digest and package archive digest are not synthesized; publisher identity and signed-candidate binding remain false. This strategy does not activate the Runtime, run Adapter health/readiness, load a model or perform inference.

Developer-reported local validation on synchronized `main` at `3204ff1d8ab43659ed7b82484f85dc309a815aa0`: **116/116** focused Backend tests passed; targeted Ruff returned `All checks passed!`; `python -m compileall -q agent api tests` and repository-root `git diff --check` completed without diagnostics. Earlier focused Desktop validation on the implementation revision passed 134 tests; targeted analyze had 86 info-level diagnostics and no warning/error diagnostics. Full command evidence is in [VALIDATION_LOG.md](../history/VALIDATION_LOG.md).

**Status:** Runtime-1 source-validation gate PASS. Live PyPI acquisition and managed installation are not yet evidenced. Batch 5 activation/readiness, Batch 6 model-backed inference and Batch 7 lifecycle management remain separate.

---

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline adjustment (FOCUSED LOCAL VALIDATION PASS; LIVE RETRY PENDING)

The total acquisition deadline is 300 seconds (previously 120) to accommodate the measured slow but continuous transfer of the largest OpenVINO wheel. The default per-request HTTP timeout remains 30 seconds; its validation bound is unchanged. Timeout still fails closed, removes private staging and prevents partial publication. Regression tests cover the deadline ceiling and cleanup behavior.

Developer-reported local validation on `ff448e17208141fd7f15047cc68163dd5295c746`: 36 focused tests, targeted Ruff, compileall and `git diff --check` passed. The live acquisition retry is pending; this does not establish a successful download or install. Batch 4B remains OPEN.

## 2026-11-28 — OpenVINO PyPI metadata response bound (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Decision**

Raise the OpenVINO recursive PyPI resolver's per-response metadata ceiling from 2 MiB to 8 MiB. Keep the existing streamed-response enforcement, dependency request/package/candidate bounds and 120-second resolution deadline unchanged.

**Context and rationale**

A live read-only size check measured the official `https://pypi.org/pypi/numpy/json` response at 3,785,289 bytes. The prior 2 MiB limit therefore rejected the dependency index required to resolve the pinned OpenVINO package closure, even though the response was well below 8 MiB. The root OpenVINO metadata responses were each below 50 KiB.

**Consequences**

- The resolver continues to reject responses whose declared `Content-Length` or cumulative streamed bytes exceed 8 MiB.
- The larger cap applies only to `OpenVinoPyPiReleaseResolver`; other PyPI consumers and the wheel/acquisition bounds are unchanged.
- Regression tests cover accepting a dependency index above 2 MiB and rejecting a response above 8 MiB.
- This is metadata parsing only. It does not change PyPI trust semantics, signed-candidate binding, installability or Runtime lifecycle boundaries.

**Status**

Source and focused regression tests are committed; developer-local unittest, Ruff, compileall and root diff validation are pending. No validation PASS is claimed.

---

## 2026-11-28 — Phase II Batch 4B5: OpenVINO Direct Upstream install strategy (FOCUSED LOCAL VALIDATION PASS)

The existing Manifest v2 installer now hosts a source-specific OpenVINO wheelhouse strategy. It re-resolves PyPI metadata and the exact reviewed wheelhouse, verifies each wheel's bytes against the current PyPI metadata, creates a private managed CPython venv, installs exact wheels offline without dependency resolution, checks the installed dependency graph and package versions, then publishes one inactive Runtime Record atomically. The operation reuses existing consent, durable operation, install locking, staging ownership, publication recovery and Registry transaction boundaries.

Direct Upstream identity remains distinct from signed Manifest v2: no manifest sequence/digest or synthetic archive digest is created; the record explicitly identifies PyPI source, wheelhouse fingerprint and Python version, while publisher identity and signed-candidate binding remain unverified. Approval is bound to the exact review identity and installed baseline and is consumed once. The Desktop uses the existing operation progress/cancellation flow.

This strategy does not activate the Runtime, run its Adapter health/readiness probe, or perform model inference. The install-time import/version check is not a readiness probe. No real machine installation smoke has been reported. Developer-reported focused local validation passed on source HEAD `4ae295713ed7db2616f207d05777fa68a8cf7ece`: 153 Backend tests, focused Ruff, compileall and root diff/show checks; 121 focused Flutter tests; targeted Flutter analyze with 86 info-only diagnostics and no warning/error diagnostics. Dart formatting was waived. See [VALIDATION_LOG.md](../history/VALIDATION_LOG.md). Batch 4B5 source validation is closed; broader Batch 4B and operational activation/inference validation remain open.

---

## 2026-11-27 — Phase II Batch 4B2: OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS; BATCH 4B2 CLOSED)

The authenticated Backend exposes a read-only OpenVINO update-check endpoint for macOS arm64 CPU. It queries official PyPI JSON metadata for stable releases of `openvino`, `openvino-genai` and `openvino-tokenizers`; installed versions are read only from exact managed Runtime Registry records. Missing or ambiguous records remain unknown. PEP 440 ordering determines update availability; release dates are informational.

The endpoint does not download, install, activate or mutate Runtime state and adds no signing, manifest, publisher-authentication or replay mechanism. Developer-reported local validation on `main` at `bac33b13676172af68aaea579adefa2e1b821f46` passed: 42/42 focused Backend tests, targeted Ruff, compileall, root `git diff --check` and `git show --check`. Batch 4B2 focused source validation is closed. This does not establish wheel installation or production installability; broader Batch 4B remains open pending genuine signed-candidate and trust/replay inputs.

---
## 2026-11-27 — Phase II Batch 4A: OpenVINO recursive wheelhouse resolution (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

The read-only PyPI resolver expands the three pinned OpenVINO roots into a bounded active dependency closure for CPython 3.11–3.14 on macOS arm64. It verifies the measured interpreter is CPython, evaluates target PEP 508 markers, combines dependency version constraints, enforces release-level and per-wheel `Requires-Python`, enumerates stable PyPI releases and selects compatible non-yanked binary wheels. It rejects source distributions, direct references, extras, ambiguous or missing wheels, malformed metadata and unsatisfied constraints. Resource bounds are explicit: 128 packages, 512 total metadata requests (including the three roots), 32 candidate versions per dependency, 2 MiB per metadata response, 256 MiB per wheel, a 120-second dependency-resolution deadline and 1 GiB aggregate. The resolver intentionally does not backtrack; later conflicts fail closed.

The complete result is validated through the immutable wheelhouse contract before `dependency_closure_complete=true` is exposed. Developer-reported macOS validation on source HEAD `f3a0e5d068024cc0eafaa140d6b05024382ed847` passed: 38 focused unittest cases, targeted Ruff (`All checks passed!`), targeted compileall, repository-root `git diff --check` and `git show --check`. The first lint run found one `I001` import-order issue, corrected in that source revision before the successful rerun. See [VALIDATION_LOG.md](../history/VALIDATION_LOG.md).

This closes Batch 4A focused source validation only. The implementation remains metadata-only: PyPI digests are not downloaded-byte verification or publisher trust; `installable=false` and `not_installed` remain invariant. No wheel download, signed-candidate binding, managed Python environment, package installation, Runtime activation or model-backed inference is established. Batch 4B owns wheel-byte verification and provisioning.
## 2026-11-27 — Fixed BentoML and Ray local embeddings drivers (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added two app-owned execution paths, each limited to `pytorch` + `embeddings` on `linux/x86_64/generic/cpu`. Both require an existing app-managed Python environment and a trusted local TorchScript encoder directory containing `model.pt`, `config.json` and `tokenizer.json`. The serialized TorchScript archive is executable content and must already have passed the trusted model-artifact approval path; neither adapter independently establishes provenance.

- **BentoML:** writes a fixed MYAGENT-owned Service module into a private temporary directory, loads only the approved local TorchScript model, starts the BentoML CLI on `127.0.0.1`, serves one bounded embedding API and terminates the owned process group. No user Service module, Bento, remote model reference, package installation or model acquisition is accepted.
- **Ray:** starts a new local Ray cluster bound to loopback, with one CPU, a 100 MiB object store and no dashboard; creates only the fixed MYAGENT-owned Actor with retries/restarts disabled, then shuts down Ray and removes its temporary state. No user Actor/Worker, remote cluster, runtime environment, package installation or model acquisition is accepted.

Both adapters serialize requests, bound model/input/output/deadline resources, disable CUDA, reject generic `generate()`, and expose only the task-specific `embed_text()` entrypoint. Runtime health probes verify imports/entrypoint availability, not model readiness. Focused unit/registry tests, Ruff, compileall and root diff-check are pending; real Linux model-backed smoke and API/Desktop task dispatch are also pending.

SpeechBrain and ESPnet remain fail-closed: the currently selected upstream model-loading paths depend on HyperPyYAML/configuration-driven dynamic imports or model-class construction. No safe fixed model/configuration contract was established for them, so they remain deferred with empty supported formats/tasks/host targets.

Official API basis: [BentoML Service definitions](https://docs.bentoml.com/en/latest/build-with-bentoml/services.html), [BentoML local serving](https://docs.bentoml.com/en/latest/build-with-bentoml/services.html), [Ray Core actors](https://docs.ray.io/en/latest/ray-core/actors.html), [Ray initialization](https://docs.ray.io/en/latest/ray-core/api/doc/ray.init.html).

---

## 2026-11-27 — Triton built-in ONNX backend admission (SOURCE IMPLEMENTED; VALIDATION PENDING)

Triton is admitted only for local ONNX BERT-style embeddings on Linux x86_64 CPU. The MYAGENT adapter creates a temporary one-model repository containing only the approved `model.onnx`, starts the existing managed `tritonserver` binary with `--model-control-mode=none`, binds HTTP to `127.0.0.1`, and loads only the ONNX graph through Triton's built-in ONNX Runtime backend. It does not accept caller-controlled repositories or `config.pbtxt`, Python/custom backends, external endpoints, GPU or arbitrary Triton models. The exact input/output tensor contract is validated before inference; the task-specific entrypoint accepts bounded token IDs and attention masks and returns masked-mean embeddings. Generic `generate()` remains unsupported. Artifact provenance remains the responsibility of the existing trusted-artifact gate. Local source validation and real Linux model-backed smoke are pending.

SpeechBrain and ESPnet remain fail-closed because their supported model-loading paths require configuration-driven dynamic imports or model-class construction; no fixed app-owned model contract has been established. BentoML and Ray are now admitted only through the fixed MYAGENT-owned TorchScript embeddings paths documented above.

Official Triton references: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_repository.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_configuration.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/backend/docs/python_based_backends.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/customization_guide/deploy.html.

---

## Phase-I Batch — NeMo Speech local CPU ASR driver (2026-11-27; LOCAL VALIDATION PENDING)

Added `NemoSpeechManagedInferenceAdapter` for local NeMo `.nemo` ASR checkpoints on Linux x86_64 CPU. It accepts only local 16 kHz mono PCM WAV input, preflights archive members and rejects unsafe paths/links/special files, restores the checkpoint with `ASRModel.restore_from(..., map_location='cpu')`, and invokes the documented `transcribe()` API in an offline, isolated, serialized child process. It does not provision dependencies or models and does not claim TTS, speaker recognition, GPU or other host support. Focused local tests, Ruff, compileall and diff-check are pending; real Linux model-backed ASR remains unverified.

## 2026-11-27 — MediaPipe TextEmbedder TFLite CPU adapter (LOCAL VALIDATION PENDING)

Added a source-specific MediaPipe TextEmbedder adapter for local TFLite text embeddings on macOS arm64 CPU. It requires an existing app-managed Python venv with MediaPipe Tasks and a local root-level `model.tflite` artifact (or a selected `.tflite` file). The adapter explicitly selects MediaPipe's CPU delegate, calls the documented `TextEmbedder.create_from_options()` / `embed()` API, returns the first floating-point embedding, validates the TFLite FlatBuffer identifier and finite bounded output, runs offline, serializes inference, and bounds prompt/model/output/deadline. It rejects non-default generation-only controls rather than implying that token/thread/context options apply to embeddings. The declared target is only `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, image/audio, object detection or generic TFLite execution is claimed. Health checks verify imports and CPU delegate availability, not model readiness. The registry now has 17 implemented drivers and 13 fail-closed declarations across the unchanged 30-entry catalog. Model metadata/tokenizer compatibility and real embedding quality require a model-backed smoke test. No package, model or Runtime is downloaded or installed.

Official API basis: https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python, https://developers.google.com/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder and https://developers.google.com/edge/api/mediapipe/python/mp/tasks/BaseOptions. MediaPipe's Python Tasks setup guide lists macOS Apple Silicon support and Python 3.9–3.14: https://developers.google.com/edge/mediapipe/solutions/setup_python.

# ADR-123 — Two-Phase Runtime Adapter and Provisioning Boundary

**Date:** 2026-11-27  
**Status:** ACCEPTED — Phase I source implementation remains separately validation-tracked; Phase II Batch 4 is in progress. OpenVINO Batch 4B5 focused source validation PASS; real installation smoke and operational acceptance remain open
**Scope:** 30-entry Local AI Setup inference catalog

## Context

The earlier Runtime roadmap combined inference-driver implementation with release acquisition, installation and Desktop Install integration. This blurred two independent capabilities: whether MYAGENT can execute inference through a Runtime, and whether MYAGENT can acquire and provision that Runtime on a host.

The 30 catalog entries are heterogeneous. They include native inference engines, Python libraries, model frameworks, speech/media toolkits, serving systems, distributed orchestration and training frameworks. A catalog entry or declared task is not evidence of an implemented inference path or a standalone installable package.

## Decision

Separate delivery into two independently testable phases.

### Phase I — Adapter Implementation (active)

- Maintain the existing single `ManagedRuntimeInferenceAdapterRegistry`.
- Implement the shared adapter lifecycle, stable failure taxonomy, health/readiness, bounded deadlines, cancellation and cleanup.
- Implement source-specific inference drivers with explicit model format, task and exact host tuple (OS, architecture, ABI, backend).
- Classify every catalog identity. A concrete driver must expose only verified supported formats/tasks/host targets. An unimplemented or unverified entry remains fail-closed with a stable deferred reason.
- Preserve the existing llama.cpp API and generation behavior.
- Do not download, extract, install, update or provision Runtime artifacts, packages, environments or dependencies. Do not write to managed installation roots, publish installed records, activate or roll back Runtime state, or call acquisition/installer APIs.

### Phase II — Runtime Acquisition & Installation (active; Batch 4 — Installation Strategies)

Phase II starts with the installability audit, not with a universal installer. The canonical inventory and per-Runtime source/distribution/target/dependency assessment are recorded in [RUNTIME_INSTALLABILITY_AUDIT.md](../roadmap/RUNTIME_INSTALLABILITY_AUDIT.md). The audit keeps Adapter target separate from install target and records unresolved dependencies as unverified rather than inventing package versions or host support.

Batch 1 exit criteria:
- all 30 catalog identities map to one official source identity;
- each row distinguishes the existing Adapter target from a verified install target;
- distribution family and known runtime dependencies are identified;
- missing release, package, ABI, driver, dependency-closure or install-strategy evidence remains explicitly blocked;
- no Runtime is marked installable/active/ready from discovery metadata or Adapter registration alone.

The audit is an engineering input, not an authorization artifact. Batch 2 resolves one Runtime and one exact host tuple at a time into immutable release/package candidates, with complete dependency closure and the existing trust/consent boundary.

### Phase-II delivery batches and non-overlapping ownership

The seven batches are sequential delivery boundaries. A later batch may consume the previous batch's output, but must not absorb its acceptance criteria or be marked complete by work performed in an earlier batch.

1. **Batch 1 — Runtime Installability Audit**
   - Identify the official source, exact candidate distribution family, install target and known dependency requirements for each Runtime.
   - Keep Adapter host support distinct from verified package installability.
   - Output: an evidence-backed installability matrix; no installation or readiness claim.

2. **Batch 2 — Signed Catalog & Manifest**
   - Define immutable, target-bound package candidates, dependency closure, provenance and the canonical signed Manifest v2 representation.
   - Preserve explicitly approved official-upstream candidate handling where applicable; never fabricate a signed-manifest identity for an unsigned upstream source.
   - Output: an authorization/reviewable candidate contract, not an installed Runtime.

3. **Batch 3 — Install Workflow Integration**
   - Connect the existing Runtime card, candidate review, explicit consent, durable install operation, progress and cancellation UI to the canonical Backend workflow.
   - Do not implement package-family installation semantics here.
   - Output: a user-visible and durable workflow that invokes the selected installation strategy.

4. **Batch 4 — Installation Strategies**
   - Implement bounded, source/package-family-specific acquisition and installation strategies inside the existing installer and operation lifecycle; do not create a parallel installer.
   - Own staging, package/environment creation, exact dependency installation, install-time verification, and atomic publication of an installed-but-inactive Runtime record.
   - The Registry write here records installed inventory/provenance only. It must not select or activate the Runtime, assert Adapter readiness, or authorize inference.
   - Failure rollback in this batch is limited to the installation transaction: discard partial staging/publication and preserve the previously committed installed/active state. It is not activation rollback or general lifecycle recovery.
   - Output: a verifiably installed, registered, inactive Runtime. Import/version checks performed during installation are not health/readiness probes.

5. **Batch 5 — Activation & Health**
   - Own the explicit transition from installed-inactive to active, including active-Runtime Registry consistency, Adapter health/readiness and capability probes.
   - Define activation ordering and fail-closed behavior. If activation or readiness fails, roll back the activation transition and restore the prior active Runtime without uninstalling a valid installed package.
   - Do not implement package acquisition/installation strategies or general update/uninstall lifecycle management here.
   - Output: an active Runtime whose Adapter readiness has been established for the exact host/runtime identity.

6. **Batch 6 — Model-to-Runtime Execution**
   - Resolve the selected model's compatibility against the active Runtime and its capabilities; dispatch model-backed execution through the existing managed adapter/lease boundary.
   - Verify model artifact identity, task/format compatibility, bounded execution, cancellation and result/error propagation.
   - Do not install or activate Runtimes in the inference path.
   - Output: demonstrated model-backed inference through the selected active Runtime.

7. **Batch 7 — Lifecycle Management**
   - Own post-install lifecycle operations: update/version replacement, uninstall, version retention/cleanup, durable restart recovery and reconciliation of interrupted lifecycle operations.
   - Reuse Batch 4 installation strategies and Batch 5 activation/readiness contracts. Updates must preserve a known-good active version until the replacement passes the required activation/readiness gate.
   - This batch's recovery scope is cross-operation and restart/lifecycle recovery; it is distinct from Batch 4's failed-install transaction cleanup and Batch 5's failed-activation rollback.
   - Output: deterministic, recoverable management of installed and active Runtime versions over time.

### Boundary rules for already implemented work

The current OpenVINO Batch 4B5 path creates a managed CPython venv, installs the reviewed wheelhouse offline, runs pip check and package import/version checks, and publishes one inactive Runtime record through the existing Registry transaction/recovery mechanism. This is correctly classified as a Batch 4 installation strategy. Reusing the existing Registry transaction and its installation-publication recovery does not mean Batch 5 activation/health or Batch 7 lifecycle management has been implemented.

The remaining real PyPI-to-managed-venv smoke is operational acceptance evidence for Batch 4. Adapter health/readiness, activation and active Registry consistency belong to Batch 5; model-backed inference belongs to Batch 6; update/uninstall/version lifecycle and restart reconciliation belong to Batch 7.

## Cross-phase invariants

- Adapter implementation state is independent of installability, installed state, activation, runtime health, model readiness and verified generation.
- No universal installer or generic shell-script execution is permitted.
- A declaration is not a driver. Unsupported entries must not resolve or report support.
- Framework, training, workflow and distributed entries require a concrete local inference path before they can be considered executable adapters.
- The 30-entry Desktop catalog, cards, labels, Install affordances and UI are unchanged by this decision.
- Existing acquisition/provisioning code remains separate from Phase-I adapter execution. The Diffusers macOS Direct Upstream PyPI package installer is an explicit package-provisioning capability, but it does not make the Diffusers inference adapter executable or imply MPS video readiness.

## Current implementation evidence

On `main`, the shared registry/lifecycle contract exists and twenty-six identities have source-specific inference drivers: `llama.cpp-cli`, `ollama`, `whisper.cpp`, `faster-whisper`, `mlx-lm`, `openvino`, `onnxruntime`, `onnxruntime-genai`, `piper`, `mlc-llm`, `transformers`, `vllm`, `sglang`, `tensorrt-llm`, `deepspeed`, `executorch`, `mediapipe`, `tensorflow`, `pytorch`, `diffusers`, `paddlenlp`, `paddlepaddle`, `nemo-speech`, `tensorrt`, `comfyui` and `triton-inference-server`. The remaining two identities are explicit fail-closed declarations: SpeechBrain and ESPnet. Diffusers inference remains limited to local CogVideoX text-to-video on Linux x86_64 CUDA; it returns MP4 bytes but is not yet integrated with Chat video asset persistence. Separately, a Direct Upstream PyPI package-install path is source-implemented for Apple Silicon macOS 15+/Metal and CPython 3.11–3.14; it pins Diffusers/PyTorch/Transformers/Accelerate, verifies PyPI metadata digests, installs offline and publishes an inactive Runtime. Local validation and a live install remain pending, publisher provenance is not asserted, and this package-install path does not enable macOS MPS video inference. This ADR does not claim that all 30 drivers, all host targets or operational smokes have been completed.

The Phase-I descriptor now reports `adapter_state=implemented|deferred` and a stable `deferred_reason`. Its compatibility `execution_state` reports `ready|adapter_not_implemented`; it does not encode installation state. Deferred resolution and direct invocation fail with `ADAPTER_NOT_IMPLEMENTED`.

The two deferred declarations carry runtime-specific fail-closed reasons: SpeechBrain (HyperPyYAML dynamic imports) and ESPnet (model-config/Python-class execution). These are admission gates, not implemented drivers; supported formats/tasks/host targets remain empty and resolution/direct generation continue to fail closed.

## Phase-I Batch — ExecuTorch local PTE text-generation driver (2026-11-27)

Added `ExecuTorchManagedRuntimeInferenceAdapter` for the dedicated `executorch` format and `text_generation` task on Linux x86_64 CPU. It requires an existing app-managed Python virtual environment with the upstream ExecuTorch LLM Runner Python bindings and a local `.pte` model with exactly one root-level Hugging Face JSON or SentencePiece tokenizer. The fixed entrypoint uses the upstream `MultimodalRunner.generate_text` text-input API; it does not interpret arbitrary model code, fetch model data, export `.pte` files, or provision the Runtime. Input, output, file traversal and execution deadline are bounded, one request is admitted at a time, and the owned process group is terminated on timeout/cancellation.

The upstream LLM Runner Python and C++ APIs are explicitly experimental. A successful import probe is environment health only; it is not model readiness. Exported graph backend/delegate and operator compatibility, tokenizer matching, and actual model generation must be established by model-specific validation. This adapter claims no macOS, Windows, ARM or accelerator target. Local unit/regression, Ruff and compileall validation are pending; no PASS is claimed.

## Phase-I Batch — ComfyUI restricted built-in-node text-to-image driver (2026-11-27; LOCAL VALIDATION PENDING)

Added `ComfyUIManagedInferenceAdapter` for one local `.safetensors` checkpoint on Linux x86_64 CUDA. The adapter does not accept caller workflow JSON, does not invoke the ComfyUI server/API, and does not load external custom nodes; a fixed in-process sequence of ComfyUI core nodes performs checkpoint loading, text conditioning, latent creation, sampling and VAE decoding in an isolated child process. Checkpoint discovery is restricted to the selected directory and `.safetensors` extension. Only `text_to_image` is supported; generic `generate()` fails closed and callers must use the task-specific `generate_image()` method. Dimensions, steps, guidance, seed, prompt, output bytes, execution deadline and concurrency are bounded; timeout/cancellation terminates the owned process group. The runtime source tree and Python environment must already be app-managed; no packages, runtime or models are acquired. This source implementation is not locally validated yet; Linux CUDA model-backed generation, dispatch integration and operational acceptance remain pending.

## Phase-I registry admission invariants (2026-11-27)

The shared registry validates adapter implementation metadata at registration time. `execution_ready` must be an actual boolean (not an integer or truthy substitute); capability, supported-format/task and declared-format/task collections must be unique tuples of normalized identifiers. A deferred declaration must provide a stable lowercase snake-case `deferred_reason` and must not advertise supported formats, tasks or host targets. An implemented adapter must not carry a deferred reason. Invalid metadata is rejected before the adapter enters the registry.

These checks protect the descriptor and resolver from contradictory or ambiguous adapter declarations. They do not prove that a Runtime is installed, active, healthy or model-ready.

## Phase-I Batch — ONNX Runtime GenAI CPU driver (2026-11-27)

Added a source-specific `onnxruntime-genai` text-generation adapter for the exact macOS arm64 / `macos-arm64` / CPU target. The driver uses an app-managed Python virtual environment and the upstream ONNX Runtime GenAI Python API; it accepts only the dedicated `onnx-genai` model format and requires a local model directory containing `genai_config.json`, `model.onnx` and `tokenizer.json`. It runs offline, bounds prompt/output/model traversal/generation options/deadline, serializes model execution, and terminates/reaps its owned process on timeout or cancellation.

The official PyPI release page exposes macOS 12+ ARM64 wheels for CPython 3.11–3.14; the official GenAI Python API documents model loading, tokenization, generation parameters and `Model.generate()`. No Windows, Linux, CUDA, DirectML, Metal or generic ONNX support is claimed by this adapter. The Python API is documented as preview and may change. The driver does not acquire or install the package or model.

Source commits: adapter `d7f39cfdaba9bc7e1591c9aa34fd3faee9b8f2e5`; output-slice correction `ec896b055bbc698e9e6d0fe58feafcff65a27f86`; registry composition `1af5852e0e74c98c522b97bd274310b993c3eacb`; duplicate-declaration correction `588bc950ee59cb0003fd8b30da4627080bcb129d`. Tests: `0984beebea8c4d5165502ddf5ca40a551751f10c` and `b731ec5e9f26e5ac5728053367ae188dca9c99e1`. Local unittest, Ruff, compileall and model-backed inference smoke remain pending.

## Phase-I feature branch — faster-whisper CPU ASR driver (2026-11-27)

A feature-branch source slice adds `faster-whisper` as a concrete ASR driver, restricted to `ctranslate2` models on `darwin/arm64/macos-arm64/cpu`. It runs the official Python API from an existing app-managed venv, requires local model artifacts and sets `local_files_only=True`; it never provisions Python packages or downloads models. Health checks distinguish environment/import availability from model readiness. The feature branch therefore has seven source-specific drivers and 23 deferred declarations; `main` remains unchanged until merge. Local tests, Ruff, compileall and real model-backed smoke are pending, so this source implementation is not validation-accepted or operationally accepted.

## Consequences
## Phase-I ONNX Runtime GenAI model-root validation hardening (2026-11-27)

The ONNX Runtime GenAI driver now requires the three upstream model artifacts (`genai_config.json`, `model.onnx`, `tokenizer.json`) to be regular files directly under the selected model directory. It no longer accepts matching filenames hidden in nested subdirectories. The JSON configuration and tokenizer files must parse as JSON objects before dispatch; parsing is bounded to 4 MiB for `genai_config.json` and 64 MiB for `tokenizer.json`. This prevents invalid directory layouts and unbounded metadata reads from passing preflight.

Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`; regression tests: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`. Local unittest, Ruff, compileall and model-backed smoke remain pending; no PASS is claimed.


The implementation can progress independently from provisioning. Existing installer/acquisition code remains available for Phase II but is prohibited from Phase-I adapter registration and dispatch. Adapter support is never inferred from catalog metadata or from the presence of downloaded files.

## References

- `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`
- `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`
- `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`
- `docs/architecture/ADR-121-native-inference-adapter-architecture.md`

## Phase-I Batch — DeepSpeed single-GPU CUDA text generation (2026-11-27; LOCAL VALIDATION PENDING)

The DeepSpeed adapter is restricted to local Safetensors causal-LM models on Linux x86_64 CUDA, with tensor parallel size one. It uses the documented deepspeed.init_inference() API and kernel injection only for GPT-2, GPT-Neo and GPT-J architecture identifiers. Model artifacts are preflighted through the existing Transformers Safetensors-only local-directory validator; remote model code and network-backed model lookup are disabled. The adapter does not launch DeepSpeed's multi-GPU launcher, perform training, provision packages/models, or claim CPU/other OS/architecture support. Health checks establish imported framework and CUDA-device availability, not model readiness. Local unit/regression, Ruff and compileall validation remain pending; real CUDA model-backed inference is unverified.
## Phase-I Batch — ONNX Runtime CPU BERT-style embeddings driver (2026-11-27; LOCAL VALIDATION PENDING)

Added a dedicated `onnxruntime` adapter for the narrow `onnx` + `embeddings` contract on Linux x86_64 / generic ABI / CPU. It requires an existing app-managed Python virtual environment containing ONNX Runtime, NumPy and Hugging Face Tokenizers, plus a local model directory with root-level `model.onnx`, `tokenizer.json` and `config.json`. The fixed entrypoint uses an explicit `CPUExecutionProvider`, accepts only BERT-style rank-2 int64 `input_ids` / `attention_mask` (optional `token_type_ids`) and a rank-3 float hidden-state output, then performs attention-mask mean pooling. It runs offline, serializes requests, bounds prompt/token/model/output/deadline sizes and terminates/reaps its owned process group on timeout or cancellation. Health checks verify package imports and CPU provider availability only; they do not establish model readiness.

The adapter supports the `embeddings` task and the normalized `feature_extraction` metadata alias; both return a pooled embedding vector. It does not claim text generation, arbitrary ONNX graph execution, vision/audio tasks, GPU providers, Windows/macOS, model conversion, package/model acquisition or Runtime provisioning. Model-specific graph input/output compatibility and real embedding quality require local model-backed smoke. Official API references: https://onnxruntime.ai/docs/api/python/api_summary and https://huggingface.co/docs/tokenizers/main/api/encoding. Focused local macOS validation PASS: 38 focused adapter/registry tests, targeted Ruff, compileall and root diff-check. Real Linux x86_64 CPU model-backed inference and embedding quality remain unverified.

## Phase-I Batch — Diffusers CogVideoX local video generation (2026-11-27; LOCAL VALIDATION PENDING)

Added a narrow Diffusers video driver for the explicit `diffusers` + `video_generation` contract. It uses the fixed upstream `CogVideoXPipeline` class, local-only `from_pretrained` loading with offline environment flags, Safetensors-only weights, a bounded generation request and an owned subprocess lifecycle. The only declared host tuple is Linux x86_64 / generic ABI / CUDA. No model identifier lookup, network access, model download, package installation, arbitrary pipeline class, custom model code, CPU/MPS, Windows or additional video architecture is supported.

The driver returns validated MP4 bytes, but does not yet persist them as ordinary Chat assets. The existing Chat asset manager validates images only; video persistence, ownership/quotas, save/download routes and Desktop playback remain a separate required integration before user-facing Chat video generation is complete. Local tests, Ruff, compileall and root diff-check are pending; model-backed CUDA generation and operational acceptance remain unverified.


## Phase-I Batch — PaddleNLP local text embeddings (2026-11-27; LOCAL VALIDATION PENDING)

Added a narrow `paddlenlp` driver for `paddle` + `embeddings` on `linux/x86_64/generic/cpu`. It loads only local PaddleNLP model directories through the fixed `AutoTokenizer` / `AutoModel` API, requires the PaddleNLP `model_config.json` and `model_state.pdparams` plus local tokenizer metadata/assets, forces CPU, and performs attention-mask mean pooling over a rank-3 hidden-state tensor. The adapter rejects generation-only controls, disables network-backed lookup, bounds artifact traversal/size, prompt, vector size and deadline, serializes inference, and owns cancellation cleanup. Its health probe establishes package imports and CPU device selection, not model readiness. The driver does not install packages, download/convert models, train, or claim GPU/other host support. Focused tests, Ruff, compileall and diff-check are pending; real model-backed embedding remains unverified. Official API references: https://paddlenlp.readthedocs.io/en/stable/_modules/paddlenlp/transformers/auto/modeling.html and https://paddlenlp.readthedocs.io/en/stable/source/paddlenlp.transformers.auto.tokenizer.html.


## 2026-11-27 — TensorRT static-engine driver boundary

Phase I now includes a narrow TensorRT image-classification adapter for a prebuilt local serialized engine on Linux x86_64 CUDA. The adapter supports only a static single-input/single-output rank-4 image graph with an explicit preprocessing manifest. TensorRT plans are executable artifacts; the managed model-artifact trust path must approve them before dispatch. The adapter does not independently verify provenance/signatures, build engines, or load custom plugin libraries. Dynamic shapes and unsupported tensor contracts fail closed. Local validation, API/Desktop dispatch integration and model-backed CUDA acceptance remain pending. The overall registry inventory is 24 implemented drivers and 6 deferred declarations.

## 2026-11-27 — ComfyUI focused validation evidence

Developer-reported macOS focused validation passed for the restricted ComfyUI driver and bundled registry: 48 unittest cases, targeted Ruff, compileall and root diff-check. The model-path validator permits only macOS's canonical `/var` → `/private/var` system alias and continues to reject arbitrary symlinked parents. This is source-level validation, not runtime acceptance. Real Linux x86_64 CUDA model-backed image generation, checkpoint provenance approval, API/Desktop dispatch integration and operational acceptance remain open. The registry remains at 25 implemented drivers and five fail-closed declarations.
## 2026-11-27 — Phase II Batch 2: signed catalog contract (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING; RELEASE BLOCKED)

Runtime Manifest v2 is the canonical signed install catalog and can contain multiple exact Runtime package records. Discovery catalogs are not install authority. Manifest v2 target validation now supports Linux and Linux CUDA; Metal remains Darwin-only and CUDA is rejected on Darwin. The package digest, byte sizes, target tuple, dependency closure, entrypoint, capabilities and provenance remain covered by the signed payload and candidate fingerprint.

This source change does not create a production signature or enable acquisition. Production release remains fail-closed until approved real artifacts, release signing key, endpoint/allowlist, bundled public trust configuration and production replay checkpoint are provisioned and reviewed. Python wheels, native installers and containers remain outside the ZIP/TAR.GZ installer contract.


## 2026-11-27 — Phase II Batch 2 focused validation PASS

Developer-reported local macOS validation on `main` at `0a962e63815754006030b5f3567fcfd36320fbf5` passed: 95 focused unit/regression tests, targeted Ruff, compileall, root `git diff --check` and `git show --check`. The Linux CPU/CUDA manifest target-schema change and package host-target regression suite are source-validated. This is not production release or operational acceptance: production trust/signing material, approved immutable artifact hosting, real signed release archives and durable replay checkpoint remain unprovisioned, so acquisition stays fail-closed. See [VALIDATION_LOG.md](../history/VALIDATION_LOG.md).


## Phase II — Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

The Desktop engine-card Install affordance is now connected to the existing model-scoped signed-candidate review and one-time consent flow. A card is actionable only when its exact mapped Runtime ID appears in the current model/host compatibility result with both `installable=true` and `inference_adapter_available=true`. The card action reuses the canonical review API, retains the selected model/source/revision/artifact/task identity, and restricts the displayed consent review to the exact Runtime ID selected. No client-authored package metadata is introduced.

Approve continues through the existing fresh trust/replay/candidate revalidation and starts the durable SQLite-backed RuntimeInstallOperation. Desktop consumes operation status by ID, restores the latest operation, displays lifecycle stage and bounded package counters, supports cooperative cancellation, and refreshes the installed inventory after successful inactive publication. The existing operation API, downloader, installer, Registry and activation boundaries are reused; no parallel provisioning path was added.

The fixed 30-entry source catalog remains discovery-only (`install_supported=false`). Missing model context, missing compatible signed candidate, incomplete signed installability/probe policy, missing adapter, or missing release trust/replay inputs leaves Install disabled or review unavailable. The checked-in acquisition config remains empty; no production Runtime is made installable by this integration. Installation does not imply activation, health or model readiness.

**Validation status:** focused developer-local source validation is PASS. On macOS, the two targeted Flutter test files passed (126 tests) and targeted Flutter analyze reported no issues. The focused Backend consent API and install operation suites previously passed 33 tests. The initial obsolete test lacking `reviewFingerprint` was removed, and the redundant non-null assertion was corrected before the successful Flutter rerun. This closes the focused source-validation gate only; it does not close production release or operational acceptance.


## Phase II — Batch 4B1: OpenVINO wheel byte acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Decision**

Add a narrow acquisition-only path for the existing recursive OpenVINO PyPI wheelhouse. Download only the exact wheel set freshly re-resolved from the measured host and reviewed through the existing read-only metadata endpoint. Require explicit user consent and compare the submitted wheelhouse fingerprint with the freshly resolved fingerprint before opening any artifact URL.

**Context**

Batch 4A established the bounded dependency closure and immutable metadata fingerprint, but did not fetch wheel bytes. The existing generic Runtime Manifest v2 installer accepts ZIP/TAR.GZ and does not define Python wheel/virtual-environment semantics. Production release-owned trust configuration and replay checkpoint are not provisioned, and PyPI JSON metadata is not a publisher signature or MYAGENT trust statement.

**Rationale**

A dedicated acquisition-only slice allows actual wheel bytes to be checked against their declared PyPI SHA-256 values without bypassing the signed-candidate authorization boundary or extending the generic archive installer to an incompatible distribution type. Private staging and all-or-nothing publication prevent a partial dependency set from being mistaken for a complete wheelhouse.

**Consequences**

- Only HTTPS `files.pythonhosted.org` artifact URLs are accepted; redirects, proxies, URL userinfo, query/fragment, unexpected path identity and non-identity content encoding are rejected.
- The Backend freshly resolves the current wheelhouse and compares the submitted fingerprint before download. Client-provided package URLs, sizes, digests, target or Python version are not accepted.
- Actual response bytes are streamed and hashed. Exact byte counts and SHA-256 equality are required per wheel. Bounds are 256 MiB per wheel, 1 GiB aggregate and 300 seconds total (the default per-request HTTP timeout remains 30 seconds).
- Wheelhouse staging is private and is atomically published only after all wheels and a verification record are written. Partial staging is removed on failure.
- The verification record explicitly retains `pypi_release_metadata_only` trust, `publisher_identity_verified=false`, `signed_candidate_bound=false` and `installable=false`. No venv creation, pip invocation, wheel import, Runtime Registry publication, activation or inference is performed.
- The next 4B steps require genuine release-owned signed candidate data plus configured trust/replay inputs. Do not create or invent signing keys, signatures, manifests or trust anchors. After authorization exists, managed environment creation and offline-only installation must be integrated behind the existing consent and operation lifecycle—not a parallel installer.

**Status**

Source implementation and focused acquisition/API regression tests are committed. Developer-reported local validation passed: 46 focused unittest cases, targeted Ruff, compileall and Git whitespace/commit checks. Batch 4B1 is CLOSED — focused source validation PASS. Batch 4B remains OPEN and production installability remains BLOCKED.


## Batch 4B1 validation closure — 2026-11-27

Developer-reported local macOS validation passed on `main` at `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`: 46/46 focused unittest cases across wheelhouse acquisition, acquisition API, recursive PyPI resolver, wheelhouse contract and Runtime Discovery API; targeted Ruff; targeted compileall; root `git diff --check`; and `git show --check`. Initial Mock streaming and positional-argument assertion failures were corrected before this successful run. The developer supplied the output; the assistant did not execute these commands.

**Batch 4B1 status: CLOSED — focused local source validation PASS.** The broader Batch 4B remains OPEN. This validation does not establish publisher identity or MYAGENT signature trust. The wheelhouse remains `pypi_release_metadata_only`, `publisher_identity_verified=false`, `signed_candidate_bound=false`, `installable=false` and `installation_status=not_installed`. No venv creation, pip installation, Registry publication, activation or inference is claimed. Further installation work remains blocked until genuine release-owned signed candidate data and configured trust/replay inputs exist.

## OpenVINO PyPI optional metadata regression validation — 2026-11-28

Developer-reported local macOS validation on `main` at `00cbe96db5f43472b65a40cc89e0b1a563e13935` passed:

- 34/34 focused tests across the PyPI resolver, wheelhouse contract, wheelhouse acquisition and direct-upstream Runtime candidate.
- Targeted Ruff: `All checks passed!`
- Targeted compileall and `git diff --check`: completed without diagnostics.

The test-fixture correction aligns mocked OpenVINO wheels with Python 3.14, the target used by the optional PyPI metadata regression. This closes the focused regression-validation item only. It does not close Batch 4B operational acceptance: real PyPI review/acquisition, managed installation and the subsequent Batch 5 activation/readiness and Batch 6 inference gates remain outstanding.
