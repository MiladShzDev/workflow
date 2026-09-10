# Desktop Testing

## Validation Strategy
- `flutter analyze` برای static correctness
- unit/widget tests برای state و presentation behavior در صورت وجود/نیاز
- E2E فقط برای مسیرهایی که bridge/backend interaction را اثبات می‌کنند

## Regression Scope
UI overflow، Material isolation و Task/History/Workspace surfaces قبلاً harden شده‌اند و Provider E2E پس از UI fixes دوباره بررسی شده است.

## Rule
هیچ موفقیت UI یا E2E بدون اجرای واقعی command و evidence ثبت نشود.
