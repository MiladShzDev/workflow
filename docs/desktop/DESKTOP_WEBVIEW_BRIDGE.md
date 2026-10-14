## 2026-10-14 — Stop semantic capture after admission (IMPLEMENTED / NOT VALIDATED)

- Once a ChatGPT network semantic candidate passes the existing admission checks, Desktop best-effort cancels the cloned response reader. This does not cancel ChatGPT's original response or relax the semantic acceptance checks; it prevents an already-accepted payload from leaving the diagnostic clone reader waiting for a later terminal event.
- The clone capture remains marked incomplete when stopped by this cleanup path; cancellation is not represented as proof that the upstream SSE stream completed.
- Local Dart/Flutter validation and macOS E2E have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-14 — Propagate active cancellation to delayed WebView submit (NOT VALIDATED)

- Active request IDs now retain their WebViewController so `cancel(requestId)` can best-effort signal the page as well as set the canonical Dart cancellation flag.
- The page-side cancellation signal uses a JSON-encoded request ID and a bounded 256-entry marker array. The delayed `submit` retry checks and consumes its marker before clicking Send or dispatching Enter. This narrows the cancellation-before-submit race; it cannot undo a submit already dispatched, and the page-side signal can fail or arrive late.
- Added a focused test for JSON-safe request ID encoding and the bounded page marker registry. The test was added but NOT run. No local checkout or Dart/Flutter executables are available in this editing environment, so formatter, focused Flutter tests, analyzer, backend tests, and macOS E2E remain NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Delayed WebView submission remains cancellable only cooperatively (NOT VALIDATED)

Source inspection found a second cancellation window in `WebViewBridgeService.send`: the injected JavaScript schedules `submit` with `setTimeout(submit, 300)` and returns a success-shaped result before that timer executes. Dart checks the cancellation flag after the bridge await, but a cancellation received after that check and before the timer fires does not currently reach the page-side closure. The API may therefore report a cancelled request while the delayed page-side submit still runs. This is a source-level race finding, not a reproduced runtime result.

Do not treat the pre-activation tombstone fix as closing this window. Follow-up should bind a request-scoped cancellation marker into the page-side submit closure and prove ordering with a regression test, or redesign submission so the bridge acknowledges the actual submit boundary. Avoid claiming cancellation preempts an already-running WebKit evaluation. Local Flutter tests, formatting, analyzer, and macOS E2E were not run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

### Semantic-looking SSE string location diagnostics — 2026-10-13 (validation pending)

When the complete capture contains semantic-looking string values but no extractable semantic graph, diagnostics include a bounded list of structural locations. Each entry contains the SSE data-event index, decoded root type, nesting depth, a fixed scope category, string length, required-marker booleans, and whether an assistant text message was already active before that event. Property names and string values are never emitted. This instrumentation does not alter extraction, ownership, freshness, schema, or template admission gates. Focused Flutter tests, formatting, analyzer, and macOS E2E have NOT RUN.

---

### Interaction-specific prompt marker diagnostics — 2026-10-13 (validation pending)

The `has_prompt_markers` field in SSE event diagnostics is now interaction-specific. For `planning`, it retains the existing planner markers. For `semantic_admission`, it checks for the NLU-layer identity, `USER REQUEST:`, `intent_class`, and `operations`. Only a boolean is logged; the prompt and user task are never emitted. This corrects the previous false-negative signal where planning-only markers were applied to an NLU prompt. A positive marker result proves the prompt text appeared in the captured user message, not that the assistant followed it. A negative result still requires checking the captured message shape and prompt-injection lifecycle. Regression tests added; formatting, tests, analyzer, and macOS E2E remain NOT RUN.

---

### Completed semantic stream without an admissible fallback — 2026-10-13 (validation pending)

