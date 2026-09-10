# MYAGENT — Flutter Desktop Architecture & Implementation Guide

## 1. Scope

مرجع فنی Desktop برای Flutter، UI lifecycle، Service layer، WebView Provider integration، Bridge، Task/History/Metrics و workspace interaction.

## 2. معماری Desktop

```text
Flutter Desktop UI
 ├─ AgentShell / Task execution UI
 ├─ Task History
 ├─ Metrics surface
 ├─ Workspace UI
 └─ Provider WebView UI
        ↓
Flutter Services
 ├─ TaskService
 ├─ MetricsService
 └─ WorkspaceService
        ↓
Flutter Bridge
        ↓
FastAPI Backend
```

## 3. اصول UI

- UI نباید business logic اصلی Agent را در خود پیاده کند.
- Serviceها مسئول API/bridge interaction هستند.
- stateهای loading، empty، error و terminal از هم تفکیک شوند.
- عملیات asynchronous باید lifecycle-aware و cancellation-aware باشند.
- اجرای Task جدید در زمان Task فعال طبق contract مسدود می‌شود.
- overflow و layout باید برای اندازه‌های واقعی Desktop کنترل شوند.
- Material components در صورت نیاز باید در scope مناسب خود isolate شوند.

## 4. Main Task lifecycle

`TaskService.queueTask()` Request ID را به UI می‌دهد.

`TaskService.cancelTask(requestId)` cancellation را به Backend می‌فرستد.

`TaskService.waitForCompletion()` باید `completed`, `failed`, `cancelled` را terminal تشخیص دهد.

`AgentShell` Request فعال را با `activeRequestId` نگه می‌دارد.

## 5. History

`TaskService` از `GET /api/v1/task` استفاده می‌کند.

History باید:

- status filter را پشتیبانی کند.
- pagination واقعی backend را مصرف کند.
- Empty و Error State را جدا نمایش دهد.
- Retry داشته باشد.
- stateهای terminal را درست نمایش دهد.

## 6. Metrics

`MetricsService` به `GET /api/v1/metrics/requests` متصل است.

UI metrics read-only است و حداقل موارد زیر را نمایش می‌دهد:

- Total
- Completed
- Failed
- Cancelled
- Running
- Average duration

## 7. Provider WebView / Bridge

Provider WebView فقط رابط Provider است.

Response باید از Bridge عبور کند و به Backend برسد؛ WebView نباید مستقیماً Workspace را تغییر دهد.

```text
Provider WebView
 → Flutter Bridge
 → FastAPI
 → Agent Core
 → Semantic / Action Boundary
 → Local Agent
 → Workspace
```

DOM capture و provider-specific parsing باید تا حد امکان isolated و قابل regression test باشند.

## 8. Workspace

Workspace interaction از طریق Backend/Local Agent انجام می‌شود. Flutter نباید برای دور زدن Action boundary مستقیماً command یا filesystem mutation حساس انجام دهد.

`WorkspaceService.pickFolder()` باید null-safe باشد و انتخاب مسیر را به contract فعلی Workspace محدود کند.

## 9. تست و validation

برای تغییرات Flutter ابتدا:

```bash
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

آخرین validation ثبت‌شده در مسیرهای UI hardening:

```text
flutter analyze → No issues found!
```

در تغییرات lifecycle یا Bridge، integration/E2E مربوطه نیز باید در صورت اثرگذاری اجرا شود.

## 10. فایل‌های کلیدی فعلی

```text
desktop/lib/services/task_service.dart
desktop/lib/services/metrics_service.dart
desktop/lib/services/workspace_service.dart
desktop/lib/screens/task_execution_viewer.dart
desktop/lib/screens/task_history_viewer.dart
desktop/lib/...
```

## 11. قواعد توسعه Flutter

- API contract را در UI بازتعریف نکن.
- state transition را deterministic نگه دار.
- async callback بدون lifecycle guard اضافه نکن.
- UI-only تغییرات را از backend contract جدا نگه دار.
- قبل از commit `flutter analyze` و در صورت تغییر behavior تست مرتبط اجرا شود.
- overflow، duplicate action و stale state را بررسی کن.
