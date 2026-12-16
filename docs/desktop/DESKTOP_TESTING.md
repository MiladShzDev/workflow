## 2026-12-15 — Video Driver admission guard (LOCAL VALIDATION PASS)

Developer-local validation against `a75440e13216c650e1297272afc5bc9f5280e693`:
- `flutter test test/video_generation_driver_policy_test.dart`: **3/3 passed**.
- Targeted `flutter analyze` for `main.dart`, the policy service and its test: **No issues found**.
- Repository-root `git diff --check`: no diagnostics.

This validates the fail-closed Chat Driver admission guard only. It does not validate the full Chat preflight/generation flow or live inference.

---

## 2026-12-15 — Native ComfyUI ambiguous execution retry (DEVELOPER LOCAL VALIDATION PASS)

The Desktop service surfaces a typed retryable outcome for execution transport timeout/client/socket failures and Backend's duplicate-in-flight response. The workflow screen retains the immutable request envelope and reuses the same Request ID and conversation on retry. It locks workflow editing while that envelope is pending and clears it on success, explicit cancellation, or non-retryable failure.

Developer-reported validation from `desktop/`:

```bash
flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart
# 43/43 passed
flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart
# No issues found
git diff --check
# no diagnostics
```

Formatter was intentionally not run. This focused validation does not qualify live model-backed inference or universal driver compatibility.

---

## 2026-12-15 — Native ComfyUI ambiguous execution retry (DEVELOPER LOCAL VALIDATION PASS)

The Desktop service now surfaces a typed retryable outcome for execution transport timeout/client/socket failures and Backend's duplicate-in-flight response. The workflow screen retains the immutable request envelope and reuses the same Request ID and conversation on retry. It locks workflow editing while that envelope is pending and clears it on success, explicit cancellation, or non-retryable failure.

From `desktop/` run:

```bash
flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart && flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart && git diff --check
```

Expected coverage: duplicate-in-flight response classification, transport failure classification, and a widget retry that reuses the original Request ID and does not resolve a new Conversation or re-execute after a successful replay. Formatter is intentionally not part of this validation request. 

---

## 2026-12-15 — Video-generation Driver preflight numeric parameter editing

The Chat preflight panel exposes editable fields for numeric Driver parameter descriptors. Values are parsed as integers or numbers, checked against descriptor bounds and step, and submitted with their numeric type preserved. Confirmation is disabled while any descriptor value is invalid. The widget regression synchronizes the frame after text entry before asserting the controller text and confirmation state.

Developer-local evidence from `desktop/`:
- Focused widget suite: `flutter test test/widgets/video_generation_preflight_dialog_test.dart` — **8/8 passed**.
- Targeted `flutter analyze` reported **11 info-level lints** (3 string-interpolation suggestions and 8 deprecated `DropdownButtonFormField.value` usages); no error- or warning-level diagnostics appeared. Analyzer is not recorded as clean.
- `git diff --check` — no diagnostics.
- No formatter command was run.
- Working-tree status included unrelated generated/runtime files under `backend/data/`, `backend/artifacts/`, `data/`, and `macos/Flutter/GeneratedPluginRegistrant.swift`; they were preserved and excluded from this change.

Implementation commit: `da404d0651b0a869ef21f791b9e88b31a7e3929d`. Test synchronization commit: `4cc46c3209cf454fae51e1c6ff390aa6120e2455`.

This accepts the focused widget behavior only. It does not qualify live ComfyUI inference, native runtime behavior or universal model-family compatibility. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — Conversation Timeline inline-video initialization-error fallback (DEVELOPER LOCAL VALIDATION PASS)

The inline player now checks `VideoPlayerController.value.hasError` after `initialize()` completes. A controller that reports an initialization error without throwing is routed through the same unavailable-preview fallback as a thrown setup error; the controller is disposed and the staged temporary directory is cleaned while **Save / Open video** remains available.

Developer-local validation from `desktop/`:
- `flutter test test/widgets/conversation_timeline_test.dart`: **36/36 passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`: **No issues found**.
- `git diff --check`: no diagnostics.
- No formatter command was run in this validation pass.

Commits: source `13ebdde9ce87a4298470ba152c5ba14261fda7ed`; regression test `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`.

The new regression sets the fake controller's `errorDescription` during initialization and verifies fallback rendering, Save / Open retention, controller disposal and exactly-once staging cleanup. This is widget-level failure-path validation, not evidence of native codec playback or live ComfyUI inference.

---

## 2026-12-15 — Native ComfyUI progress phase and polling lifecycle (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local evidence from `desktop/`:
- `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **40 tests passed**.
- Targeted `flutter analyze` across the service, screen and their two test files — **No issues found** (4 items).
- `dart format --set-exit-if-changed` was run on the same four files and reported **3 files changed, 1 unchanged**. No subsequent formatter-stability check is claimed.
- `git diff --check` — no diagnostics.

The initial Timer regression failed two disposal tests because a 500 ms polling delay remained pending after screen disposal. The screen-owned Timer cancellation correction is committed as `321d3ef857b7c1a50a4400f1b24e87564f68e3cf`; the 40-test rerun passed. These are service/widget lifecycle tests, not live ComfyUI inference or node-level progress evidence. Full combined Backend/Desktop evidence is in `docs/history/VALIDATION_LOG.md`.

---

## Native ComfyUI stale process binding recovery

The Desktop status contract requires `binding_state` to be `verified`, `lost`, or `not_applicable`; unknown or missing values fail closed. When a previously available Trusted Local process transitions to `lost`, the screen distinguishes process loss from an unconfigured Product and clears the previous Trusted Local acknowledgement. Reattachment remains disabled until the user explicitly acknowledges Trusted Local again.

