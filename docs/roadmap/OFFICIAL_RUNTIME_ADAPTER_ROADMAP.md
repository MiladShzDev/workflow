## 2026-12-07 — stable-diffusion.cpp managed macOS release installation

Source implementation committed; local validation pending. The Bundled inference engines card now has a standalone Runtime review/install path for stable-diffusion.cpp on macOS arm64 CPU. Backend resolves the official leejet/stable-diffusion.cpp GitHub Release, obtains one-time candidate-bound consent, downloads the exact macOS arm64 ZIP, validates archive structure and the unique arm64 sd-cli executable, then runs the bounded shell-free `sd-cli --help` health/Wan-option probe and atomically publishes the exact release as Active. The official macOS CI build is universal arm64/x86_64 but CPU-compatible: it does not set -DSD_METAL=ON, and upstream CMake defaults SD_METAL to OFF on Apple platforms.

Trust is upstream release metadata only. GitHub publisher SHA-256 is checked when supplied; a local SHA-256 alone is not publisher authentication. Engine installation does not download model weights or prove model compatibility, model loading, readiness, or a working video inference. The CLI probe validates only process startup and the option surface required by the adapter.

## 2026-12-01 — Diffusers disposable offline-install validation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

A separate validation-only path now exists for the exact macOS ARM64 CPython 3.14 wheelhouse. It validates the builder audit/archive bindings, extracts only exact SHA-256-matching wheels, installs them into a disposable copied-interpreter venv with pip index access disabled, and runs pip check, exact-version/import/CogVideoX/MPS checks plus a synthetic MP4 export. Installation/import subprocesses require macOS sandbox-exec with network denied. The temporary environment is deleted; the managed Runtime root and Registry are untouched and no Runtime is activated.

The command requires the explicit --acknowledge-unreviewed-wheel-execution option because wheel installation executes package-controlled code. This is a deliberate operator risk acknowledgement, not a trust decision or security approval. Missing sandbox support rejects execution. Source and regression tests are committed; developer-local pytest/Ruff/compileall/diff-check and the real wheelhouse validation remain pending. See the Runtime Package Installation Contract and Validation Log.

# Phase II — Runtime Acquisition & Installation

**Current milestone:** Batch 4 — Installation Strategies. OpenVINO Batch 4B5 and MLX-LM Runtime-1 retain their prior source/local validation evidence. Diffusers now has a source-implemented Direct Upstream PyPI acquisition and offline managed-install path for Apple Silicon macOS; local validation and live installation remain pending.

**Current evidence:** OpenVINO has a source-validated managed-venv wheelhouse strategy and a previously reported live installation smoke. MLX-LM now has source-validated PyPI dependency resolution, wheelhouse acquisition, Direct Upstream consent binding and managed inactive-install publication for `darwin/arm64/metal` / CPython 3.14. MLX-LM live PyPI acquisition and managed installation have not yet been reported. Neither source validation nor inactive Registry publication establishes Batch 5 activation/readiness or Batch 6 model-backed inference.

**MLX-LM Runtime-1 source-validation evidence:** developer-reported validation on `main` at `3204ff1d8ab43659ed7b82484f85dc309a815aa0` passed 116 focused Backend tests, targeted Ruff, `python -m compileall -q agent api tests`, and repository-root `git diff --check`. The exact command/results are recorded in [Validation Log](../history/VALIDATION_LOG.md). This is not a live wheelhouse acquisition or managed installation smoke.

**Diffusers macOS Runtime-1 source implementation (2026-11-30):** the standalone engine card now reviews a pinned official PyPI closure (`torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`) for macOS 15+, arm64/Metal and CPython 3.11–3.14. After explicit one-time consent, Backend downloads exact wheels from `files.pythonhosted.org`, checks each size/SHA-256 against PyPI release metadata, supports progress/cancellation, installs offline into a managed venv, checks `pip check` and Diffusers/CogVideoX/MPS imports, and publishes an inactive Registry record. PyPI metadata hashes do not authenticate publishers; publisher provenance and signed-candidate binding remain false. This is package installation only, not MPS video inference. Focused Backend/Dart regression source has been added; local unittest, Ruff, compileall, Dart format/analyze/test and live target-host install validation are pending.

