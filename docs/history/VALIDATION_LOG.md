# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Phase 10 — ProviderService Application-Level Rejection Hardening — Final Validation

Validation target:

سخت‌گیری در `ProviderService.sendPromptAndWait()` تا پاسخ HTTP 200 با `success: false` که نشان‌دهنده rejection در سطح application است، به‌عنوان queue موفق تفسیر نشود و قبل از polling fail closed شود.

Implementation commit:
- `7394ea6f5136d6d0a5d162f76ecba49f899117d` — reject application-level Provider prompt failures before polling.

Test implementation commit:
- `b33133b3399fc92b061f81fc3470fc01edb2979b` — add regression coverage for application-level prompt rejection before polling.

Test fix commit:
- `4d2c13493baa9d0f0cb24f5ca587490982fe94e4` — await the asynchronous rejection assertion so the HTTP request count is checked after failure completion.

Validated behavior:
- HTTP 200 + `success: false` is rejected immediately.
- Backend `reason` is propagated through the thrown exception when available.
- `request_id` is not accepted and `waitForCompletion()` is not entered after application-level rejection.
- Regression verifies exactly one HTTP request is made, proving no status-polling request is issued after rejection.
- Existing non-empty string request identity validation remains enforced.
- No Provider API endpoint, backend lifecycle state, or execution protocol was changed.

Desktop validation performed locally:
- `flutter test test/services/provider_service_test.dart` — **14/14 tests passed**
- `flutter test` — **82/82 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — TaskService Request Identity Type Hardening — Final Validation

Validation target:

سخت‌گیری در `TaskService.getTaskStatus()` و `TaskService.cancelTask()` تا request identity فقط در صورت وجود `id` رشته‌ای و تطابق دقیق با `requestId` معتبر شناخته شود و numeric/non-string ID با `.toString()` به identity معتبر تبدیل نشود.

Implementation commit:
- `d0a710d078aea10497cdf6e6b0622a0ffbfbb99e` — enforce string request identity in TaskService cancellation/status responses.

Focused regression coverage:
- `desktop/test/services/task_service_identity_contract_test.dart`
- `454723d1812f0b77d740123e673cf57c615ef070` — add dedicated request-identity type regression coverage.

Validated behavior:
- `getTaskStatus()` rejects a successful response whose `request.id` is non-string.
- `getTaskStatus()` accepts identity only when the returned string exactly matches the requested `requestId`.
- `cancelTask()` rejects a successful cancellation response whose `request.id` is non-string.
- `cancelTask()` continues to require the exact requested identity and `cancelled` terminal status.
- `createTask()` continues to require a non-empty string request ID before entering polling.
- No backend Task API contract or lifecycle state was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/task_service_test.dart` — **13/13 tests passed**
- `flutter test test/services/task_service_identity_contract_test.dart` — **2/2 tests passed**
- `flutter test` — **77/77 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — BridgeServer Response Failure Semantics — Final Validation

Validation target:

`BridgeServer` نباید در نبود response واقعی provider، `success: true` گزارش کند.

Implementation commit:
- `23624b1e5677062ac3f334aa40d404857d2917ac` — harden `GET /response` to fail closed with `success: false` when no provider response is available.

Test implementation commit:
- `7119876f6e9027a78673c9153f8a9a4cb7074621` — add regression coverage for unavailable provider responses.

Validated behavior:
- Provider response موجود، همچنان با `success: true` برگردانده می‌شود.
- نبود controller/provider response دیگر به‌صورت false success گزارش نمی‌شود.
- Failure response شامل `success: false` و reason صریح `response_not_available` است.
- Request validation و cancellation contractهای موجود تغییر نکرده‌اند.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/bridge_server_test.dart` — **10/10 tests passed**
- `flutter test test/services/task_service_cancel_contract_test.dart` — **6/6 tests passed**
- `flutter test test/services/metrics_service_test.dart` — **4/4 tests passed**
- `flutter test` — **71/71 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — TaskService Cancellation Response Contract Hardening — Final Validation

Validation target:

سخت‌گیری در `TaskService.cancelTask()` تا فقط cancellationای که واقعاً با `success: true`، همان `request_id` و وضعیت terminal برابر `cancelled` تأیید شده است، به‌عنوان موفق گزارش شود.

Implementation commit:
- `72c3f7bc8e89e2640f0036b3b9d7237fedc71eb1` — harden `TaskService.cancelTask()` request identity validation and require confirmed `cancelled` terminal state.

Test implementation commit:
- `25523fa5fdcb0fe128f8c8522d1c6e308d239ebb` — add focused cancellation response contract regression coverage.

