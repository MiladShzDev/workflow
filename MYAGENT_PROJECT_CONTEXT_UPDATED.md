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

# 2026-09-10 — ChatGPT WebView Response Capture E2E تکمیل شد

در تست واقعی WebView، ارسال Prompt به `chatgpt_web` از طریق Bridge با موفقیت انجام شد.

تست‌های اولیه نشان دادند که DOM پاسخ واقعی را در اختیار Bridge قرار می‌دهد، اما Observer ممکن بود متن UI/metadata مانند `ChatGPT said:` را به عنوان پاسخ نهایی قبول کند.

اصلاح انجام‌شده:

- `desktop/lib/services/webview_bridge_service.dart` در `_looksLikeTransientProviderState` به‌روزرسانی شد.
- مقدار metadata شناخته‌شده `chatgpt said:` به `transientExactValues` اضافه شد تا پاسخ نهایی محسوب نشود.
- تغییر مستقیماً در Repository اعمال و commit شد.

تست نهایی E2E:

```text
POST http://127.0.0.1:9876/send
provider=chatgpt_web
request_id=webview-capture-e2e-005
```

Prompt:

```text
فقط این متن را دقیقاً پاسخ بده: WEBVIEW_CAPTURE_OK_FINAL
```

نتیجه:

```json
{
  "success": true,
  "provider": "chatgpt_web",
  "request_id": "webview-capture-e2e-005",
  "response": "WEBVIEW_CAPTURE_OK_FINAL"
}
```

نتیجه این مرحله:

- [✓] Prompt injection به WebView
- [✓] دسترسی Bridge به Controller مربوط به `chatgpt_web`
- [✓] Capture پاسخ واقعی از DOM
- [✓] رد metadata/UI text شناخته‌شده مانند `ChatGPT said:`
- [✓] Observer پاسخ نهایی صحیح را برگرداند
- [✓] تست واقعی End-to-End برای Response Capture در ChatGPT WebView

---

# 2026-09-10 — Request Lifecycle و Asynchronous Queue تکمیل شد

چرخه عمر Request بین Provider API، `RequestStateManager` و `RequestWorker` یکپارچه شد و مسیر Provider دیگر منتظر پایان اجرای WebView نمی‌ماند.

تغییرات انجام‌شده:

- `backend/agent/core/request_state.py` بازطراحی شد.
- وضعیت‌های Request اکنون transition-controlled هستند:

```text
created → queued → running → completed
                    └──────→ failed
```

- انتقال غیرمجاز وضعیت پذیرفته نمی‌شود.
- `created_at` و `updated_at` با timestamp timezone-aware ثبت می‌شوند.
- `set_response()` نتیجه Execution را به وضعیت terminal مناسب (`completed` یا `failed`) تبدیل می‌کند.
- `backend/agent/execution/request_worker.py` به قابلیت asynchronous submission مجهز شد.
- `RequestWorker.submit()` با `asyncio.create_task()` اجرای واقعی را در background آغاز می‌کند و reference مربوط به Task را برای lifecycle مدیریت می‌کند.
- `RequestWorker.process()` همچنان به عنوان مسیر اجرای مستقیم برای `TaskRunner` حفظ شده است.
- `backend/api/providers.py` در `POST /api/v1/providers/{provider}/send` اکنون Request را ایجاد و queue می‌کند و بلافاصله `request_id` و وضعیت `queued` را برمی‌گرداند.
- اجرای واقعی همچنان با همان `request_id` به `ExecutionEngine`، Provider/WebView و ResponsePipeline منتقل می‌شود.
- endpoint زیر برای polling وضعیت Request باقی مانده و اکنون برای lifecycle asynchronous کاربرد واقعی دارد:

```text
GET /api/v1/providers/request/{request_id}
```

تست هدفمند اضافه شد:

```text
backend/tests/test_request_lifecycle.py
```

سناریوهای تست:

- `submit()` قبل از completion کنترل را به caller برمی‌گرداند و Request در `queued/running` قرار می‌گیرد.
- همان Request پس از اجرای Worker به `completed` می‌رسد و response ثبت می‌شود.
- transition غیرمجاز `queued → completed` مستقیماً توسط `RequestStateManager` رد می‌شود.

رفع نهایی تست asynchronous:

- اجرای مستقیم تست با `PYTHONPATH=.` برای resolve شدن package `agent` استفاده شد.
- انتظار تست برای completion به‌جای وابستگی به تعداد `asyncio.sleep(0)` به Task واقعی `RequestWorker` متصل شد.
- نتیجه اعتبارسنجی نهایی:

```text
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
PYTHONPATH=. python tests/test_request_lifecycle.py
```

نتیجه:

```text
Ran 2 tests in 0.004s
OK
```

مسیر فعلی lifecycle:

```text
POST /providers/{provider}/send
 ↓
RequestStateManager.create()
 ↓
RequestWorker.submit()
 ↓
queued
 ↓
asyncio background task
 ↓
running
 ↓
ExecutionEngine
 ↓
Provider/WebView
 ↓
ResponsePipeline / ActionExecutor
 ↓
completed / failed
 ↓
RequestStateManager.set_response()
 ↓
GET /providers/request/{request_id}
```

---