**MLX-LM resolver corrections:** the resolver skips invalid PEP 440 release keys and discovers dependency versions through the bounded PEP 691 JSON Simple API rather than the unbounded project-level PyPI release-history response. Stable candidates are derived from non-yanked wheel filenames, with version-specific metadata fetched only for the bounded candidate set. The resolver retains an 8 MiB cap for pinned root-release and dependency version-release metadata and now uses a separate 16 MiB cap for PEP 691 Simple Index responses, with the 16,384-file, 2,048-version, 32-candidate, request, package and deadline bounds unchanged. The Desktop-reported `pydantic-core` response was 8,447,184 bytes, exceeding the former shared cap by 58,576 bytes. A regression fixture accepts a valid Simple Index response above 8 MiB. The source correction is committed; local unittest, Ruff, compileall and diff validation are pending. This is not an operational acceptance result.

**Production boundary:** Direct Upstream paths use exact official PyPI metadata and explicit candidate review; they do not fabricate signed Manifest v2 identity or claim publisher identity verification. For MLX-LM, `publisher_identity_verified=false` and `signed_candidate_bound=false` remain explicit. Each other Runtime still requires its own source, trust, dependency, target and release evidence. Production acquisition remains fail-closed wherever required candidate/trust inputs are absent.

## Canonical Phase-II batch boundaries

Follow the ownership and exit criteria in [ADR-123](../architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md):

1. **Batch 1 — Runtime Installability Audit:** official source, target, package family and dependency evidence.
2. **Batch 2 — Signed Catalog & Manifest:** immutable target-bound candidates, dependency closure, provenance and authorization contract.
3. **Batch 3 — Install Workflow Integration:** Runtime card, consent, durable operation, progress and cancellation.
4. **Batch 4 — Installation Strategies:** package-family-specific acquisition/install, managed environment, install-time verification and installed-but-inactive Registry publication. Only failed-install transaction cleanup belongs here.
5. **Batch 5 — Activation & Health:** activation transition, active Registry consistency, Adapter health/readiness and failed-activation rollback.
6. **Batch 6 — Model-to-Runtime Execution:** active Runtime selection, model compatibility and real model-backed execution.
7. **Batch 7 — Lifecycle Management:** update, uninstall, version retention and restart/reconciliation recovery.

**Non-overlap rule:** Batch 4 Registry publication is inventory registration of an inactive installation, not activation. Its transaction recovery is not Batch 5 activation rollback or Batch 7 lifecycle recovery. Batch 4's install-time import/version checks are not Batch 5 health/readiness probes.

**Next Batch 4 acceptance gate:** run and record a real OpenVINO PyPI-to-managed-venv installation smoke on the target host. Do not claim Batch 5/6/7 completion from Batch 4 source tests or installation publication.

Batch 1 audit: [30-runtime installability audit](RUNTIME_INSTALLABILITY_AUDIT.md). Batch 2 contract: [Trusted Runtime Catalog](../protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md) and [Runtime Release Signing](../protocols/RUNTIME_RELEASE_SIGNING.md).
---

## 2026-11-27 — TensorFlow Lite BERT-style embeddings adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a narrow TensorFlow Lite text-embedding driver for local BERT-style TFLite encoders on macOS arm64 CPU. It requires an existing app-managed Python environment with TensorFlow and Tokenizers, plus local root-level `model.tflite`, `config.json` and `tokenizer.json`. The model must be a TFLite FlatBuffer (`TFL3`) with static rank-2 token inputs named for input IDs, attention mask and optionally token types; input tensors must be int32/int64, and the selected output must be a finite float rank-2 pooled vector or rank-3 token representation. Rank-3 outputs are attention-mask mean pooled. Dynamic sequence shapes, unsupported input names/dtypes, quantized outputs, and unsupported generation-only controls fail closed. The interpreter is invoked with an explicit CPU-compatible environment, bounded thread count, serialized execution, offline process isolation and deadline/output/model limits. Health probing checks TensorFlow/Tokenizers imports and CPU device availability, not model readiness. The exact target is `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, SavedModel, generic TFLite, vision/audio or text-generation support is claimed. The unchanged 30-entry registry now has 18 implemented drivers and 12 fail-closed declarations. Developer-reported focused local validation passed: 34/34 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real model-backed embedding, tokenizer/model compatibility, vector quality, dependency provisioning, Desktop integration and operational acceptance remain open.

 Official API basis: https://www.tensorflow.org/api_docs/python/tf/lite/Interpreter. TensorFlow 2.21.0 publishes macOS arm64 CPU wheels for CPython 3.10–3.13: https://pypi.org/project/tensorflow/2.21.0/.

