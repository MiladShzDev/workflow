## ProcessManager cancellation tombstone capacity (2026-11-12)

The ProcessManager cancellation tombstone registry has a hard per-manager maximum of 4,096 entries and retains its existing TTL expiry. Capacity exhaustion rejects admission of a new inactive request tombstone; it never evicts an unexpired cancellation tombstone. Re-latching an existing request refreshes its TTL and remains idempotent at capacity.

Request IDs with registered active child processes reserve tombstone capacity. This reservation ensures inactive tombstone traffic cannot consume the capacity needed to latch cancellation for an active helper. Request-scoped cancellation remains serialized with helper spawn under the existing ProcessManager lock; there is no process-wide execution gate. If a cancellation latch cannot be installed, cancellation fails closed and the request must not be represented as successfully cancelled or proceed to process termination as though the latch succeeded.

The legacy `cancel(request_id)` behavior remains unchanged for requests with no active child: it returns zero and does not create a stale tombstone. `cancel_all()` latches all active request IDs before beginning termination. These limits apply to the ProcessManager registry, not the separate Desktop Bridge tombstone contract.

Focused developer-reported validation on source commit `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1`: `pytest -q backend/tests/test_process_manager.py` — 19 passed in 1.28s; `pytest -q backend/tests/test_request_worker.py backend/tests/test_request_state_persistence.py` — 28 passed in 1.54s. This evidence covers the named Backend suites only; it does not establish live macOS dispatch/TCC or overall ADR-076 Batch 7 acceptance.

# Request Lifecycle Contract

## State Machine
```text
created → queued → running → completed
                     ├→ failed
                     └→ cancelled
```

`completed`, `failed`, `cancelled` terminal هستند.

## Two-Stage Provider Lifecycle

For provider-backed requests requiring semantic admission, the lifecycle is ordered: semantic_admission -> admitted -> execution -> completed. semantic_admission and execution are interaction phases under one outer request state, not terminal request states. For TaskRunner's deferred generic-request path, the outer request is persisted as `queued` before the background semantic-admission task is scheduled. It remains cancellable while Stage A is running; `created` is not a cancellable state.

### Stage A — Semantic Admission

The provider returns only a canonical NaturalLanguageIntent graph. This output is internal control-plane data and is never the user-facing response. Malformed or non-canonical non-empty output fails closed with semantic_resolution_failed. Once the Desktop SSE capture is terminal, a missing or rejected network candidate gets at most three consecutive one-second samples to yield a fresh valid DOM/body fallback; otherwise the bridge returns a deterministic semantic payload failure rather than the generic 60-second timeout. Stage A cannot emit execution_completed.

### Stage B — Provider Execution

Stage B starts only after successful Stage A. It receives the original canonical task/request plus resolved_intent as routing context. It produces the user-facing provider response. For say hello, Stage A may return CHAT / say hello, while Stage B returns hello. Only Stage B may emit execution_completed, once per outer request.

### Correlation and Ordering

request_id identifies the outer request. interaction_kind is mandatory for every provider interaction. If needed, interaction_id identifies an individual interaction. Stage A and Stage B for one request must not run concurrently, and a late response from either stage must not overwrite another stage's state or response. The TaskRunner deferred continuation must reuse this same persisted outer request and must not call request creation again. Before semantic admission it verifies the exact request ID, provider, original prompt and Computer Use opt-in value against persisted state; an identity mismatch fails closed. After asynchronous semantic admission it rechecks that the same request is still non-terminal before continuing to execution or project side effects. If cancellation wins during admission, no later execution submission or project initialization may start.

### Per-Stage Timeout

Semantic admission and execution have independent bounded budgets. Stage A timeout terminates the request as semantic_resolution_failed and prevents Stage B from starting. Stage B timeout terminates execution failure. A stage timeout must cancel its current interaction and release resources.

## Ownership
RequestStateManager منبع state، RequestStore مسئول persistence، RequestWorker مسئول execution control است.

## Concurrency
RequestWorker با semaphore bounded concurrency را enforce می‌کند. انتظار semaphore در `queued` باقی می‌ماند و cancellation در این مرحله باید task را بدون شروع execution متوقف کند.

## Cancellation
Cancellation در `queued` و `running` قابل اعمال است. `CancelledError` از execution به worker propagate می‌شود و worker آن را swallow نمی‌کند. task مربوط به request باید پس از cancellation دیگر execution را ادامه ندهد.

### Durable Operation Action cancellation and native helper fencing

For a request with a durable Computer Use Operation Action admitted, cancellation is accepted only when both the bound Operation ID and Action ID are present. The synchronous cancellation latch runs while the existing admission/cancellation lock is held and before the request transitions to terminal `cancelled`; the Action admission fence is retained until the durable Action outcome is resolved. Legacy non-durable Computer Use admission remains non-cancellable through this path.

The request-owned ProcessManager serializes cancellation against helper process creation. Cancellation either installs a request-scoped tombstone before a helper can spawn, or observes and terminates the registered active child. A helper start is refused while the tombstone is active. Tombstones are bounded by their TTL; they are not a process-wide execution gate.

The Operation deadline is rechecked after target revalidation and immediately before native dispatch. The exact deadline is also passed to the fixed-purpose macOS helper, which checks it immediately before posting the first native event (without splitting an already-started mouse down/up pair). Cancellation before helper start is a definite no-dispatch result; cancellation after helper start is an unknown dispatch outcome and must not be replayed. An uncertain outcome or unavailable independent verifier retains the durable Action fence.

The focused Backend unit/regression tests validate these state and boundary contracts; they do not establish live Quartz/CGEvent behavior, macOS TCC attribution or real-device cancellation/deadline acceptance.

