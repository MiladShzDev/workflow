# MYAGENT — Project Architecture & Development State

## 1. هدف پروژه

این پروژه یک Coding Agent شبیه Codex است که چند Provider هوش مصنوعی مبتنی بر WebView را در یک Agent Core مرکزی قرار می‌دهد و اجرای واقعی عملیات روی کامپیوتر را به Local Agent واگذار می‌کند.

Providerهای فعلی:

- ChatGPT Web
- Claude Web
- Gemini Web
- GitHub Copilot Web
- Perplexity Web

هدف این است که Providerها نقش «هوش و تصمیم‌گیری» داشته باشند، اما ایجاد/ویرایش فایل، ساخت پوشه، اجرای Command، Git و سایر عملیات واقعی روی Workspace توسط Backend/Local Agent انجام شود.

---

# 2026-09-10 — Git Integration با Sandbox

در این مرحله Git به عنوان یک Action کنترل‌شده به Local Agent متصل شد.

تغییرات انجام‌شده:

- فایل `backend/agent/git_sandbox.py` ایجاد شد.
- `GitSandbox` اجرای Git را فقط داخل Workspace مدیریت می‌کند.
- قبل از اجرای Git، Workspace بررسی می‌شود و با `git rev-parse --show-toplevel` اطمینان حاصل می‌شود که Repository معتبر است و root Repository خارج از Workspace قرار ندارد.
- فقط عملیات زیر در `GitSandbox` مجاز هستند:

```text
status
diff
log
branch
```

- اجرای Git با `subprocess.run(..., shell=False)` انجام می‌شود.
- فایل `backend/agent/actions/git.py` ایجاد شد.
- `GitAction` عملیات Git را به `GitSandbox` واگذار می‌کند.
- `GitAction` در `core/agent_container.py` به `ActionRegistry` اضافه و به `WorkspaceManager` متصل شد.
- `ActionProtocol` برای Action canonical با نام `git` به‌روزرسانی شد.
- `ActionValidator` برای `git` اضافه شد و فقط عملیات `status`, `diff`, `log`, `branch` را قبل از اجرا می‌پذیرد.
- Git همچنان از همان مسیر امنیتی عمومی عبور می‌کند:

```text
ActionRequest
 ↓
ActionExecutor
 ↓
ActionValidator
 ↓
GitAction
 ↓
GitSandbox
 ↓
Git Repository داخل Workspace
```

تست مستقل ایجاد شد:

```text
backend/tests/test_git_action.py
```

سناریوهای تست‌شده:

- اجرای موفق `git status` داخل Workspace
- رد شدن عملیات غیرمجاز مانند `git commit` توسط `ActionValidator`
- رد شدن Git بدون `operation`

اعتبارسنجی انجام‌شده:

```text
cd /Users/milad/Documents/Develop/myagent/backend

python -m py_compile agent/actions/validator.py

python -m unittest tests/test_git_action.py -v
```

نتیجه:

```text
Ran 3 tests in 0.050s
OK
```

وضعیت فعلی پروژه:

[✓] Canonical Local Semantic Execution Path
[✓] Multi-action semantic execution
[✓] Multi-action provider execution
[✓] Provider Response → ActionRequest[]
[✓] ActionRequest[] → validated local execution
[✓] Production WebView Response Capture hardening
[✓] Robust ChatGPT WebView DOM selector fallback
[✓] Flutter static analysis
[✓] Canonical Provider send(message, request_id) interface
[✓] Legacy Provider base removed
[✓] Capability source of truth
[✓] Provider fallback / health recovery
[✓] Command execution policy
[✓] Git integration با sandbox

موارد اصلی باقی‌مانده:

[ ] تست واقعی End-to-End برای Response Capture در ChatGPT WebView

نقطه فعلی توسعه:

Git اکنون به عنوان یک Action کنترل‌شده در Local Agent قرار دارد. اجرای Git فقط در Workspace معتبر و با allowlist محدود انجام می‌شود و قبل از اجرا از مسیر `ActionValidator` عبور می‌کند. مرحله بعدی اصلی، تست واقعی End-to-End برای Response Capture در ChatGPT WebView است.
