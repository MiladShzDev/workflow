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
