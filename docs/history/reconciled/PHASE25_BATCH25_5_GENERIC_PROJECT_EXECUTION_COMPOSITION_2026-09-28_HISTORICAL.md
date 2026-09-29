> Historical evidence preserved from `phase25-generic-autonomous-project-orchestration`. This artifact is retained for auditability and does not override the current R1 contracts or implementation.

# Phase 25 Batch 25.5 — Generic Project Execution Composition Contract

**Date:** 2026-09-28

**Status:** CLOSED — PASS

## 1. هدف و مرز

Batch 25.5 فقط composition بین خروجی‌های durable Batchهای 25.3/25.4 و authority اجرای موجود را تعریف می‌کند.

مرز:

`Durable Generic Project → Generic Execution Composition → ProjectExecutionApplicationBoundary → ProjectExecutionLoop → Canonical Action Boundary → Workspace → Verification/Recovery/Revision`

این Batch نباید یک execution engine جدید ایجاد کند.

## 2. پیش‌شرط‌های معماری

ورودی Batch باید قبلاً:

- توسط Generic Intent Resolution به PROJECT پذیرفته شده باشد؛
- توسط Provider-backed Planner به `ValidatedGenericProjectPlan` تبدیل شده باشد؛
- توسط Generic Project Materialization به Project/Mission/ProjectPlan/ProjectExecutionModel durable تبدیل شده باشد؛
- توسط GenericProjectTaskRoutingAdapter به `ProjectTaskRoutingRequirements` تبدیل شده باشد.

## 3. API Boundary نهایی

### 3.1 ورودی canonical

Composition API باید یک object/adapter typed داشته باشد که حداقل این identityها را حمل کند:

- `request_id`
- `Project`
- `ProjectPlan`
- `ProjectExecutionModel`
- `ProjectTaskRoutingRequirements`
- workspace identity
- در صورت resume/revision، active plan revision identity از state durable

Generic execution composition نباید provider response خام، intent raw یا framework-specific request را بپذیرد.

### 3.2 اجرای canonical

Composition باید در نهایت معادل این فراخوانی را انجام دهد:

```
ProjectExecutionLoop.run(
    model=model,
    workspace_id=project.workspace_id,
    operation_binding=binding,
    routing_requirements=routing,
    state_store=state_store,
    ...
)
```

تنها `ProjectExecutionLoop` مجاز به orchestration اجرای TaskGraph است.

### 3.3 Operation Binding

برای هر Task در `ProjectExecutionModel.task_graph` باید دقیقاً یک `ProjectExecutableOperation` در `ProjectExecutableOperationBinding` وجود داشته باشد.

الزامات:

- binding باید با model identity دقیقاً match شود؛
- workspace identity باید match شود؛
- action request، اگر وجود دارد، فقط پس از `ActionProtocol.normalize` معتبر است؛
- composition نباید executable operation را از provider output خام اجرا کند.

### 3.4 Routing

`ProjectTaskRoutingRequirements` تولیدشده در Batch 25.4 ورودی canonical routing است.

Batch 25.5 نباید:

- capability/modality را بازنویسی کند؛
- provider انتخاب کند؛
- failover مستقل پیاده کند؛
- Task را خارج از ProjectExecutionLoop اجرا کند.

### 3.5 Persistence

Composition باید از `ProjectExecutionStateStore` موجود استفاده کند.

الزامات:

- state قبل/حین/بعد execution با همان project/workspace/plan identity ذخیره شود؛
- resume از durable state انجام شود؛
- revised execution از active model/binding/revision موجود استفاده کند؛
- persistence جدید یا موازی ایجاد نشود.

### 3.6 Mutation Boundary

هیچ generic composition component مجاز به mutation مستقیم Workspace نیست.

مسیر اجباری:

`Semantic/Action Normalization → ActionProtocol → ActionValidator → ActionExecutor → Workspace`

Composition فقط operation/action را به executor canonical تحویل می‌دهد.