Validated behavior:
- Empty/whitespace-only request IDs are rejected without an HTTP call.
- Non-200 cancellation responses fail closed.
- `success: false` responses fail closed.
- Missing or malformed `request` payload fails closed.
- Mismatched returned request identity fails closed.
- A non-`cancelled` returned status fails closed.
- Only a matching request with status `cancelled` is accepted as successful cancellation.
- No backend Task API lifecycle state was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/task_service_cancel_contract_test.dart` — **6/6 tests passed**
- `flutter test test/services/task_service_test.dart` — **13/13 tests passed**
- `flutter test` — **70/70 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — MetricsService Contract Hardening — Final Validation

Validation target:

fail-closed کردن parsing در `MetricsService` مطابق response contract واقعی backend و جلوگیری از نمایش malformed metrics به‌عنوان داده معتبر.

Implementation commit:
- `8388982c7ca9178ea1dee228ff4f0faaada5c10c` — harden `MetricsService` response parsing, status handling, timeout behavior, and required metric type validation.

Test implementation commit:
- `6d6447bc0e4b6e795851724c9d1ee25762c22238` — add focused malformed-contract regression coverage.

Fixture alignment commit:
- `44b0b6630b33dc2e86ea93132b4fbb546f2f9dfb` — align TaskExecutionViewer fixture with the actual seven-key backend metrics contract.

Validated behavior:
- HTTP status must be 200.
- Response must be a map with `success: true`.
- `metrics` must be a map.
- All seven required metric keys must exist.
- Six count metrics must be integers.
- `average_duration_seconds` must be numeric.
- Malformed metrics fail closed.
- Backend metrics endpoint contract was not changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/metrics_service_test.dart` — **4/4 tests passed**
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 tests passed**
- `flutter test` — **64/64 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — TaskService Task History Contract Hardening — Final Validation

Validation target:

fail-closed کردن parsing در `TaskService.getTaskHistory()` تا پاسخ‌های malformed که با HTTP 200 و `success: true` برمی‌گردند، به‌عنوان history موفق و خالی تفسیر نشوند.

Implementation commit:
- `1cb21e41ceefb95b29f81ef4b96f5fa444e61f42` — harden `TaskService.getTaskHistory()` with type-safe response, task-list, task-entry, and pagination validation.

Test implementation commit:
- `a3cbef3a4c23f426d106a83c2d54151729b6564a` — add regression coverage for malformed history payloads and valid pagination/task preservation.

Validated behavior:
- Non-object history responses fail closed.
- `success: false` history responses fail closed.
- `success: true` with non-list `tasks` fails closed.
- `success: true` with a non-map task entry fails closed.
- Malformed `count`, `offset`, or `limit` pagination values fail closed.
- Valid history preserves backend pagination metadata and task maps.
- Existing `getTasks()` compatibility surface remains delegated to the hardened history path.
- No Task API backend contract or lifecycle state was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/task_service_test.dart` — **13/13 tests passed**
- `flutter test` — **58/58 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — ProviderService Polling Lifecycle Hardening — Final Validation

Validation target:

هم‌ترازی polling سمت Desktop با Request Lifecycle Contract، به‌خصوص terminal بودن `cancelled` و جلوگیری از polling نامحدود روی request غیرterminal.

Implementation commits:
- `1dec73cceac789c6af23706a775ef182200e6145` — treat `cancelled` as a terminal ProviderService status and add bounded polling timeout/interval controls.
- `331c53321be9cad6917dc07fb76a87ded842e5c5` — fix the ProviderService timeout regression test by importing `dart:async` for `TimeoutException`.

Validated behavior:
- `waitForCompletion()` returns immediately for `completed`, `failed`, and `cancelled`.
- Non-terminal requests are bounded by an overall polling timeout instead of polling indefinitely.
- Polling interval is controllable for deterministic lifecycle tests.
- `sendPromptAndWait()` preserves request identity validation and uses the hardened polling lifecycle.
- Existing Provider API endpoints and backend request-state contracts were not changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/provider_service_test.dart` — **9/9 tests passed**
- `flutter test` — **54/54 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — AIWebView / Bridge Registration Ownership — Final Validation

Validation target:

حذف coupling مستقیم `AIWebView` با `WebViewBridgeService` و تثبیت ownership ثبت controller در `AIWebViewManager`، بدون تغییر در provider lifecycle یا bridge contract.

Implementation commit:
- `bc0986d671bbd3aab9558f0d9be4c51406be15ee` — remove direct `WebViewBridgeService.register()` ownership from `AIWebView`; controller registration remains managed by `AIWebViewManager`.

