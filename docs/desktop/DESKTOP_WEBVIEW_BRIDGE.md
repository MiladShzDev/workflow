## 2026-12-04 — Active output-only Web Provider presentation channel (SOURCE COMMITTED; VALIDATION PENDING)

Ordinary cloud Provider answers use `ProviderBridge.respond` and the normal execution transport; the legacy `chat`/`question` labels are not active for the bundled cloud WebView Providers. The Desktop bridge therefore detects the unique request-specific response marker pair in the output-only prompt, captures stable assistant-turn HTML only as an optional presentation field, and keeps the response text unchanged for Backend validation. The HTML is bounded, excludes interactive/hidden nodes, and retains only visible HTTPS images. Backend may substitute this presentation-only HTML for the displayed result only after the text answer has passed response-marker and output-format validation; structured formats and generated-image asset ingestion remain unchanged. The existing ConversationTimeline sanitizer handles final rendering. Source commits: Desktop `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend `e28bd0b70f25f7cd963080c498538c402cd073d9`. Validation pending.

---

## 2026-11-30 — Current generic Provider turn contract

The current Backend no longer emits semantic_admission for generic user requests and no longer sends chat/question labels from ProviderBridge.respond. Generic requests are submitted once with the shared output-only prompt contract and the normal execution transport lifecycle. COC-001 T4 now establishes one fresh Provider conversation before that single submission; it does not add a second semantic/classifier turn. Explicit project planning remains a separate internal planning interaction.

The bridge now has a typed image-output slice for explicit image-generation prompts on the four image-generation-capable Providers (ChatGPT, Gemini, Copilot and Perplexity; Claude excluded). It captures image bytes from the fresh request-correlated assistant node and sends them through the authenticated local Chat Asset API; the Bridge response carries opaque asset IDs, never Base64. This source path is not yet locally validated or accepted by live WebView E2E.

---

## COC-001 T4 — WebView Provider fresh-thread isolation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The five supported cloud WebView Provider integrations use code-owned canonical new-thread routes before every request:

| Provider | New-thread route |
|---|---|
| ChatGPT | `https://chatgpt.com/` |
| Claude | `https://claude.ai/new` |
| Gemini | `https://gemini.google.com/app` |
| Copilot | `https://copilot.microsoft.com/` |
| Perplexity | `https://www.perplexity.ai/` |

`ProviderFreshThreadAdapter` preserves the existing WebKit profile/cookies while navigating away from the previous remote thread. It authorizes submission only after the HTTPS host and canonical path match, the Provider-specific visible assistant/user turn selectors return zero, and an enabled composer exists with empty text. The proof carries the exact Backend Request ID and an in-runtime per-Provider generation. Missing routes, changed UI selectors, a populated surface or an unprovable state fail closed; the bridge does not fall back to the prior thread.

Before the composer is filled/submitted, a request-scoped Fetch/XHR observer is armed. It observes same-origin POST bodies without retaining or logging their content and marks the prompt verified only when the exact expected prompt is present as a body string (including a parsed JSON string leaf). The request cannot enter response observation until that verification succeeds. DOM completion, ChatGPT SSE capture and generated-media capture are fenced by the same Request ID and fresh-thread generation.

The WebView controller-ready callback is one-shot across subsequent route navigations, so a fresh-thread navigation does not re-register or replace the persistent Provider runtime. The adapter's route/selector profiles are source-level integration contracts and still require authenticated macOS WebView acceptance; Flutter tests, `flutter analyze` and live Provider checks are pending. This is not a T4 acceptance PASS.

## ChatGPT outbound prompt verification diagnostics

The ChatGPT network probe verifies that the parsed `/backend-api/f/conversation` POST body contains a string exactly equal to the prompt submitted by the active Bridge request. A mismatch remains fail-closed; visible Provider output or a matching response marker is not a substitute for outbound-body verification.