### 3.7 Verification / Recovery / Revision

Composition نباید verifier، recovery engine یا revision engine جدید بسازد.

مسئولیت‌ها:

- execution/retry/replan/resume: `ProjectExecutionLoop` و authorities موجود؛
- verification: existing `VerificationEngine` / production verifier;
- crash reconciliation: existing durable operation/reconciliation boundary؛
- revision: existing Project Revision Control Plane.

## 4. Genericity Constraint

API admission و composition نباید به این موارد وابسته باشد:

- Flutter
- Android Studio
- counter
- recipe
- 3D
- vendor/framework/IDE خاص

این موارد فقط می‌توانند در یک acceptance scenario به عنوان محتوای Project ظاهر شوند.

## 5. Domain-specific Production Seam

بازرسی فعلی نشان می‌دهد `ProjectExecutionApplicationBoundary` هنوز در production executor/verifier برای operationهای legacy به رفتار Flutter/counter/Android Studio متکی است.

این coupling در Batch 25.5 نباید گسترش یابد.

Batch 25.5 فقط باید seam عمومی را طوری بسازد که generic TaskGraph بتواند به execution authority موجود وارد شود. حذف یا isolation این admission dependencyها موضوع صریح Batch 25.6 است.

## 6. Acceptance Criteria

- **AC-25.5.1:** Generic validated plan به canonical `ProjectExecutionModel` و execution composition وارد شود.
- **AC-25.5.2:** TaskGraph فقط از `ProjectExecutionLoop` عبور کند.
- **AC-25.5.3:** scheduler/executor/recovery/verification authority دوم ایجاد نشود.
- **AC-25.5.4:** هر Task دقیقاً یک operation binding معتبر داشته باشد.
- **AC-25.5.5:** routing requirements حاصل از Batch 25.4 بدون drift به execution loop برسد.
- **AC-25.5.6:** execution state از `ProjectExecutionStateStore` durable شود.
- **AC-25.5.7:** Workspace mutation فقط از canonical Action boundary انجام شود.
- **AC-25.5.8:** verification از authority موجود استفاده کند.
- **AC-25.5.9:** resume/recovery/revision identity continuity حفظ شود.
- **AC-25.5.10:** generic multi-stage TaskGraph بدون نام یا recognizer دامنه‌ای وارد composition شود.
- **AC-25.5.11:** provider هیچ مسیر مستقیم برای filesystem mutation نداشته باشد.
- **AC-25.5.12:** تست composition از Generic Plan → Materialization → Routing → Existing ProjectExecutionLoop → Durable State را با identity preservation اثبات کند.

## 7. Test Boundary

حداقل suite مستقیم Batch 25.5 باید پوشش دهد:

1. composition موفق generic Project؛
2. TaskGraph چندمرحله‌ای و dependency identity؛
3. preservation دقیق capability/modality routing؛
4. operation binding/model/workspace mismatch → fail closed؛
5. durable state persistence؛
6. exact resume بدون اجرای دوباره Taskهای terminal/verified؛
7. failure/recovery delegation به existing loop؛
8. عدم mutation مستقیم provider/composition؛
9. regression برای existing ProjectExecutionApplicationBoundary / ProjectExecutionLoop.

## 8. Non-Goals

- بازنویسی `ProjectExecutionLoop`;
- scheduler جدید؛
- Task executor جدید؛
- VerificationEngine جدید؛
- Recovery/Reconciliation engine جدید؛
- Revision Control Plane جدید؛
- provider filesystem access؛
- حذف کامل Flutter/counter coupling از production executor در این Batch.

## 9. خروجی مورد انتظار implementation

پس از implementation، یک composition seam عمومی و typed باید وجود داشته باشد که Generic Project را بدون عبور از domain-specific admission logic به execution authority موجود متصل کند.

سپس local validation و documentation closure انجام می‌شود. Batch تا دریافت evidence واقعی local **CLOSED** تلقی نمی‌شود.


