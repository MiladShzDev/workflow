# Request Lifecycle Contract

## State Machine
```text
created → queued → running → completed
                     ├→ failed
                     └→ cancelled

created → intelligence_proposed
created → clarify
created → rejected
```

`completed`, `failed`, `cancelled`, `intelligence_proposed`, `clarify`, and `rejected` are terminal request states. Desktop polling must recognize the same terminal-state set as `RequestStateManager`; otherwise it can continue polling a request that the backend has already finalized.

## Two-Stage Provider Lifecycle

For provider-backed requests requiring semantic admission, the lifecycle is ordered: semantic_admission -> admitted -> execution -> completed. semantic_admission and execution are interaction phases under one outer request state, not terminal request states.

### Stage A — Semantic Admission

The provider returns only a canonical NaturalLanguageIntent graph. This output is internal control-plane data and is never the user-facing response. Malformed or non-canonical non-empty output fails closed with semantic_resolution_failed. Stage A cannot emit execution_completed.

### Stage B — Provider Execution

Stage B starts only after successful Stage A. It receives the original canonical task/request plus resolved_intent as routing context. It produces the user-facing provider response. For say hello, Stage A may return CHAT / say hello, while Stage B returns hello. Only Stage B may emit execution_completed, once per outer request.

### Cancellation During Deferred Admission

Generic requests accepted with an immediate `queued` acknowledgement keep their semantic-admission coroutine registered by the outer `request_id`. If the request is cancelled while admission is pending, TaskRunner first delegates the canonical state transition to RequestWorker and, only when that transition succeeds, cancels the matching deferred coroutine. Completion callbacks must remove both the background-task handle and request-to-task mapping and consume unexpected task exceptions.

Cancellation of the Python coroutine is a best-effort lifecycle signal, not proof that every provider/WebView operation has stopped. Provider adapters must honor the request cancellation signal and release their own in-flight resources. Late semantic results must still be checked against canonical request state before project initialization or execution.

### Correlation and Ordering

request_id identifies the outer request. interaction_kind is mandatory for every provider interaction. If needed, interaction_id identifies an individual interaction. Stage A and Stage B for one request must not run concurrently, and a late response from either stage must not overwrite another stage's state or response.

After any awaited semantic-admission call returns, TaskRunner must re-read RequestStateManager before interpreting the result or entering project initialization/execution. If the request is already terminal or its state is missing, the late admission result is ignored and no subsequent workspace/project side effect may begin. This guard complements response-persistence rejection; it does not claim to cancel a provider interaction that is already in progress.

### Per-Stage Timeout

Semantic admission and execution have independent bounded budgets. Stage A timeout terminates the request as semantic_resolution_failed and prevents Stage B from starting. Stage B timeout terminates execution failure. A stage timeout must cancel its current interaction and release resources.

## Desktop Workspace Visibility Evidence Contract

When semantic metadata requests `ui_visibility_paths`, filesystem read-back alone is insufficient. ExecutionEngine registers a request-scoped visibility challenge and waits for Desktop evidence before finalizing the request. The outer request remains non-terminal while this bounded verification is pending.

### Challenge

`GET /api/v1/task/{request_id}/workspace-visibility`

- While verification is pending, returns `success: true`, `status: "pending"`, and a challenge containing the exact `request_id`, opaque `token`, expected workspace-relative `paths`, `reported_paths`, and `created_at`.
- If no challenge is active, returns `status: "not_pending"`. A missing request returns `success: false`, `status: "not_found"`.
- Desktop polls while the same outer request is active. The challenge is in-memory and is not persisted across Backend restarts.

### Evidence submission

`POST /api/v1/task/{request_id}/workspace-visibility`

Request body contains `token` and a non-empty `rendered_paths` list. Desktop may submit only paths from the challenge's expected path set. The Backend rejects unknown requests, terminal requests, invalid tokens, malformed/absolute/traversal paths, and unexpected paths. Partial evidence is accumulated for that request and token. The request is verified only when every expected path has been reported.

Desktop must open the parent directory, scan it through the Workspace API, scroll each expected row into the list viewport, wait for a Flutter frame, confirm the row's RenderBox intersects the viewport, and then report only that expected path. A filesystem scan without the render-frame step is not accepted as evidence.

The Backend waits for at most 25 seconds. Complete evidence produces `workspace_ui_visibility.status = "verified"` with request-correlated evidence. Missing or incomplete evidence times out as `not_verified` and the task fails closed. File-content read-back remains an independent mandatory check where requested. Cancellation removes the in-flight challenge through coroutine finalization.

This contract is implemented but not locally validated. Tests and a fresh macOS Desktop E2E remain required; Phase 25.7 is OPEN / NOT ACCEPTED and Phase 26 remains blocked.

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

## Provider/WebView Cancellation Boundary

Cancellation from a deferred semantic-admission request is already attempted through the existing chain: `TaskRunner.cancel` delegates to `RequestWorker.cancel`; the worker schedules `ExecutionEngine.cancel`; the engine calls `ProviderBridge.cancel`, which posts the request ID to the Desktop bridge. The WebView bridge records cancellation for active request IDs, checks the flag around prompt submission, and checks it during response-observation polling.

Desktop now keeps a bounded set of up to 256 pending cancellation IDs for requests that have not reached `/send` yet. A cancellation for an inactive request is acknowledged when its tombstone is registered; the next `send` consumes that tombstone synchronously and returns `cancelled` before looking up or activating a WebView. Duplicate pending cancellation is idempotent. When the registry is full, a new inactive cancellation is rejected and the bridge reports `cancellation_not_registered`. Active requests continue to use the active cancellation set, and request finalization clears their markers.

For the delayed-submit window, Desktop also maps active request IDs to their WebViewController. `cancel` sets the canonical Dart flag and asynchronously attempts to register the request ID in a page-side cancellation marker array (bounded to 256 entries). Each delayed `submit` retry checks and consumes that marker before clicking Send or dispatching Enter. This narrows but does not eliminate the race: the marker evaluation may fail or arrive after submission, and an already-dispatched provider request cannot be undone. Treat this as best-effort cooperative cancellation until deterministic integration and real Desktop E2E coverage pass.

This remains cooperative cancellation, not preemption of an in-flight WebKit JavaScript evaluation. If cancellation arrives while `runJavaScriptReturningResult` is awaiting, the await itself is not interrupted; the bridge can only observe the flag after that await returns. Focused regression coverage has been added for cancellation-before-activation and one-shot consumption, but tests have not been run locally. Do not claim provider/WebView cancellation is fully validated until backend/Desktop tests and real E2E validation pass.

## Timeout
Request-level timeout توسط RequestWorker روی execution اعمال می‌شود. timeout باید execution را cancel کند، resource/semaphore را آزاد کند و request را به terminal `failed` با reason مشخص برساند. اگر cancellation همزمان request را به `cancelled` رسانده باشد، timeout نباید response یا terminal state را overwrite کند.

## Multi-Provider Integration
RequestWorker می‌تواند `provider_names` را بدون شکستن مسیر single-provider به ExecutionEngine منتقل کند. Request concurrency و provider concurrency دو boundary مستقل هستند؛ هر request سقف provider concurrency خود را در `MultiProviderExecutor` دارد و مجموع requestهای همزمان توسط RequestWorker محدود می‌شود.

## Terminal-State Integrity
`RequestStateManager.set_response` فقط برای request غیر-terminal مجاز است. response دیررس پس از هر terminal state (`completed`, `failed`, `cancelled`, `intelligence_proposed`, `clarify`, یا `rejected`) نباید state یا response موجود را تغییر دهد.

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
