## Runtime install operation UI/service validation (2026-10-25; PENDING)

The Native Inference service now starts the independent runtime install API, validates the opaque operation UUID, polls sanitized stage/counters, and submits explicit cancellation requests. The screen displays indeterminate/determinate progress, stage, and cancellation state while the backend operation is active. Focused service tests cover start, poll, cancel, and malformed operation IDs in `desktop/test/native_inference_service_test.dart`.

Required local validation from `desktop/`:

```bash
flutter test test/native_inference_service_test.dart
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
```

These commands have not been run in this environment. Do not treat the UI integration as validated until they pass. The operation state remains process-local; screen/app restart recovery and end-to-end install/activation are still outstanding. Runtime acquisition remains fail-closed.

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