## 10. Implementation checkpoint — 2026-09-28

Implemented the first composition seam:

- `backend/agent/runtime/generic_project_execution_composition.py`
  - `GenericProjectExecutionCompositionInput`
  - `GenericProjectExecutionComposer`
  - validates request-derived Project identity, workspace identity, model/binding/routing identity;
  - derives canonical routing through `GenericProjectTaskRoutingAdapter`;
  - delegates execution to the existing `ProjectExecutionApplicationBoundary`.
- `ProjectExecutionApplicationBoundary.run(...)` now accepts an optional complete canonical execution context:
  - `execution_model`
  - `operation_binding`
  - `routing_requirements`
  These three inputs are all-or-nothing and identity-validated before entering `ProjectExecutionLoop`.
- `backend/tests/test_generic_project_execution_composition.py` adds direct composition coverage for:
  - generic multi-stage TaskGraph;
  - capability preservation;
  - identity drift fail-closed;
  - delegation to the existing application boundary.

This checkpoint does **not** close Batch 25.5. Local authoritative test evidence, compile/diff validation, and final documentation/validation-log closure remain required.


## 11. Final Local Validation — 2026-09-28

Batch 25.5 is closed after developer-machine validation of the generic execution composition against the existing production execution authority.

### Implementation

- Added `backend/agent/runtime/generic_project_execution_composition.py`.
- Added `GenericProjectExecutionCompositionInput` and `GenericProjectExecutionComposer`.
- Validated request-derived Project identity, workspace identity, execution-model identity, operation-binding identity and routing identity.
- Reused `GenericProjectTaskRoutingAdapter` for canonical routing.
- Delegated execution to the existing `ProjectExecutionApplicationBoundary`.
- Extended `ProjectExecutionApplicationBoundary.run(...)` with an all-or-nothing canonical execution context:
  - `execution_model`
  - `operation_binding`
  - `routing_requirements`
- Preserved a supplied generic operation binding instead of reconstructing it through legacy domain-specific operation kinds.

### Real generic execution acceptance

The direct acceptance test demonstrates:

`Generic Project Plan → Materialization → Routing → GenericProjectExecutionComposer → ProjectExecutionApplicationBoundary → existing ProjectExecutionLoop → ActionExecutor → Workspace → ProjectExecutionStateStore`

The scenario uses a generic two-stage TaskGraph with `create_file` operations and does not depend on Flutter, Android Studio or the `counter` domain.

Observed assertions include:

- both generic workspace artifacts are created;
- durable execution state reaches `completed`;
- both Task execution states reach `completed`;
- the persisted active operation binding preserves the supplied `ACTION_EXECUTION` operation and `create_file` action for `task-1`;
- the canonical Project/workspace/plan identities remain bound.

### Local authoritative validation

Command:

```
python -m unittest \
  tests.test_generic_project_execution_composition \
  tests.test_project_execution_application \
  tests.test_task_runner_project_execution_composition \
  tests.test_project_execution_loop

python -m compileall agent tests

git diff --check
git diff main...HEAD --check
git status --short
```

Result:

- **29/29 tests PASS**
- `python -m compileall agent tests`: **PASS**
- `git diff --check`: **PASS**
- `git diff main...HEAD --check`: **PASS**
- `git status --short`: only previously known unrelated developer/runtime changes were present; they were not modified, reset, stashed or committed by Batch 25.5.

### Acceptance coverage

- AC-25.5.1: PASS
- AC-25.5.2: PASS
- AC-25.5.3: PASS
- AC-25.5.4: PASS
- AC-25.5.5: PASS
- AC-25.5.6: PASS
- AC-25.5.7: PASS
- AC-25.5.8: PASS
- AC-25.5.9: PASS
- AC-25.5.10: PASS
- AC-25.5.11: PASS
- AC-25.5.12: PASS

**Status: CLOSED — PASS.**
