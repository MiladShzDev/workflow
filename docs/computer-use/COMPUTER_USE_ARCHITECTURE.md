# Cross-Platform Computer Use Architecture

> **Implementation status (2026-11-01):** This document defines the target cross-platform capability model, not a claim that every listed operation or adapter is implemented. Current repository evidence is macOS-focused. MacOSComputerAdapter supports a bounded subset of application lifecycle, screen observation, pointer/keyboard and optional process-boundary operations. The audited Phase 17 closure matrix explicitly leaves FIND_WINDOW, DOUBLE_CLICK, HOTKEY, SCROLL, DRAG and WAIT_FOR unsupported. No Windows adapter is present in the audited source tree. See docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md.

## هدف

Computer Use باید بتواند محیط عمومی کامپیوتر را روی macOS و Windows مشاهده و کنترل کند؛ نه اینکه به Android Studio یا یک برنامه خاص محدود باشد. این هدف معماری است و پشتیبانی عملیاتی هر سیستم‌عامل فقط پس از وجود Adapter، policy، تست و پذیرش واقعی همان پلتفرم اعلام می‌شود.

## لایه‌ها

```text
Tool Planner
 → validated Computer-Use Action
 → Computer Use Policy
 → Computer Use Engine
 → Platform Adapter
 → OS / Application
```

## قابلیت‌های هدف

- launch/focus/close application
- find/read window
- click/double-click/scroll/drag
- type text و keyboard shortcuts
- screen observation
- wait-for condition
- process start/observe/cancel

فهرست بالا capabilityهای هدف است؛ فهرست Actionهای پشتیبانی‌شده در کد و شواهد پذیرش، مرجع وضعیت عملیاتی است.

## Adapterهای هدف

- MacOSComputerAdapter — پیاده‌سازی محدود موجود؛ جزئیات capability باید از supports()، policy و closure evidence خوانده شود.
- WindowsComputerAdapter — هدف معماری؛ در ممیزی سورس 2026-11-01 یافت نشد و نباید implemented معرفی شود.

لایه Agent نباید به API اختصاصی یک سیستم‌عامل وابسته باشد. IDEها، terminalها، مرورگرها و سایر برنامه‌ها باید از طریق همین abstraction مصرف شوند.

## الزامات امنیتی

- عملیات باید allowlist و policy داشته باشند.
- اجرای shell دلخواه و automation بدون اعتبارسنجی ممنوع است.
- عملیات قابل مشاهده، قابل لغو و auditپذیر هستند.
- دسترسی به filesystem و process باید از boundaryهای موجود عبور کند.
- عملیات destructive نیازمند کنترل و تأیید مناسب هستند.
- capabilityهای سیستم‌عامل باید پیش از اجرا بررسی شوند.

## محدوده فعلی

ProcessManager پایه اجرای محدود process است. IDE launch فعلی صرفاً یک vertical slice است و نباید قرارداد نهایی Computer Use تلقی شود. پیاده‌سازی‌های Workspace و Chat دو مسیر با lifecycle و boundary متفاوت‌اند؛ وضعیت دقیق هرکدام در ممیزی کامل Computer Use ثبت شده است.


## Accepted Operation and evidence contracts (ADR-076)

The accepted v1 contracts are:

- [Computer Use Operation Contract](../protocols/COMPUTER_USE_OPERATION_CONTRACT.md): one user approval per bounded Operation; constituent Actions inherit only the immutable parent scope and still undergo per-Action policy/target checks.
- [Computer Use Observation, Target and Visual Consent Contract](../protocols/COMPUTER_USE_OBSERVATION_TARGET_CONTRACT.md): AX-first observation, explicitly consented local visual capture, target freshness and native input boundary.

Remote Provider screenshot/image disclosure remains prohibited under ADR-073. The contracts are design-level only; no runtime capability is implied.
