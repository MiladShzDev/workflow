# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Phase 10 — Task API Provider Selection Boundary Hardening — Final Validation

Validation target:

سخت‌گیری boundary در `POST /api/v1/task` برای `provider_names` تا payloadهای malformed قبل از ورود به `TaskRunner` رد شوند و API failure به‌صورت truthful و `invalid_request` گزارش شود.

Implementation/test commits:
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — validate `provider_names` as a non-empty list of non-empty strings at the Task API boundary.
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid `provider_names` payloads.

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

### Workspace Explorer → WorkspaceService Consolidation — Final Validation

Validation target:

یکپارچه‌سازی مسیر Desktop Workspace Explorer با `WorkspaceService` موجود، به‌جای abstraction موازی `FileSystemService` برای همان Workspace API.

Concrete repository gap identified:
- `WorkspaceExplorer` از `FileSystemService` استفاده می‌کرد، در حالی که `WorkspaceService` همان endpointهای Workspace را با parsing type-safe و HTTP client قابل تزریق پوشش می‌داد.
- این دو abstraction موازی، hardening انجام‌شده در `WorkspaceService` را از مسیر واقعی Workspace Explorer جدا می‌کردند.

Implementation/test commits:
- `564d95b632427976e1680eb4b13ed4191d8bd6d9` — route Workspace Explorer through the canonical `WorkspaceService`.
- `61a5c2b0c43aef6e307510e6010273580f0a3897` — add focused Workspace Explorer widget coverage.

Validated behavior:
- Workspace Explorer scan از `WorkspaceService.scanWorkspace()` استفاده می‌کند.
- File open از `WorkspaceService.readFile()` استفاده می‌کند.
- Directory selection برای read-file درخواست اضافی ایجاد نمی‌کند.
- Workspace API contract همان endpointهای موجود باقی مانده و backend تغییر نکرده است.

Desktop validation performed locally:
- `flutter test test/screens/workspace_explorer_test.dart` — **2/2 tests passed**
- `flutter test test/services/workspace_service_test.dart` — **3/3 tests passed**
- `flutter test` — **40/40 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

### WorkspaceService / Workspace Explorer Contract Hardening — Final Validation

Validation target:

هم‌ترازی Desktop `WorkspaceService.scanWorkspace()` با response contract واقعی Backend `GET /api/v1/workspace/scan` و fail-closed بودن parsing برای payloadهای malformed.

Concrete repository gap identified:
- Backend endpoint `GET /api/v1/workspace/scan` response field واقعی `files` است.
- Desktop `WorkspaceService.scanWorkspace()` قبلاً `entries` را می‌خواند و در نتیجه می‌توانست با یک پاسخ معتبر backend، لیست workspace را خالی برگرداند.
- `readFile()` نیز در برابر payload با `content` غیررشته‌ای parsing type-safe نداشت.

Implementation/test commits:
- `854efd514fa8b0e2f9085fb953dc90c1a621082b` — align `WorkspaceService` with backend `files` response contract, add injectable HTTP client, and harden malformed payload handling.
- `83615b7d4d9f7f2da182d53bfeff5fff985cfce9` — add focused `WorkspaceService` contract tests.

Validated behavior:
- `scanWorkspace()` consumes the backend `files` field and preserves returned entries.
- A payload containing only the obsolete/wrong `entries` field fails closed to an empty list.
- `readFile()` rejects non-string `content` instead of performing an unsafe cast.
- Production endpoint remains `GET /api/v1/workspace/scan`; no backend API contract was changed.

Desktop validation performed locally:
- `flutter test test/services/workspace_service_test.dart` — **3/3 tests passed**
- `flutter test` — **38/38 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**
