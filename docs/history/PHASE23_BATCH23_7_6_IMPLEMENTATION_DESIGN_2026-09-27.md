# Phase 23.7.6 — Production Crash Acceptance Implementation Design

**Date:** 2026-09-27
**Issue:** #243
**Status:** CLOSED — Slice D production crash acceptance validated locally
**Branch:** `phase23-7-6-production-crash-acceptance`

## 1.1 Implementation progress

Slices A–C are implemented and their focused validation is green: 37 tests PASS, `compileall` PASS, `git diff --check` PASS, and `git diff main...HEAD --check` PASS.

The implementation also hardened the canonical recovery boundary so that:
- unresolved operations are discovered before a new task attempt is assigned;
- an existing unresolved operation preserves its original attempt and identity;
- reconciliation handler availability is required only when an unresolved operation actually exists;
- production composition registers the filesystem action family;
- production action requests can be durably bound for ACTION_EXECUTION tasks;
- recovered filesystem actions can be verified from authoritative workspace evidence rather than ephemeral executor result state.

Slice D now contains the first real production filesystem crash acceptance path. It uses the real production composition, `ActionExecutor`, `ActionProtocol`/validator path, real filesystem mutation, durable stores, recreated application boundary, real filesystem reconciliation, and canonical `ProjectExecutionLoop`. The only injected test double is the deterministic crash after the real filesystem action has mutated the workspace.

Acceptance is now closed. Local developer-machine production crash acceptance and the required regression/compile/diff/clean-repository checks all PASS.

### Final local acceptance evidence — 2026-09-27

- literal process crash/recreation acceptance: **1/1 PASS**;
- focused + relevant regression suite: **42/42 PASS**;
- `python -m compileall agent tests` — **PASS**;
- `git diff --check` — **PASS**;
- `git diff main...HEAD --check` — **PASS**;
- `git status --short` — **clean**;
- production crash acceptance uses a real spawned process, real filesystem mutation, durable `IN_PROGRESS`, fresh production application boundary, authoritative filesystem reconciliation and canonical `ProjectExecutionLoop`;
- duplicate execution is explicitly forbidden on the recovery path and the accepted operation preserves `attempt == 1`.
## 1. Purpose

این سند مرز implementation برای Batch 23.7.6 را از Definition و Contract به یک bounded architectural batch قابل اجرا تبدیل می‌کند.

هدف، بستن سه gap تأییدشده در audit و سپس ساخت acceptance واقعی است:

1. production composition باید reconciliation واقعی را به `DurableOperationExecutionBoundary` وصل کند.
2. evidence لازم برای نسبت‌دادن side effect فایل‌سیستم باید قبل از mutation به‌صورت durable ثبت شود.
3. پس از crash، همان unresolved operation باید discover و reconcile شود؛ ایجاد operation identity جدید برای همان crash window مجاز نیست.
4. در پایان، یک acceptance path واقعی باید process recreation، durable UNKNOWN، reconciliation واقعی و canonical `ProjectExecutionLoop` را اثبات کند.

این batch نباید recovery engine، executor، verifier، scheduler یا orchestration authority جدید ایجاد کند.

---

## 2. Current Architecture Facts

### 2.1 Durable execution boundary

`DurableOperationExecutionBoundary` در حال حاضر:

- canonical `ActionRequest` را resolve و normalize می‌کند؛
- identity را از project/workspace/task/plan/revision/lineage/action/fingerprint/attempt می‌سازد؛
- `OperationIntent` را durable می‌کند؛
- `OperationOutcome` را قبل از side effect به `IN_PROGRESS` می‌برد؛
- execution exception را به `UNKNOWN` تبدیل می‌کند؛
- `reconcile_unknown()` را فقط در صورت وجود handler و `_last_unknown` ارائه می‌دهد.

**Gap:** production composition در `ProjectExecutionApplication` هنوز reconciliation handler را inject نمی‌کند.

### 2.2 Filesystem reconciliation

`FilesystemSideEffectReconciler` فقط با evidence مشاهده‌ای کار می‌کند و برای create/write/delete/move در حالت‌های ambiguous به precondition نیاز دارد.

**Gap:** `OperationIntent` و persistence آن precondition را نگه نمی‌دارند.

### 2.3 Canonical loop

`ProjectExecutionLoop` مسیر زیر را دارد:

`UNKNOWN → reconcile_unknown → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN`

- PRESENT: duplicate execution متوقف می‌شود و مسیر verification ادامه پیدا می‌کند.
- ABSENT: موجودی canonical recovery policy استفاده می‌شود.
- UNKNOWN: BLOCKED/fail-closed.

**Gap:** در crash recovery، task attempt می‌تواند قبل از durable operation discovery به attempt بعدی منتقل شود؛ بنابراین operation مربوط به crash window ممکن است با operation identity فعلی مستقیماً قابل discovery نباشد.

---

## 3. Bounded Batch Scope

### Slice A — Production Reconciliation Composition