Focused regression coverage:
- Service accepts a lost user-owned process binding as unavailable and rejects unknown binding states.
- Screen refresh from verified to lost shows the reattachment state and resets the prior consent checkbox.
- A second attach cannot be dispatched until fresh consent is supplied; the test then verifies the selected PID/port and restored available state.

Developer-local validation passed **37/37** focused service/screen tests; targeted Flutter analysis reported no issues, formatter check reported **4 files / 0 changed**, and repository-root `git diff --check` emitted no diagnostics. The first screen-test attempt failed with `StateError: Bad state: No element`; after restoring the affected test file from `origin/main`, the focused rerun passed. From `desktop/`:
```bash
dart format lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart
dart format --set-exit-if-changed lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart
flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart
flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart
```
From repository root, run `git diff --check`. The two Flutter test files overlap only where explicitly invoked; report their combined command result once, not as separate additive counts. These are service/widget contract regressions, not live ComfyUI inference or OS process-termination evidence.

---

## 2026-12-15 — Inline video playback controls regression (DEVELOPER LOCAL VALIDATION PASS)

Developer-local validation on the seek-slider correction:
- `dart format lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — formatted 2 files.
- `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — 2 files, 0 changed.
- `flutter test test/widgets/conversation_timeline_test.dart` — **35/35 passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — **No issues found**.
- Repository-root `git diff --check` — no diagnostics appeared in the supplied output.

Coverage includes Play/Pause controller callbacks, 75% seek callback and elapsed-time update, long-duration formatting, controller disposal and temporary-directory cleanup. The seek test invokes the rendered Slider callback directly; it does not prove physical pointer hit testing, native codec playback or live ComfyUI inference. The formatter changed the two targeted files locally; their final commit/status is not yet confirmed.

---

## 2026-12-15 — Inline video seek regression correction (LOCAL REVALIDATION PENDING)

The latest developer-local run passed formatter stability and targeted analysis, but the timeline suite reported **34 passed / 1 failed**: tapping the built-in VideoProgressIndicator did not reach its scrub gesture in the current widget-test surface, leaving the fake controller's seekCalls empty. The control now uses a keyed Material Slider whose value reflects the controller position and whose onChanged seeks to the selected millisecond. The regression invokes the rendered Slider callback directly and checks both the controller seek and updated elapsed-time label. This isolates the UI callback-to-controller contract; it does not claim physical pointer dispatch or native codec playback. Source commit: 5bbe0402eb6e59f3417e771b70ab891ed1ff5349; test commit: be196609714543592723a20998d7ac5f967035b8. Re-run focused test, targeted analyze, formatter dry-run and root diff-check locally.

---

## 2026-12-15 — Inline video controls test harness follow-up (REVALIDATION PENDING)

The developer-local rerun found that pointer taps on the Play/Pause button still failed hit testing in the test overlay. The regression now invokes the rendered `IconButton.onPressed` callback directly and asserts the callback is available before invocation; this tests the control's callback-to-controller contract, not physical pointer dispatch. The fake controller now calls `super.dispose()` so the notifier is disposed correctly without creating a native codec. Correction commit: `c12023d3a759ca6a8be4dd5b7f2bd679ff3112d0`. Re-run local focused tests, analyzer, formatter dry-run and root diff-check. Native playback remains unverified.

---

## 2026-12-15 — Inline Conversation video playback test harness correction (REVALIDATION PENDING)

The first developer-local run of the playback-control regression failed because `find.byTooltip('Play video')` selected a tooltip overlay render object that was not hit-testable; the fake controller's play call therefore remained at zero. The test now taps `conversation-video-play-pause` by key. The fake controller's `dispose` override intentionally avoids native/plugin disposal and has a narrowly scoped `must_call_super` suppression. Test correction: `24f2d8449f3b4dab1b79264711d2b7c75f425d32`. Re-run the focused widget suite, targeted analyzer, formatter dry-run and root diff-check. This remains widget-level fake-controller evidence only.

---

## 2026-12-15 — Conversation Timeline inline video playback controls (LOCAL VALIDATION PENDING)

The inline video player presents elapsed and total duration as `MM:SS / MM:SS`, switching to `HH:MM:SS` when the duration is at least one hour. The existing Play/Pause button and scrub-enabled progress indicator are covered by a fake-controller widget regression that checks the controller calls and confirms disposal/temporary-directory cleanup. Test commit: `5552fa8845d070dbf6458d660e71abbe8b503381`; source commit: `30b982a0ae34cf6486779d74803689b65d9451f1`. Run the focused timeline test, targeted analyzer, formatter check and repository-root diff-check locally before accepting this increment. The fake controller does not prove native codec or platform playback.

## 2026-12-15 — Inline video staging writer dependency propagation (DEVELOPER LOCAL VALIDATION PASS)

The optional `videoFileWriter` dependency is forwarded from `ConversationTimeline` through `_ConversationVideoAssetCard` into `_InlineConversationVideoPlayer`. When no writer is injected, production retains the flushed `File.writeAsBytes(..., flush: true)` path.

