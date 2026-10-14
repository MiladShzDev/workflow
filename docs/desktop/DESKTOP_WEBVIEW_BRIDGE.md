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





## Planning candidate handoff for bounded retry

A complete ChatGPT planning stream that does not match the planning envelope is not accepted by the Desktop bridge and must not be treated as successful planning. The bridge forwards that bounded raw candidate to the backend planning adapter solely so its strict normalizer can reject it and trigger the single correction request. Incomplete streams remain pending; semantic-admission candidates continue to fail closed at the bridge boundary. Only a normalized and validated backend plan may proceed to materialization.

### ChatGPT delta-patch reconstruction

The bridge reconstructs `p`/`o`/`v` conversation delta patches and extracts text from content-bearing fields while excluding unrelated protocol metadata. This is required for streamed semantic JSON reconstruction before schema validation.

## WebKit response payload limits

ChatGPT network/SSE and DOM snapshot reads cross the WebKit-to-Dart bridge. Keep those return values bounded to avoid serialization/evaluation failures on large hydrated conversations:

- network semantic/latest SSE is transferred to Dart in consecutive 12 KiB chunks; the aggregate WebView probe capture remains bounded at 1 MiB;
- hydrated page body text returned to Dart: at most the trailing 24 KiB;
- semantic DOM candidates remain independently bounded before extraction.

These limits bound only bridge transfer payloads; they do not grant trust to provider output or bypass semantic validation. A real macOS WebView run is required to verify that the `FWFEvaluateJavaScriptError` / observer-timeout failure is resolved.

### Interaction-scoped network payload

The bridge returns only the stream relevant to the current interaction: semantic SSE for `semantic_admission`, or latest-response SSE for planning/execution. It does not serialize both buffers into one WebKit result. This reduces transfer size without changing the existing Dart reconstruction/validation contract. Local Flutter regression and real macOS E2E are still required; this mitigation is not yet verified against the observed WebKit error.


### Large SSE capture regression (2026-10-14)

The Desktop log recorded a successful ChatGPT SSE response with a body length of 133,212 bytes, larger than the previous 128 KiB capture ceiling. The capture ceiling is now 256 KiB for this bounded probe, and the capture state is published before enforcing the byte limit so a single oversized network chunk cannot be discarded without leaving any captured data. If the ceiling is reached, the reader is cancelled and the stream remains explicitly incomplete; incomplete data must not be treated as a verified semantic response. This code change is pending local Flutter regression validation and a real macOS Desktop rerun.

### Planning SSE bridge transfer regression (2026-10-14)

The follow-up Desktop log showed that semantic admission now succeeds, but planning still returned an invalid/empty response. The root cause was a separate transport truncation: the JavaScript bridge returned only the trailing 64 KiB of latest_sse and did not reassemble the remaining planning/execution response, even though the WebView probe had captured a larger bounded stream. A terminal marker in that suffix could coexist with missing JSON at the beginning.

Planning/execution and semantic-admission SSE now use the same bounded, consecutive 12 KiB transfer/reassembly strategy. The bridge records the total stream length and refuses to treat a partially transferred response as complete, even if its available text contains a terminal marker. This code change is pending local Flutter regression validation and a real macOS Desktop rerun.



### Interaction-scoped ChatGPT SSE capture (2026-10-14)

The latest local log reports that the focused Flutter suite passed (**9 tests**), while the real Desktop E2E still failed during planning. Semantic admission was accepted with an incomplete underlying stream; planning then received a 6,510-character semantic-admission-shaped candidate instead of a valid planning envelope, even though the latest SSE capture was 153,559 characters. This is consistent with an earlier asynchronous Fetch-clone reader publishing into the probe after the next interaction had reset it.

The probe now increments a capture generation for each submitted interaction. A Fetch reader captures the generation at request start and may publish SSE text/completion only while that generation remains active; stale readers are cancelled/ignored. A focused unit guard covers generation equality. This is a race-condition mitigation based on the observed trace; local validation and a fresh macOS Desktop E2E are still required.


### Follow-up prompt submission diagnostics (2026-10-14)

- The latest developer-provided macOS log reports the focused Flutter bridge test command as **10 tests passed**, but the real Desktop request still times out during the planning interaction.
- Semantic admission was accepted (intent=PROJECT, complete semantic candidate, 7 operations). The subsequent planning interaction timed out with an empty response. The available trace shows a single captured /backend-api/f/conversation response (120,619-byte SSE) and no evidence of a second planning SSE response, so the capture-generation race is not confirmed as the current cause.
- The bridge now waits for visible ChatGPT stop-generation controls to disappear before clicking Send or falling back to Enter, preventing a follow-up prompt from being sent while the prior answer is still streaming. On timeout, it logs the send diagnostic, capture generation, latest SSE length/completion, and recent conversation request records.
- This is a diagnostic/submit-ordering mitigation, not a validated fix. Run the focused Flutter tests and repeat the real macOS Desktop E2E; use the new CHATGPT RESPONSE TIMEOUT DIAGNOSTICS line to distinguish a missed submission from a submitted request with no response.


### Planning response envelope recovery (2026-10-14)

- The latest macOS trace passes semantic admission and reaches a real planning SSE response, but the extracted planning candidate is not parseable as JSON; it is rejected before project materialization. The focused Flutter command reports 10 tests passed, which does not imply Desktop E2E success.
- The bridge now permits one narrowly bounded recovery: it scans a provider response for exactly one parseable JSON object with schema version `1` and all required planning identity fields, allowing Markdown fences or surrounding explanation. It serializes that object back to canonical JSON before the normal planning contract check.
- Missing fields, malformed JSON, unsupported schema versions, internal prompt echoes, and multiple distinct matching envelopes remain rejected. This is a transport-envelope compatibility improvement, not proof that the provider produced a valid plan or that Phase 25.7 is accepted.
- Added focused tests for a fenced envelope and malformed/ambiguous candidates. The updated tests have not yet been run on the developer Mac; repeat focused Flutter tests and the real E2E before treating this change as validated.


### Duplicate planning envelope rejection correction (2026-10-14)

Planning recovery now counts valid JSON envelope occurrences instead of deduplicating them by serialized value. Two copies of the same valid planning object are still ambiguous and are rejected. The focused Flutter test exposed this case; local rerun and the real macOS Desktop E2E are pending.
