# Multimodal Chat — Batch 6 Acceptance Protocol

**Scope:** final integration and target-device acceptance for Batches 1–5.
**Branch:** `main`
**Status:** Backend full-suite, focused Ruff and compileall PASS (developer-reported); Flutter focused image-chat tests PASS (102/102) and earlier full suite PASS (603/603, not rerun in this update). Post-fix `flutter analyze --no-pub` reports 110 infos, zero warnings and zero errors (developer-reported); analyzer infos remain open. The 11 targeted Dart files passed the formatter check. Apple Silicon model, performance, visual-quality, offline, failure-path and full-conversation acceptance remain pending.
**Execution policy:** local-only · exact manually selected model/runtime · no fallback or substitution.

This document is the acceptance record template and repeatable procedure. Source-level tests and mocked adapters do not count as proof that MLX-Gen ran successfully on Apple Silicon.

## 1. Required local software validation

Run from the repository root after pulling the latest `main`. Do not stage or modify local runtime data, request fixtures, app-state data, or the developer's Xcode scheme.

### Backend — full test suite

From `backend/`:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

Targeted multimodal regression suite:

```bash
python -m unittest \
  tests.test_multimodal_capabilities \
  tests.test_chat_asset_manager \
  tests.test_chat_asset_api \
  tests.test_image_generation_mlx \
  tests.test_image_generation_api \
  tests.test_multimodal_chat_image_lifecycle -v
```

Syntax compilation:

```bash
python -m compileall -q agent api core tests
```

If Ruff 0.17.5 is installed in the project virtual environment:

```bash
python -m ruff check \\
  agent/inference/image_generation_mlx.py \\
  agent/inference/multimodal_capabilities.py \\
  agent/inference/chat_asset_manager.py \\
  api/image_generation.py \\
  api/chat_assets.py \\
  tests/test_image_generation_mlx.py \\
  tests/test_image_generation_api.py \\
  tests/test_chat_asset_manager.py \\
  tests/test_chat_asset_api.py \\
  tests/test_multimodal_chat_image_lifecycle.py
```

### Flutter Desktop — full test suite

From `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib test
flutter analyze
flutter test
```

The focused image-chat regression tests can also be run independently:

```bash
flutter test \
  test/chat_image_asset_service_test.dart \
  test/chat_image_task_policy_test.dart \
  test/unified_image_chat_controls_test.dart \
  test/native_inference_service_test.dart
```

Acceptance requires no Dart formatter changes, no analyzer errors, and a successful full Flutter test suite. Existing analyzer warnings/infos must be reported separately and classified as baseline or introduced; do not hide them by broad suppressions.

### Repository integrity

From the repository root:

```bash
git diff --check <BASELINE_SHA>..HEAD
git status --short
```

Inspect the status output. Preserve and exclude user-owned runtime/request data, local app-state, generated artifacts and local Xcode scheme changes.

## 2. Real Apple Silicon runtime gate

Run the application on the target Apple Silicon Mac with the pinned managed MLX-Gen runtime and an already downloaded model package. No model download or remote inference is allowed during the inference test.

Before running, record:

- Mac model/chip, physical RAM, macOS version and architecture.
- MYAGENT build type (Debug/Release), app version/commit, Python and Flutter versions.
- MLX-Gen runtime version and executable SHA-256.
- Exact model repository, immutable revision and model fingerprint.
- Model package manifest digest and the selected model's declared generation/edit/variation/mask capabilities.
- Available RAM immediately before activation and whether Metal was positively verified.

Activation must report the exact runtime/model pair. Capability is only accepted after a successful capability-specific local execution; catalog metadata alone is not evidence.

### Generation and edit checks

1. Activate the exact downloaded image model from Local AI Setup.
2. Generate a new image from a fixed prompt and fixed seed at a recorded resolution.
3. Retrieve and render the transient result in the same Chat conversation.
4. Reuse that output as the source of a second image request.
5. Perform image editing only if the exact model reports an edit mode. Record whether `edit` or `variation` ran.
6. Test inpainting only when the exact selected model explicitly reports mask support. Confirm white mask pixels are repainted and black pixels are preserved; compare source and result at identical dimensions.
7. Verify the source asset remains unchanged and the edited output records source lineage.
8. Save one generated output explicitly, quit the app, relaunch it and verify that the saved output reloads while unsaved transient assets do not survive.
9. Repeat one generation and one edit after warm-up to expose first-run versus steady-state behavior.

A model without an edit or mask capability is not a failure of the application: the corresponding operation must be visibly unavailable/rejected, with no substitute model or fallback.

## 3. RAM, latency and stability measurements

For each exact model/runtime pair, record cold activation, first generation, warm generation and edit separately.

| Metric | Required evidence |
|---|---|
| Activation | Duration, outcome, exact runtime/model fingerprints |
| Generation | Wall-clock seconds for cold first run and each warm run |
| Editing | Wall-clock seconds and selected edit mode |
| Peak memory | Peak RSS of the MLX-Gen child process; also record system memory pressure |
| Available RAM | Before activation, before each run, after each run and after cleanup |
| Output | Dimensions, encoded size, media type, seed and opaque asset ID |
| Stability | Number of successful runs, failures, timeouts, cancellations, app/Backend crashes |
| Cleanup | Child process reaped, temporary files removed, transient assets expired/cleared |
| Network | Evidence that inference succeeded with network disconnected and no remote model/provider calls |

