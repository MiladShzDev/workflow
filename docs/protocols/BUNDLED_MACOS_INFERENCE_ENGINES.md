## 2026-11-16 — Xcode staging completeness gate includes llama-server

The existing Hugging Face package lifecycle already stores the main GGUF and its mmproj sidecar together in one revision-scoped package directory. The model inventory intentionally exposes only the main GGUF as a selectable model; the projector is not a second chat model. Ordinary image turns dispatch through the verified `llama-server` path.

A packaging defect allowed Xcode's existing-payload guard to classify an app as complete when `llama-cli`, `llama-gguf`, `whisper-cli`, and metadata were present even if `llama-server` was missing. That silently left text inference operational while image inference remained unavailable. The guard now also requires an executable `llama-server`. An existing incomplete app fails the build and must be rebuilt cleanly; the staging script deliberately does not overwrite existing executable payloads. Local Backend tests, macOS build/signing, and a real Gemma image request remain required before acceptance.

## 2026-11-11 — Latest developer-reported GGUF runtime/API smoke result (MACOS DEBUG; LIMITED PASS)

- The tested Debug app bundle's llama.cpp executable reports `0.7.0-dev (build 11669, commit 620d2225c)`, Darwin arm64. Apple M4 device discovery reports `MTL0` with 12124 MiB total memory.
- `dolphin3-ollama.gguf` loaded as `Q4_K - Medium` and produced non-empty text through standalone CLI (reported 20.5 tokens/s generation) and the direct Backend GGUF generation API (HTTP 200, `status=completed`, `model_loaded=true`).
- After the API generation, status reported `BUNDLED_RUNTIME_VERIFIED`, signature/digest verified, `verified_for_generation=true` and `ready_for_generation=true`.
- This validates one macOS Apple M4 Debug bundle, llama.cpp and one local GGUF model. It does **not** accept the Release distribution, Developer ID signing/notarization, Windows, ONNX Runtime, MLC LLM, whisper.cpp, other model families, or the full Native Inference phase. API response does not independently prove Metal device selection or API-path GPU utilization. Automated suites and complete Desktop UI E2E remain open.
- Evidence provenance and exact request/results: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — GGUF Chat generation و readiness نهایی روی Apple M4

- توسعه‌دهنده اجرای Backend از طریق `backend/scripts/run_local_backend.sh` را گزارش کرد. status API runtime داخل app bundle را با `BUNDLED_RUNTIME_VERIFIED`، امضای معتبر و artifact digest تأییدشده شناسایی کرد.
- مدل `dolphin3.gguf` از Desktop پاسخ غیرخالی دقیق `GGUF runtime is working.` را تولید کرد.
- status پس از generation شامل `verified_for_generation=true` و `ready_for_generation=true` بود؛ target برابر `darwin/arm64`، Metal پشتیبانی‌شده و `setup_required=false` گزارش شد.
- این developer-reported smoke test مسیر launcher، bundle verification و GGUF Chat generation را برای app bundle آزمایش‌شده تأیید می‌کند. این شاهد به معنی پذیرش Release package یا تمام engineهای تعریف‌شده در این سند نیست. Computer Use و disclosure خارج از محدودهٔ GGUF Chat هستند و gateهای آن‌ها تغییر نمی‌کنند.

---

## 2026-11-05 — مسیر اجرای Backend توسعه با Runtime داخل app bundle

در اجرای دستی Backend با `uvicorn main:app`، متغیر `MYAGENT_APP_BUNDLE_PATH` به‌صورت خودکار از محیط Flutter به پردازش مستقل ترمینال منتقل نمی‌شود. در این حالت `RuntimeRegistry` عمداً فقط مسیر صریح یا runtime فعال‌شده در storage را بررسی می‌کند و ممکن است `RUNTIME_NOT_INSTALLED` برگرداند، حتی اگر یک candidate محلی قبلاً با موفقیت مستقیماً اجرا شده باشد.

برای جلوگیری از تکرار این خطا، پس از ساخت Debug app با payload کامل، Backend توسعه را از ریشهٔ repository با اسکریپت زیر اجرا کنید:

```bash
bash backend/scripts/run_local_backend.sh
```