For a parsed mismatch, Desktop logs bounded comparison metadata only: body length/source/parse status, expected prompt length, JSON string count and maximum string length, number of same-length candidate strings, longest common prefix/suffix lengths for the closest same-length candidate, and the first differing UTF-16 code-unit index. It does not log prompt text, candidate text, JSON values, cookies, authorization headers or request tokens. Prefix/suffix/index fields are diagnostic only and never relax exact equality.

A same-length candidate with a non-negative first-difference index proves that a string of the expected length was present but differed at that position; it does not identify the differing character. Use the metadata to determine whether the mismatch is near the beginning, middle or end without exposing prompt contents.

## Explicit Provider image-output capture (ADR-127; source implementation partial)

Image extraction runs only for explicit image-generation prompts and the four Desktop Provider IDs whose fixed profile declares `image_generation`: `chatgpt`, `gemini`, `copilot`, and `perplexity` (also accepting their canonical `*_web` profile IDs). Claude remains a supported WebView Provider but is excluded from image generation because its fixed profile does not declare that capability. The current DOM observer records the fresh assistant node after the per-request baseline, along with the exact bridge `request_id` and an incrementing `capture_generation`. Extraction checks the active Provider host, request identity and capture generation; it does not search the full page for arbitrary images.

The extractor also admits image-only responses when the stable request-scoped DOM probe sees a fresh image node; the placeholder is replaced by the standard Chat image caption only after Backend returns verified asset IDs. It waits briefly for delayed image elements, filters out small/invisible/button-contained images, bounds dimensions to 8192 per axis and 4,194,304 pixels, and accepts only PNG/JPEG/WebP signatures. It reads response bodies incrementally, enforcing 4 MiB per image, four images maximum and 16 MiB aggregate before constructing the final byte arrays. Cross-origin/CORS failures, unsupported signatures, missing images, oversized data or stale identity fail closed. No Provider image URL is sent to Backend.

Desktop sends the resulting typed bytes to the authenticated `POST /api/v1/chat-assets/provider-output` endpoint using `LocalBackendAuth`. The request contains Provider ID, Request ID, capture generation and media bytes; it does not send a conversation ID. Backend derives conversation ownership from its active Request state and returns opaque asset IDs. The WebView bridge then returns only those IDs and the capture generation to the original Backend Provider request. If the upload acknowledgement is missing or invalid, Desktop calls the authenticated generation-scoped cleanup route so orphaned transient assets are discarded.

The response extractor and DOM completion observer now use code-owned Provider-scoped selector profiles for the five CPC integrations. ChatGPT retains its correlated network/SSE response path; Claude, Gemini, Copilot and Perplexity use their respective assistant-root/content-boundary profiles. The extractor selects the last visible assistant root, removes nested duplicate matches and hidden accessibility/control content, and does not use whole-page body text as the ordinary fallback for those four Providers. These selectors remain provisional source-level candidates and require live authenticated WebView review. No image output is considered delivered merely because Provider text claims success; Backend replaces an explicit image-generation response without verified asset IDs with a media-unavailable result.

**Focused validation status:** developer-reported Flutter validation passed **57 tests** across `test/services/webview_bridge_service_test.dart` and `test/chat_image_asset_service_test.dart`. Developer-reported Backend validation passed **28 tests** across Provider output ingress and Chat asset API tests, with one non-blocking AnyIO deprecation warning; targeted Ruff and compileall passed. Full Desktop regression, full Backend regression, `flutter analyze`, selected local-model non-regression suites and live macOS Provider WebView-to-Chat rendering remain pending. Do not claim acceptance until actual decoded image bytes appear in the same conversation and the transcript contains only opaque asset markers.

## Completed SSE without a semantic payload

A terminal marker only proves that a captured stream reached a terminal state; it does not prove that the stream contains the classifier's framed semantic JSON. If a completed stream contains only metadata/content-type/status patches, the semantic extractor must return no candidate and admission must fail closed. Do not convert those patches or unrelated visible text into a classification, and do not add keyword-based fallback that can silently bypass the provider contract. The regression fixture for this condition is in `desktop/test/services/webview_bridge_service_test.dart`. Runtime cause and local validation remain pending until the full request-scoped capture and Flutter tests are available.

## Request-scoped Network/SSE capture