## 2026-11-27 — MediaPipe TextEmbedder TFLite CPU adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a source-specific MediaPipe TextEmbedder adapter for local TFLite text embeddings on macOS arm64 CPU. It requires an existing app-managed Python venv with MediaPipe Tasks and a local root-level `model.tflite` artifact (or a selected `.tflite` file). The adapter explicitly selects MediaPipe's CPU delegate, calls the documented `TextEmbedder.create_from_options()` / `embed()` API, returns the first floating-point embedding, validates the TFLite FlatBuffer identifier and finite bounded output, runs offline, serializes inference, and bounds prompt/model/output/deadline. It rejects non-default generation-only controls rather than implying that token/thread/context options apply to embeddings. The declared target is only `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, image/audio, object detection or generic TFLite execution is claimed. Health checks verify imports and CPU delegate availability, not model readiness. The registry now has 17 implemented drivers and 13 fail-closed declarations across the unchanged 30-entry catalog. Model metadata/tokenizer compatibility and real embedding quality require a model-backed smoke test. No package, model or Runtime is downloaded or installed. Developer-reported macOS focused validation passed: 35/35 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real model-backed TFLite embedding, model/tokenizer compatibility, embedding quality, provisioning, Desktop integration and operational acceptance remain unverified.

Official API basis: https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python, https://developers.google.com/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder and https://developers.google.com/edge/api/mediapipe/python/mp/tasks/BaseOptions. MediaPipe's Python Tasks setup guide lists macOS Apple Silicon support and Python 3.9–3.14: https://developers.google.com/edge/mediapipe/solutions/setup_python.

## 2026-11-27 — ONNX Runtime CPU embeddings adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Implemented a narrow ONNX Runtime inference path for BERT-style text embeddings on Linux x86_64 CPU. The adapter runs an existing app-managed Python venv offline, requires local `model.onnx`, `tokenizer.json` and `config.json`, validates graph input/output metadata at execution, and uses CPUExecutionProvider plus attention-mask mean pooling. It supports the `embeddings` task and normalized `feature_extraction` metadata alias; it does not claim generic ONNX support or text generation. Developer-reported macOS focused validation PASS: 38/38 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real Linux model-backed inference and embedding quality remain pending. The source registry inventory is now 16 implemented and 14 deferred identities (30 total). No package/model download, installation or Runtime provisioning is included.

## 2026-11-27 — ExecuTorch Phase-I local PTE LLM-runner adapter (LOCAL VALIDATION PENDING)

The `executorch` catalog identity now has a source-specific driver for local `.pte` text generation on Linux x86_64 CPU. The adapter requires an existing app-managed Python venv with the upstream ExecuTorch LLM Runner Python bindings and one root-level `.pte` model plus exactly one root-level JSON or SentencePiece tokenizer. It calls the documented `MultimodalRunner.generate_text` API with a text input, offline environment, bounded inputs/output/deadline and serialized process lifecycle. The Python/C++ LLM Runner API is explicitly experimental upstream. Exported model/operator/delegate compatibility, tokenizer matching and actual CPU generation remain model-specific acceptance requirements. This Phase-I slice performs no model export, package install, Runtime provisioning, acquisition or Desktop change. Local Backend unittest, Ruff and compileall are pending; real model-backed generation and operational acceptance are unverified. Inventory: 15 implemented drivers and 15 fail-closed declarations across the unchanged 30-entry catalog. Official references: https://github.com/pytorch/executorch/blob/main/extension/llm/runner/README.md and https://docs.pytorch.org/executorch/stable/llm/run-with-c-plus-plus.html.

---