Use Activity Monitor or a process-level sampler to capture the MLX-Gen child process, not only the Flutter or Backend parent process. Record units and sampling interval. Do not equate total unified memory or GPU memory with process RSS. Do not invent a quality score or compare models with different prompts, seeds, dimensions or settings.

At minimum, run three warm generations and three warm edits when the selected model supports editing. Report median and maximum latency; report p95 only when the sample count is large enough to make it meaningful. Record visual quality observations separately: prompt adherence, composition, artifacts, edit locality, preservation of unmasked areas and mask-boundary quality.

The current runtime's resource admission floor is 8 GiB available RAM. A run that is refused below this floor is an expected safe refusal, not a successful generation. Do not lower the guard merely to make a low-memory test pass.

## 4. Full ordinary-Chat conversation acceptance

Use one ordinary Chat conversation and capture the sequence:

1. Send a text request and receive a local text-model answer.
2. Attach a source image and ask a visual-analysis question; verify the selected local vision path answers against that image.
3. Enable image mode and explicitly select the exact local image model.
4. Generate an image from a prompt and verify it appears in that same conversation.
5. Ask a text follow-up about the generated image without starting a new conversation.
6. Reuse the generated/saved image as the source and request an edit.
7. Verify the new image appears in the same conversation, source image remains unchanged, and lineage is correct.
8. Save the edited image explicitly; restart the app and verify it can be reloaded and reused.
9. Verify text/vision history remains intact and image asset markers/paths do not leak into model-visible text or user-facing diagnostics.

The same scenario must be repeated with network access disabled. The test is failed if any request is sent to a cloud endpoint, if a different model is silently selected, or if a capability is inferred from a different model.

## 5. Failure-path acceptance

- Cancel generation from the Chat UI; confirm the request stops, the MLX-Gen process exits, progress clears and the conversation remains usable.
- Close the app or disconnect the client during generation; confirm Backend cancellation and process reaping.
- Exercise timeout using a controlled test configuration or a test double; do not wait 30 minutes for every regression.
- Exercise low-memory refusal without deliberately exhausting system memory.
- Attempt unsupported edit/mask operations; verify fail-closed behavior.
- Verify a source asset cannot be read from another request/conversation.
- Verify generated outputs remain transient until explicit save.
- Verify restart restores only explicitly saved outputs.
- Verify failure diagnostics contain stable error codes and no local filesystem paths, credentials or raw image data.

## 6. Evidence record

Append one dated entry to `docs/history/VALIDATION_LOG.md` only after the developer supplies actual terminal/device output. Include:

- Commit SHA and clean/dirty Git status (with local-only paths redacted where appropriate).
- Exact commands and exit status for Backend and Flutter.
- Test counts, failures/errors, formatter/analyzer result and Ruff result.
- Hardware, macOS, runtime/model fingerprints and capability evidence.
- Per-run latency/RAM/output-size measurements and sample count.
- Conversation sequence result, network-isolation evidence and failure-path outcomes.
- Explicit PASS/FAIL per gate; leave unrun gates **PENDING**.

Do not mark the multimodal capability, Batch 6 or the broader Native Inference phase accepted until all applicable gates above have evidence. GitHub Actions is informational only and is not a substitute for local validation.

## Developer-reported software validation update — 2026-11-17

- Focused Desktop Flutter command (asset service, task policy, unified image controls, conversation timeline, native inference): **102 tests passed**.
- Full Desktop `flutter test`: **603 tests passed**.
- Tested source revision: `c3cd7000d5c24f3a55e77f2e0fb5f8be15e9d916`.
- The earlier generated-image timeline failures were corrected (valid PNG fixture, then distinct card/Image keys); this latest developer-provided run passes both focused and full Flutter suites.
- These results do not validate the real MLX runtime, image quality, RAM/latency, network isolation, or the full text→vision→generation→edit conversation. Backend full-suite validation and all device acceptance gates remain **PENDING**.
- Exact terminal evidence is recorded in `docs/history/VALIDATION_LOG.md`.


## Developer-reported Backend software validation update — 2026-11-17

- Tested revision: `9588d7940139712127a9bbbc6c1d80ecf993fae0` on `main`.
- Focused Ruff 0.17.5 across 11 Batch 6 Backend files: **All checks passed!**
- Full Backend command `python -m unittest discover -s tests -p 'test_*.py' -v`: **3,233 tests; 11 skipped; OK; 14.990s**.
- Backend syntax command `python -m compileall -q agent api core tests`: completed without output/errors (**PASS**).
- Evidence was supplied from the developer's local terminal; no local execution is claimed by the assistant.
- Earlier Flutter evidence: focused **102/102 PASS**, full **603/603 PASS**. Analyzer has 115 diagnostics (no errors reported); formatter/analyzer follow-up is not closed.
- These software results do not establish real MLX execution, visual quality, RAM/latency, stability, offline operation or end-to-end Chat acceptance. All target-device gates in Sections 2–6 remain pending.