اسکریپت مسیر Debug و سپس Release را فقط در محل‌های استاندارد build بررسی می‌کند؛ در صورت نیاز می‌توان مسیر دقیق را با `MYAGENT_APP_BUNDLE_PATH=/absolute/path/to/desktop.app` تعیین کرد. اسکریپت وجود `llama-cli`، candidate metadata و staged inventory را بررسی می‌کند و همان app bundle را به Backend معرفی می‌کند. سپس verifier اصلی API همچنان SHA-256، revision، معماری و امضاهای app و executable را مستقلاً کنترل می‌کند. این اسکریپت Runtime نمی‌سازد، دانلود نمی‌کند، نصب نمی‌کند و readiness را دور نمی‌زند.

اگر اسکریپت اعلام کرد payload وجود ندارد، مسیر staging/build باید بررسی شود؛ فایل مدل GGUF را حذف یا دوباره دانلود نکنید. این launcher فقط مسیر صحیح Backend توسعه را برقرار می‌کند و جایگزین تست واقعی generation نیست.

## 2026-10-27 — Bundle-to-GGUF prompt path wired; target-Mac validation required

- Added a macOS-only verifier for the staged llama.cpp payload: app-bundle path, pinned source revision metadata, inventory path/size/SHA-256, nested and outer code signatures, symlink/path containment, and arm64 architecture.
- Xcode now stages available candidates before signing the outer app; nested executables are signed first. Debug builds without a candidate remain buildable but Native Inference stays disabled; Release builds fail closed if no candidate payload exists.
- Backend resolves only the executable inside the app bundle when launched by Desktop, verifies it before generation, invokes the no-shell GGUF service only after verification, and records generation verification only after a non-empty response.
- Added focused API and bundle-verifier regression tests. No local Python tests, Xcode build, signature verification, or model-backed generation were run in this environment. Current candidates include llama.cpp and whisper.cpp only; ONNX Runtime/MLC LLM and the all-engine release gate remain open. A production Developer ID Team ID trust pin/notarization is not provisioned by this change.
- Status: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; no real inference success is claimed until target-Mac checks pass.

---

> **Implementation update — 2026-10-27:** The legacy engine catalog/install endpoints and source-build fallback UI/router have been removed from the active app/API surface in a bounded source batch. This does not mean any native engine is bundled or ready. Runtime readiness remains fail-closed; local Backend/Flutter validation could not be run in this environment. See `docs/history/VALIDATION_LOG.md`.

# Bundled Inference Engines for macOS Apple Silicon

**Status:** ARCHITECTURE DECISION ACCEPTED FOR IMPLEMENTATION; BINARY PACKAGING AND VALIDATION OPEN  
**Target:** macOS arm64 (Apple Silicon)  
**Related:** ADR-066, MODEL_SOURCE_LIFECYCLES.md, docs/desktop/

## Decision

MYAGENT will not present or use a runtime-engine catalog, query upstream engine releases, or download inference-engine executables/libraries at application runtime on the macOS Apple Silicon target. The release build must bundle the approved engine runtimes inside the signed application package.

Initial engine families:

1. **llama.cpp** — GGUF LLM execution; Metal enabled when the built artifact and host capability support it.
2. **ONNX Runtime** — ONNX model execution; include the CoreML Execution Provider in the arm64 macOS build where its build and runtime checks pass.
3. **MLC LLM** — compiled LLM deployment engine. Its engine/compiler/runtime components and the model-specific compiled library/metadata must be packaged as a compatible set; a generic binary alone is not proof that an arbitrary model can run.
4. **whisper.cpp** — local speech-to-text runtime, using supported Apple Silicon acceleration where verified.

## Packaging contract

- Native engine artifacts are produced by a pinned, reproducible release pipeline and copied into the macOS .app bundle (for example, Contents/Frameworks for dynamic libraries and Contents/Resources/InferenceEngines for resources/manifests). Final paths must match the actual macOS packaging layout.
- Every engine has a checked-in source/third-party metadata record: upstream repository, immutable source revision, license/SPDX identifier, build options, expected artifact paths, architecture, enabled acceleration providers, artifact SHA-256, and validation status.
- Build-time source acquisition is a release/build responsibility, never a runtime engine download. Release artifacts are signed with the app and nested executable code is signed/notarized according to the macOS release pipeline.
- Runtime discovery becomes a local inspection of the application bundle. It must not call a remote engine catalog or treat an arbitrary PATH executable as bundled.
- A missing, corrupt, wrong-architecture, unsigned, or unvalidated engine is reported as unavailable/unverified. No engine is called ready until its native smoke test succeeds.
- Runtime engines and model weights are separate lifecycle objects. This decision does not bundle every model or authorize automatic model downloads. Model files remain separately selected/provisioned unless a later product decision explicitly selects and licenses default models.
- The online model catalog, if retained, is for model discovery only; it must not be used to discover or install engine binaries.