Before a Provider interaction is submitted, the bridge increments the page-side capture generation and stores the exact bridge `request_id` in the network probe. Fetch captures snapshot both values when the request starts and only publish stream data while both still match. XHR semantic capture applies the same identity/generation checks. The Dart observer rejects any probe snapshot whose `capture_request_id` does not exactly match the active bridge request, including chunked transfer reads.

Because each Provider WebView has a single composer and a single active capture buffer, `/send` is fail-fast serialized per Provider session. A second request for the same Provider while the first remains active returns `provider_session_busy`; it is not automatically retried because submission state may be uncertain. This is deliberately a bridge request identity, not a claim that Provider-internal request IDs are available from every transport.

The network stream still must pass the existing completion and response/semantic validation checks. DOM MutationObserver remains a fallback and does not bypass semantic framing or Action validation. Remote JavaScript configuration is not introduced.

Implementation commits: `3b0c7edc863e846574dfb933212bc3e5df350fd4`, `978f9b347ddaa1cc8c99e970cb856806fef8cf16`, `7be9606613d1e1b21fe943eda74102486f687ea9`, `5330fd63ff4c73a7e1dd03c5230460367bef2a5c`, `f19a950b8473b4e135883aab3b06209822b82a94` (chunk transfer identity + generation guard), `d62a5de9ab4b3ef045a442350e9e9335f9a6c431` (fail closed on incomplete transfer). Regression test commit: `8ab5bd841682a1a4d26abdb5163b00cb25e08a49`. Local validation and macOS E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## Duplicate request identity

An active `request_id` cannot be reused for a second `/send`. The bridge returns `request_already_active` before looking up or submitting to the Provider. This prevents concurrent invocations with the same ID from sharing `_activeRequests` and makes the first request's cancellation/cleanup lifecycle deterministic. A cancellation already registered for that ID is still consumed/handled before the duplicate guard.

Implementation: `d00fcaa2faa16b053325464220062d83b834d748`. Regression test: `0d35165334fbc27ccf8fcc1aad320235a1c6f47b`. Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## Terminal failure diagnostics

The `send` lifecycle preserves the first concrete failure reason through `finally` cleanup. An early `javascript_timeout` must terminate as `timeout`; cancellation must terminate as `cancelled`; empty or absent observations use their concrete reason rather than being mislabeled as `request_aborted`. This metadata does not change response acceptance, semantic framing, Action validation, retry policy, or the HTTP response contract.

Implementation commits: `075d40a42b6a4d86eb9584bd3b31bc0ac384f9b8`, `83217e6b8980f2135f124b8db8f77aab9f9320e3`. Validation remains pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

# Desktop WebView & Bridge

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
- `cancel(request_id)` request فعال را علامت‌گذاری می‌کند؛ اگر `/cancel` پیش از رسیدن `/send` به activation برسد، یک tombstone یک‌بارمصرف در registry محدود ۲۵۶تایی ثبت می‌شود. `send` آن را پیش از controller lookup/activation مصرف می‌کند و prompt را submit نمی‌کند. اگر ظرفیت tombstoneها پر باشد، cancellation پذیرفته نمی‌شود و `request_not_active` برمی‌گردد.
- cancellation باید polling پاسخ را متوقف کند و نباید success جعلی تولید کند.

## Timeouts / Disconnect

- اجرای JavaScript Provider حداکثر `10s` منتظر می‌ماند و در timeout با `javascript_timeout` fail می‌شود.
- مشاهده پاسخ Provider حداکثر `60s` ادامه دارد و در timeout با `response_timeout` fail می‌شود.
- اگر controller Provider در طول observation جایگزین یا unregister شود، request با `provider_disconnected` fail می‌شود.
- خطاهای lifecycle باید به شکل observable و fail-closed propagate شوند.

## HTTP Bridge Contract