# 2026-09-10 — Desktop Provider Request Polling آماده شد

لایه Desktop برای مصرف lifecycle asynchronous Provider API تکمیل شد.

تغییرات انجام‌شده:

- `desktop/lib/services/provider_service.dart` به قابلیت دریافت وضعیت Request مجهز شد.
- متد `getRequestStatus(requestId)` endpoint زیر را مصرف می‌کند:

```text
GET /api/v1/providers/request/{request_id}
```

- متد `waitForCompletion(requestId)` با polling کنترل‌شده هر 500ms تا رسیدن به وضعیت terminal (`completed` یا `failed`) Request را دنبال می‌کند.
- متد `sendPromptAndWait(provider, prompt)` ابتدا Request را enqueue می‌کند، `request_id` را استخراج می‌کند و سپس lifecycle را تا completion دنبال می‌کند.
- `sendPrompt()` رفتار asynchronous خود را حفظ کرده و همچنان پاسخ فوری queue شامل `request_id` را برمی‌گرداند.
- برای polling درخواست‌ها timeout ده‌ثانیه‌ای در هر درخواست HTTP در نظر گرفته شده است.
- هیچ تغییری در Backend lifecycle ایجاد نشد و Desktop مستقیماً با قرارداد فعلی Backend یکپارچه شد.

Commit:

```text
433d4945cdff70310f2dfb97c11ffd3c3414de88
```

وضعیت این مرحله:

- [✓] Desktop می‌تواند Request ID دریافت کند.
- [✓] Desktop می‌تواند وضعیت asynchronous Request را polling کند.
- [✓] Desktop می‌تواند lifecycle را تا `completed/failed` دنبال کند.
- [✓] API enqueue موجود بدون تغییر باقی مانده است.

---

# 2026-09-10 — اتصال Request Lifecycle به Desktop UI تکمیل شد

چرخه عمر asynchronous Provider Request اکنون در UI مربوط به Provider نیز قابل مشاهده و استفاده است.

تغییرات انجام‌شده:

- `desktop/lib/screens/provider_panel.dart` به `ProviderService` متصل شد.
- برای Provider انتخاب‌شده، UI امکان وارد کردن Prompt و اجرای Request را فراهم می‌کند.
- UI ابتدا `POST /api/v1/providers/{provider}/send` را اجرا می‌کند و `request_id` را دریافت می‌کند.
- سپس با `ProviderService.waitForCompletion()` وضعیت Request را polling می‌کند.
- وضعیت‌های lifecycle در UI نمایش داده می‌شوند:

```text
queued → running → completed
                 └→ failed
```

- `request_id` در UI نمایش داده می‌شود تا Request قابل ردیابی باشد.
- هنگام اجرای Request، ورودی و انتخاب Provider غیرفعال می‌شود تا از ارسال همزمان ناخواسته جلوگیری شود.
- در وضعیت `completed` پاسخ نهایی Provider نمایش داده می‌شود.
- در وضعیت `failed` خطای Request نمایش داده می‌شود.
- قرارداد Backend و endpointهای lifecycle بدون تغییر باقی ماندند.
- این مرحله فقط اتصال لایه UI به سرویس lifecycle موجود را انجام داد و منطق اجرای Local Agent را به UI منتقل نکرد.

Commit:

```text
3d1ac07724611c68b81830fa0292b84f3a8cb66f
```

وضعیت این مرحله:

- [✓] Provider UI می‌تواند Prompt ارسال کند.
- [✓] `request_id` در UI دریافت و نمایش داده می‌شود.
- [✓] وضعیت asynchronous Request در UI polling می‌شود.
- [✓] وضعیت `queued/running/completed/failed` قابل نمایش است.
- [✓] Response نهایی یا خطا در UI نمایش داده می‌شود.
- [✓] Backend lifecycle contract بدون تغییر حفظ شده است.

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
[✓] تست واقعی End-to-End برای Response Capture در ChatGPT WebView
[✓] Request lifecycle state machine
[✓] Asynchronous Provider request submission
[✓] Request ID واحد در مسیر Provider Execution
[✓] Polling endpoint برای Request state
[✓] تست lifecycle asynchronous با اجرای مستقیم و PYTHONPATH صحیح
[✓] Desktop Provider request polling service
[✓] Desktop wait-for-completion lifecycle helper
[✓] Desktop Provider UI lifecycle integration
[✓] نمایش Request ID و وضعیت‌های queued/running/completed/failed در Provider UI

## نقطه فعلی توسعه

چرخه عمر Request در Backend asynchronous، transition-controlled و قابل polling است و Desktop نیز هم لایه سرویس و هم UI مربوط به Provider را به این lifecycle متصل کرده است. مسیر فعلی Provider UI شامل ارسال Prompt، دریافت `request_id`، polling وضعیت و نمایش نتیجه یا خطا است. قرارداد Backend بدون تغییر حفظ شده و اجرای واقعی همچنان در Backend/Local Agent انجام می‌شود.

مرحله بعدی باید اعتبارسنجی هدفمند همین مسیر در محیط واقعی Desktop/WebView و سپس اتصال lifecycle به جریان اصلی Task/Agent UI انجام شود، بدون ایجاد polling یا منطق اجرای موازی و تکراری.