## 2026-11-27 — OpenVINO GenAI CPU model/device/plugin adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The managed registry now composes a source-specific OpenVINO GenAI text-generation adapter for darwin/arm64/macos-arm64/cpu. It requires an app-managed Python venv and a converted OpenVINO model directory containing config.json, IR XML and binary weights. It uses a fixed openvino_genai.LLMPipeline entrypoint and the current DecodedResults.texts result contract, offline filtered environment, bounded inputs/output/deadline, process-group cleanup and one in-flight generation. Device/plugin inventory comes from OpenVINO Core.available_devices; only CPU is accepted for this macOS target. The adapter does not claim generic ONNX graph execution, GPU/NPU support on macOS, package installation, model conversion, Desktop installation or real inference acceptance.

Official basis: OpenVINO 2026 PyPI installation docs restrict macOS inference to CPU; the GenAI API documents LLMPipeline; Core.available_devices reports installed plugin devices. References: https://docs.openvino.ai/2026/get-started/install-openvino/install-openvino-pip.html, https://docs.openvino.ai/2026/openvino-workflow-generative/inference-with-genai.html, https://docs.openvino.ai/2026/api/genai_api/_autosummary/openvino_genai.DecodedResults.html, https://docs.openvino.ai/2026/about-openvino/release-notes-openvino.html and https://docs.openvino.ai/2026/api/ie_python_api/_autosummary/openvino.Core.html.

Source commits: 03c241597658523c55de463df82a420a45b9dd92, 32556f5a01cf2c81407e7f9d7fc00694b493a50a, afd19c1e9e821774104556f94f9bafdf75711dbd, 23e0e5f7468cb747a2fdf0deac9d8d2b99ce5ebb, 1ff3ab0d7b2706fb6569838aa858b2a8b9d549dd, 8b1dfc8ffac4b0fb377cde059d3e59858559bba9, 7bd6bc0a358b6681bd725e7f3de27ddf181d37b1, 67add27b0a587f94c90a146dddefc8906e5461b7, dbfb5deecc39e9964d6be30786941471ef574a49, 08a708af4a15a114be9610ec06e1aaa91c131984, 6727c7cfca2775f3fa6d38d43c972d2872ca2158, 58139afdcab2bbe20f44cb0e687b1623240ae0c3, 19a50b6e98a419aa6cf95e3b973367905a7f9b18, abf677ac19c3c537a374e1704186f533f4d1b194 and 84923905e1e81893ccd452e162748b1fb3bc24f2 and 2c45647b73cbf6852bbd3bd682e26ccc2d150584. Local Backend validation is pending; managed OpenVINO model inventory/provisioning and real model smoke remain open.

---

## 2026-11-27 — MLX-LM inference driver source slice (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The managed adapter registry now composes a dedicated MLX-LM text-generation driver for the exact macOS arm64 CPU target. It requires an app-managed Python virtual environment and a managed model directory, runs the pinned local environment offline through a fixed Python entrypoint, and bounds generation inputs/output/deadline with process cleanup. This does not yet provision the isolated environment, implement a reviewed install candidate, connect a Desktop installation action, or prove real model inference. Developer-local focused validation passed (13/13 tests, targeted Ruff and compileall). Real package provisioning and model generation smoke remain pending. OpenVINO now has a source-specific GenAI CPU driver; its local validation is pending. Other Batch 2 gates include Ollama installation/Desktop/Smoke and whisper.cpp real ASR smoke.

---

## 2026-11-27 — Candidate-bound direct-upstream release review (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Backend now exposes `GET /api/v1/native-inference/runtime-discovery/releases/review`. It resolves one exact source-specific host-compatible release asset and returns a deterministic review fingerprint bound to repository, release tag/URL, asset name/URL, target, size and publisher-declared digest metadata. The response explicitly remains `upstream_release_metadata_only`, `installable=false`, and `not_installed`; the fingerprint is an identity checksum, not a signature or proof that an upstream tag is immutable.

The acquisition endpoint now requires explicit consent plus that exact review fingerprint. It resolves the current release again and compares the fingerprint before downloading; changed or missing review identity is rejected, and a stale review cannot start a download. Desktop's service exposes the review request and sends the fingerprint with the explicit acquisition decision.