Developer-reported local validation on the corrected revision:
- `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — completed and formatted **2 files** (both files changed by the formatter; this was a formatting run, not a clean dry-run).
- `flutter test test/widgets/conversation_timeline_test.dart` — **33/33 passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — **No issues found**.
- Root `git diff --check` — no diagnostics appeared in the supplied output.

The test covers the inline unavailable fallback, Save/Open availability, controller-factory invocation and exactly-once temporary-directory cleanup under setup failure. This is widget-level evidence, not proof of native codec coverage or live ComfyUI inference. The two formatter-modified local files' working-tree status/commit is not yet confirmed.

---

## 2026-12-15 — Inline video file-writer injection propagation correction (LOCAL REVALIDATION PENDING)

The first developer-local run after the inline staging test seam was introduced failed at Dart compilation: `_ConversationVideoAssetCard` referenced `widget.videoFileWriter`, but that intermediate widget did not declare or receive the dependency. The source correction now forwards `ConversationTimeline.videoFileWriter` into `_ConversationVideoAssetCard` and then into `_InlineConversationVideoPlayer`. Production still uses `File.writeAsBytes(..., flush: true)` when no writer is injected; the injected writer remains a deterministic widget-test seam. Source correction commit: `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`. Focused Flutter test, targeted analyze, formatter and root diff-check must be rerun locally before acceptance.

---

## 2026-12-14 — Transcript publication recovery formatting follow-up completed

The earlier entry titled “ComfyUI transcript publication recovery regressions” is superseded with respect to its FORMAT COMMIT PENDING note. The developer subsequently committed and pushed the actual formatted `comfyui_workflows_screen.dart` as `0cf6fad5e`; the formatting delta is no longer pending. The 15-test PASS and five informational analyzer findings recorded in that earlier entry remain the supplied validation evidence.

---

## 2026-12-14 — ComfyUI video asset retrieval deferred until export (DEVELOPER LOCAL TEST PASS; THREE INFO LINTS)

- Video asset bytes are no longer fetched when the output card is first built; retrieval begins only after the user presses Export.
- The video card shows a ready state, then a preparing state during retrieval. Retrieval errors are visible and the export action supports retry.
- Image output behavior remains eager so the existing image preview remains available.
- Developer-reported focused widget suite: **15/15 passed**.
- `dart format` reported **2 files, 0 changed**; formatter dry-run also reported **0 changed**.
- Targeted `flutter analyze` reported three info-level `curly_braces_in_flow_control_structures` lints at lines 420, 433 and 442; no errors or warnings.
- Repository-root `git diff --check` emitted no diagnostics.

The test `defers video asset download until export and closes it on screen disposal` verifies no video GET occurs before the export action, that the request starts on export, and that screen disposal closes the HTTP client. This is widget-level lifecycle evidence, not proof of live ComfyUI inference or model-family compatibility. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-14 — ComfyUI transcript publication recovery regressions (DEVELOPER LOCAL TEST PASS; FORMAT COMMIT PENDING)

The ComfyUI Workflows screen has distinct recovery states for:
- transcript append returning false or throwing: retry publication with the same Request ID, without re-executing the graph;
- Conversation refresh throwing after a successful append: retain published state and expose refresh-only retry, without republishing the marker;
- concurrent publication attempts: a screen-local in-flight guard prevents duplicate calls.

Developer-reported local validation: focused screen suite **15/15 passed**; targeted analyzer had **zero errors/warnings and five info-level** `curly_braces_in_flow_control_structures` findings; formatter dry-run reported **0 changed** after formatting; root `git diff --check` emitted no diagnostics. The initial formatter invocation changed `comfyui_workflows_screen.dart`; its local formatting delta remains to be committed separately. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-14 — ASGI disconnect-event propagation regression validated PASS

Developer-reported local validation: focused API suite **17 tests passed**; ComfyUI regression suite **240 tests passed**; targeted Ruff passed; compileall and root diff-check emitted no diagnostics.

The test drives the FastAPI app through an in-process ASGI 3 scope, delivers `http.disconnect` during blocked execution, and verifies HTTP 499, child execution cancellation and terminal `client_disconnected` progress. Source commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. This is not a real Desktop TCP socket-to-ASGI integration test.

## 2026-12-14 — ASGI disconnect-event propagation regression (LOCAL VALIDATION PENDING)

Added a FastAPI ASGI-stack regression that sends `http.disconnect` while ComfyUI execution is blocked, then asserts HTTP 499, child execution cancellation and terminal `client_disconnected` progress state. Commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Focused/regression Python suites, Ruff, compileall and root diff-check are pending. This uses an in-process ASGI harness, not a live Flutter TCP socket.

## 2026-12-14 — Backend disconnect branch test validated PASS

Developer-reported Python validation:
- Focused native workflow API tests: **16 passed**.
- ComfyUI regression suite: **239 passed**.
- Targeted Ruff: all checks passed.
- Targeted compileall and repository-root diff-check: no diagnostics.

The new route-level test exercises the explicit `Request.is_disconnected()` branch and verifies cancellation of the execution child task, HTTP 499 and terminal `client_disconnected` progress state. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. This remains deterministic endpoint-level evidence, not a live Desktop socket-to-ASGI integration test.

## 2026-12-14 — Backend disconnect propagation follow-up (VALIDATED PASS BELOW)

Inspection confirmed the Desktop screen owns and closes the shared HTTP client on disposal, while the Backend endpoint polls `Request.is_disconnected()` and cancels its ComfyUI execution child task. The existing Backend cancellation test covered direct ASGI route-task cancellation, not the endpoint's explicit disconnected-client branch. A new route-level regression drives that branch and checks HTTP 499 plus terminal `client_disconnected` progress state. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`.

This is outside Flutter widget validation and remains pending Python validation. It is not a real socket-level Desktop-to-ASGI integration test.

## 2026-12-14 — Video output-asset disposal regression validated PASS

