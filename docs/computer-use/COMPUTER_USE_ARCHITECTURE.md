# Cross-Platform Computer Use Architecture

## هدف

Computer Use باید بتواند محیط عمومی کامپیوتر را روی macOS و Windows مشاهده و کنترل کند؛ نه اینکه به Android Studio یا یک برنامه خاص محدود باشد.

## لایه‌ها

```text
Tool Planner
 → validated Computer-Use Action
 → Computer Use Policy
 → Computer Use Engine
 → Platform Adapter
 → OS / Application
```

## قابلیت‌های عمومی

- launch/focus/close application
- find/read window
- click/double-click/scroll/drag
- type text و keyboard shortcuts
- screen observation
- wait-for condition
- process start/observe/cancel

## Adapterها

- `MacOSComputerAdapter`
- `WindowsComputerAdapter`

لایه Agent نباید به API اختصاصی یک سیستم‌عامل وابسته باشد. IDEها، terminalها، مرورگرها و سایر برنامه‌ها باید از طریق همین abstraction مصرف شوند.

## الزامات امنیتی

- عملیات باید allowlist و policy داشته باشند.
- اجرای shell دلخواه و automation بدون اعتبارسنجی ممنوع است.
- عملیات قابل مشاهده، قابل لغو و auditپذیر هستند.
- دسترسی به filesystem و process باید از boundaryهای موجود عبور کند.
- عملیات destructive نیازمند کنترل و تأیید مناسب هستند.
- capabilityهای سیستم‌عامل باید پیش از اجرا بررسی شوند.

## محدوده فعلی

`ProcessManager` پایه اجرای محدود process است. IDE launch فعلی صرفاً یک vertical slice است و نباید قرارداد نهایی Computer Use تلقی شود. UI automation، screen observation و Windows adapter در مراحل بعدی تکمیل می‌شوند.