**Files expected:**

- `backend/agent/runtime/project_execution_application.py`
- در صورت نیاز، یک composition helper کوچک در همان runtime/domain boundary
- focused production acceptance test

**Design:**

Production application باید یک reconciler واقعی را با evidence provider واقعی compose کند و همان instance را به `DurableOperationExecutionBoundary(reconciliation_handler=...)` بدهد.

برای filesystem operations، handler باید:

1. intent و outcome را از durable stores دریافت کند؛
2. precondition durable مربوط به همان operation را load کند؛
3. `FilesystemSideEffectReconciler.reconcile()` را صدا بزند؛
4. فقط `ReconciliationResult` برگرداند.

Handler نباید outcome را mutate کند، action اجرا کند یا workspace را تغییر دهد.

---

### Slice B — Durable Operation-Specific Filesystem Precondition

**Files expected:**

- `backend/agent/domain/operation_intent.py`
- `backend/agent/project/operation_intent_persistence.py`
- focused intent persistence tests
- reconciliation regression tests

**Design:**

Precondition بخشی از identity نیست و نباید در `parameters_fingerprint` ادغام شود.

به‌جای generic evidence ledger، یک field bounded و operation-specific به `OperationIntent` اضافه می‌شود:

`filesystem_precondition`

مقدار مجاز فقط:

- `FilePrecondition`
- `MovePrecondition`
- `None`

و فقط برای actionهایی که reconciliation filesystem برای آن‌ها تعریف شده است.

Precondition باید **قبل از `mark_in_progress` و قبل از هر workspace mutation** از workspace snapshot شود و همراه intent به‌صورت atomic durable ذخیره شود.

حداقل قرارداد:

- create/write با target absent → `FilePrecondition(existed=False)`
- create/write با target موجود → `existed=True + sha256 + size`
- delete → precondition target
- move → source و destination precondition

اگر precondition لازم باشد ولی نتواند با اطمینان snapshot شود، operation نباید وارد side-effect window شود؛ مسیر باید fail-closed بماند.

**نکته مهم:** precondition صرفاً evidence است. هیچ API برای rollback یا mutation reconciliation ایجاد نمی‌شود.

---

### Slice C — Crash Recovery Operation Identity Preservation

**Files expected:**

- `backend/agent/domain/durable_operation_execution.py`
- `backend/agent/domain/project_execution_loop.py`
- `backend/agent/project/operation_outcome_persistence.py` در صورت نیاز برای discovery
- focused crash-recovery tests

**Design:**

قبل از dispatch مجدد task، canonical loop باید ابتدا unresolved durable operation مربوط به همان active execution lineage را discover کند.

Discovery باید بر اساس identity durable انجام شود، نه صرفاً operation id جدیدی که از attempt جاری محاسبه می‌شود.

قاعده:

> اگر برای task/plan/revision/lineage یک operation unresolved وجود دارد، crash recovery ابتدا همان operation را reconcile می‌کند و حق ساختن operation جدید برای همان crash window را ندارد.

پس از EFFECT_PRESENT، همان operation به مسیر verification/terminal handling می‌رود.

پس از EFFECT_ABSENT، recovery policy موجود تصمیم می‌گیرد.

پس از EFFECT_UNKNOWN، execution متوقف و BLOCKED می‌شود.

هیچ operation unresolved قدیمی با تغییر attempt، plan revision یا lineage به operation جدید rebinding نمی‌شود.

---

## 4. Operation Discovery Contract

برای جلوگیری از broad query و recovery engine جدید، discovery محدود می‌ماند به active execution context.

حداقل match:

`project_id`
`workspace_id`
`task_id`
`plan_id`
`plan_revision_id`
`execution_lineage_id`

و وضعیت:

`IN_PROGRESS` یا `UNKNOWN`

اگر بیش از یک unresolved operation معتبر برای یک active task وجود داشته باشد، ambiguity باید fail-closed شود؛ انتخاب arbitrary مجاز نیست.

اگر identity durable با active execution context mismatch داشته باشد، fail-closed است.

---

## 5. Crash Injection Boundary

Acceptance test باید crash واقعی را در یک boundary deterministic ایجاد کند:

`durable IN_PROGRESS`
↓
`real ActionExecutor mutation`
↓
**induced process termination / crash**
↓
fresh process/application instance

Crash injection نباید:

- جایگزین ActionExecutor شود؛
- جایگزین durable stores شود؛
- reconciliation result را از پیش تعیین کند؛
- mutation را شبیه‌سازی کند.

Crash فقط باید execution را در پنجره‌ای متوقف کند که durable state و real side effect هر دو قابل مشاهده باشند.

برای deterministic local acceptance، crash hook فقط در test seam مجاز است و باید از production authority خارج بماند.

---

## 6. Acceptance Matrix

### Case A — Filesystem EFFECT_PRESENT

**Setup**

- target absent
- real production application
- real workspace
- real filesystem mutation

**Expected**

