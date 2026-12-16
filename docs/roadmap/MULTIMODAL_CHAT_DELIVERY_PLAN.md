## Chat model selection UX batch — ADR-085

**Contract:** `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`
**Desktop design:** `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`
**Status:** Initial Desktop source committed; local validation and macOS visual QA pending.

- [x] Define canonical specialty grouping, declared/verified/executable distinction and single-active-model dispatch policy.
- [x] Replace the Composer Provider dropdown with `+ Add Model` specialty picker.
- [x] Add selected specialty-coloured model chips with explicit active/remove actions.
- [x] Reset/prune conversation-scoped selection safely and snapshot one Provider per request.
- [x] Preserve image-generation, attachments, cancellation and Computer Use source paths (regression validation pending).
- [ ] Run focused local Flutter tests, analyzer and formatter; complete macOS visual QA.

This UX batch does not implement new speech/audio/video/embedding adapters and does not change Backend routing.

---

## Chat model selection UX batch — ADR-085

**Contract:** `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`
**Desktop design:** `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`
**Status:** Contract accepted on main; Desktop implementation started. Local validation pending.

- [x] Define canonical specialty grouping, declared/verified/executable distinction and single-active-model dispatch policy.
- [ ] Replace the Composer Provider dropdown with `+ Add Model` specialty picker.
- [ ] Add selected specialty-coloured model chips with explicit active/remove actions.
- [ ] Reset/prune conversation-scoped selection safely and snapshot one Provider per request.
- [ ] Preserve image-generation, attachments, cancellation and Computer Use behavior.
- [ ] Run focused local Flutter tests, analyzer and formatter; complete macOS visual QA.

This UX batch does not implement new speech/audio/video/embedding adapters and does not change Backend routing.

---


# Multimodal Chat — Local Delivery Plan