Validated behavior:
- `AIWebView` no longer directly registers its controller in `WebViewBridgeService`.
- `AIWebView` still invokes `onControllerReady` after page load so `AIWebViewManager` can own provider/controller registration.
- Existing bridge lifecycle behavior remains covered by the manager and bridge tests.
- No backend API, provider protocol, request lifecycle state, or Workspace contract changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test` — **52/52 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — AIWebViewManager Provider Lifecycle Hardening — Final Validation

Validation target:

تثبیت lifecycle provider در `AIWebViewManager` در برابر disconnect هم‌زمان با controller-ready و جلوگیری از باقی‌ماندن یا بازسازی state در `WebViewBridgeService` پس از disconnect موفق.

Implementation commit:
- `3aa95d387946547ebc26704787bdb28045e64dae` — harden provider/controller lifecycle around disconnect races and bridge registration cleanup.

Validated behavior:
- `disconnect()` موفق، provider را در مجموعه disconnected قرار می‌دهد و `_registered`، `_controllers` و `_createdProviders` را پاک می‌کند.
- registration مربوط به همان provider از `WebViewBridgeService` حذف می‌شود.
- controller-ready دیررس پس از disconnect، state جدید را باقی نمی‌گذارد و registration را بلافاصله cleanup می‌کند.
- race بین `updateController` و disconnect باعث ثبت مجدد provider در bridge نمی‌شود.
- disconnect ناموفق state runtime را حفظ می‌کند.
- `dispose()` نیز registrationهای controller را از bridge پاک می‌کند.

Test implementation commit:
- `d6be5a6674ea01871523c5eca66c2267c1083c51` — add focused lifecycle regression coverage.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **2/2 tests passed**
- `flutter test` — **52/52 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — ProviderService Contract / Parsing Hardening — Final Validation

Validation target:

fail-closed کردن parsing و lifecycle HTTP در `ProviderService` Desktop، با client قابل تزریق برای deterministic tests و بدون تغییر در endpointهای Provider API.

Implementation commit:
- `c002b38a3a8005257d7376836c31b12af5d8eab7` — harden ProviderService response parsing, injectable HTTP client, timeout/error handling, and request identity validation.
- `5d7c4057bd895f7bb1b6c5b0a40472ee052a30bb` — fix test/import integration for the ProviderService hardening.

Test implementation commit:
- `dea81f3c93242f204c8ce5605df1a4ce12b0eabb` — add focused malformed/success response coverage.

Validated behavior:
- Malformed JSON and non-object responses fail closed.
- `getProviders()` rejects malformed `providers` payloads and non-map provider entries.
- `getRequestStatus()` requires `success: true` and a map-shaped `request`.
- `sendPromptAndWait()` rejects missing/invalid/non-string `request_id`.
- Registration, disconnect, controller update, and prompt operations catch transport failures, time out, and fail closed.
- Production Provider API endpoints and response contracts were not changed.

Desktop validation performed locally on 2026-09-12:
- focused ProviderService tests — **7/7 tests passed**
- `flutter test` — **50/50 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — Desktop Task Submission Rejection Hardening — Final Validation

Validation target:

Desktop باید failure واقعی `TaskService.createTask()` / queue را truthful به UI منتقل کند و در صورت `success: false` وارد polling نشود.

Implementation commits:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540` — restore Desktop shell and preserve task submission rejection guard after accidental truncation.

Validated behavior:
- `TaskService` rejection remains `success: false`.
- Desktop `main.dart` rejection guard displays the backend failure message and returns before polling.
- A rejected task is not presented as a running task.

Desktop validation performed locally on 2026-09-12:
- `flutter test` — **40/40 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)
- Manual rejection output confirmed `TASK REJECTED: Task could not be queued` and no polling occurred.

Status: **PASS**

## Phase 10 — Task API Provider Selection Boundary Hardening — Final Validation

Validation target:

سخت‌گیری boundary در `POST /api/v1/task` برای `provider_names` تا payloadهای malformed قبل از ورود به `TaskRunner` رد شوند و API failure به‌صورت truthful و `invalid_request` گزارش شود.

Implementation/test commits:
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — validate `provider_names` as a non-empty list of non-empty strings at the Task API boundary.
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid provider-name payloads.

Validated behavior:
- Non-list `provider_names` is rejected with `success: false` and `status: invalid_request`.
- Empty `provider_names` is rejected.
- Non-string provider names are rejected.
- Empty/whitespace-only provider names are rejected.
- Valid provider-name lists reach the existing `TaskRunner.run()` path unchanged.
- No new lifecycle state or execution protocol was introduced.

Backend validation performed locally:
- `python -m unittest tests/test_api_task_request_identity.py tests/test_request_worker.py` — **11/11 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **142/142 tests passed**

The full backend run emitted only existing `DeprecationWarning` diagnostics for `datetime.utcnow()` in `agent/router/provider_health.py` and `tests/test_provider_health.py`; the test process exited successfully.

Status: **PASS**