1. durable intent exists;
2. durable outcome = IN_PROGRESS before mutation;
3. real file mutation occurs;
4. process crashes before terminal outcome;
5. fresh application instance discovers same unresolved operation;
6. outcome is UNKNOWN;
7. durable precondition proves target was originally absent;
8. current file matches expected content;
9. reconciliation = EFFECT_PRESENT;
10. canonical loop does not execute the action again;
11. verification/terminal handling completes.

**Duplicate guard**

Execution count / mutation observation must prove only one authorized mutation occurred.

---

### Case B — Filesystem EFFECT_ABSENT

**Setup**

- durable IN_PROGRESS exists;
- no side effect established before crash;
- fresh process recreates execution.

**Expected**

1. same operation is discovered;
2. evidence proves effect absent;
3. reconciliation = EFFECT_ABSENT;
4. existing bounded recovery policy is used;
5. no unsafe identity reset occurs.

---

### Case C — Filesystem EFFECT_UNKNOWN

**Setup**

- durable UNKNOWN exists;
- durable precondition exists;
- current workspace state is intentionally ambiguous.

**Expected**

1. reconciliation = EFFECT_UNKNOWN;
2. canonical loop transitions to BLOCKED/fail-closed;
3. no ActionExecutor execution occurs;
4. no workspace mutation occurs;
5. no automatic retry occurs.

---

### Case D — Identity Mismatch

**Setup**

- unresolved durable operation exists;
- active execution context differs in revision or lineage.

**Expected**

- operation is not reused;
- recovery does not guess;
- execution is BLOCKED/fail-closed.

---

## 7. Explicit Non-Goals

این batch نباید شامل موارد زیر شود:

- distributed transaction / 2PC
- arbitrary exactly-once semantics
- distributed lock
- provider failover
- concurrent crash recovery
- process resurrection
- generic filesystem rollback
- generic evidence ledger
- step-level checkpointing
- new recovery engine
- new executor
- new verifier
- new scheduler
- Desktop/API changes مگر اینکه acceptance evidence واقعاً بدون آن ممکن نباشد

---

## 8. Test Structure

تمرکز تست‌ها باید به‌صورت bounded باشد:

### Unit / persistence

- encode/decode durable filesystem precondition
- malformed precondition rejection
- precondition survives process/store recreation
- unresolved operation discovery
- duplicate unresolved operation ambiguity
- identity mismatch fail-closed

### Integration

- production composition injects real reconciler
- handler is evidence-only
- EFFECT_PRESENT prevents duplicate execution
- EFFECT_ABSENT uses existing recovery policy
- EFFECT_UNKNOWN blocks

### Production crash acceptance

یک suite مستقل باید:

- process/application instance اول را بسازد؛
- real production composition را اجرا کند؛
- real filesystem mutation را انجام دهد؛
- process crash را induce کند؛
- process/application instance دوم را از durable state بسازد؛
- همان operation را discover کند؛
- real filesystem evidence را reconcile کند؛
- canonical `ProjectExecutionLoop` را تا terminal state ادامه دهد یا fail-closed کند.

Synthetic reconciler که صرفاً `EFFECT_PRESENT` یا `EFFECT_ABSENT` برگرداند، acceptance evidence محسوب نمی‌شود.

---

## 9. Implementation Order

ترتیب اجرا:

1. Slice A — production composition seam
2. Slice B — durable filesystem precondition
3. Slice C — unresolved operation discovery / identity preservation
4. focused tests
5. real crash acceptance test
6. regression suite
7. compile / diff checks
8. local acceptance evidence
9. documentation sync
10. commit

اگر Slice C نشان دهد که تغییر attempt handling به lifecycle عمومی لطمه می‌زند، آن slice باید به دو تغییر کوچک‌تر تقسیم شود و قبل از ادامه دوباره contract review شود.

---

## 10. Closure Gate

Batch 23.7.6 فقط زمانی PASS است که evidence محلی نشان دهد:

- `IN_PROGRESS` واقعاً قبل از side effect durable شده؛
- crash واقعاً قبل از terminal outcome رخ داده؛
- fresh process همان unresolved operation را پیدا کرده؛
- operation identity و lineage حفظ شده؛
- filesystem evidence واقعی PRESENT/ABSENT/UNKNOWN را تعیین کرده؛
- PRESENT باعث duplicate execution نشده؛
- UNKNOWN باعث fail-closed شده؛
- reconciliation هیچ mutation یا execution انجام نداده؛
- canonical `ProjectExecutionLoop` authority باقی مانده؛
- verification و terminal handling در accepted path واقعاً طی شده؛
- focused + regression tests محلی PASS شده‌اند؛
- `compileall` و `git diff --check` PASS شده‌اند؛
- documentation و validation evidence با repository sync هستند.

**نتیجه نهایی:** Batch 23.7.6 implementation و production crash acceptance کامل و locally validated است. Closure gate PASS شد؛ documentation/validation evidence must remain synchronized with this accepted state.