- `POST /send` برای payload نامعتبر `400` و `invalid_json` یا `invalid_request` برمی‌گرداند.
- `POST /send` در failureهای application-level همچنان JSON با `success: false` و `request_id` معتبر برمی‌گرداند.
- `POST /cancel` برای payload نامعتبر `400` می‌دهد؛ برای request فعال یا cancellation پیش از activation که در tombstone محدود پذیرفته شده باشد `success: true` و `status: cancelled` برمی‌گرداند؛ برای ID خالی یا وقتی ظرفیت tombstoneهای pending پر است `success: false` و `reason: request_not_active` برمی‌گرداند. `success: true` تأیید پذیرش cancellation است، نه شاهد لغو یک درخواست Provider که از قبل submit شده است.
- `GET /response` بدون provider معتبر `400 / invalid_provider` برمی‌گرداند.

## Execution response acceptance

For an interaction that emits `execution_completed`, a stable DOM fallback is not sufficient evidence of executable output. The Desktop bridge must fail closed unless the response is a complete JSON object with a non-empty `actions` list; each action must have a non-empty string `name` and a `parameters` map. Incomplete streams, plain-text success claims, malformed JSON, empty action lists, and wrong-shape payloads must not emit `execution_completed`. Backend ActionProtocol/ActionValidator remains the canonical authorization and execution boundary; this Desktop check is only an early transport-shape gate.

This bounded response-contract slice was ported to `main` on 2026-10-16. Regression coverage was added but not run in this environment; this is not Phase 25.7 acceptance evidence.

## Failure Handling
Bridge باید malformed payload، timeout، disconnect و cancellation را به شکل قابل مشاهده مدیریت کند و state جعلی موفقیت تولید نکند.

## E2E Path
Provider Web → Flutter Bridge → FastAPI → Agent Core → Local Agent → Workspace.

## Validation Evidence
Slice 9.2 و Slice 9.3 با تست‌های Desktop و `flutter analyze` اعتبارسنجی شده‌اند. آخرین validation محلی Slice 9.3 شامل `flutter analyze` موفق و **16/16** تست Flutter موفق است.

## Historical Semantic Admission Transport (retired for CPC-001 cloud Providers)

The transport details in this section describe the former classifier-first protocol. The five bundled cloud WebView Providers reject `semantic_admission` at the current Desktop boundary; this section is retained only as historical implementation context and must not be treated as an active route.

For provider-backed `semantic_admission`, the WebView bridge treats the Provider network response as an untrusted transport stream rather than as a DOM response.

The boundary is:

`Provider Network Stream → Transport Decode → Streamed Text Reconstruction → Complete Semantic JSON → Semantic Contract Validation`

ChatGPT streamed structured output may split one JSON document across multiple string fragments. The bridge therefore MUST preserve string leaves in transport order and MUST NOT discard fragments merely because an individual fragment lacks `intent_class`, `operations`, or `{`. Reconstruction remains bounded by the network-capture limit; only a complete JSON object containing the required semantic fields and passing the template rejection check is admitted.

Synthetic nested JSON tests are regression coverage for the decoder; real Desktop E2E remains the acceptance authority for the external Provider transport boundary.

If a bounded semantic capture has been finalized but cannot be canonicalized, `semantic_admission` fails closed and must not enter execution. When the stream is terminal but has no extractable network payload, the bridge allows at most three consecutive one-second samples for a fresh, valid DOM/body fallback. Three consecutive missing or rejected candidates return `semantic_payload_missing` or `semantic_fallback_rejected` instead of waiting for the generic 60-second response timeout. An incomplete stream or a valid fallback resets/avoids this terminal-failure counter.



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

### Bounded SSE terminal metadata detection — 2026-10-16 (NOT VALIDATED)

The terminal detector accepts the explicit `data: [DONE]` marker and existing JSON-patch terminal fields. It also recognizes `status: finished_successfully` and `end_turn: true` fields nested in provider message envelopes, with a maximum traversal depth of 32. The capture remains capped at 1 MiB; each WebKit-to-Dart payload field remains capped at 64 KiB and partial chunk transfers are rejected. The adaptive 4–8 MiB budget from PR #302 was not ported. Regression tests were added but not run; this change is not acceptance evidence.

### WebKit process termination diagnostics

