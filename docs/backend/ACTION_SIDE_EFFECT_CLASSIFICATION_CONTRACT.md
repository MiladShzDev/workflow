# Phase 23.7.2 — Action Side-Effect Classification Contract

## 1. Purpose

این قرارداد canonical mapping بین executable Action semantics و bounded side-effect classification را تعریف می‌کند.

Classification فقط **evidence/metadata** است. نه executor است، نه scheduler و نه recovery engine.

Canonical execution boundary:

`ActionProtocol → ActionValidator → ActionExecutor`

Canonical project orchestration:

`ProjectExecutionLoop`

## 2. Classification values

مقادیر مجاز و انحصاری:

- `IDEMPOTENT`
- `RETRY_SAFE`
- `RECONCILIATION_REQUIRED`
- `CONFIRMATION_REQUIRED`

هیچ مقدار دیگری معتبر نیست.

### IDEMPOTENT

اجرای تکراری همان canonical intent، طبق semantics فعلی، side effect نامطلوب جدید ایجاد نمی‌کند.

### RETRY_SAFE

تکرار همان intent بدون reconciliation اضافی، طبق implementation evidence، برای recovery ایمن است.

این class فقط با evidence صریح مجاز است؛ نام action یا وجود operation_id به‌تنهایی evidence نیست.

### RECONCILIATION_REQUIRED

پس از interruption/crash باید ابتدا وضعیت side effect تعیین شود یا execution fail closed شود.

### CONFIRMATION_REQUIRED

اجرای operation به confirmation صریح نیاز دارد. این class مانع از نیاز به reconciliation در یک outcome نامعلوم نمی‌شود.

## 3. Classification registry

Registry baseline فعلی:

| Action | Class |
|---|---|
| `read_file` | `IDEMPOTENT` |
| `list_files` | `IDEMPOTENT` |
| `search_files` | `IDEMPOTENT` |
| `git` | `IDEMPOTENT` |
| `create_directory` | `IDEMPOTENT` |
| `create_file` | `RECONCILIATION_REQUIRED` |
| `write_file` | `RECONCILIATION_REQUIRED` |
| `delete_file` | `RECONCILIATION_REQUIRED` |
| `move_file` | `RECONCILIATION_REQUIRED` |
| `command` | `RECONCILIATION_REQUIRED` |
| `process` | `RECONCILIATION_REQUIRED` |
| `ide` | `RECONCILIATION_REQUIRED` |
| `computer_use.read_screen` | `IDEMPOTENT` |
| `computer_use.find_window` | `IDEMPOTENT` |
| `computer_use.wait_for` | `IDEMPOTENT` |
| `computer_use.focus_application` | `IDEMPOTENT` |
| `computer_use.launch_application` | `RECONCILIATION_REQUIRED` |
| `computer_use.close_application` | `CONFIRMATION_REQUIRED` |
| `computer_use.click` | `RECONCILIATION_REQUIRED` |
| `computer_use.double_click` | `RECONCILIATION_REQUIRED` |
| `computer_use.type_text` | `RECONCILIATION_REQUIRED` |
| `computer_use.press_key` | `RECONCILIATION_REQUIRED` |
| `computer_use.hotkey` | `RECONCILIATION_REQUIRED` |
| `computer_use.scroll` | `RECONCILIATION_REQUIRED` |
| `computer_use.drag` | `RECONCILIATION_REQUIRED` |
| `computer_use.run_process` | `RECONCILIATION_REQUIRED` |

## 4. Scope of action names

Top-level names must first pass through `ActionProtocol.canonical_name()`.

Aliases are not classification keys.

Therefore:

`write` → canonical `write_file` → classification of `write_file`

A non-canonical or unknown action must not receive a classification from a guessed alias or fallback rule.

## 5. Computer-use classification

`computer_use` is an envelope. Classification is determined by its nested `action`.

The nested action must be recognized by the canonical `ComputerUseAction` vocabulary.

Unsupported/unrecognized nested actions fail closed.

Request flags:

- `destructive`
- `confirmation_required`

are policy inputs and do not change the baseline class to a safer class.

A destructive request cannot downgrade a `RECONCILIATION_REQUIRED` class to `IDEMPOTENT` or `RETRY_SAFE`.

Confirmation also does not establish that a previous UNKNOWN operation had no side effect.

## 6. Determinism

For identical canonical action semantics and equivalent immutable parameters, classification must be deterministic.

Classification must not depend on:

- wall-clock time;
- process PID;
- request correlation id;
- lifecycle checkpoint presence;
- previous transient process state;
- random values.

Classification must not execute the action.

## 7. Fail-closed behavior

The classifier must fail closed when:

- action name is unknown;
- nested computer-use action is unknown;
- a new action exists without an explicit registry entry;
- implementation evidence is insufficient for a claimed safe class;
- a requested platform capability is unsupported and classification would otherwise imply executable safety.

No fallback to `IDEMPOTENT` is permitted.

## 8. Relationship to OperationIntent

Batch 23.7.1 owns durable operation identity and `INTENDED` persistence.

Batch 23.7.2 consumes canonical action semantics but does not alter:

- `operation_id`;
- parameters fingerprint;
- task/revision/lineage binding;
- durable intent persistence.

Classification is therefore orthogonal evidence attached to the same operation identity.

## 9. Relationship to outcomes

This contract does not define durable outcome state.

Later Batch 23.7.3 will define:

`NOT_STARTED | IN_PROGRESS | SUCCEEDED | FAILED | UNKNOWN`

Until then, classification must not be interpreted as proof that an operation executed or did not execute.

In particular:

`RECONCILIATION_REQUIRED + UNKNOWN` → reconcile or fail closed.

It must never imply automatic retry.

## 10. Acceptance requirements

A conforming implementation must provide tests for:

- all current top-level ActionProtocol names;
- all supported computer-use nested actions;
- unknown top-level action rejection;
- unknown nested action rejection;
- deterministic repeated classification;
- no execution/mutation during classification;
- destructive/confirmation flags not weakening safety;
- ActionProtocol/Validator/Executor regression;
- Durable OperationIntent regression.

Required local validation before closure:

`python -m unittest <focused-classification-tests>`

relevant regression suites,

`python -m compileall agent tests`

`git diff main...HEAD --check`

and clean working tree.

## 11. Authority and non-goals

The classifier is not:

- an executor;
- a retry engine;
- a reconciliation engine;
- a verifier;
- a scheduler;
- a new recovery engine.

No exactly-once guarantee is implied.

Arbitrary external side effects remain subject to the Phase 23.7 guarantee boundary:

**no unsafe duplicate + explicit UNKNOWN + reconciliation or fail-closed stop.**
