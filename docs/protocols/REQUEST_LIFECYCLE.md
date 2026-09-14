# Request Lifecycle Contract

## State Machine
```text
created → queued → running → completed
                     ├→ failed
                     └→ cancelled
```

`completed`, `failed`, `cancelled` terminal هستند.

## Ownership
RequestStateManager منبع state، RequestStore مسئول persistence، RequestWorker مسئول execution control است.

## Concurrency
RequestWorker با semaphore bounded concurrency را enforce می‌کند. انتظار semaphore در `queued` باقی می‌ماند و cancellation در این مرحله باید task را بدون شروع execution متوقف کند.

## Cancellation
Cancellation در `queued` و `running` قابل اعمال است. `CancelledError` از execution به worker propagate می‌شود و worker آن را swallow نمی‌کند. task مربوط به request باید پس از cancellation دیگر execution را ادامه ندهد.

در مسیر Desktop Bridge نیز موفقیت cancellation فقط زمانی معتبر است که پاسخ cancellation:
- `success: true` با نوع دقیق boolean داشته باشد؛
- `request_id` رشته‌ای و دقیقاً برابر request درخواستی باشد؛
- `status: "cancelled"` داشته باشد.

هر پاسخ malformed، mismatched، non-terminal، non-200 یا transport failure باید fail-closed به `False` تبدیل شود و نباید cancellation موفق تلقی شود.

## Timeout
Request-level timeout توسط RequestWorker روی execution اعمال می‌شود. timeout باید execution را cancel کند، resource/semaphore را آزاد کند و request را به terminal `failed` با reason مشخص برساند. اگر cancellation همزمان request را به `cancelled` رسانده باشد، timeout نباید response یا terminal state را overwrite کند.

## Multi-Provider Integration
RequestWorker می‌تواند `provider_names` را بدون شکستن مسیر single-provider به ExecutionEngine منتقل کند. Request concurrency و provider concurrency دو boundary مستقل هستند؛ هر request سقف provider concurrency خود را در `MultiProviderExecutor` دارد و مجموع requestهای همزمان توسط RequestWorker محدود می‌شود.

## Terminal-State Integrity
`RequestStateManager.set_response` فقط برای request غیر-terminal مجاز است. response دیررس پس از `completed`، `failed` یا `cancelled` نباید state یا response موجود را تغییر دهد.

## Process-Restart Recovery
RequestStateManager در startup stateهای persisted را بررسی می‌کند. هر request غیر-terminal که در `queued` یا `running` باقی مانده باشد، در اولین recovery به‌صورت fail-closed به terminal `failed` تبدیل می‌شود.

- response recovery دارای `success: false` و `status: "failed"` است.
- reason ثابت recovery برابر `Execution interrupted by process restart` است.
- requestهای `completed`، `failed` و `cancelled` بدون تغییر باقی می‌مانند.
- recovery idempotent است؛ request بازیابی‌شده دوباره تغییر نمی‌کند.
- recovery به معنی resume، retry، rollback یا exactly-once نیست.
- late execution response پس از recovery نمی‌تواند terminal state را overwrite کند.

## Invariants
- No orphan task
- No duplicate execution for one request id
- No terminal-state regression
- No execution after queued cancellation
- semaphore/resource release after cancellation or timeout
- bounded request concurrency
- persisted `queued`/`running` requests do not remain non-terminal after process restart
