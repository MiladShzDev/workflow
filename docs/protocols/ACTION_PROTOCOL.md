# Action Protocol

## Purpose
ActionProtocol canonical boundary بین semantic model output و execution layer است.

## Pipeline
`Provider Output → SemanticAnalyzer/IntentConverter/ActionMapper → ActionProtocol → ActionValidator → ActionExecutor → Workspace`

برای local Computer Use، process execution همچنان داخل همین action boundary باقی می‌ماند و از مسیر `process Action → ProcessManager → OS process` عبور می‌کند.

## Rules
- canonicalization با validation membership یکی نیست.
- ActionValidator/Executor مرجع نهایی مجاز بودن Action هستند.
- unknown/malformed/unauthorized action باید fail-closed شود.
- explanation-only semantic response نباید Action مصنوعی تولید کند.
- Actionهای انتخاب‌نشده Multi-Provider هرگز merge یا execute نمی‌شوند.
- runtime exception در implementation یک Action نباید از ActionExecutor عبور کند؛ باید به `ActionResult(success=False, ...)` تبدیل شود.
- خروجی Action باید `ActionResult` معتبر باشد و `success`، `message` و `data` contract مشخص خود را رعایت کنند؛ malformed result باید fail-closed شود.
- `ActionPlanner.plan()` برای compatibility می‌تواند malformed entries را فیلتر کند، اما این رفتار برای execution boundary کافی نیست.
- `Orchestrator` باید برای اجرای واقعی از strict planning استفاده کند تا malformed action ورودی silently حذف نشود.
- `Orchestrator.execute()` باید هر `ActionResult` را همراه با همان `ActionRequest` که واقعاً اجرا شده برگرداند؛ ترتیب planner ممکن است با ترتیب ورودی متفاوت باشد و caller نباید result را با index ورودی correlate کند.
- `Orchestrator.execute()` می‌تواند `request_id` معتبر دریافت کند و باید همان identity را روی هر `ActionExecutionResult` runtime حفظ کند؛ این فیلد برای correlation در ExecutionEngine است و نباید با identity دیگری جایگزین شود.
- خروجی `Orchestrator.execute()` یک runtime boundary است؛ ExecutionEngine باید collection، `ActionExecutionResult`، request identity و nested `ActionResult` را قبل از per-action processing و event publication validate کند.
- Orchestrator می‌تواند طبق fail-fast semantics پس از اولین Action failure، collection کوتاه‌تر از ورودی برگرداند؛ این collection معتبر است و failure resultهای برگشتی باید حفظ و گزارش شوند.
- collection خالی برای ورودی non-empty یا collection بزرگ‌تر از تعداد Actionها malformed است و باید fail-closed شود.
- exception یا malformed output از Orchestrator نباید باعث false success شود و باید task را fail-closed به `failed` ببرد.
- single-provider actions نیز باید با `normalize_many_strict()` وارد Orchestrator شوند؛ malformed action entry نباید با `normalize_many()` silently drop شود.
- strict normalization علاوه بر malformed و duplicate action، پارامترهای ناشناخته برای هر action را نیز fail-closed رد می‌کند؛ پارامترهای alias مانند `filename`/`body` ابتدا به canonical form تبدیل می‌شوند.
- اگر هر action در Bridge payload قابل canonicalization نباشد، کل provider execution قبل از Orchestrator fail-closed می‌شود.
- هر terminal provider execution failure در مسیر single-provider باید علاوه بر `context.update_task(..., "failed", ...)` یک `execution_result_ready` event نیز منتشر کند تا event lifecycle با task lifecycle همگام بماند.
- `process` فقط executableهای allowlisted مانند `flutter` و `dart` را می‌پذیرد و arguments باید به‌صورت argv معتبر ارائه شوند؛ shell command string مجاز نیست.
- `process` باید working directory داخل Workspace داشته باشد و symlink componentهای مسیر رد می‌شوند.
- ProcessManager باید process را با `shell=False`، `stdin=DEVNULL` و process-group isolation اجرا کند و concurrency، timeout و captured output را bounded نگه دارد.
- cancellation یک process باید process group را terminate کند؛ cancellation race پیش از process registration نیز باید مانع اجرای process شود.
- اجرای synchronous Orchestrator در ExecutionEngine نباید event loop را block کند؛ local action execution باید خارج از event loop اجرا شود تا RequestWorker بتواند timeout/cancellation را اعمال کند.

- `create_file` must create a new workspace file without replacing an existing file; explicit replacement belongs to `write_file`. The filesystem implementation must enforce this atomically to avoid a check-then-write race. A newly created file must not become visible at its final path until its complete contents have been written; a failed write must not leave a partial target file. Temporary files must be removed after publication failures, and the final file must retain the normal create-file permission mode subject to the process umask. `write_file`/`write_text` replacement of an existing file requires an atomic expected-prior-state compare-and-swap and preservation of existing permission bits. The current filesystem does not provide that primitive and therefore rejects replacement even when `expected_prior_sha256` matches. A digest check followed by ordinary replacement is not sufficient because a concurrent writer may change the target between operations. Replacement remains BLOCKED pending a documented supported-filesystem/coordinator contract and race-focused evidence; new-file atomic no-replace publication is a separate capability. `move_file` must reject an already-existing destination entry rather than silently overwriting it, and a rejected move must leave both source and destination unchanged. On Linux, use `renameat2(RENAME_NOREPLACE)` when the libc and filesystem support it, providing atomic no-replace behavior for files and directories. On platforms or filesystems without that primitive, use the guarded existence-check fallback and do not claim it closes a concurrent destination-creation race.
- `create_file` requires an explicit string `content` parameter at validation time; an empty string is valid, but missing or null content must fail closed before action execution.

## Security
Action payload untrusted است؛ arguments و paths باید policy و Workspace boundary را پاس کنند.


## File publication failure codes

File publication actions preserve a stable machine-readable code in `ActionResult.data.error_code` when the failure is a known publication conflict. Callers must branch on this code, not parse the human-readable `message`.

- `PRECONDITION_FAILED`: the observed prior digest did not match `expected_prior_sha256`.
- `TARGET_MISSING`: a prior digest was supplied, but the target was absent.
- `TARGET_EXISTS`: create-only publication found or raced with an existing destination.
- `UNSUPPORTED_ATOMIC_CAS`: the prior digest matched the observation, but this backend cannot safely replace the existing target atomically under that precondition; the file remains unchanged by this action.

The direct Workspace REST endpoints also return known publication failures as HTTP 409 with a structured `detail` object containing `error_code` and `message`. These codes improve failure clarity; they do not implement CAS. In particular, `UNSUPPORTED_ATOMIC_CAS` must not be retried using hash-then-replace, advisory locks, or post-write read-back. Other unexpected failures continue to return a failed `ActionResult` with a human-readable message and without a publication error code. Existing-file replacement remains fail-closed.