For `semantic_admission`, the upstream NLU prompt is constructed by the backend and requests a JSON semantic graph; the user-entered task is inserted into that prompt. When the SSE stream is complete but extraction returns no graph, the bridge still checks the DOM/body fallback. If three completed-stream samples provide no valid fresh candidate, it returns `semantic_payload_missing`; if a candidate exists but fails the semantic/freshness gates, it returns `semantic_fallback_rejected`. This prevents a known semantic-output failure from being mislabeled as a generic 60-second response timeout. Valid candidates still require the existing schema, freshness, and stability checks.

This change improves failure classification only. A completed stream with no assistant-owned semantic markers is evidence that the required graph was absent from the captured assistant output, but it does not establish why the provider did not follow the internal prompt. Local formatting, focused tests, analyzer, and real macOS E2E remain NOT RUN.

---

### Assistant message freshness across same-origin frames — 2026-10-13 (validation pending)

The bounded DOM snapshot walker can inspect the top-level document and same-origin iframe documents. Its assistant-message freshness count must cover the same inspected documents; counting only the top-level shell can report zero even when the conversation lives in a frame. The snapshot now accumulates `[data-message-author-role="assistant"]` elements as each document is inspected, while keeping semantic-candidate count separate. Frame traversal continues for counting after the candidate collection limit is reached. This does not relax semantic JSON/schema or stale-response gates. Tests, formatting, analyzer, and real Desktop E2E remain NOT RUN.

---

### Semantic fallback freshness counter — 2026-10-13 (validation pending)

The DOM snapshot previously exposed the number of extracted semantic candidates as its message count. That made the freshness gate unable to distinguish a new assistant message with no semantic candidate from no new assistant message. The snapshot now separately counts elements marked with `data-message-author-role="assistant"`; semantic candidate count remains a separate field. Freshness still requires a newly observed assistant message and a valid, non-template semantic graph, and all existing schema/prompt/stale-response rejection gates remain in force. Local tests, formatting, analyzer, and Desktop E2E have not run.

---

### Cross-channel semantic reconstruction — 2026-10-13 (validation pending)

The latest Desktop log showed a complete 17,926-character SSE capture with terminal marker, while assistant text and assistant-owned model_dil_v2 constants each contained only partial semantic markers. The extractor now performs one final bounded reconstruction attempt by joining those two assistant-owned channels only after each has independently failed. The joined candidate must still parse as complete JSON, contain both `intent_class` and `operations`, and not be the known template. User/system/context events are not included. Regression tests cover successful split reconstruction and rejection of malformed joins.

This is a hypothesis-driven fallback based on content-free diagnostics; the raw provider payload was not logged, so the exact original fragment boundary is not confirmed. Local Dart formatting, focused Flutter tests, analyzer, and Desktop E2E remain unrun.
### WebKit content-process termination recovery — 2026-10-13 (validation pending)

The AIWebView now reports `WebResourceErrorType.webContentProcessTerminated` to the provider manager. The manager guards recovery by lifecycle generation and controller identity, unregisters the dead bridge controller, clears registration/runtime state, and advances the generation. The generation is included in the AIWebView key so recovery creates a new State/controller. ProviderRuntime listens for the explicit recovery-pending state and rebuilds the hidden provider view without replacing healthy views on ordinary ready/status notifications.

The bridge's initial response snapshot is now inside the request `try/finally`, and a controller identity check prevents prompt submission if that controller was unregistered while the snapshot was being read. An interrupted prompt is not automatically replayed. Regression tests cover termination recovery state and rejection of stale-generation termination callbacks.

Source changes: `b4e95413db4d49f02ee345d13a5eda46d687ea77`, `40e2ec25528f4a0d14984c883ac0f6ef584e73f7`, `f949c281bd94be1a142e890fdd95e831cbcada8a`, `ea288f80cefe1d7a5d12de799a0655f479d84cab`, `173d9d4488a4b49a0ceb29b2dc68d14772717859`, `40547e5828f9d7919460394ec0e704330bb60e55`, `eb06dadbf65d36eafad2ac6a339736cca743d18a`; regression-test commit: `a4d7e12d83b0c8773f559d63af813e14304401dd`.