This slice still downloads only into managed Runtime download storage. It does not create a managed Runtime Registry record, extract/install/activate/probe a Runtime, or enable inference. Local Backend and Flutter validation is pending; do not treat this source commit as accepted.

---

## 2026-11-26 — Direct-upstream provenance value object (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A typed, immutable provenance record now binds a completed direct GitHub release download to its exact allowlisted repository, release tag/URL, asset identity/URL, host target, byte size and SHA-256 evidence. The deterministic fingerprint is an identity checksum over the recorded metadata and artifact digest, not a publisher signature. Publisher digest absence remains explicit.

The provenance factory independently re-hashes the on-disk archive (regular-file and exact-size checks) rather than trusting only the downloader's returned digest field.

This is an intermediate trust/provenance model only. It is deliberately non-installable and is not accepted by the signed Manifest v2 Registry, consent workflow or installer. The current Ollama Windows x64 download therefore remains a downloaded archive, not an installed Runtime. The next bounded slice must design a separate explicit review/consent contract for this provenance without weakening signed-manifest verification. Archive extraction and managed installation are not part of this commit.

Developer-local tests, Ruff, compileall and diff-check are pending. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama official release acquisition: Windows x64 source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

Added a source-specific Ollama branch to the existing OfficialGitHubRuntimeAcquirer. It admits only the exact official ollama/ollama repository and the standalone ollama-windows-amd64.zip asset for Windows x86_64. The resolver explicitly rejects macOS, Windows ARM64, OllamaSetup.exe, install scripts, and Ollama GPU-variant archives (ROCm/MLX); the download path repeats the same source/target/asset identity checks before writing bytes. The existing bounded download, restricted HTTPS redirect, exact size, local SHA-256 and publisher SHA-256 verification behavior is reused.

The target choice is grounded in the upstream v0.40.18 release asset list and official Windows documentation: the standalone ZIP is the integration/service package, while the EXE is the interactive installer and GPU variants have separate dependency requirements. The supported MYAGENT slice here is Windows x86_64 CPU only; no NVIDIA/AMD/MLX capability is inferred. macOS upstream publishes multiple distinct package forms and no architecture-specific asset identity in the inspected release metadata, so macOS acquisition remains fail-closed pending a separate app-bundle/DMG distribution contract.

**Important boundary:** this commit implements acquisition only. It does not extract or install the archive, create an UMRP candidate, publish an inactive Registry record, activate or probe a Runtime, add a Desktop acquisition action, or prove real inference. runtime_discovery.py continues to advertise only the already-registered llama.cpp Desktop acquisition action. No Runtime is claimed Installed, Active or Ready.

Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70 (source adapter), b103a1e97ad3117964874180fed8d3825cec547c (focused regression tests), 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting).

Developer-local Backend validation is pending. Required commands and exact scope are recorded in docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — Whisper model acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop-specific acquisition gap is now implemented at source level: official repository/task-gated catalog detail, verified root-level GGML artifact listing, explicit single-artifact selection, dedicated `whisper_cpp` task submission and post-completion refresh of the Managed Whisper inventory. The implementation reuses the existing pinned Hugging Face review and package downloader. It does not claim successful local validation or real ASR operation; developer-local Backend/Dart validation and a real audio transcription smoke remain required.

Source HEAD: `93d42ccc77d5f1a57e532ca792827157e17a3ad8`. See `docs/history/VALIDATION_LOG.md`.

---


## 2026-11-26 — whisper.cpp Desktop ASR interaction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing Backend ASR route and Desktop service methods are now connected to a screen-level workflow. The Native Inference screen refreshes the verified Whisper model inventory, allows explicit model and local audio selection, gates dispatch on the exact active `whisper.cpp` Runtime, and renders transcript/error feedback. The panel only uses already-managed verified models; the later 2026-11-26 managed Whisper catalog acquisition handoff entry supersedes the earlier model-acquisition limitation. No alternate downloader, model store, Runtime installer or activation path was introduced.

Developer-local Flutter format, focused widget tests, analyzer and real model-backed transcription smoke remain pending. This closes only the source implementation of the Desktop interaction layer; it does not mark whisper.cpp operationally accepted.