When a semantic response read fails with a `PlatformException`, the bridge logs bounded native error metadata (code/message/details) but never the prompt or response body. The backend rejection diagnostic retains the Provider's bounded `reason` field, allowing a failure such as `chatgpt_webview_javascript_unavailable` to remain distinguishable from an invalid semantic graph. These changes improve observability only; a WebKit content-process termination remains an E2E failure until a local macOS reproduction demonstrates recovery and acceptance artifacts are verified.

## DOM completion fallback for response-only interactions

For chat/question only, the bridge installs a request-scoped MutationObserver before submitting the prompt. It tracks newly appearing assistant nodes and snapshots text/HTML. A DOM candidate becomes eligible only after 2 seconds without a text/HTML signature change, no visible Stop/generation control, and an enabled Send control. Existing response-only acceptance checks still run. This is a fallback, not proof by itself: ChatGPT response-only still waits for terminal correlated SSE when capture is available, semantic-admission still requires its marker/semantic contract, and execution still requires its validated action contract. If selectors or controls are not detected, the existing extraction path remains in use and timeout/fail-closed behavior is preserved.


## Correlated Provider response lifecycle

Each request follows a deterministic lifecycle: `idle → sending → streaming → done/error/timeout/cancelled`. Events carry `request_id`, `provider`, monotonically increasing `sequence`, event `type`, current `state`, `source`, and `content_format`; optional deltas carry content and terminal events carry a reason. Exactly one terminal event is permitted. Late deltas and duplicate terminal notifications are ignored.

The bridge currently logs lifecycle metadata and response length only; it does not log prompt or response text. Existing request-scoped Fetch/XHR instrumentation and terminal SSE reconstruction remain the preferred ChatGPT transport. MutationObserver remains a guarded fallback and cannot bypass semantic framing or executable Action validation.

The existing JavaScript (10s) and response observation (60s) deadlines remain in force. Automatic retry is not performed after provider submission because a timeout does not prove the provider failed to receive the prompt. Remote configuration and event-driven JSChannel delivery require a separately verified server contract and replay/E2E coverage; this slice does not claim either capability.


## Provider image-output transport — ADR-127 (SOURCE IMPLEMENTED; ACCEPTANCE PARTIAL)

The current bridge source has a typed generated-media capture path for ChatGPT, Gemini, Copilot and Perplexity. It extracts bounded JPEG/PNG/WebP bytes only from the request-scoped assistant response node, then uses the authenticated local Chat Asset API. Claude remains excluded by its fixed image-generation capability profile. The `/send` result carries only request-bound opaque asset references after Backend admission; Base64 and Provider URLs are not written to the transcript.

The active WebView hostname is checked against the selected Provider before composer mutation. Capture metadata binds the bridge Request ID and integral capture generation to the completion probe. The probe must be stable, Stop hidden, Send enabled, and its assistant node connected. The latest hardening also binds the capture to the exact probe object and exact DOM node: a probe replacement, node replacement or detached source node during image retrieval fails closed. Every Base64 chunk rechecks this ownership and completion proof, followed by a final check before the WebView buffer is consumed. The completion observer requires the same assistant DOM node to remain selected throughout its stability window.

The Desktop-to-Backend handoff uses the authenticated local Chat Asset API and preserves Provider/Request/capture-generation correlation. Backend derives conversation ownership from active Request state, validates media bytes and raster structure, and returns opaque asset IDs. Cancellation/failed handoff uses generation-scoped cleanup and tombstones to prevent late ingestion. The WebView never causes Backend to fetch a remote media URL.

The assistant Chat timeline reuses the existing generated-image asset card backed by `ChatImageAssetService`; only opaque asset IDs may enter the transcript. Source-level regression coverage exists for Provider mapping, capture metadata rejection, authenticated transfer, and cancellation/late-ingress behavior.

This remains source implementation, not live acceptance. The reported 57-test Flutter run predates the latest exact-node provenance changes; the updated focused Flutter suite and focused Backend tests have not yet been run locally. Live Provider DOM compatibility and macOS WebView-to-Chat rendering remain deferred until all CPC batches are implemented.