Developer-reported local validation:
- Focused ComfyUI workflow screen suite: **11/11 passed**. Coverage includes pending image asset GET, pending video asset GET and pending workflow POST client closure when the screen is disposed.
- Targeted Flutter analyzer: **No issues found**.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD`: no diagnostics.

Video regression commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Exact local HEAD SHA was not supplied. This is Desktop widget-level client lifecycle evidence only; live Backend cancellation remains a separate validation gate.

## 2026-12-14 — Add video output-asset disposal regression (SUPERSEDED BY PASS BELOW)

Added a second screen-disposal regression for the video asset path. It selects the Video output task, holds the GET to `/api/v1/video-generation/assets/{asset_id}` pending, disposes the screen and asserts that the shared screen-owned HTTP client is closed. This complements the existing image asset GET and workflow POST disposal regressions.

Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Local validation is pending; run the focused workflow-screen test, targeted analyze and repository-root diff-check before accepting this increment. This is still widget-level lifecycle coverage, not live Backend cancellation.

## 2026-12-14 — ComfyUI screen-owned HTTP lifecycle validation PASS

Developer-reported local validation from `desktop/`:
- `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded` — **10/10 passed**, including both `closes the active asset download HTTP client when the screen is disposed` and `closes the active workflow HTTP client when the screen is disposed`.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **No issues found**.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — no diagnostics.

The output asset loader now routes the default image/video GET through the same screen-owned client as workflow dispatch. Source commit: `42bf4f79186cc05d6d072cdd20f0050c49beff0f`; asset disposal regression: `cea72f5f0756b193975e5dec3f5f14d647650936`. The exact local HEAD SHA was not supplied, so this record does not invent one. This is widget-level client ownership/disposal evidence; live Backend disconnect propagation and ComfyUI runtime cancellation remain separate validation gates. The direct screen-disposal regression holds the image asset GET open; consider adding equivalent video-route coverage.

## 2026-12-14 — ComfyUI output asset download lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The default image/video output loader now receives the screen-owned execution HTTP client rather than creating an independent client. Screen disposal therefore closes both the in-flight workflow dispatch transport and any default asset-content GET using that client. An injected `loadAssetBytes` callback remains available for deterministic tests. A widget regression holds an asset GET open and asserts client closure after disposal. Commits: source `42bf4f79186cc05d6d072cdd20f0050c49beff0f`; test `cea72f5f0756b193975e5dec3f5f14d647650936`. Local focused Flutter test/analyze/diff-check pending.

## 2026-12-14 — ComfyUI screen-owned execution client disposal (LOCAL VALIDATION PASS)

Developer-reported post-cleanup validation: focused `comfyui_workflows_screen_test.dart` passed 9/9, including active client closure on screen disposal; targeted `flutter analyze` reported no issues; repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` was clean. The screen-disposal regression is accepted at the Flutter widget-test and targeted static-analysis level. This does not substitute for live end-to-end verification of Backend disconnect cancellation.

## 2026-12-14 — ComfyUI screen disposal regression (WIDGET PASS; POST-CLEANUP REVALIDATION PENDING)

Developer-reported focused widget run passed all 9 tests, including the active HTTP-client disposal regression. Targeted analyze reported one info-level unnecessary `dart:typed_data` import in the test file; the import was removed in `e2a059d66ffadff4cb53d339f8a1eae8255ed45e`. Re-run the focused widget test and analyzer after that source cleanup is pending. The prior auth fixture, visibility, fake-async and timeout failure history remains documented below.

## 2026-12-14 — ComfyUI disposal regression: initialize local backend auth (REVALIDATION PENDING)

The fourth local run failed at the five-second request-start wait while targeted analyze and root diff-check passed. The test already provided a conversation ID. The actual request path evaluates `LocalBackendAuth.headers()` before invoking the injected HTTP client; without a token initialized by the native-host MethodChannel, it throws before the MockClient handler can signal request start.

The regression now mocks `com.myagent/backend-supervisor`'s `getLocalClientToken` response and initializes `LocalBackendAuth` before dispatch. Test commit: `2c7b955e107ac761905fd6f2327201d4f0492d4b`. This is pending local Flutter rerun; it does not yet prove disposal behavior.

## 2026-12-14 — ComfyUI disposal regression: use real-time request-start bound (REVALIDATION PENDING)

The five-second `Future.timeout` was awaited under Flutter widget-test fake async, so its timer could not fire while the test awaited the unresolved request-start signal without advancing fake time. The regression now awaits that bounded signal inside `tester.runAsync`, giving the diagnostic timeout a real-time clock. Test commit: `de58577f482512c4b41d437eb629a000cb5c447d`.

This only makes a missing request-start signal fail promptly and diagnostically; it does not prove that the request starts or that client disposal works. Rerun the focused widget test locally before acceptance.

## 2026-12-14 — ComfyUI Workflows screen disposal regression test synchronization (REVALIDATION PENDING)

The disposal widget regression intentionally holds the execution HTTP response open while checking that screen disposal closes its injected client. Its action sequence must not use `pumpAndSettle()` during the pending request because the indeterminate progress animation does not settle. After entering output node IDs, the test must explicitly `ensureVisible` the Execute button, settle the scroll, assert that the button is enabled, tap it and wait for the mock request-start signal with a bounded timeout. Test correction commit: `6eccc34047b33b835f653a94662a1ec5cf29a0e7`. Local Flutter rerun remains pending; previous timeout evidence is retained in the Validation Log.

## 2026-12-08 — Native Inference Discovery grid layout regression (SOURCE UPDATED; LOCAL VALIDATION PENDING)