Local formatting, Flutter tests, `flutter analyze`, and real macOS Desktop E2E have not run in this editing environment. This is not yet proof of runtime recovery or Phase 25.7 acceptance.


### Semantic fallback with an empty initial assistant baseline — 2026-10-13 (validation pending)

A new ChatGPT conversation may have no assistant response in the initial snapshot. Semantic DOM/body-delta fallback therefore does not require an initial response signature, but it does require the assistant-message count to increase and the candidate to pass the non-template semantic JSON gate (`intent_class` and `operations`). If a baseline signature exists, replayed content is rejected; prompt echoes and invalid candidates remain rejected. One bounded diagnostic per request records message counts, candidate presence/lengths, and extraction mode without logging provider response text.

Source commit: `f347efbefe68ae944bd1500274e9e8c1981fbf09`; test commit: `66db9289ebf4137245a2493a27e3f9781aa6234d`. Flutter/Dart validation and real Desktop E2E remain pending.


### Semantic fallback candidate selection refinement — 2026-10-13 (validation pending)

DOM response and body delta are now validated independently. A stale or invalid DOM response does not shadow a fresh body delta; the selector returns no candidate unless one of them passes semantic schema checks and the freshness gate. Regression tests cover stale-DOM/fresh-delta selection and fail-closed behavior when neither candidate is valid.

Source commit: `38cc3acb2fb05ce1be9645497b44afd8a1aca6b7`; test commit: `29736232984acd2575e2251f8a64a01dfb52f8db`. Local Flutter/Dart validation and Desktop E2E remain pending.


### Fresh semantic DOM fallback — 2026-10-13 (validation pending)

When a completed ChatGPT SSE capture contains no extractable semantic graph, the observer now continues to the existing provider DOM/body-delta snapshot instead of aborting before checking the rendered response. This fallback is allowed only for semantic admission and only when the candidate is valid non-template JSON containing `intent_class` and `operations`, the initial response signature is known, the current message count exceeds the initial count, and the candidate differs from both the baseline response and submitted prompt. The final stable candidate is checked again before returning it. Missing freshness evidence fails closed.

Regression coverage was added in `desktop/test/services/webview_bridge_service_test.dart` for fresh acceptance and stale, missing-baseline, prompt-echo, invalid-schema, and message-count rejection. Source commits: `7d8703aa46d7e3233f7fa42ee76dfe52f853f368`, `05e45fcfd806dd99cfa131c86289baf99e78b900`, `29c9959f8ccb6222634661f8a0aa599e0cba8d20`; test commits: `2b2ca9b8ccfd8600b715459121d097f1530bc1cc`, `ac6fa28d69de11ca2d14c3250ab64710ee19545a`, `636eeffec68002df326b6582434fb19eebbebf9e`.

Validation has not been run in this remote-editing environment. Do not treat this implementation as verified until local formatting, focused Flutter tests, analysis, and the actual Desktop E2E pass.


### Structured constants patch follow-up — 2026-10-13

The next real Desktop run showed that the `model_dil_v2/constants` patch value is a `Map` (`value_length=1` in the current diagnostic), while the candidate counters still reported no semantic map. Flattening the map into a string buffer can lose the object boundary. The Bridge now searches this assistant-owned constants value for an explicit semantic object before falling back to bounded string reconstruction. A regression test covers a nested semantic object in a constants map. This is still unvalidated locally and does not establish Phase 25.7 acceptance.# Desktop WebView & Bridge

## Responsibility
Provider WebView فقط رابط تعامل با UI Provider است. Bridge پیام‌ها را به requestهای backend منتقل و identity/lifecycle را حفظ می‌کند.

## Boundary
WebView output trusted نیست و نباید مستقیم filesystem یا command execution انجام دهد.