**Architecture decision:** ADR-083
**Contract:** `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`
**Status:** Batch 1 focused validation confirmed; Batch 2 focused Backend validation passed; Batch 3 real-runtime validation pending; Batch 4 focused Backend/Desktop and Ruff validations passed (developer-reported), hardware acceptance pending; Batch 5 focused Backend (53/53) and Desktop (84/84) tests plus compileall/Ruff passed (developer-reported), Flutter analyzer reports 115 diagnostics and final format/full-suite checks remain pending; Batch 6 acceptance protocol and Backend image-lifecycle integration regression committed, local full-suite and Apple Silicon evidence pending. See `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.
**Execution policy:** local only · exact model selected manually · explicit or source-bounded Auto capability task mode · highest quality

## Product outcome

One ordinary Chat conversation supports text generation, image understanding, image generation and image editing through exact user-selected local models/runtimes. The user explicitly enters image mode and selects the exact image model; task may be explicit or inferred from source-image presence within that selected model's verified capabilities. No remote/cloud execution, automatic model selection, model substitution or fallback is allowed.

This is a target, not a claim that all four capabilities currently work. Repository review found current Local GGUF/Ollama text generation and bounded image-understanding routes. It did not establish an accepted local image-generation or image-editing runtime.

## Delivery batches

### Batch 1 — Capability contracts and manual local admission

- [x] Record local-only, manual-routing and highest-quality policy in ADR-083.
- [x] Define task identifiers and declared-versus-verified capability evidence.
- [x] Add a deterministic registry that resolves only the exact user-selected local model/runtime.
- [x] Reject remote execution, unverified capability, missing model and implicit fallback.
- [x] Add focused Backend unit tests.
- [x] Developer local focused Backend test/compile validation and full-range `git diff --check` confirmed (developer-reported; see Validation Log).

### Batch 2 — Asset Management

- [x] Add a dedicated Backend ChatAssetManager, separate from Computer Use VisualEvidenceStore.
- [x] Generate opaque asset IDs and bind transient assets to exact request/conversation ownership.
- [x] Fully decode one JPEG/PNG/WebP frame with pinned Pillow after enforcing 4 MiB, 8192-axis and 4,194,304-pixel bounds.
- [x] Enforce 64-entry / 16 MiB transient quotas, 15-minute TTL and process-shutdown cleanup.
- [x] Keep inputs and generated outputs transient by default; reject persistence of user-input assets.
- [x] Persist generated outputs only after explicit authenticated Desktop save; enforce 256-entry / 512 MiB saved quotas.
- [x] Publish private files atomically with SHA-256 manifest, integrity checks, symlink/traversal guards and staging cleanup.
- [x] Record source asset lineage for generated/edit outputs.
- [x] Wire request-scoped `clear_request` into AgentContainer terminal cleanup: inputs clear on completion; all transient assets clear on failure/cancellation.
- [x] Add authenticated local list/metadata/content/save/delete API; never return local paths.
- [x] Add manager/API regression tests for ownership, decoder rejection, quotas, expiry, symlinks, traversal, integrity, partial writes and cleanup.
- [x] Developer local focused Backend tests, targeted compileall and diff-check: **51/51 tests passed**; all listed commands completed without reported errors (developer-reported, 2026-11-17).
- Initial macOS symlinked-ancestor path canonicalization failures and the subsequent missing-assets-directory inventory regression were corrected; the symlinked-ancestor and empty-inventory regressions now pass. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence provenance.
- [ ] Integrate inference adapters and Chat UI with opaque asset IDs (later orchestration batch; legacy Base64 routes remain unchanged).

### Batch 3 — Local image generation runtime

- [x] Review and select MLX-Gen `0.38.0` as the initial Apple Silicon engine; integrate through its documented public CLI.
- [x] Add a managed-runtime adapter that requires macOS arm64, explicitly verified Metal, the pinned runtime release and the managed runtime directory.
- [x] Extend the existing Local AI Setup Hugging Face package task/downloader with `package_type=mlx_image`; keep GGUF as the default and retain the existing task journal, credentials, resume, cancellation and managed model store.
- [x] Add LFS SHA-256 and Git blob SHA-1 verification for nested model snapshot files.
- [x] Add exact model activation, runtime/model fingerprints, text-to-image capability inspection and declared-versus-verified evidence.
- [x] Add offline, bounded, serial generation with timeout/process cleanup and ChatAssetManager transient output registration.
- [x] Add focused Backend regression source and expose image package download, downloaded-model inventory, exact activation and transient generation through the existing Desktop service.
- [x] Complete image-model discovery/file-list/activation presentation in the visible Local AI Setup screen using the existing Hugging Face catalog and shared model-package task lifecycle.
- [ ] Run focused Backend tests, compileall, formatting/static checks and Desktop service tests locally.
- [ ] Provision the pinned runtime on Apple Silicon and complete a real image generation, transient asset retrieval and explicit save/reload check.
- [ ] Validate cancellation, timeout, memory-pressure refusal and network isolation on the target Mac.
- Runtime and model installation are separate: this batch reuses the existing model download lifecycle but requires the pinned MLX-Gen runtime to be provisioned in managed `runtimes/mlx-gen`. It does not auto-install executable code.
- The adapter does not claim capability VERIFIED at activation. Only a successful real generation registers the exact model/runtime pair as verified.
- See `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`. Until local and real-device checks pass, Batch 3 remains implementation-complete but not accepted.

### Batch 4 — Local image editing runtime (FOCUSED BACKEND UNIT TESTS PASS; FULL ACCEPTANCE PENDING)

- [x] Extend the pinned MLX-Gen adapter with model-capability-gated image-to-image edit/reference and latent variation modes.
- [x] Add an authenticated local edit endpoint accepting request-bound opaque source/mask asset IDs.
- [x] Preserve source assets and publish a distinct generated output with source lineage; persistence remains explicit through the existing save API.
- [x] Gate inpainting on explicit per-model masked-edit capability; validate source/mask ownership and dimensions and normalize white-repaint/black-preserve mask semantics.
- [x] Reuse offline execution, serial concurrency, timeout, cancellation/process reaping and temporary cleanup.
- [x] Add focused capability parser, registry and Desktop service regression source.
- [x] Developer-reported focused Backend unit tests: **51/51 passed** across MLX-Gen adapter, edit API, capability registry and Chat asset modules (2026-11-17; exact command in Validation Log).\n- [x] Developer-reported targeted Backend `compileall` completed without errors.\n- [x] Developer-reported Ruff 0.17.5 check on all six targeted Backend files: **All checks passed** (2026-11-17; see Validation Log).\n- [ ] Review and commit formatter changes from `dart format` (two local files changed; diff not yet supplied).\n- [x] Developer-reported `flutter test test/native_inference_service_test.dart`: **71/71 passed**.\n- [ ] Run full-range `git diff --check` after reviewing/committing the local formatter diff.
- [ ] Provision the pinned runtime and verify image-to-image and inpainting on exact models that report those capabilities; complete visual QA and save/reload checks.
- [ ] Validate cancellation, timeout, low-memory refusal and offline network behavior on target Apple Silicon.

### Batch 5 — Unified Chat orchestration and UI (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- [x] Add an image-mode entry point to the ordinary Chat composer without changing the existing text/vision provider path.
- [x] Require explicit selection of one exact downloaded local image model; do not auto-select, rank, substitute or fall back to another model.
- [x] Add explicit Generate/Edit choices and a user-visible Auto capability mode: infer generation when no source image exists; infer source editing when an attached or saved source image exists.
- [x] Constrain source editing to modes reported by the exact selected model (`edit` preferred, otherwise `variation`); unsupported capability fails closed.
- [x] Render transient generated output inside the conversation and persist an opaque asset marker so explicitly saved images can be reloaded from transcript history.
- [x] Provide a saved-image library picker and reuse saved output as a later source image.
- [x] Add stage-level progress, request-scoped HTTP cancellation, Backend disconnect monitoring/process cancellation, stable diagnostic messages and partial-success reporting when generation finishes but preview retrieval fails.
- [x] Keep generated outputs transient until the user explicitly saves them; preserve source assets and lineage.
- [x] Keep Computer Use text-only and isolated.
- [x] Developer-reported focused Backend image/capability/asset tests: **53/53 passed**; targeted `compileall` completed without errors; targeted Ruff: **All checks passed**.
- [x] Developer-reported focused Desktop image asset/task policy/controls/NativeInference tests: **84/84 passed**.
- [ ] Flutter analyzer cleanup/classification: 115 diagnostics were reported, including 3 unnecessary non-null assertion warnings and existing info/deprecation diagnostics; no analyzer errors were reported. Do not treat this as a clean analyzer pass.
- [ ] Final formatter check, full Backend/Flutter suites and full-range diff-check remain pending.
- [ ] Real Apple Silicon, visual, persistence/restart, full conversation and packaged acceptance are deferred to Batch 6.

### Batch 6 — End-to-end acceptance (IN PROGRESS; LOCAL/HARDWARE EVIDENCE PENDING)

- [x] Add a Backend integration regression for generate → edit → explicit save → manager restart → saved asset reload, using a deterministic fake adapter (does not prove real MLX execution).
- [x] Add a Flutter timeline widget regression for generated-image rendering, internal marker suppression and explicit save callback identity; avoid redundant metadata I/O when message bytes/state are already loaded.
- [x] Add the detailed local validation, Apple Silicon benchmark and full ordinary-Chat acceptance procedure: `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.
- [ ] Run the complete Backend unittest discovery suite and full Flutter test suite locally; run formatter, analyzer and targeted static checks.
- [ ] Run the exact downloaded MLX-Gen model on Apple Silicon for generation and capability-supported editing/inpainting.
- [ ] Measure cold/warm latency, MLX-Gen child-process peak RSS, available RAM, output dimensions/size and stability across repeated runs.
- [ ] Complete one ordinary Chat conversation covering text, image analysis, generation, follow-up analysis, source reuse/edit, explicit save and restart reload.
- [ ] Verify cancellation/process reaping, low-memory refusal, timeout, ownership isolation and offline/no-remote behavior.
- [ ] Complete packaged macOS acceptance and record visual-quality evidence using reproducible prompts/seeds/settings.

Batch 6 is not accepted until the applicable gates have local evidence. Mocked integration tests do not substitute for the real-model/device run.

## Gates and non-goals

- No generation/editing capability is advertised until its local adapter and model/runtime have passed capability-specific validation.
- The existing GGUF/Ollama vision routes are retained; this plan does not migrate or widen Computer Use.
- Provider/model outputs remain untrusted and cannot bypass ActionProtocol, ActionValidator or ActionExecutor.
- Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED; its trusted catalog, acquisition, model lifecycle, provider integration and packaged acceptance gates remain authoritative.
