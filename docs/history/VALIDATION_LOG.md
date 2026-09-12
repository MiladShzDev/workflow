# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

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

## Phase 10 — Desktop Task Submission Rejection Hardening — Final Validation

Validation target:

هم‌ترازی Desktop task-submission lifecycle با contract واقعی `POST /api/v1/task` تا پاسخ‌های application-level با `success: false`، حتی در HTTP 200، به‌عنوان task پذیرفته‌شده وارد polling lifecycle نشوند.

Implementation commit:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540` — restore the Desktop shell after accidental truncation and preserve the task-submission rejection guard in `main.dart`.

Validated behavior:
- `TaskService.queueTask()` can return the backend rejection payload without converting it into a transport failure.
- Desktop submission checks `queued['success']` before accepting the request ID and entering `waitForCompletion()` polling.
- A rejected task with `success: false` and an ID is therefore not treated as an accepted/running task.
- Backend rejection message is surfaced to the user when available.
- No backend API, lifecycle state, or execution protocol was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test` — **40/40 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Relevant regression evidence from `test/services/task_service_test.dart`:
- `rejected task never enters polling lifecycle` passed.
- Rejection payload observed: `{success: false, id: rejected-id, status: failed, message: Task could not be queued}`.
- Test output confirms `TASK REJECTED: Task could not be queued` and no polling lifecycle was entered.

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

## Phase 10 — Desktop Task History & Execution Detail Integration

Historical Phase 10 validation entries remain below this point.