After pulling the latest `main`, run from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib/models/model_catalog_grid_layout.dart lib/screens/native_inference_screen.dart test/models/model_catalog_grid_layout_test.dart
flutter test test/models/model_catalog_grid_layout_test.dart
flutter analyze lib/models/model_catalog_grid_layout.dart lib/screens/native_inference_screen.dart test/models/model_catalog_grid_layout_test.dart
```

The regression test covers the eight-card/four-column case that previously under-sized the viewport by 80 px, actual item-count row calculation, the 20-item page cap, empty state and invalid geometry. Then run the application on macOS and inspect Discovery Models at wide and narrow window widths. Local commands and visual verification are pending; no PASS is claimed.

---

## 2026-12-06 — Diffusers review-card overflow regression validation PASS (DEVELOPER-REPORTED)

**Validated revision:** `86a5433f77f40ee99d92f3abb692cb5355a4727c` on `main`.

**Command (from `desktop/`):**
```bash
flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart --reporter expanded
```

**Reported result:** `All tests passed!` — **154 tests passed** across the two selected test files. The run includes the Diffusers local offline-bundle selection route and the PyPI/offline-bundle locked review-card Widget cases. No RenderFlex overflow or test failure appeared in the supplied output.

The validated layout keeps the expanded Diffusers review card at 456 px and reserves a 100 px activity region for ordinary cards; the test suite confirms the tested UI states render without overflow. This is focused Flutter regression evidence only. Dart format validation, targeted `flutter analyze`, macOS packaged-app runtime acceptance, XPC installation, Diffusers/Torch imports, MPS inference and image generation were **not** part of this run and remain separate gates.

Evidence is developer-reported from the exact command/output supplied in the conversation; this documentation update did not execute local Flutter commands.

## 2026-12-01 — ADR-127 Provider WebView image-output transfer (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added request-correlated fresh assistant-node image capture in `webview_bridge_service.dart`, bounded JPEG/PNG/WebP byte extraction, and authenticated upload through `ChatImageAssetService.createProviderOutput` to `POST /api/v1/chat-assets/provider-output`. The bridge returns only opaque asset IDs to Backend. Backend derives conversation ownership, validates the active Request and capture generation, and ProviderBridge verifies the asset references before adding transcript markers.

After pulling `main`, run from `backend/`:

```bash
python -m unittest tests.test_provider_output_ingress tests.test_chat_asset_api tests.test_chat_asset_manager tests.test_conversation_terminal_persistence tests.test_provider_bridge tests.test_provider_bridge_dynamic_runtime tests.test_provider_bridge_cancellation -v
ruff check agent/inference/chat_asset_manager.py agent/inference/provider_output_ingress.py agent/execution/provider_bridge.py api/chat_assets.py api/providers.py api/task.py tests/test_provider_output_ingress.py tests/test_chat_asset_api.py tests/test_chat_asset_manager.py tests/test_conversation_terminal_persistence.py
python -m compileall -q agent/inference/chat_asset_manager.py agent/inference/provider_output_ingress.py agent/execution/provider_bridge.py api/chat_assets.py api/providers.py api/task.py tests/test_provider_output_ingress.py tests/test_chat_asset_api.py tests/test_chat_asset_manager.py tests/test_conversation_terminal_persistence.py
git diff --check
```

Then run from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib/services/webview_bridge_service.dart lib/services/chat_image_asset_service.dart lib/widgets/conversation_timeline.dart test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart test/widgets/conversation_timeline_test.dart
flutter analyze lib/services/webview_bridge_service.dart lib/services/chat_image_asset_service.dart lib/widgets/conversation_timeline.dart
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart test/widgets/conversation_timeline_test.dart test/webviews/webview_bridge_service_semantic_extraction_test.dart
```

These commands have NOT been run on this revision.

Live macOS acceptance:
1. Sign in to ChatGPT, Gemini, Copilot or Perplexity in its Desktop WebView and select that Provider in Chat.
2. Send an explicit request such as: `Create a square image of a red fox in a snowy forest. Return only the image.`
3. Verify that the actual decoded image appears in the same conversation, not just a caption or asset ID.
4. Reopen that conversation within the transient asset TTL and verify the image bytes load again from Backend.
5. If the Provider returns multiple images, verify every image marker renders as a separate card in the same assistant turn.
6. Verify Claude (whose fixed profile does not declare image generation) never produces an image-success claim; expect an unavailable/unsupported response or a failed Provider request if it returns no text.
7. Cancel a request during image capture/upload and verify no orphan asset is recreated after generation-scoped cleanup.

The transcript must contain only opaque asset markers, never Base64 or remote Provider URLs. No PASS or completed E2E is claimed until these checks succeed.

---

## 2026-12-01 — Output-only Provider WebView lint cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The user-reported full `flutter analyze` completed with 0 errors, 0 warnings and 144 info-level findings. This bounded cleanup addresses the seven info findings in the two Desktop files directly involved in Provider presentation/WebView bridge behavior: `provider_panel.dart` (three string-interpolation findings) and `webview_bridge_service.dart` (one escaped-quote finding plus two embedded-JavaScript whitespace-regex escape findings). The embedded JavaScript escapes were adjusted to preserve the intended JavaScript string/regex behavior while satisfying Dart string parsing. The other 137 project-wide info findings are outside this batch and remain untouched.

Source commits: `996e5ea245918f72c8195415f4d36c45af877faa`, `448e70a69e114e091c23acf00494a3e835f7be01`, `d4b5046a9fb424bf853e6d7e10177f04205d109a`.