## Request Lifecycle Contract

Bridge requestها باید با `request_id` قابل ردیابی باشند و lifecycle آن‌ها را از شروع تا terminal state حفظ کنند.

- `register(provider, controller)` کنترلر فعال Provider را ثبت می‌کند.
- `unregister(provider)` کنترلر Provider را از registry حذف می‌کند.
- `send(provider, prompt, request_id)` request را فعال ثبت می‌کند و در پایان، چه success و چه failure/cancellation، آن را cleanup می‌کند.
- requestهای فعال از طریق `isActive(request_id)` قابل تشخیص هستند.
- `cancel(request_id)` فقط request فعال را cancel می‌کند؛ request غیر‌فعال با `request_not_active` رد می‌شود.
- cancellation باید polling پاسخ را متوقف کند و نباید success جعلی تولید کند.

## Timeouts / Disconnect

- اجرای JavaScript Provider حداکثر `10s` منتظر می‌ماند و در timeout با `javascript_timeout` fail می‌شود.
- مشاهده پاسخ Provider حداکثر `60s` ادامه دارد و در timeout با `response_timeout` fail می‌شود.
- اگر controller Provider در طول observation جایگزین یا unregister شود، request با `provider_disconnected` fail می‌شود.
- خطاهای lifecycle باید به شکل observable و fail-closed propagate شوند.

## HTTP Bridge Contract

- `POST /send` برای payload نامعتبر `400` و `invalid_json` یا `invalid_request` برمی‌گرداند.
- `POST /send` در failureهای application-level همچنان JSON با `success: false` و `request_id` معتبر برمی‌گرداند.
- `POST /cancel` برای payload نامعتبر `400` می‌دهد؛ برای request فعال `success: true` و `status: cancelled` و برای request غیر‌فعال `success: false` و `reason: request_not_active` برمی‌گرداند.
- `GET /response` بدون provider معتبر `400 / invalid_provider` برمی‌گرداند.

## Failure Handling
Bridge باید malformed payload، timeout، disconnect و cancellation را به شکل قابل مشاهده مدیریت کند و state جعلی موفقیت تولید نکند.

## E2E Path
Provider Web → Flutter Bridge → FastAPI → Agent Core → Local Agent → Workspace.

## Validation Evidence
Slice 9.2 و Slice 9.3 با تست‌های Desktop و `flutter analyze` اعتبارسنجی شده‌اند. آخرین validation محلی Slice 9.3 شامل `flutter analyze` موفق و **16/16** تست Flutter موفق است.

## Semantic Admission Transport

For provider-backed `semantic_admission`, the WebView bridge treats the Provider network response as an untrusted transport stream rather than as a DOM response.

The boundary is:

`Provider Network Stream → Transport Decode → Streamed Text Reconstruction → Complete Semantic JSON → Semantic Contract Validation`

ChatGPT streamed structured output may split one JSON document across multiple string fragments. The bridge therefore MUST preserve string leaves in transport order and MUST NOT discard fragments merely because an individual fragment lacks `intent_class`, `operations`, or `{`. Reconstruction remains bounded by the network-capture limit; only a complete JSON object containing the required semantic fields and passing the template rejection check is admitted.

Synthetic nested JSON tests are regression coverage for the decoder; real Desktop E2E remains the acceptance authority for the external Provider transport boundary.

If a bounded semantic capture has been finalized but cannot be canonicalized, `semantic_admission` fails closed with `semantic_resolution_failed`; it must not wait for the generic 60-second response timeout and must not enter execution.



### ChatGPT delta-patch reconstruction

The bridge reconstructs `p`/`o`/`v` conversation delta patches and extracts text from content-bearing fields while excluding unrelated protocol metadata. This is required for streamed semantic JSON reconstruction before schema validation.

## WebKit response payload limits