در Desktop Bridge، cancellation برای request فعال فوراً ثبت می‌شود؛ برای race بین ارسال cancel و فعال‌شدن `/send` نیز Bridge می‌تواند یک tombstone محدود و یک‌بارمصرف ثبت کند. در این حالت `success: true` به معنی پذیرفتن درخواست cancellation است، نه ادعای توقف اجرای Provider که هنوز شروع نشده است. `send` باید tombstone را پیش از controller lookup، فعال‌سازی و هر `await` مصرف کند و هیچ promptی را برای آن request ارسال نکند. ظرفیت tombstoneها ۲۵۶ است؛ اگر پر باشد، cancellation غیرفعال رد می‌شود. در Desktop Bridge موفقیت cancellation فقط زمانی معتبر است که پاسخ cancellation:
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

### Startup Conversation Reconciliation

در startup، پس از recovery درخواست‌های قطع‌شده، Backend باید هر Task پایدارشده در یکی از `RequestStateManager.TERMINAL_STATUSES` را که به یک conversation مرتبط است با transcript همگام کند. این کار فقط به failure ناشی از restart محدود نیست: crash می‌تواند بعد از ذخیره هر terminal state و قبل از ذخیره assistant turn رخ دهد. از `_persist_terminal_conversation_turn` موجود استفاده شود تا retry از طریق `request_id` idempotent بماند. خطای یک request نباید reconciliation درخواست‌های دیگر را متوقف کند. این رفتار consistency اتمیک میان دو store یا exactly-once execution را تضمین نمی‌کند.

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

## Desktop Workspace Visibility Evidence Contract

When semantic metadata requests `ui_visibility_paths`, filesystem read-back alone is insufficient. ExecutionEngine registers a request-scoped challenge and waits for Desktop evidence before finalizing the request. The request remains non-terminal while this bounded verification is pending.

### Challenge API

`GET /api/v1/task/{request_id}/workspace-visibility`

- While verification is pending, returns `success: true`, `status: "pending"`, and a challenge with the exact `request_id`, opaque `token`, expected workspace-relative `paths`, `reported_paths`, and `created_at`.
- No active challenge returns `status: "not_pending"`; a missing request returns `status: "not_found"`.
- Challenge state is process-local and is not persisted across Backend restarts.

### Evidence API

`POST /api/v1/task/{request_id}/workspace-visibility`

The request body contains a non-empty `token` and a non-empty `rendered_paths` list (maximum 64 paths). Desktop may report only paths in the challenge's expected set. Backend validates request state, token, path normalization and expected-path membership. Partial evidence accumulates; verification succeeds only after every expected path is reported.

Desktop must scan the parent directory, render the expected row, scroll it into the visible list viewport, wait for a Flutter frame, confirm viewport intersection, then submit that path. A scan result alone is not render evidence. Evidence from a stale request, invalid token, malformed path, unexpected path, or terminal request is rejected.

### Timeout and terminal outcome

The verifier has a 25-second bound. Timeout, unavailable verifier, invalid expected paths, or incomplete evidence makes execution fail closed with `workspace_ui_visibility.status = not_verified`. File-content read-back and UI visibility are independent checks. This contract is implementation-only until local tests and the real Desktop E2E are evidenced; it does not accept Phase 25.7.



## Provider-First Semantic Admission Routing

All non-empty natural-language requests use Provider `semantic_admission` before intent-based routing. Explicit `mission:` / `project:` prefixes remain a separate backward-compatible explicit contract. Stage A and Stage B are ordered interactions under the same outer `request_id`; the original request remains authoritative user context.

- CHAT/QUESTION routes to user-facing response generation. Plain text is a valid response and is not required to satisfy an Action JSON schema.
- TASK routes only canonicalized, allowlisted operations through ActionProtocol, ActionValidator, and ActionExecutor.
- PROJECT creates and persists the project plan, pauses for explicit approval, and executes only after Resume Build.
- AMBIGUOUS or invalid semantic data must clarify or fail closed before side effects.

An HTML/DIL/Markdown response is content, not filesystem intent. It must not create Workspace files unless an explicit user request is converted to a validated Action. Missing execution output is a bounded execution/capture failure, not a semantic-classification failure.

## Response-only CHAT/QUESTION completion

The ExecutionEngine may return outer status `response_completed` for a successful CHAT or QUESTION response. This is a provider-response lifecycle status, not an Action execution status. RequestStateManager accepts it as terminal `completed` only when the outer response is successful and its nested response contains successful non-empty text, an empty `actions` list, and `interaction_kind` equal to `chat` or `question`. The provider response payload is preserved for status retrieval. Any malformed payload or any proposed Action in this response-only envelope fails closed as `Invalid execution response`; it must not be routed to Action execution.


## Terminal cancellation and transcript reconciliation

When `POST /api/v1/task/{request_id}/cancel` observes that the Task is already terminal, it must not invoke cancellation again. It should still call the idempotent terminal-conversation persistence helper before returning the existing terminal-state response. This covers recovered Tasks whose transcript has not yet been reconciled and clients that retry cancellation instead of reading Task status. Developer-reported local regression validation passed 11/11 focused tests; compile and diff checks also returned without errors. The assistant did not independently execute the commands.


## 2026-10-26 — Project plan projection recovery coverage (VALIDATION PENDING)

The project admission test suite now includes a regression for a truncated/invalid Workspace plan JSON file. The test exercises the existing Control Plane-to-Workspace reconciliation method and asserts that the projection is restored from durable state without changing that state. Local execution is pending; this does not establish atomic cross-store persistence or full Project/Task lifecycle acceptance.