After pulling `main`, run from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib/screens/provider_panel.dart lib/services/webview_bridge_service.dart
flutter analyze lib/screens/provider_panel.dart lib/services/webview_bridge_service.dart
flutter test test/screens/provider_panel_dynamic_test.dart test/services/webview_bridge_service_test.dart test/webviews/webview_bridge_service_semantic_extraction_test.dart
```

Post-change local validation has NOT RUN; do not claim these findings are cleared until the developer reports the command output.

---

## 2026-11-24 — T2 focused Desktop validation PASS

On developer-pulled `cb3f35e0384deabe881092f539fd168e27b3eb2d`, the four-file Dart format/write and dry-run checks passed; `flutter test test/native_inference_service_test.dart` passed **109/109**. Targeted analyzer reported 83 info-level lints and no errors or warnings. Backend and repository-level evidence is recorded in `../history/VALIDATION_LOG.md`. This is focused validation, not full Desktop or E2E acceptance.

---

## 2026-11-24 — T2 Desktop validation follow-up (REVALIDATION REQUIRED)

The developer-reported focused service suite passed **109/109** before two analyzer fixes. The previous formatter dry-run reported that the service and service test require formatting; because it used `--output=none`, it did not write either file. Analyzer errors were fixed in commits `0acf2679c193b1bd8a99e1039bd39d928d4e16ee` and `e3705aaa15834a65bdcdf71e841da37b223d88d6`.

After pulling the latest `main`, run from `desktop/`:

```bash
dart format lib/screens/native_inference_screen.dart lib/screens/runtime_extension_consent_section.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/runtime_extension_consent_section.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/runtime_extension_consent_section.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
```

Then from repository root run `git diff --check 0ce3db915148d4c7ba2896e7e21cb17910ea4b37..HEAD`. The 109-test result predates the fixes and is not post-fix evidence. Backend T2 checks are still required; do not mark T2 accepted until both Backend and Desktop validation pass.

---

## 2026-11-24 — Local AI Setup T2 Native Inference service repair (VALIDATION PENDING)

The focused `native_inference_service_test.dart` suite retains the source-aware Hugging Face/Ollama/Local File Runtime Discovery coverage and Runtime Extension consent API regressions. Two additional cases verify canonical task forwarding and rejection of a response whose source kind differs from the request. The service was reconstructed from healthy historical commit `67fd1792452106a8abf9e1ab9c0177cb677a24f3`, then the source-aware T2 method was reapplied.

Required commands from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/runtime_extension_consent_section.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
git diff --check
```

No local execution is claimed. T2 remains open pending developer-provided output.

---

## Runtime install operation UI/service validation (2026-10-25; TARGETED VALIDATION PASS, USER-REPORTED)

The Native Inference service starts the independent runtime install API, validates the opaque operation UUID, polls sanitized stage/counters, and submits explicit cancellation requests. The screen displays progress/stage and offers cancellation while the backend operation is active. Focused service tests cover start, poll, cancel, and malformed operation IDs in `desktop/test/native_inference_service_test.dart`.

Developer-provided macOS output reports the following post-cleanup checks passed from `desktop/`:

- `flutter test test/native_inference_service_test.dart` — 27 tests passed.
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — `No issues found!` (0.8s).

These are user-reported results; the assistant did not execute the commands. This evidence covers only the named service test file and three analyzed Dart files, not the full Flutter suite or end-to-end install/activation. The operation state remains process-local; screen/app restart recovery and end-to-end install/activation are still outstanding. Runtime acquisition remains fail-closed.


The Native Inference service starts the independent runtime install API, validates the opaque operation UUID, polls sanitized stage/counters, and submits explicit cancellation requests. The screen displays progress/stage and offers cancellation while the backend operation is active. Focused service tests cover start, poll, cancel, and malformed operation IDs in `desktop/test/native_inference_service_test.dart`.

Developer-reported pre-cleanup validation: `flutter test test/native_inference_service_test.dart` passed 27 tests. The targeted analyzer reported 17 info-level findings and no errors/warnings. Follow-up cleanup replaced the reported string-concatenation patterns with interpolation and migrated `DropdownButtonFormField.value` to `initialValue`. These changes are committed, but the commands below must be rerun against the updated commit before claiming the cleanup is validated.

Required local validation from `desktop/`:

```bash
flutter test test/native_inference_service_test.dart
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
```

The assistant did not execute these commands. The operation state remains process-local; screen/app restart recovery and end-to-end install/activation are still outstanding. Runtime acquisition remains fail-closed.

---

# Desktop Testing

## Validation Strategy
- `flutter analyze` برای static correctness
- unit/widget tests برای state و presentation behavior در صورت وجود/نیاز
- E2E فقط برای مسیرهایی که bridge/backend interaction را اثبات می‌کنند

## Regression Scope
UI overflow، Material isolation و Task/History/Workspace surfaces قبلاً harden شده‌اند و Provider E2E پس از UI fixes دوباره بررسی شده است.

## Rule
هیچ موفقیت UI یا E2E بدون اجرای واقعی command و evidence ثبت نشود.

## 2026-11-24 — T3 compatibility recommendation focused Desktop validation PASS

Developer-reported local macOS validation on `4b48e617d312dc0803a6fcd2d0a5655491b9a485`:

```bash
flutter test test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
git diff --check
```

The focused widget/service suite passed **119/119**. Targeted analyzer completed with **no errors** and 82 info-level lint findings. `git diff --check` emitted no diagnostics. The earlier two undefined-identifier errors and two widget-test expectation failures were corrected before this run. This is focused Desktop validation, not full Flutter or end-to-end acceptance. Formatter was not rerun after the final corrections and is not claimed here.



## 2026-12-14 — Conversation Timeline video staging disposal regression (VALIDATION PENDING)

The inline video player must not construct a native controller after its widget has been disposed while temporary-directory creation or file staging is pending. The regression injects a delayed temporary-directory factory and asserts that disposal removes the staged directory without invoking the controller factory.

Run from `desktop/`:

```bash
flutter test test/widgets/conversation_timeline_test.dart
flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart
```

Run from repository root:

```bash
git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD
```

This regression is committed but local validation is pending. It does not replace macOS native playback testing or establish model-backed ComfyUI inference.


Implementation follow-up: source formatting commit `55afe67ea49e8d8965acf62af464aebabb107dac` and stronger test synchronization commit `c3f221ca7cab94402405e3085f55abd86bc00413` are also on `main`. The regression now asserts the delayed directory factory was actually entered before disposing the player, preventing a false-positive test that could otherwise skip the staging path.


