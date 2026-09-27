# Phase 23.7.2 — Action Side-Effect Classification Contract — Definition

**Status:** CLOSED — implementation and local validation complete

**Date:** 2026-09-27

**Parent:** Phase 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery

## 1. Architectural boundary

این Batch فقط قرارداد **طبقه‌بندی deterministic و implementation-backed اثر جانبی Action** را تعریف می‌کند.

هدف:

`Canonical Action → Deterministic Side-Effect Classification → Recovery Policy Evidence`

این Batch هنوز outcome را ثبت نمی‌کند، UNKNOWN را resolve نمی‌کند و retry/reconciliation را اجرا نمی‌کند.

مرزهای موجود حفظ می‌شوند:

- `ActionProtocol → ActionValidator → ActionExecutor` تنها mutation/execution boundary است.
- `ProjectExecutionLoop` تنها orchestration authority است.
- classification یک metadata/evidence contract است، نه execution authority.
- `OperationIntent` و identity پایدار Batch 23.7.1 حفظ می‌شوند و classification نباید identity را تغییر دهد.

## 2. Repository audit evidence

Audit روی branch فعلی و implementation واقعی تأیید کرد:

- `ActionProtocol` canonical action names و parameter sets را تعریف می‌کند.
- actionهای فعلی شامل `create_file`, `write_file`, `read_file`, `delete_file`, `move_file`, `create_directory`, `list_files`, `search_files`, `command`, `process`, `git`, `ide` و `computer_use` هستند.
- `command` محدود به commandهای allowlisted است، اما بعضی commandهای مجاز mutation ایجاد می‌کنند؛ بنابراین command را نمی‌توان صرفاً read-only تلقی کرد.
- `process` و terminal/process boundaries واقعاً external process اجرا می‌کنند.
- `computer_use` یک envelope است و semantic actionهای nested دارد؛ بنابراین classification آن باید در سطح nested action انجام شود، نه صرفاً نام envelope.
- `computer_use` دارای `destructive` و `confirmation_required` است. این flags policy/authorization هستند و نباید بدون evidence به‌عنوان outcome یا idempotency proof تفسیر شوند.
- `operation_id` فعلی correlation/request identity است و classification authority نیست.
- Batch 23.7.1 فقط durable `INTENDED` را ایجاد کرده است؛ outcomeهای `IN_PROGRESS/SUCCEEDED/FAILED/UNKNOWN` هنوز متعلق به Batch 23.7.3 هستند.

## 3. Classification vocabulary

چهار مقدار canonical:

- `IDEMPOTENT`
- `RETRY_SAFE`
- `RECONCILIATION_REQUIRED`
- `CONFIRMATION_REQUIRED`

### 3.1 IDEMPOTENT

تکرار همان operation با همان canonical intent نباید اثر نامطلوب اضافی نسبت به یک execution موفق ایجاد کند، و repository evidence برای این ادعا وجود دارد.

در این contract، عملیات مشاهده‌ای و read-only نیز می‌توانند در این طبقه قرار گیرند؛ منظور از idempotent بودن، عدم ایجاد mutation نامطلوب در تکرار است.

### 3.2 RETRY_SAFE

تکرار operation در صورت failure/unknown، با همان intent، طبق semantics اثبات‌شده implementation ایمن است و نیاز به reconciliation برای تشخیص اثر قبلی ندارد.

این طبقه از `IDEMPOTENT` قوی‌تر از نظر recovery است و **نباید بدون evidence مستقل** به action نسبت داده شود.

### 3.3 RECONCILIATION_REQUIRED

execution می‌تواند side effect ایجاد کند و تکرار آن بدون تعیین وضعیت اثر قبلی unsafe یا ambiguous است. Recovery باید ابتدا evidence/reconciliation معتبر داشته باشد یا fail closed کند.

### 3.4 CONFIRMATION_REQUIRED

اجرای operation یا تکرار آن نیازمند confirmation صریح در contract/policy است، معمولاً به‌دلیل اثر خارجی/کاربرمحور یا destructive semantics.

`CONFIRMATION_REQUIRED` جایگزین reconciliation evidence نیست. اگر outcome قبلی UNKNOWN باشد، confirmation به‌تنهایی ثابت نمی‌کند که side effect قبلی رخ نداده است.

## 4. Canonical classification matrix

طبقه‌بندی baseline برای implementation فعلی:

| Canonical action | Classification | Rationale |
|---|---|---|
| `read_file` | `IDEMPOTENT` | observation-only |
| `list_files` | `IDEMPOTENT` | observation-only |
| `search_files` | `IDEMPOTENT` | observation-only |
| `git` | `IDEMPOTENT` | current validator allowlists status/diff/log/branch only |
| `create_directory` | `IDEMPOTENT` | directory creation is repeatable for the same path under current semantics |
| `create_file` | `RECONCILIATION_REQUIRED` | existence/content after interrupted creation is not an operation outcome ledger |
| `write_file` | `RECONCILIATION_REQUIRED` | interrupted write may leave an ambiguous filesystem state |
| `delete_file` | `RECONCILIATION_REQUIRED` | absence alone cannot prove whether this execution performed the deletion |
| `move_file` | `RECONCILIATION_REQUIRED` | source/destination state can be ambiguous after interruption |
| `command` | `RECONCILIATION_REQUIRED` | allowlisted commands include mutating operations such as mkdir/touch |
| `process` | `RECONCILIATION_REQUIRED` | external process side effects cannot be assumed retry-safe |
| `ide` | `RECONCILIATION_REQUIRED` | launches/invokes an external IDE/process boundary |
| `computer_use.read_screen` | `IDEMPOTENT` | observation-only |
| `computer_use.find_window` | `IDEMPOTENT` | observation/query semantic when supported |
| `computer_use.wait_for` | `IDEMPOTENT` | observation/wait semantic |
| `computer_use.focus_application` | `IDEMPOTENT` | repeatable UI state selection under current adapter semantics |
| `computer_use.launch_application` | `RECONCILIATION_REQUIRED` | external application/process state may already have changed |
| `computer_use.close_application` | `CONFIRMATION_REQUIRED` | may terminate external application state, including potentially unsaved state |
| `computer_use.click` | `RECONCILIATION_REQUIRED` | target-dependent UI mutation cannot be assumed repeat-safe |
| `computer_use.double_click` | `RECONCILIATION_REQUIRED` | target-dependent UI mutation |
| `computer_use.type_text` | `RECONCILIATION_REQUIRED` | external UI state may have changed after partial/interrupted input |
| `computer_use.press_key` | `RECONCILIATION_REQUIRED` | target-dependent state transition |
| `computer_use.hotkey` | `RECONCILIATION_REQUIRED` | target-dependent state transition |
| `computer_use.scroll` | `RECONCILIATION_REQUIRED` | external UI state transition |
| `computer_use.drag` | `RECONCILIATION_REQUIRED` | target-dependent UI mutation |
| `computer_use.run_process` | `RECONCILIATION_REQUIRED` | external process side effects |

Classification is based on current repository semantics, not on action names alone.

## 5. Dynamic escalation and confirmation

The static class is the baseline recovery classification. Request-level policy may impose a stricter requirement.

For `computer_use`:

- `destructive=true` is an explicit destructive declaration.
- `confirmation_required=true` is a confirmation input/policy signal.
- A destructive request must not be downgraded to a less restrictive classification.
- Classification implementation must not infer that a successful confirmation proves prior side-effect absence.
- Unsupported nested actions or unsupported platform adapters fail closed rather than receiving an optimistic class.

## 6. Determinism and fail-closed rules

Classification must:

1. operate on the canonicalized action name;
2. use a bounded, explicit classification registry;
3. produce the same class for the same canonical action semantics;
4. never infer safety from `operation_id`, request correlation, process PID or checkpoint existence;
5. reject unknown canonical actions;
6. reject unknown nested `computer_use` actions;
7. reject classifications not backed by current implementation/contract evidence;
8. never silently downgrade `RECONCILIATION_REQUIRED` or `CONFIRMATION_REQUIRED`;
9. preserve Batch 23.7.1 operation identity unchanged.

## 7. Recovery boundary

This Batch establishes evidence consumed by later recovery:

`classification → outcome handling`

It does **not** implement:

- durable `IN_PROGRESS/SUCCEEDED/FAILED/UNKNOWN`;
- crash injection;
- duplicate suppression;
- filesystem/process reconciliation;
- automatic retry;
- ProjectExecutionLoop crash recovery.

In particular:

`UNKNOWN + RETRY` is not a valid implication of this contract.

## 8. Acceptance plan

Implementation of this Batch must prove:

1. every currently canonical top-level action has an explicit classification;
2. every supported nested `computer_use` action has an explicit classification;
3. unknown action/nested action fails closed;
4. classification is deterministic and stable across repeated calls;
5. classification does not execute the action or mutate state;
6. destructive/confirmation flags cannot weaken the baseline safety class;
7. current ActionProtocol/Validator/Executor behavior remains unchanged;
8. Batch 23.7.1 durable operation-intent behavior remains unchanged;
9. focused classification tests and relevant regression tests pass;
10. local compile/diff validation and documentation evidence are recorded before closure.

## 9. Non-goals

- durable operation outcomes;
- idempotency ledger implementation;
- crash recovery;
- retry execution;
- filesystem/process reconciliation;
- distributed transactions;
- exactly-once external execution;
- new executor/scheduler/verifier/recovery engine;
- replacement of ProjectExecutionLoop;
- Desktop/API changes unless a concrete dependency is proven.

## 10. Exit gate

Batch 23.7.2 may close only after:

- focused tests pass;
- relevant Action/operation-intent regression passes;
- `python -m compileall agent tests` passes;
- `git diff main...HEAD --check` passes;
- working tree is clean;
- `docs/history/VALIDATION_LOG.md`, roadmap, context, ADR/changelog and implementation history are synchronized;
- actual developer-machine validation output is available.