ChatGPT network/SSE and DOM snapshot reads cross the WebKit-to-Dart bridge. Keep those return values bounded to avoid serialization/evaluation failures on large hydrated conversations:

- network semantic/latest SSE returned to Dart: at most 64 KiB per field;
- hydrated page body text returned to Dart: at most the trailing 24 KiB;
- semantic DOM candidates remain independently bounded before extraction.

These limits bound only bridge transfer payloads; they do not grant trust to provider output or bypass semantic validation. A real macOS WebView run is required to verify that the `FWFEvaluateJavaScriptError` / observer-timeout failure is resolved.

### Interaction-scoped network payload

The bridge returns only the stream relevant to the current interaction: semantic SSE for `semantic_admission`, or latest-response SSE for planning/execution. It does not serialize both buffers into one WebKit result. This reduces transfer size without changing the existing Dart reconstruction/validation contract. Local Flutter regression and real macOS E2E are still required; this mitigation is not yet verified against the observed WebKit error.

### WebKit process termination diagnostics

When a semantic response read fails with a `PlatformException`, the bridge logs bounded native error metadata (code/message/details) but never the prompt or response body. The backend rejection diagnostic retains the Provider's bounded `reason` field, allowing a failure such as `chatgpt_webview_javascript_unavailable` to remain distinguishable from an invalid semantic graph. These changes improve observability only; a WebKit content-process termination remains an E2E failure until a local macOS reproduction demonstrates recovery and acceptance artifacts are verified.



### Semantic-admission SSE ownership boundary — 2026-10-13

For data-framed ChatGPT SSE, semantic admission must not recursively promote planner-like JSON found inside user messages, system envelopes, or model_editable_context. Reconstruction is now scoped to an assistant-authored message with author.role == assistant and content_type == text; path-only /message/content/parts/* deltas are accepted only while that assistant text message is active. A user/system/context message clears the active message buffer. Standalone semantic payloads and non-SSE raw bodies retain their separate compatibility path.

Regression coverage now includes rejecting user/system/context-only semantic decoys and reconstructing assistant text split across message and patch events. The source/test changes have been committed remotely but have NOT yet been formatted or run locally. This is not acceptance evidence; Phase 25.7 remains OPEN / NOT ACCEPTED and Phase 26 remains blocked.

### Assistant-owned model_dil_v2 constants — 2026-10-13

The latest Desktop trace shows a generated assistant text message followed by patches to `/message/content/parts/0`, `/message/metadata/model_dil_v2/constants`, and `/message/metadata/model_dil_v2/fallbackMarkdown`. The visible text fragment is too short to explain the semantic markers observed elsewhere in the same capture. Semantic extraction now also checks the constants patch, but only while an assistant-authored `content_type=text` message owns the active stream; a user/system/context envelope clears both buffers. The fallbackMarkdown field is not treated as semantic input. Regression tests cover assistant-owned constants and rejection of context-only constants. This is a source-level hypothesis tied to the observed patch paths, not a verified E2E fix; local validation remains required.

### Cross-channel join diagnostics — 2026-10-13 (validation pending)

The content-free SSE diagnostics now report the combined assistant-text/constants candidate length, whether each required semantic marker appears in that combined candidate, and whether it forms a complete non-template semantic JSON object. This is intended to distinguish a malformed/incomplete join from a candidate that passes the semantic-object parser on the next Desktop run. No provider content is logged. This is diagnostic instrumentation only; it does not establish the production root cause or acceptance. Local formatting, focused Flutter tests, analyzer, and real macOS Desktop E2E remain unrun.

### Completed stream with no semantic payload — 2026-10-13

A complete SSE stream can contain syntactically valid events without containing a semantic graph in assistant-owned output. The bridge now distinguishes that case from a parser failure using content-free booleans. It continues to reject such captures; diagnostics never include assistant text. This classifies the observed failure but does not repair the upstream generation/prompt path. Validation remains pending.