## 2026-12-14 — Batch G inline video staging regression: first developer-local validation (FAILED; correction committed, rerun pending)

Developer-reported `flutter pub get` completed successfully. `flutter test test/widgets/conversation_timeline_test.dart` reached the new `removes staged video directory when player is disposed before setup` regression but failed at the final filesystem assertion: the temporary directory still existed. The targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` lints and no reported errors/warnings; `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD` emitted no diagnostics. The test failure is retained as evidence. The test now explicitly pumps the fake-async continuation after completing the delayed directory future before waiting for real filesystem cleanup (test commit `5be52c5ff11aa65d7090484c117119e18490490d`). This is a test synchronization correction, not yet validated. Re-run the focused widget suite and analyzer. `flutter pub get` output alone does not establish that the generated `desktop/pubspec.lock` has been committed to `main`; confirm with `git status --short` and `git diff -- desktop/pubspec.lock`, then commit the actual generated lockfile if changed.


## 2026-12-14 — Batch G inline video staging cleanup regression: deterministic cleanup seam (LOCAL VALIDATION PENDING)

The second developer-local run again failed the final temporary-directory existence assertion after all 31 preceding Conversation Timeline tests passed. The previous pump-only correction did not resolve the fake-async/filesystem timing issue. The cleanup path now accepts an injectable `ConversationVideoTemporaryDirectoryCleanup`; production continues to use asynchronous `Directory.exists`/`Directory.delete`, while the widget regression injects synchronous deletion and asserts that the post-dispose cleanup branch was invoked exactly once, no controller was constructed, and the directory no longer exists. Source commit `851a6f6c10b656b5bbcb6566fc87dff927e9edcd`; regression commit `83f107c5458f0456fccf236cb112148e99545d4c`. This correction has not yet been run locally. The two failed runs remain recorded and are not overwritten. Developer-reported analyzer output contained 12 info-level `unnecessary_underscores` lints and no errors; diff-check emitted no diagnostics. `flutter pub get` changed the local `desktop/pubspec.lock`, but the developer's output does not include its diff/content, and the GitHub `main` lockfile still lacks `video_player`; do not commit an inferred lockfile. The working tree also contains numerous unrelated backend data/artifacts and generated macOS files; preserve them and stage only explicitly reviewed files.


## 2026-12-14 — Native ComfyUI output-node membership validation (DEVELOPER LOCAL PASS)

- `ComfyUIWorkflowService.executeWorkflow` now rejects any selected output-node ID that is not a key in the imported user graph, before JSON serialization and HTTP dispatch.
- Regression `rejects output node IDs absent from the imported graph before dispatch` verifies an `ArgumentError` and zero HTTP requests when one selected ID is unknown.
- Developer-local `comfyui_workflow_service_test.dart`: **18/18 passed**.
- Developer-local `comfyui_workflows_screen_test.dart`: **15/15 passed**.
- `dart format --set-exit-if-changed` reported **3 files, 0 changed**.
- Targeted `flutter analyze` reported **No issues found** for four files.
- Repository-range `git diff --check 87e9fce54de182e0b779baeb89ecd5567612e3a2..HEAD` emitted no diagnostics.

This validates only local output-node reference integrity. It deliberately does not validate or restrict `class_type`, model names, node families, weights, custom nodes or dependencies, and it is not evidence of live ComfyUI inference or universal model-family compatibility. Source/test commits: `d644e7969ae6d9078b997b8a2e348350e8474535`, `02aa504b7fa7cd53bfbbca42d7f2924abca9c8da`; test formatting commit: `e31fdb5d4efaa3dc3960faf6afaeab9b90dbae50`. Follow-up screen lint cleanup: `e4678431e1a3beccc02deeca41fc59e42e2b2005`.


## 2026-12-15 — Native ComfyUI duplicate output asset-reference validation (DEVELOPER LOCAL PASS)

- Desktop rejects a native execution response that repeats the same transient asset_id across output entries, before returning results for transcript publication.
- The regression supplies two output entries with the same asset identity and expects FormatException; distinct output assets remain supported.
- Developer-local comfyui_workflow_service_test.dart: **19/19 passed**.
- Developer-local comfyui_workflows_screen_test.dart: **15/15 passed**.
- dart format --set-exit-if-changed reported **2 files, 0 changed**.
- Targeted flutter analyze reported **No issues found** across four files after removing an unnecessary cast in commit 308da287a8961cc5bb7f9d5cf48f606ac6b56417.

This validates duplicate transient asset-reference rejection at the Desktop response boundary. It does not qualify live ComfyUI inference or universal model-family compatibility. The latest validation output did not include a post-fix repository git diff --check result.


## 2026-12-15 — Conversation Timeline inline video setup-failure fallback (VALIDATION PENDING)

A widget regression now injects a video-controller factory failure after temporary video bytes have been staged. It asserts that the Timeline renders the inline-preview-unavailable fallback, retains **Save / Open video**, invokes the injected staging cleanup once, and removes the temporary directory. Test commit: `526f0e2f7194b2e82f56d565848c1592545c7045`.

Run from `desktop/`:
- `dart format --set-exit-if-changed test/widgets/conversation_timeline_test.dart`
- `flutter test test/widgets/conversation_timeline_test.dart`
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`

Run from repository root:
- `git diff --check <previous-main-sha>..HEAD`

Local validation is pending. This test exercises fallback and temporary-file cleanup with an injected controller failure; it does not prove playback on a real host codec or live ComfyUI inference.


### Follow-up: bounded pumping and analyzer cleanup