## Engine-specific requirements

| Engine | Required bundled proof |
|---|---|
| llama.cpp | arm64 executable/library, pinned source revision, Metal/CPU build identity, GGUF load and real generation smoke test |
| ONNX Runtime | arm64 library, CoreML EP availability reported by the built runtime, a representative licensed ONNX model inference test |
| MLC LLM | compatible runtime/compiler components plus a model-specific compiled library and config; real generation test on the supported macOS/Metal target |
| whisper.cpp | arm64 executable/library, pinned source revision, real transcription smoke test using an explicitly provisioned Whisper model and a small test audio fixture |

## Security and release acceptance

- Do not ship placeholder files or download engine binaries on first launch.
- Do not claim all four engines are bundled merely because source code or build recipes exist in the repository.
- Verify every packaged native binary's architecture and linked-library closure; reject unexpected writable or external executable paths.
- Keep model input/output untrusted and behind the existing MYAGENT inference/provider safety boundaries.
- Keep engine build logs, SBOM/license notices, artifact hashes, signing/notarization evidence and smoke-test results as release artifacts.
- If any engine cannot be built, signed, packaged and tested on the release runner, report it as unavailable in that build rather than silently downloading it.

## Current implementation status

This document records the intended architecture, not proof that the binaries are already bundled. The active Native Inference UI/API surface no longer exposes runtime catalog checks, runtime install operations, or the source-build fallback. Some legacy internal runtime acquisition modules and historical tests/docs may remain for a later reference-audited cleanup. The repository does not yet contain accepted packaged artifacts for all four engines. Phase acceptance remains blocked until a signed macOS arm64 package includes all four engines and the target-device smoke tests pass.



## Fixed packaging contract — 2026-10-27

The machine-readable inventory is `desktop/assets/inference_engines/bundled_engines_manifest.json`. The release toolchain/source baseline is `desktop/macos/InferenceEngines/build-lock.json`. Both are **pinned but not build-validated** in this change. The app must continue to report every engine as `not_packaged` until actual artifacts and local Apple Silicon evidence exist.

### Immutable source pins and licenses

| Engine | Version pin | Immutable source commit | Upstream license | Required build profile |
|---|---|---|---|---|
| llama.cpp | `v0.7.0` | `620d2225cc436ab0b001e3200e590e3b286ef9ab` | MIT | Release, arm64, macOS 15.0 minimum, Metal embedded/enabled, `GGML_NATIVE=OFF`, CPU fallback; CLI only, no server/network fetch |
| ONNX Runtime | `v1.31.1` | `6af1a932e2286d5c58166085d24c68783033edee` | MIT | Release shared library, arm64, `--use_coreml`; CoreML EP must be present and actually selected by smoke test |
| MLC LLM | immutable `main` snapshot dated 2026-10-06 | `8978ea9aec626d64096aaa92fbc89bda2e3ea802` | Apache-2.0 | arm64-apple-darwin, Metal; recursive submodules pinned to source gitlinks. No stable release tag was returned by the upstream releases endpoint when the pin was prepared, so this commit is used instead of a floating branch |
| whisper.cpp | `v1.9.5` | `d1be6fde11ac6e0407606b4e42fe72d34add8037` | MIT | Release, arm64, `GGML_METAL=ON`, `WHISPER_COREML=ON`, `WHISPER_COREML_ALLOW_FALLBACK=OFF`, `WHISPER_CURL=OFF`, `WHISPER_SDL2=OFF`; CLI enabled, server/tests disabled in release artifact |

The source version and commit are both recorded intentionally: tags are human-readable, while the commit SHA is the identity used for checkout and verification. For annotated tags, the commit above is the dereferenced commit, not the tag-object SHA.

### Toolchain and dependency lock

`desktop/macos/InferenceEngines/build-lock.json` records the pinned baseline: Xcode 16.4 (16F6), macOS SDK 15.5, deployment target 15.0, CMake 3.31.6, Ninja 1.12.1, Git 2.49.0, Python 3.12.9 and LLVM 19.1.7. This is a **candidate lock, not a claim that the selected source commits have already built successfully with it**. A failed build must be resolved by a reviewed lock update and full rerun; do not silently use a newer host toolchain.

Dependency rules:

- Build on a native Apple Silicon host. Set `CMAKE_OSX_ARCHITECTURES=arm64`, `CMAKE_OSX_DEPLOYMENT_TARGET=15.0`, and Release configuration for each CMake-based engine.
- Recursively initialize submodules at the exact gitlink SHAs in each pinned source commit. Record each submodule revision in build metadata/SBOM; do not use branch heads.
- ONNX Runtime must be built from the pinned source with CoreML enabled (official build option `--use_coreml`). Pin the transitive source revisions from the checkout and the Python/protobuf/CMake build dependencies; `--skip_submodule_sync` is permitted only after that exact source tree has been materialized and verified.
- MLC LLM requires its pinned TVM/Relax, tokenizers-cpp, xgrammar and other source submodules, plus a hash-locked isolated Python build environment and pinned LLVM/Metal toolchain. Compiler-only dependencies are not shipped unless a binary dependency scan proves they are needed at runtime.
- llama.cpp and whisper.cpp use the GGML source pinned through their respective source revisions. Do not link to a separately installed Homebrew copy or share a GGML library between different source revisions unless an ABI and source-revision compatibility check explicitly proves it safe.
- No Homebrew paths, developer-machine paths, unpinned package installs, build-time downloads during an offline/reproducibility verification run, or undeclared dynamic libraries may remain in the final dependency closure.

### Exact paths inside `desktop.app`

All paths below are relative to `desktop.app/`:

| Payload | Required final path |
|---|---|
| llama.cpp executable(s) | `Contents/Frameworks/InferenceEngines/llama-cli`, `.../bin/llama-gguf` |
| ONNX Runtime dylib and headers | `Contents/Frameworks/InferenceEngines/onnxruntime/lib/libonnxruntime.dylib`, `.../include/` |
| MLC LLM runtime libraries | `Contents/Frameworks/InferenceEngines/mlc-llm/lib/libmlc_llm.dylib`, `.../libtvm_runtime.dylib`, `.../libtvm_runtime_extra.dylib` |
| whisper.cpp executable | `Contents/Frameworks/InferenceEngines/whisper-cli` |
| Engine manifest / build metadata | `Contents/Resources/InferenceEngines/bundled_engines_manifest.json`, `.../build-metadata.json` |
| Third-party notices / SBOM / hashes | `Contents/Resources/InferenceEngines/THIRD_PARTY_NOTICES.txt`, `.../sbom.cdx.json`, `.../artifacts.sha256` |
| MLC model compatibility profiles | `Contents/Resources/InferenceEngines/mlc-llm/model-profiles.json` |

The Xcode/macOS packaging phase must copy these paths explicitly; adding the JSON to Flutter assets alone does not package native code. Every executable and dylib is nested code under `Contents/Frameworks` so the code-signing phase can sign it before signing the outer app. Headers and metadata are resources, not executable search paths. Final load commands must use relocatable `@rpath` / `@loader_path` references that resolve only inside the app or to Apple system frameworks.

Model weights remain outside these engine paths and are not included by this contract. A model-specific compiled MLC library is treated as a model compatibility artifact, not a generic runtime binary; it must be explicitly listed in a model profile and approved for distribution before shipping.

### Artifact integrity, signatures and acceptance

The build must generate, from actual staged outputs (never from a guessed value):

1. `build-metadata.json`: source commit, recursive submodule SHAs, exact toolchain versions, complete build flags, target, dependency inventory, build timestamp, and output file list.
2. `artifacts.sha256`: SHA-256 for every staged executable, dylib, framework, and MLC model library/config. Verify hashes before copying and again after copying into the .app.
3. CycloneDX SBOM and `THIRD_PARTY_NOTICES.txt`: direct and transitive components, versions/commit SHAs, SPDX licenses, and required notices. Do not infer the license of model weights from the engine license.
4. Architecture and linkage evidence: `lipo -archs` for every Mach-O, `otool -L` for each executable/library and recursive dependency closure. Reject x86_64-only code, unresolved links, Homebrew paths, undeclared libraries, or unsupported deployment targets.
5. Code-signing evidence: verify every nested code object using `codesign --verify --strict --verbose=2`; sign nested code before the outer app; verify the outer app after signing and verify the notarization ticket on the final release artifact. Hash/signature verification is not a substitute for runtime smoke tests.
6. Runtime smoke tests on Apple Silicon: llama.cpp loads a separately provisioned test GGUF and generates non-empty output; ONNX Runtime reports `CoreMLExecutionProvider` and runs a licensed test ONNX model with that provider selected; MLC runs a model whose profile exactly matches its compiled library/config; whisper.cpp transcribes a short fixture using a separately provisioned Whisper model.

