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


## Normative Computer Use contract

[ADR-076 — Bounded Computer Use Operations, Single Approval and Local Visual Evidence](../03_ARCHITECTURE_DECISIONS.md#adr-076--bounded-computer-use-operations-single-approval-and-local-visual-evidence) is the **only** normative Computer Use contract. It owns Operation approval, Action admission/execution, request identity, observation, target freshness, separate Visual Capture consent, evidence lifecycle, timeout/cancellation and verification.

The former standalone Operation and Observation/Target/Visual Consent contract files are retired; their normative content is consolidated into ADR-076. ADR-073's text-only Provider boundary remains binding. Visual evidence is local-only and must never be disclosed to a Provider under contract v1. This architecture overview is explanatory and grants no additional runtime capability.


## Batch 7 implementation snapshot — TYPE_TEXT (2026-11-11)

The current Batch 7 source includes a trusted Operation-owned approved-text resolver, exact-content local approval preview, durable TYPE_TEXT Action execution-context integration and an independent fresh AX read-back verifier. The verifier binds only the trusted approved-text SHA-256/UTF-8 byte length, requires a fresh request-owned pre-dispatch baseline, revalidates process/window/element identity, rejects sensitive/secure targets and stores hash-only evidence. A value already present in the baseline is not credited as a new dispatch effect. Developer-reported focused Backend validation for the TYPE_TEXT slice passed 47/47 across four modules; the exact checkout SHA was not included in that terminal output. Subsequent bounded semantic CLICK-checkbox and PRESS_KEY-Tab independent verifiers were implemented, with focused validation reported as 104 passed, 1 skipped and 7 subtests across six modules (checkout SHA not captured). A separate observation-freshness/adapter regression run on confirmed checkout `aed10774ec2d7b452f13fe397c06dba400b12d97` passed 64 tests and 3 subtests across two modules. These are distinct focused results, not one combined suite. This is not live native dispatch/TCC/UI acceptance. Broader CLICK variants, visual-point CLICK, general key input, live Quartz/CGEvent delivery, TCC attribution, cancellation and Desktop E2E remain open; the default durable Action catalogue remains closed to these Actions. ADR-076 remains the only normative contract.


## Batch 7 implementation snapshot — Native Input receipt validation (2026-11-11)

The developer ran `pytest -q tests/test_computer_use_macos_native_input.py` from `backend/` on confirmed checkout `d59defd7b6acbd704cfd751e0676e1dcc3770c65`: **23 passed, 7 subtests passed in 0.11s**. This is focused adapter/receipt regression evidence only. It is not evidence of live Quartz/CGEvent UI side effects, TCC attribution, durable CLICK/PRESS_KEY integration, independent click/key verifiers or end-to-end acceptance. ADR-076 remains the only normative contract; Batch 7 remains open and the default durable catalogue remains closed to CLICK, PRESS_KEY and TYPE_TEXT.