---

## 2026-11-26 — Batch 2 first whisper.cpp ASR driver slice (INITIAL SOURCE STATE; SUPERSEDED BY LATER API/DESKTOP INTEGRATION)

A source-specific `WhisperCppManagedRuntimeInferenceAdapter` now implements bounded local transcription using the official whisper.cpp CLI's JSON output mode. It was initially registered with `execution_ready=False`; the later ASR API integration section below records the authenticated route, safe audio staging, managed model inventory and active Runtime lease dispatch now committed. The checked-in source pin is v1.9.5 at `d1be6fde11ac6e0407606b4e42fe72d34add8037`; the only declared host target is macOS 15+ arm64 CPU per the existing build lock. Windows and accelerator targets are not claimed. Source validation and real ASR smoke are pending.

---

## 2026-11-26 — Ollama driver implementation status

The first source-specific driver is now source-committed: app-owned `ollama serve` process lifecycle, local readiness probe, bounded text generation, local installed-model verification and authenticated managed inference route. Supported host profiles are macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). The release-composed activation controller must be configured with `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the app default remains llama.cpp-cli. Vision, embeddings, upstream release acquisition, installer/dependency closure, and real host inference smoke are not complete. Focused macOS source-level validation has passed (Ollama-specific 156-test suite and Batch 1 regression suite); real runtime smoke and Windows execution remain pending.

# Official Runtime Adapter Roadmap

**Status:** Target scope and direct-upstream acquisition policy approved. Ollama's native text-generation driver and managed dispatch route are source-committed with focused macOS source-level validation PASS; trusted upstream candidate admission, managed installation, model-specific smoke and the remaining first-four drivers are pending.

## 1. Approved targets

The next four Runtime targets, in addition to the existing `llama.cpp-cli` baseline, are:

| Runtime ID | Exact official upstream | Intended task vertical | Distribution path to implement and assess |
|---|---|---|---|
| `ollama` | `ollama/ollama` | Text generation (first source-specific driver implemented); vision and embeddings remain deferred | Official platform release packages; Homebrew is a system-managed fallback, not UMRMP registration |
| `whisper.cpp` | `ggml-org/whisper.cpp` | Automatic speech recognition | Exact upstream release artifacts or a reproducible app-owned build/package |
| `openvino` | `openvinotoolkit/openvino` | Task support must be supplied by the concrete OpenVINO model/plugin adapter; the runtime alone does not imply a task | Intel's official OpenVINO archive/repository distribution; platform and device support must be independently assessed |
| `mlx-lm` | `ml-explore/mlx-lm` | Text generation | Pinned Python distribution in an isolated managed environment; Apple Silicon/macOS compatibility must be enforced |

The official repository identities are already present in the Runtime Discovery allowlist. Exact official upstream releases may now be used as acquisition sources under ADR-120. A release asset is not install authorization by itself: the adapter must resolve exact version/asset/target, obtain explicit consent, download and verify bytes, then bind immutable upstream provenance into the existing managed lifecycle.

## 2. Required implementation slices per Runtime

Each target must have its own source-specific adapter and tests for:

1. Exact official publisher/repository or package namespace identity.
2. Bounded HTTPS metadata retrieval, redirect policy, rate-limit handling and response-size limits.
3. Immutable version and artifact identity; no mutable `latest` reference in an install transaction.
4. Explicit OS, architecture, ABI, accelerator and minimum-OS compatibility assessment. Filenames alone are never sufficient.
5. Distribution-specific dependency closure and safe installation semantics. No arbitrary shell script, post-install command, or user-supplied URL.
6. Producing a typed `OfficialRuntimeReleaseCandidate` with exact repository, immutable release/tag, asset identity, target, license/source metadata, size and digest provenance. Publisher SHA-256 is checked when available; otherwise MYAGENT records a locally computed digest without calling it publisher-authenticated.
7. Fresh candidate review, explicit consent, durable operation, inactive Registry publication, activation, health/capability probes, rollback and recovery.
8. A real inference adapter with explicit model formats and task IDs. No capability is inferred from the Runtime name or upstream README.

## 3. Shared UMRMP lifecycle

The four source adapters must converge on the existing UMRMP path; they must not create a second installer or Registry:

`official source metadata -> exact release resolver -> typed upstream candidate -> consent -> bounded download -> digest verification -> dependency closure -> install -> inactive Registry -> activation -> health/capability probes -> Ready`

Installed, Active and Ready remain distinct states. A source install or successful process launch is not sufficient evidence of model-specific readiness.

## 4. Target-specific constraints

- **Ollama:** its upstream distribution contains a service/runtime layout and platform-specific native payloads. The adapter must model the complete payload and service lifecycle; installing only a CLI executable is insufficient.
- **whisper.cpp:** inference is speech recognition, not text generation. The managed adapter must define audio input constraints, model compatibility and an ASR-specific probe.
- **OpenVINO:** OpenVINO is a toolkit/runtime, not a universal model runner. A concrete device/plugin and model graph path must be registered before a model can be Ready. CPU/GPU/NPU claims require target-specific evidence.
- **MLX-LM:** the upstream project is a Python package built on MLX for Apple Silicon. The implementation must use an isolated Python environment and pinned, verified dependency closure; it must not mutate the application's Python environment. Non-Apple-Silicon hosts are unsupported unless a separately verified upstream backend is implemented.

## 5. Direct-upstream acquisition policy

Direct official-upstream acquisition does not require a MYAGENT-signed Manifest, publisher key provisioning or a MYAGENT-hosted artifact/manifest server. Each adapter must enforce the exact app-owned source allowlist, HTTPS transport, bounded metadata and artifact sizes, immutable version and asset identity, explicit consent, safe dependency resolution and local SHA-256 verification. Publisher SHA-256 is compared when supplied; otherwise the computed digest is recorded as local-only integrity metadata.

The legacy signed Manifest v2 path remains available during migration, but it is not the exclusive install gate for official upstream packages. No arbitrary community source, shell installer, mutable URL or fabricated signature is permitted.

## 6. Acceptance gates

For each Runtime, record independently:
- source metadata tests and target-selection tests;
- adapter tests including malformed metadata, redirect, size, digest and dependency failures;
- Ruff, focused unittest and compileall results;
- developer-run host installation using an exact official upstream candidate;
- Registry, activation, probe, rollback and restart-recovery evidence;
- model-specific real inference test and task-level output validation.

No Runtime is declared complete until all gates relevant to its supported target pass. Tests are run by the developer locally; source commits and GitHub Actions are not substitutes for local validation.

## 2026-11-26 — whisper.cpp ASR dispatch integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Completed the Backend dispatch slice after the source-specific CLI driver: a dedicated whisper_cpp model-package acquisition identity restricted to ggerganov/whisper.cpp, pinned revision, one .bin artifact and ASR source metadata; completed digest-verified model inventory; authenticated multipart transcription endpoint; active whisper.cpp Runtime and exact host-target resolution; activation execution lease; bounded temporary audio staging, size/type/deadline/thread/language controls; and cancellation-safe process cleanup. Desktop service methods expose model inventory and transcription without introducing a second model store or downloader.

The implementation does not claim successful local test execution or real transcription. The next acceptance step is developer-local Backend/Dart validation, followed by installation/activation of the signed Runtime and a real audio fixture smoke on the declared macOS arm64 CPU target. The Native Inference screen workflow and Windows support remain open.


## 2026-11-27 — PyTorch TorchScript embeddings driver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The PyTorch descriptor now has a source-specific, offline TorchScript embeddings adapter for the exact macOS arm64 CPU target. The accepted bundle is local `model.pt` + `config.json` + `tokenizer.json`; it loads a TorchScript ScriptModule on CPU, tokenizes locally, validates a two-/three-input forward signature, and emits finite embeddings. The adapter does not accept arbitrary state dictionaries or pickle checkpoints, does not expose MPS/GPU or generic PyTorch execution, and does not provision packages or models. The 30-descriptor registry now contains 19 implemented drivers and 11 fail-closed declarations. Focused developer-local validation is pending; real model-backed execution, model/tokenizer compatibility, embedding quality, provisioning, Desktop integration and operational acceptance remain open.