A failed or missing check leaves that engine unavailable. Never convert a build-only success, source checkout, presence of a dylib, signature success, or SHA-256 match into `ready=true`.

### MLC LLM: model-specific compatibility contract

MLC LLM does not have a generic “works with every model” binary contract. For each supported model, `model-profiles.json` must pin all of these fields:

- Stable `model_id`, exact upstream model revision, model-weight SHA-256 and tokenizer revision/SHA-256.
- Exact `mlc-chat-config.json` SHA-256, architecture/model type, quantization, context window and any compile-time overrides.
- Compiled model-library SHA-256, MLC LLM source commit, TVM/Relax gitlink commit, target triple `arm64-apple-darwin`, and device backend `metal`.
- License and distribution review for the model weights, tokenizer, configuration and compiled library independently of the Apache-2.0 MLC runtime license.

At load time every identity field and digest must match exactly. Reject wildcard matching and libraries compiled for x86_64, iOS, Android, WebGPU/Vulkan, another MLC/TVM revision, different quantization, tokenizer, or model configuration. Then run a real short-generation smoke test. If no model profile is pinned and validated, MLC may be described as a packaged engine only after its runtime files are present, but **MLC model generation remains unavailable**. Currently the profile list is empty and no MLC model is approved.

### Current truth

The manifest records fixed source revisions and build contracts, but all four engines remain `not_packaged`; artifact hashes are null because no actual outputs exist. The toolchain/source combination has not been built or smoke-tested in this environment. Do not mark the contract as release-accepted until the local Apple Silicon validation evidence described above is committed to the release record.


## GGUF execution gate hardening — 2026-10-27

The active `POST /api/v1/native-inference/gguf/generate` route returns HTTP 503 with `BUNDLED_RUNTIME_NOT_VERIFIED` before constructing or invoking the GGUF inference service. The current runtime registry resolves configured executable paths but does not provide independently verified application-bundle provenance, code-signature, artifact-digest, and real-generation evidence. This prevents an external `MYAGENT_LLAMA_CPP_EXECUTABLE` from bypassing ADR-066.

This is a fail-closed containment change, not completion of runtime verification. Ollama generation remains a separate local integration and is unchanged. GGUF generation may be re-enabled only after backend-consumable bundle verification and tests prove the packaged engine/model smoke-test contract.


## 2026-11-02 — Xcode staging path source audit and next local acceptance step

- Source inspection confirms `desktop/macos/Runner.xcodeproj/project.pbxproj` already contains the `Stage Inference Engine Candidates` build phase, ordered after `Package Python Backend`. The phase invokes `scripts/stage-cmake-candidates-into-app.sh` when a candidate is selected, before Xcode signs the outer app. The older README statement that staging is not wired into an Xcode phase was stale and has been corrected.
- Candidate selection is explicit through `MYAGENT_ENGINE_CANDIDATE_ROOT`; Debug can omit a candidate, while Release fails closed without one. When more than one local candidate exists, set this variable to the exact candidate directory to avoid ambiguous discovery.
- The staging script verifies candidate profiles and artifact hashes/sizes, copies the three arm64 executables to the flat code-signing directory, signs nested executables, and writes `candidate-build-metadata.json` plus `staged-engine-payload.json`. Readiness and generation flags intentionally remain false.
- `AppDelegate.swift` supplies `MYAGENT_APP_BUNDLE_PATH` to the packaged Backend; `runtime_bootstrap.py` selects only the bundled `llama-cli`; `BundledRuntimeVerifier` checks the bundle path, candidate revision, staged inventory, digest, nested/outer signatures and arm64 before the GGUF API invokes it. The Native Inference screen imports a user-selected GGUF into managed model storage without moving/deleting the source file and calls the GGUF API for generation.
- `verify-bundle.sh` is a separate final audit for the full four-engine release contract (including bundle manifest, build metadata, SBOM, notices, artifact hashes and readiness evidence). It is not the interim two-engine candidate verifier and should not be used to mark this candidate accepted.
- This is a source audit only; no Xcode build, packaging, code-signature verification or in-app generation was executed as part of this documentation correction. The next local gate is a fresh isolated Release build with `MYAGENT_ENGINE_CANDIDATE_ROOT` explicitly set, followed by bundle inspection and a short Dolphin generation from the Native Inference screen. Do not overwrite the existing Release app output or alter readiness flags.