The first developer-local run exposed two test-harness issues: `pumpAndSettle` timed out because the Conversation Timeline includes continuously animated widgets, and the targeted analyzer reported 12 `unnecessary_underscores` infos in existing multi-underscore callback parameters in the same test file. The regression was adjusted to use a bounded 100 ms pump instead of settling the entire timeline, and unused callback parameter names were changed to `_` wildcards.

Follow-up source/test commit: `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c`. Re-run formatting, the focused widget suite and targeted analyzer; the result remains **VALIDATION PENDING** until the new run is supplied. The first run reached 32 passing tests before the new regression timed out; do not treat it as a passing suite.


## 2026-12-15 — Inline video controller setup-failure regression (RETEST PENDING)

The first developer-local rerun after replacing `pumpAndSettle` with a bounded pump still failed: the expected `conversation-video-inline-unavailable` key was absent, while targeted `flutter analyze` reported no issues. The test had relied on a fixed 100 ms delay after asynchronous file staging, which did not prove that the injected controller factory and cleanup had completed. Commit `83647f5d8290ca1a9920a5937da555d14902ef9f` replaces that delay with explicit `Completer` synchronization for controller-factory entry and cleanup completion, and asserts exactly one factory call. The focused Flutter test must be rerun locally; no PASS is claimed.


## 2026-12-15 — Inline video controller setup-failure regression (LOCAL RETEST PENDING)

The Completer-based test synchronization also timed out before the injected controller factory was reached. The asynchronous `File.writeAsBytes` staging operation was running inside the widget test's fake-async zone, so waiting on external Completers did not advance that IO boundary. Added an injectable `ConversationVideoFileWriter` seam to `ConversationTimeline`; production retains the default flushed asynchronous file write, while the regression injects a synchronous real-file writer to keep IO outside fake-async scheduling. The test now pumps bounded frames and verifies controller-factory invocation, unavailable-preview fallback, retained Save / Open action and exactly-once cleanup. Source commit `eb0b29199abd637eb22883a361d2f31f43a25600`; test commit `addc4f947842d626b80ad89ea94fbbb8c8570892`. Local formatter, focused test, analyzer and diff-check remain pending; no PASS is claimed.


## 2026-12-15 — Trusted Local stale ComfyUI binding recovery (DEVELOPER LOCAL VALIDATION PASS)

The Desktop workflow service validates the Native Product `binding_state` response and the workflow screen distinguishes a lost Trusted Local process binding from an unconfigured Product. A verified-to-lost transition clears the previous Trusted Local acknowledgement; reattachment therefore requires a fresh explicit consent action. Service and screen regressions cover lost/unknown binding states and the consent/reattach cycle.

Developer-local validation:
- `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`: **37/37 passed**.
- `flutter analyze` on the four changed service/screen source and test files: **No issues found**.
- `dart format --set-exit-if-changed` on those four files: **4 files, 0 changed**.
- Repository-root `git diff --check`: no diagnostics.

The first run had one test failure at line 236 (`StateError: Bad state: No element`); the screen-test file was restored from `origin/main`, then the focused suites passed 37/37. The final formatter check and diff-check were run after that restoration and were clean. This is Desktop service/widget regression evidence; it does not establish live ComfyUI inference, OS sandboxing or termination of the user-owned process.


## User-owned ComfyUI process detach regression coverage

The service regression verifies the authenticated `POST /api/v1/comfyui-workflows/detach` request and requires the response to confirm `detached=true`, Product unavailable and `process_lifecycle=user_owned_not_managed`. A malformed response that claims the process was terminated is rejected. The screen regression verifies that detach is exposed only for the user-owned Trusted Local binding, invokes the detach callback once, refreshes Product status and returns to the attach flow without implying that the ComfyUI process stopped.

Developer-reported local evidence: the combined service/screen suite passed **37/37** tests; targeted Flutter analysis reported no issues; formatter check reported **4 files / 0 changed**; repository-root `git diff --check` emitted no diagnostics. Backend detach regressions are included in the 33/33 focused Product API run. See `docs/history/VALIDATION_LOG.md`.

 
## 2026-12-15 — Confirm lazy video retrieval and screen-disposal regression

The current ComfyUI Workflows screen test named “defers video asset download until export and closes it on screen disposal” covers the video route directly. It verifies that execution completion does not eagerly request video bytes, explicit Export starts the request-owned GET to /api/v1/video-generation/assets/{asset_id}, and disposing the screen closes the shared screen-owned HTTP client while the response is pending. The request retains its request_id and conversation_id binding.

The test was committed in 34ee4523180953f6a5e72a76cd05e4ad7f3e8e7f and is included in the subsequently reported 37/37 focused Desktop service/screen validation. This supersedes older notes suggesting that only image-route disposal was covered. It remains widget-level lifecycle evidence, not proof of live ComfyUI inference cancellation.

## 2026-12-15 — UVG-10 Chat Provider Driver admission guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat no longer treats a null or unrecognized persisted `driver_id` as the legacy Wan Driver. A small policy gate admits only the currently wired Chat execution IDs (Wan, CogVideoX and the separately composed Managed ComfyUI Driver); null/blank IDs return `VIDEO_DRIVER_UNAVAILABLE`, and unknown persisted IDs return `VIDEO_DRIVER_NOT_REGISTERED` before preflight or generation dispatch. The policy has focused unit tests. Source commits: `ea265ce902eb74ffad5ce0fa0556905130c032d6`, `efb3186fe485ab3210d54a3d1434bc6088d12a1e`, `24ca68302da621dd684ce44725805da70249591d`, `9e84d6c77f5a4ffa9792474fd348758d94ba0bbb`. Desktop local test/analyzer validation is pending. This is a fail-closed Chat admission correction, not the family-neutral generation API or full UVG-10 completion.
