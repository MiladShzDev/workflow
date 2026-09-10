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

---

# 2026-09-10 — ChatGPT WebView Response Capture E2E Investigation

در تست واقعی WebView، ارسال Prompt به `chatgpt_web` از طریق Bridge با موفقیت انجام شد.

درخواست تست:

```text
POST http://127.0.0.1:9876/send
provider=chatgpt_web
request_id=webview-capture-e2e-002
```

نتیجه POST:

```json
{
  "success": true,
  "provider": "chatgpt_web",
  "request_id": "webview-capture-e2e-002",
  "response": "ChatGPT said:"
}
```

همچنین خواندن مستقیم آخرین پاسخ از WebView با endpoint زیر انجام شد:

```text
GET http://127.0.0.1:9876/response?provider=chatgpt_web
```

و نتیجه واقعی WebView:

```json
{
  "success": true,
  "response": "WEBVIEW_CAPTURE_OK"
}
```

نتیجه این مرحله:

- [✓] Prompt injection به WebView
- [✓] دسترسی Bridge به Controller مربوط به `chatgpt_web`
- [✓] وجود پاسخ واقعی `WEBVIEW_CAPTURE_OK` در DOM و توانایی خواندن آن توسط `readLastResponse`
- [ ] مسیر `observeResponse` هنوز در برخی شرایط یک متن UI/metadata مانند `ChatGPT said:` را به عنوان پاسخ نهایی قبول می‌کند.

بنابراین Capture واقعی WebView از نظر DOM خوانی کار می‌کند، اما معیار اعتبارسنجی Observer باید سخت‌گیرانه‌تر شود تا metadata/UI text مانند `ChatGPT said:` به عنوان پاسخ مدل پذیرفته نشود.

اقدام بعدی:

- اصلاح `WebViewBridgeService._looksLikeTransientProviderState` / validation برای رد metadata شناخته‌شده مانند `ChatGPT said:`.
- سپس فقط یک تست E2E مجدد با همان `request_id` جدید انجام شود.
- در صورت دریافت مستقیم متن `WEBVIEW_CAPTURE_OK` از POST، مرحله Response Capture E2E تکمیل خواهد شد.

---

## وضعیت فعلی پروژه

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
[~] تست واقعی End-to-End برای Response Capture در ChatGPT WebView — DOM capture موفق است، اما Observer هنوز metadata را گاهی پاسخ نهایی تشخیص می‌دهد.

## نقطه فعلی توسعه

Git به عنوان Action کنترل‌شده در Local Agent تکمیل شده است. در WebView واقعی، پاسخ `WEBVIEW_CAPTURE_OK` از DOM قابل خواندن است و مشکل فعلی فقط در validation نهایی Observer است که باید metadataهایی مانند `ChatGPT said:` را رد کند. پس از اصلاح این validation، یک تست E2E نهایی انجام می‌شود.
